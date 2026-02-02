"""Authentication service."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.persistence.models.user import AccountType, User, UserSession
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    generate_token,
    hash_password,
    hash_token,
    validate_refresh_token,
    verify_password,
)

settings = get_settings()


class AuthService:
    """Authentication service."""

    async def signup(
        self,
        db: AsyncSession,
        email: str,
        password: str,
        display_name: Optional[str] = None,
    ) -> Tuple[User, str, str]:
        """Create new user account and return tokens."""
        # Check if email exists
        existing = await db.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none():
            raise ValueError("Email already registered")

        # Create user
        user = User(
            email=email.lower(),
            password_hash=hash_password(password),
            account_type=AccountType.EMAIL.value,
            display_name=display_name,
        )
        db.add(user)
        await db.flush()

        # Create tokens
        access_token, refresh_token = await self._create_session(db, user)

        return user, access_token, refresh_token

    async def login(
        self,
        db: AsyncSession,
        email: str,
        password: str,
        device_info: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> Tuple[User, str, str]:
        """Login user and return tokens."""
        result = await db.execute(select(User).where(User.email == email.lower()))
        user = result.scalar_one_or_none()

        if not user or not user.password_hash:
            raise ValueError("Invalid email or password")

        if not verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")

        if not user.is_active:
            raise ValueError("Account is disabled")

        # Create tokens
        access_token, refresh_token = await self._create_session(
            db, user, device_info=device_info, ip_address=ip_address
        )

        return user, access_token, refresh_token

    async def logout(self, db: AsyncSession, refresh_token: str) -> bool:
        """Revoke refresh token."""
        token_hash = hash_token(refresh_token)
        result = await db.execute(
            select(UserSession).where(UserSession.refresh_token_hash == token_hash)
        )
        session = result.scalar_one_or_none()

        if session:
            session.is_revoked = True
            await db.flush()
            return True

        return False

    async def refresh_tokens(
        self,
        db: AsyncSession,
        refresh_token: str,
    ) -> Tuple[str, str]:
        """Refresh access and refresh tokens."""
        # Validate token
        payload = validate_refresh_token(refresh_token)
        if not payload:
            raise ValueError("Invalid refresh token")

        # Check session
        token_hash = hash_token(refresh_token)
        result = await db.execute(
            select(UserSession).where(UserSession.refresh_token_hash == token_hash)
        )
        session = result.scalar_one_or_none()

        if not session or session.is_revoked:
            raise ValueError("Token has been revoked")

        if session.expires_at < datetime.now(timezone.utc):
            raise ValueError("Token has expired")

        # Get user
        user_id = uuid.UUID(payload["sub"])
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user or not user.is_active:
            raise ValueError("User not found or disabled")

        # Revoke old session and create new
        session.is_revoked = True

        access_token, new_refresh_token = await self._create_session(db, user)

        return access_token, new_refresh_token

    async def create_guest(
        self,
        db: AsyncSession,
        device_id: str,
    ) -> Tuple[User, str, str]:
        """Create guest user."""
        # Check if device already has a guest
        result = await db.execute(
            select(User).where(User.device_id == device_id, User.is_guest == True)
        )
        existing = result.scalar_one_or_none()

        if existing:
            # Return existing guest
            access_token, refresh_token = await self._create_session(db, existing)
            return existing, access_token, refresh_token

        # Create new guest
        user = User(
            account_type=AccountType.GUEST.value,
            is_guest=True,
            device_id=device_id,
            display_name=f"Guest_{device_id[:8]}",
        )
        db.add(user)
        await db.flush()

        access_token, refresh_token = await self._create_session(db, user)

        return user, access_token, refresh_token

    async def convert_guest(
        self,
        db: AsyncSession,
        user: User,
        email: str,
        password: str,
        display_name: Optional[str] = None,
    ) -> Tuple[User, str, str]:
        """Convert guest to full account."""
        if not user.is_guest:
            raise ValueError("User is not a guest")

        # Check email availability
        result = await db.execute(select(User).where(User.email == email.lower()))
        if result.scalar_one_or_none():
            raise ValueError("Email already registered")

        # Update user
        user.email = email.lower()
        user.password_hash = hash_password(password)
        user.account_type = AccountType.EMAIL.value
        user.is_guest = False
        if display_name:
            user.display_name = display_name

        await db.flush()

        # Create new tokens
        access_token, refresh_token = await self._create_session(db, user)

        return user, access_token, refresh_token

    async def google_auth(
        self,
        db: AsyncSession,
        google_id: str,
        email: str,
        name: Optional[str] = None,
    ) -> Tuple[User, str, str]:
        """Authenticate with Google."""
        # Check for existing user by Google ID
        result = await db.execute(select(User).where(User.google_id == google_id))
        user = result.scalar_one_or_none()

        if user:
            if not user.is_active:
                raise ValueError("Account is disabled")
            access_token, refresh_token = await self._create_session(db, user)
            return user, access_token, refresh_token

        # Check for existing user by email
        result = await db.execute(select(User).where(User.email == email.lower()))
        user = result.scalar_one_or_none()

        if user:
            # Link Google ID to existing account
            user.google_id = google_id
            if not user.is_active:
                raise ValueError("Account is disabled")
            await db.flush()
            access_token, refresh_token = await self._create_session(db, user)
            return user, access_token, refresh_token

        # Create new user
        user = User(
            email=email.lower(),
            google_id=google_id,
            account_type=AccountType.GOOGLE.value,
            display_name=name,
            email_verified=True,
        )
        db.add(user)
        await db.flush()

        access_token, refresh_token = await self._create_session(db, user)

        return user, access_token, refresh_token

    async def apple_auth(
        self,
        db: AsyncSession,
        apple_id: str,
        email: Optional[str] = None,
        name: Optional[str] = None,
    ) -> Tuple[User, str, str]:
        """Authenticate with Apple."""
        # Check for existing user by Apple ID
        result = await db.execute(select(User).where(User.apple_id == apple_id))
        user = result.scalar_one_or_none()

        if user:
            if not user.is_active:
                raise ValueError("Account is disabled")
            access_token, refresh_token = await self._create_session(db, user)
            return user, access_token, refresh_token

        # Check for existing user by email (if provided)
        if email:
            result = await db.execute(select(User).where(User.email == email.lower()))
            user = result.scalar_one_or_none()

            if user:
                user.apple_id = apple_id
                if not user.is_active:
                    raise ValueError("Account is disabled")
                await db.flush()
                access_token, refresh_token = await self._create_session(db, user)
                return user, access_token, refresh_token

        # Create new user
        user = User(
            email=email.lower() if email else None,
            apple_id=apple_id,
            account_type=AccountType.APPLE.value,
            display_name=name,
            email_verified=bool(email),
        )
        db.add(user)
        await db.flush()

        access_token, refresh_token = await self._create_session(db, user)

        return user, access_token, refresh_token

    async def request_password_reset(
        self,
        db: AsyncSession,
        email: str,
    ) -> Optional[str]:
        """Request password reset. Returns token if user exists."""
        result = await db.execute(select(User).where(User.email == email.lower()))
        user = result.scalar_one_or_none()

        if not user:
            return None

        # Generate reset token
        token = generate_token(32)
        user.password_reset_token = hash_token(token)
        user.password_reset_expires = datetime.now(timezone.utc) + timedelta(hours=1)

        await db.flush()

        return token

    async def reset_password(
        self,
        db: AsyncSession,
        token: str,
        new_password: str,
    ) -> bool:
        """Reset password with token."""
        token_hash = hash_token(token)
        result = await db.execute(
            select(User).where(User.password_reset_token == token_hash)
        )
        user = result.scalar_one_or_none()

        if not user:
            return False

        if (
            not user.password_reset_expires
            or user.password_reset_expires < datetime.now(timezone.utc)
        ):
            return False

        # Update password
        user.password_hash = hash_password(new_password)
        user.password_reset_token = None
        user.password_reset_expires = None

        # Revoke all sessions
        await db.execute(
            UserSession.__table__.update()
            .where(UserSession.user_id == user.id)
            .values(is_revoked=True)
        )

        await db.flush()

        return True

    async def _create_session(
        self,
        db: AsyncSession,
        user: User,
        device_info: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> Tuple[str, str]:
        """Create access and refresh tokens with session."""
        access_token = create_access_token(
            subject=str(user.id),
            is_admin=user.is_admin,
        )
        refresh_token = create_refresh_token(subject=str(user.id))

        # Store session
        session = UserSession(
            user_id=user.id,
            refresh_token_hash=hash_token(refresh_token),
            device_info=device_info,
            ip_address=ip_address,
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.refresh_token_expire_days),
        )
        db.add(session)
        await db.flush()

        return access_token, refresh_token


# Singleton instance
auth_service = AuthService()
