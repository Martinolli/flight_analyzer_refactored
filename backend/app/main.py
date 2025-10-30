from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import data, charts, assistant
from app.core.config import settings

app = FastAPI(
    title="Flight Data Analyzer API",
    version="2.0.0",
    docs_url="/api/docs"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(data.router, prefix="/api/v1/data", tags=["data"])
app.include_router(charts.router, prefix="/api/v1/charts", tags=["charts"])
app.include_router(assistant.router, prefix="/api/v1/assistant", tags=["assistant"])

@app.get("/health")
async def health_check():
    return {"status": "healthy"}