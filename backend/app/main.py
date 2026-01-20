from fastapi import FastAPI
from contextlib import asynccontextmanager
from .database import db
from .routers import session, transcript

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    db.connect()
    yield
    # Shutdown
    db.close()

app = FastAPI(
    title="Virtual GD System",
    description="Backend for Virtual Group Discussion with AI Participants",
    version="1.0.0",
    lifespan=lifespan
)

@app.get("/")
async def health_check():
    return {"status": "ok", "service": "Virtual GD Backend"}

app.include_router(session.router)
app.include_router(transcript.router)

