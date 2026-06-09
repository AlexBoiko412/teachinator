import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from core.config import get_settings
from core.database import engine, Base
from core.rate_limit import limiter
from api.routes import auth, exercises, sessions, shop, users

settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Teachinator backend...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database ready.")
    yield
    logger.info("Shutting down...")
    await engine.dispose()

app = FastAPI(
    title="Teachinator API",
    description="Automated game-based educational content generation",
    version="2.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    response = JSONResponse(
        status_code=429,
        content={"detail": "Забагато запитів. Зачекай хвилину і спробуй знову."},
    )
    return request.app.state.limiter._inject_headers(response, request.state.view_rate_limit)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(exercises.router, prefix="/api")
app.include_router(sessions.router, prefix="/api")
app.include_router(shop.router, prefix="/api")
app.include_router(users.router, prefix="/api")

@app.get("/health")
async def health():
    return {"status": "ok", "service": "teachinator-backend"}

@app.get("/")
async def root():
    return {"message": "Teachinator API v2.0.0", "docs": "/docs"}
