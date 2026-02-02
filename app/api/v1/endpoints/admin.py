"""Admin endpoints."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy import delete, func, select

from app.api.deps import CurrentAdminUser, DbSession
from app.domain.services.product_service import product_service
from app.persistence.models.additive import Additive
from app.persistence.models.audit import AdminAuditLog
from app.persistence.models.product import Product, ProductScore
from app.persistence.models.user import User

router = APIRouter(prefix="/admin", tags=["Admin"])


# Schemas
class ProductListItem(BaseModel):
    id: UUID
    barcode: str
    name: Optional[str]
    brand: Optional[str]
    source: str
    nutri_score_grade: Optional[str]
    is_complete: bool

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    items: list[ProductListItem]
    total: int
    page: int
    page_size: int


class ProductUpdateRequest(BaseModel):
    name: Optional[str] = None
    brand: Optional[str] = None
    categories: Optional[str] = None
    energy_kcal: Optional[float] = None
    fat: Optional[float] = None
    saturated_fat: Optional[float] = None
    sugars: Optional[float] = None
    fiber: Optional[float] = None
    protein: Optional[float] = None
    salt: Optional[float] = None


class ScoreOverrideRequest(BaseModel):
    nutri_score_grade: str
    reason: str


class AdditiveRequest(BaseModel):
    e_number: str
    name: str
    category: str
    risk_level: str = "safe"
    description: Optional[str] = None
    health_concerns: Optional[str] = None
    eu_approved: bool = True
    fda_approved: bool = True


class AdditiveResponse(BaseModel):
    id: UUID
    e_number: str
    name: str
    category: str
    risk_level: str
    eu_approved: bool
    fda_approved: bool

    model_config = {"from_attributes": True}


class UserListItem(BaseModel):
    id: UUID
    email: Optional[str]
    display_name: Optional[str]
    account_type: str
    is_guest: bool
    is_admin: bool
    is_active: bool

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    items: list[UserListItem]
    total: int
    page: int
    page_size: int


class AuditLogItem(BaseModel):
    id: UUID
    admin_id: Optional[UUID]
    action: str
    resource_type: str
    resource_id: Optional[str]
    created_at: str

    model_config = {"from_attributes": True}


class StatsResponse(BaseModel):
    total_users: int
    total_products: int
    total_scans: int
    active_users_today: int


async def log_audit(
    db,
    admin: User,
    action: str,
    resource_type: str,
    resource_id: str = None,
    old_values: dict = None,
    new_values: dict = None,
    request: Request = None,
):
    """Log admin action."""
    log = AdminAuditLog(
        admin_id=admin.id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        old_values=old_values,
        new_values=new_values,
        ip_address=request.client.host if request and request.client else None,
        user_agent=request.headers.get("User-Agent") if request else None,
    )
    db.add(log)


# Products
@router.get("/products", response_model=ProductListResponse)
async def list_products(
    admin: CurrentAdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    source: Optional[str] = None,
    has_score: Optional[bool] = None,
):
    """List products with filters."""
    query = select(Product)

    if source:
        query = query.where(Product.source == source)

    # Count
    count_query = select(func.count(Product.id))
    if source:
        count_query = count_query.where(Product.source == source)
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0

    # Results
    result = await db.execute(
        query.order_by(Product.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    products = list(result.scalars().all())

    items = []
    for p in products:
        items.append(
            ProductListItem(
                id=p.id,
                barcode=p.barcode,
                name=p.name,
                brand=p.brand,
                source=p.source,
                nutri_score_grade=p.current_score.nutri_score_grade if p.current_score else None,
                is_complete=p.is_complete,
            )
        )

    return ProductListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.patch("/products/{product_id}")
async def update_product(
    product_id: UUID,
    request: ProductUpdateRequest,
    admin: CurrentAdminUser,
    db: DbSession,
    req: Request,
):
    """Update product details."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    old_values = {}
    new_values = {}

    for field, value in request.model_dump(exclude_unset=True).items():
        if value is not None:
            old_values[field] = getattr(product, field)
            setattr(product, field, value)
            new_values[field] = value

    await log_audit(
        db, admin, "update", "product", str(product_id), old_values, new_values, req
    )

    await db.flush()
    return {"message": "Product updated"}


