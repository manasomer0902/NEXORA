from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    health,
    catalogue,
    inventory,
    shopping,
    checkout,
    orders,
    admin,
    storefront,
)

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(catalogue.router)
api_router.include_router(inventory.router)
api_router.include_router(shopping.router)
api_router.include_router(checkout.router)
api_router.include_router(orders.router)
api_router.include_router(admin.router)
api_router.include_router(storefront.router)
