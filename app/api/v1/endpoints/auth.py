"""Authentication endpoints."""
from fastapi import APIRouter, HTTPException, Request, status

from app.adapters.oauth.apple import apple_oauth
from app.adapters.oauth.google import google_oauth
from app.api.deps import CurrentUser, DbSession
from app.config import get_settings
from app.domain.services.auth_service import auth_service
from app.schemas.auth import (
    AppleAuthRequest,
    ConvertGuestRequest,
    ForgotPasswordRequest,
    GoogleAuthRequest,
    GuestRequest,
    GuestResponse,
    LoginRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    SignupRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse

settings = get_settings()
router = APIRouter(prefix="/auth", tags=["Authentication"])


def _get_token_response(access_token: str, refresh_token: str) -> TokenResponse:
    """Create token response."""
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(request: SignupRequest, db: DbSession):
    """Create a new user account."""
    try:
        user, access_token, refresh_token = await auth_service.signup(
            db=db,
            email=request.email,
            password=request.password,
            display_name=request.display_name,
        )
        return _get_token_response(access_token, refresh_token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, req: Request, db: DbSession):
    """Login with email and password."""
    try:
        client_ip = req.client.host if req.client else None
        user_agent = req.headers.get("User-Agent")

        user, access_token, refresh_token = await auth_service.login(
            db=db,
            email=request.email,
            password=request.password,
            device_info=user_agent,
            ip_address=client_ip,
        )
        return _get_token_response(access_token, refresh_token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: RefreshTokenRequest, db: DbSession):
    """Logout and revoke refresh token."""
    await auth_service.logout(db, request.refresh_token)


@router.get("/me", response_model=UserResponse)
async def get_current_user(current_user: CurrentUser):
    """Get current authenticated user."""
    return UserResponse.model_validate(current_user)


@router.post("/refresh-token", response_model=TokenResponse)
async def refresh_token(request: RefreshTokenRequest, db: DbSession):
    """Refresh access token using refresh token."""
    try:
        access_token, new_refresh_token = await auth_service.refresh_tokens(
            db=db,
            refresh_token=request.refresh_token,
        )
        return _get_token_response(access_token, new_refresh_token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(request: ForgotPasswordRequest, db: DbSession):
    """Request password reset email."""
    token = await auth_service.request_password_reset(db, request.email)
    # In production, send email with reset link
    # For now, just acknowledge the request
    return {"message": "If the email exists, a reset link has been sent"}


@router.post("/reset-password")
async def reset_password(request: ResetPasswordRequest, db: DbSession):
    """Reset password with token."""
    success = await auth_service.reset_password(
        db=db,
        token=request.token,
        new_password=request.password,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )
    return {"message": "Password reset successful"}


@router.post("/google", response_model=TokenResponse)
async def google_auth(request: GoogleAuthRequest, db: DbSession):
    """Authenticate with Google."""
    user_info = await google_oauth.verify_token(request.id_token)
    if not user_info:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token",
        )

    try:
        user, access_token, refresh_token = await auth_service.google_auth(
            db=db,
            google_id=user_info["google_id"],
            email=user_info["email"],
            name=user_info.get("name"),
        )
        return _get_token_response(access_token, refresh_token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/apple", response_model=TokenResponse)
async def apple_auth(request: AppleAuthRequest, db: DbSession):
    """Authenticate with Apple Sign In."""
    user_info = await apple_oauth.verify_token(request.identity_token)
    if not user_info:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Apple token",
        )

    try:
        user, access_token, refresh_token = await auth_service.apple_auth(
            db=db,
            apple_id=user_info["apple_id"],
            email=user_info.get("email") or request.email,
            name=request.full_name,
        )
        return _get_token_response(access_token, refresh_token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/guest", response_model=GuestResponse)
async def create_guest(request: GuestRequest, db: DbSession):
    """Create a guest account."""
    user, access_token, refresh_token = await auth_service.create_guest(
        db=db,
        device_id=request.device_id,
    )

    scans_remaining = settings.guest_scan_limit - user.guest_scan_count

    return GuestResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
        scans_remaining=max(0, scans_remaining),
    )


@router.post("/convert-guest", response_model=TokenResponse)
async def convert_guest(
    request: ConvertGuestRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    """Convert guest account to full account."""
    if not current_user.is_guest:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is not a guest",
        )

    try:
        user, access_token, refresh_token = await auth_service.convert_guest(
            db=db,
            user=current_user,
            email=request.email,
            password=request.password,
            display_name=request.display_name,
        )
        return _get_token_response(access_token, refresh_token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
