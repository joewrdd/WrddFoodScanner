"""API v1 router."""
from fastapi import APIRouter

from app.api.v1.endpoints import admin, auth, avatar, health, history, products, search, users

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(products.router)
api_router.include_router(users.router)
api_router.include_router(history.router)
api_router.include_router(avatar.router)
api_router.include_router(search.router)
api_router.include_router(admin.router)
