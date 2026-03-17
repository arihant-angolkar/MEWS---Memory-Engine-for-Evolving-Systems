from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import router as api_router

app = FastAPI(
    title="MEWS: Memory Engine for Evolving Systems",
    description="Foundational memory infrastructure for AI agents.",
    version="0.1.0"
)

# Allow CORS for the frontend observatory
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

from app.api.policy_debug import router as policy_router
app.include_router(policy_router, tags=["Debug - Policy Engine"])

from app.api.reasoning_debug import router as reasoning_router
app.include_router(reasoning_router, tags=["Debug - Reasoning Engine"])

from app.api.collaboration_debug import router as collaboration_router
app.include_router(collaboration_router, tags=["Debug - Multi-Agent Collaboration"])

from app.core.scheduler import MEWSScheduler

@app.on_event("startup")
async def startup_event():
    scheduler = MEWSScheduler()
    scheduler.start()

@app.get("/")
async def root():
    return {"system": "MEWS", "status": "active", "philosophy": "Memory is Experience"}
