from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.ingestion.router import router as ingestion_router
from app.detection.router import router as detection_router
from app.classification.router import router as classification_router
from app.risk.router import router as risk_router
from app.recommendation.router import router as recommendation_router
from app.api.router import router as api_router

app = FastAPI(title="ECDAT API", description="Enterprise Cryptographic Discovery & Analysis Tool API")

# Configure CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For local/docker demo, allow all. Restrict in production.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Root hello-world endpoint
@app.get("/")
async def root():
    return {"message": "Hello World from ECDAT FastAPI Backend!"}

# Health check endpoint
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "ECDAT Backend",
        "database": "connected"
    }

# Include all modular routers
app.include_router(ingestion_router, prefix="/api")
app.include_router(detection_router, prefix="/api")
app.include_router(classification_router, prefix="/api")
app.include_router(risk_router, prefix="/api")
app.include_router(recommendation_router, prefix="/api")
app.include_router(api_router, prefix="/api")
