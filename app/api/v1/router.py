from fastapi import APIRouter
from app.api.v1 import events, metrics, funnel

api_router = APIRouter()

api_router.include_router(events.router)
api_router.include_router(metrics.router)
api_router.include_router(funnel.router)