import sys
from pathlib import Path

# Add server directory to path
server_dir = Path(__file__).parent
sys.path.insert(0, str(server_dir))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from api import api_router
from utils.logger import logger
from utils.config import config

# Create FastAPI application
app = FastAPI(
    title="RuStore APK Uploader",
    description="API for uploading Android APK files to RuStore Console",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router)

# Static files for frontend (will be served from client/dist)
client_dist = server_dir.parent / "client" / "dist"

# Check if frontend exists and mount assets
if client_dist.exists():
    try:
        app.mount("/assets", StaticFiles(directory=client_dist / "assets"), name="assets")
        logger.info(f"Frontend assets mounted from {client_dist / 'assets'}")
    except Exception as e:
        logger.warning(f"Failed to mount frontend assets: {e}")


@app.get("/")
async def root():
    """Serve frontend or API info."""
    index_file = client_dist / "index.html"

    logger.debug(f"Client dist path: {client_dist}, exists: {client_dist.exists()}")
    logger.debug(f"Index file path: {index_file}, exists: {index_file.exists()}")

    # Check if frontend build exists (check at request time)
    if client_dist.exists() and index_file.exists():
        logger.info("Serving frontend index.html")
        return FileResponse(index_file)
    else:
        logger.warning("Frontend not built, returning API info")
        return {
            "name": "RuStore APK Uploader",
            "version": "1.0.0",
            "api_docs": "/api/docs",
            "message": "Frontend not built. See README for build instructions. Run 'cd client && npm run build'"
        }


@app.on_event("startup")
async def startup_event():
    """Application startup."""
    logger.info("Starting RuStore APK Uploader...")
    logger.info(f"API docs available at http://localhost:{config.APP_PORT}/api/docs")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown."""
    logger.info("Shutting down RuStore APK Uploader...")


def main():
    """Run the application."""
    import uvicorn

    logger.info(f"Starting server on port {config.APP_PORT}")

    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=config.APP_PORT,
        log_level=config.LOG_LEVEL.lower(),
        reload=True  # Enable for development
    )


if __name__ == "__main__":
    main()
