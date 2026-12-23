from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.audit import router as audit_router
from app.api.auth import router as auth_router
from app.api.bills import router as bills_router
from app.api.dashboard import router as dashboard_router
from app.api.inventory import router as inventory_router
from app.api.products import router as products_router
from app.api.purchasing import router as purchasing_router
from app.api.returns import router as returns_router
from app.api.warehouses import router as warehouses_router

app = FastAPI(title="NEXUS INVENTORY", version="1.0.0")

# Flask frontend (port 5001) ke browser ko API call karne ki permission
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5001", "http://localhost:5001"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(products_router, prefix="/api/v1")
app.include_router(warehouses_router, prefix="/api/v1")
app.include_router(inventory_router, prefix="/api/v1")
app.include_router(bills_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")
app.include_router(purchasing_router, prefix="/api/v1")
app.include_router(returns_router, prefix="/api/v1")


@app.get("/api/v1/health")
def health_check():
    return {"status": "ok", "service": "nexus-inventory"}
