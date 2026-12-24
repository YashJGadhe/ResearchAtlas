"""
Research Atlas — FastAPI entry point.

Run locally:
    uvicorn app.main:app --reload --port 8000
"""

from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.core.config import settings
from app.core.database import connect_to_mongo, close_mongo_connection
from app.core.scheduler import start_scheduler, stop_scheduler

from app.routes import (
    auth_routes,
    seed_routes,
    faculty_routes,
    export_routes,
    user_routes,
    papers_routes,
    snapshot_routes,
    scimago_routes,
    admin_registration_routes,
    profile_routes,
    notification_routes,
    admin_notification_routes,
)

from app.utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # --- startup ---
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    await connect_to_mongo()
    start_scheduler()
    yield
    # --- shutdown ---
    stop_scheduler()
    await close_mongo_connection()
    logger.info("👋 Shutdown complete")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS — allow the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth_routes.router)
app.include_router(user_routes.router)
app.include_router(seed_routes.router)
app.include_router(faculty_routes.router)
app.include_router(export_routes.router)
app.include_router(papers_routes.router)
app.include_router(snapshot_routes.router)
app.include_router(scimago_routes.router)
app.include_router(admin_registration_routes.router)
app.include_router(profile_routes.router)
app.include_router(notification_routes.router)
app.include_router(admin_notification_routes.router)


@app.get("/api/health", tags=["Health"])
async def health():
    return {"status": "healthy"}


# ---------------------------------------------------------------------------
# Serve the React Frontend (For the .exe build)
# ---------------------------------------------------------------------------
frontend_path = os.path.join(os.path.dirname(__file__), "..", "dist")

# Mount the assets folder
if os.path.exists(frontend_path):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_path, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_react(full_path: str):
        # Don't intercept API calls
        if full_path.startswith("api/"):
            return {"error": "API route not found"}
        return FileResponse(os.path.join(frontend_path, "index.html"))
else:
    logger.warning("⚠️ Frontend 'dist' folder not found. Run 'npm run build' in the frontend folder.")

































# """







# Research Atlas — FastAPI entry point.

# Run locally:
#     uvicorn app.main:app --reload --port 8000
# """

# from contextlib import asynccontextmanager

# from fastapi import FastAPI
# from fastapi.middleware.cors import CORSMiddleware

# from app.core.config import settings
# from app.core.database import connect_to_mongo, close_mongo_connection

# from app.core.scheduler import start_scheduler, stop_scheduler


# from app.routes import (
#     auth_routes,
#     seed_routes,
#     faculty_routes,
#     export_routes,
#     user_routes,
#     papers_routes,
#     snapshot_routes,
#     scimago_routes,
#     admin_registration_routes,
#     profile_routes,
#     notification_routes,          # ← add this
#     admin_notification_routes,     # ← add

# )

# from app.utils.logger import get_logger

# logger = get_logger(__name__)


# @asynccontextmanager
# async def lifespan(_app: FastAPI):
#     # --- startup ---
#     logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
#     await connect_to_mongo()
#     yield
#     # --- shutdown ---
#     await close_mongo_connection()
#     logger.info("👋 Shutdown complete")
    
# @asynccontextmanager
# async def lifespan(_app: FastAPI):
#     logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
#     await connect_to_mongo()
#     start_scheduler()
#     yield
#     stop_scheduler()
#     await close_mongo_connection()
#     logger.info("👋 Shutdown complete")


# app = FastAPI(
#     title=settings.APP_NAME,
#     version=settings.APP_VERSION,
#     lifespan=lifespan,
# )

# # CORS — allow the React frontend
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://127.0.0.1:5173"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Routers
# app.include_router(auth_routes.router)
# app.include_router(user_routes.router)
# app.include_router(seed_routes.router)
# app.include_router(faculty_routes.router)
# app.include_router(export_routes.router)
# app.include_router(papers_routes.router)
# app.include_router(snapshot_routes.router)
# app.include_router(scimago_routes.router)
# app.include_router(admin_registration_routes.router)
# app.include_router(profile_routes.router)
# app.include_router(notification_routes.router)     # ← add this
# app.include_router(admin_notification_routes.router)   # ← add


# @app.get("/", tags=["Health"])
# async def root():
#     return {
#         "app": settings.APP_NAME,
#         "version": settings.APP_VERSION,
#         "status": "ok",
#     }


# @app.get("/health", tags=["Health"])
# async def health():
#     return {"status": "healthy"}