@router.post("/products/{product_id}/override-score")
async def override_score(
    product_id: UUID,
    request: ScoreOverrideRequest,
    admin: CurrentAdminUser,
    db: DbSession,
    req: Request,
):
    """Override product Nutri-Score."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if request.nutri_score_grade not in ("A", "B", "C", "D", "E"):
        raise HTTPException(status_code=400, detail="Invalid grade")

    # Mark old scores as not current
    for score in product.scores:
        score.is_current = False

    # Create override score
    score = ProductScore(
        product_id=product_id,
        nutri_score_grade=request.nutri_score_grade,
        nutri_score_value=0,
        negative_points=0,
        positive_points=0,
        is_current=True,
        is_overridden=True,
        override_reason=request.reason,
    )
    db.add(score)

    await log_audit(
        db,
        admin,
        "override_score",
        "product",
        str(product_id),
        new_values={"grade": request.nutri_score_grade, "reason": request.reason},
        request=req,
    )

    await db.flush()
    return {"message": "Score overridden"}


@router.post("/products/{product_id}/refresh")
async def refresh_product(
    product_id: UUID,
    admin: CurrentAdminUser,
    db: DbSession,
    req: Request,
):
    """Refresh product from external API."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    refreshed = await product_service.refresh_product(db, product.barcode)

    await log_audit(db, admin, "refresh", "product", str(product_id), request=req)

    if not refreshed:
        raise HTTPException(status_code=404, detail="Product not found in external API")

    return {"message": "Product refreshed"}


# Additives
@router.get("/additives", response_model=list[AdditiveResponse])
async def list_additives(
    admin: CurrentAdminUser,
    db: DbSession,
):
    """List all additives."""
    result = await db.execute(select(Additive).order_by(Additive.e_number))
    additives = list(result.scalars().all())
    return [AdditiveResponse.model_validate(a) for a in additives]


@router.post("/additives", response_model=AdditiveResponse, status_code=201)
async def create_additive(
    request: AdditiveRequest,
    admin: CurrentAdminUser,
    db: DbSession,
    req: Request,
):
    """Create additive."""
    # Check if exists
    result = await db.execute(select(Additive).where(Additive.e_number == request.e_number))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Additive already exists")

    additive = Additive(**request.model_dump())
    db.add(additive)

    await log_audit(
        db, admin, "create", "additive", request.e_number, new_values=request.model_dump(), request=req
    )

    await db.flush()
    return AdditiveResponse.model_validate(additive)


@router.put("/additives/{additive_id}", response_model=AdditiveResponse)
async def update_additive(
    additive_id: UUID,
    request: AdditiveRequest,
    admin: CurrentAdminUser,
    db: DbSession,
    req: Request,
):
    """Update additive."""
    result = await db.execute(select(Additive).where(Additive.id == additive_id))
    additive = result.scalar_one_or_none()

    if not additive:
        raise HTTPException(status_code=404, detail="Additive not found")

    old_values = additive.to_dict()
    for field, value in request.model_dump().items():
        setattr(additive, field, value)

    await log_audit(
        db, admin, "update", "additive", str(additive_id), old_values, request.model_dump(), req
    )

    await db.flush()
    return AdditiveResponse.model_validate(additive)


@router.delete("/additives/{additive_id}", status_code=204)
async def delete_additive(
    additive_id: UUID,
    admin: CurrentAdminUser,
    db: DbSession,
    req: Request,
):
    """Delete additive."""
    result = await db.execute(select(Additive).where(Additive.id == additive_id))
    additive = result.scalar_one_or_none()

    if not additive:
        raise HTTPException(status_code=404, detail="Additive not found")

    await log_audit(db, admin, "delete", "additive", str(additive_id), request=req)
    await db.delete(additive)


# Users
@router.get("/users", response_model=UserListResponse)
async def list_users(
    admin: CurrentAdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """List users."""
    count_result = await db.execute(select(func.count(User.id)))
    total = count_result.scalar() or 0

    result = await db.execute(
        select(User)
        .order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    users = list(result.scalars().all())

    return UserListResponse(
        items=[UserListItem.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
    )


# Audit logs
@router.get("/audit-logs")
async def list_audit_logs(
    admin: CurrentAdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    """List audit logs."""
    result = await db.execute(
        select(AdminAuditLog)
        .order_by(AdminAuditLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    logs = list(result.scalars().all())

    return {
        "items": [
            {
                "id": str(log.id),
                "admin_id": str(log.admin_id) if log.admin_id else None,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
        "page": page,
        "page_size": page_size,
    }


# Stats
@router.get("/stats", response_model=StatsResponse)
async def get_stats(
    admin: CurrentAdminUser,
    db: DbSession,
):
    """Get dashboard stats."""
    from datetime import datetime, timedelta, timezone
    from app.persistence.models.scan import ScanEvent

    # Total users
    users_result = await db.execute(select(func.count(User.id)))
    total_users = users_result.scalar() or 0

    # Total products
    products_result = await db.execute(select(func.count(Product.id)))
    total_products = products_result.scalar() or 0

    # Total scans
    scans_result = await db.execute(select(func.count(ScanEvent.id)))
    total_scans = scans_result.scalar() or 0

    # Active users today
    today = datetime.now(timezone.utc).date()
    active_result = await db.execute(
        select(func.count(func.distinct(ScanEvent.user_id))).where(
            func.date(ScanEvent.scanned_at) == today
        )
    )
    active_users_today = active_result.scalar() or 0

    return StatsResponse(
        total_users=total_users,
        total_products=total_products,
        total_scans=total_scans,
        active_users_today=active_users_today,
    )
