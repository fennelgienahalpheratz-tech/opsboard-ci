# cache test
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models
from .database import engine
from .routers import auth_router, sales, bookings

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="OpsBoard API",
    description="Internal sales dashboard + resource booking API.",
    version="1.0.0",
)

# CORS is wide open here for local/demo use. In the AKS deployment this
# should be locked down to the frontend's actual ingress hostname —
# left permissive intentionally so the reasoning is visible rather than
# silently "fixed" in a way that hides the trade-off.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(sales.router)
app.include_router(bookings.router)


@app.get("/health")
def health_check():
    """Used by the Kubernetes liveness/readiness probes — see k8s/backend-deployment.yaml."""
    return {"status": "ok"}
