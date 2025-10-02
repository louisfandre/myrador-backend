"""
Main FastAPI application for Myrador.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings
from app.core.database import engine, Base
from app.api import auth, organizations, funds, folders, documents, analyses, agents, agent_management, update_agents, update_agents_openai, upload_documents_to_agents
import os

# Create database tables
Base.metadata.create_all(bind=engine)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="SaaS B2B platform for investment funds and investment banks",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add trusted host middleware for multi-tenant
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]  # In production, specify exact domains
)

# Static files are now served from S3
# No need to mount local static files

# Include API routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(organizations.router, prefix="/api/v1")
app.include_router(funds.router, prefix="/api/v1")
app.include_router(folders.router, prefix="/api/v1")
app.include_router(analyses.router, prefix="/api/v1")
app.include_router(agents.router, prefix="/api/v1")
app.include_router(agent_management.router, prefix="/api/v1")
app.include_router(update_agents.router, prefix="/api/v1")
app.include_router(update_agents_openai.router, prefix="/api/v1")
app.include_router(upload_documents_to_agents.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")


@app.get("/")
async def root():
    """Root endpoint - redirect to S3 static files."""
    from fastapi.responses import RedirectResponse
    
    # Redirect to S3 static files
    s3_static_url = "https://myrador-static-files-prod.s3.eu-west-3.amazonaws.com/index.html"
    return RedirectResponse(url=s3_static_url)

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": settings.APP_NAME}

@app.get("/test-static")
async def test_static():
    """Test static files endpoint."""
    static_dir = "static"
    if os.path.exists(static_dir):
        files = []
        for root, dirs, filenames in os.walk(static_dir):
            for filename in filenames:
                files.append(os.path.join(root, filename).replace(static_dir + "/", ""))
        return {"static_dir": static_dir, "files": files}
    return {"error": "Static directory not found"}

# This route should be defined after all API routes


@app.middleware("http")
async def static_files_middleware(request: Request, call_next):
    """
    Middleware to handle static files before they reach the catch-all route.
    """
    path = request.url.path
    
    # Handle static files
    if path.startswith("/static/"):
        file_path = path.replace("/static/", "")
        full_file_path = os.path.join("static", file_path)
        
        # Try the normal path first
        if os.path.exists(full_file_path) and os.path.isfile(full_file_path):
            return FileResponse(full_file_path)
        
        # Try the nested static path as fallback
        nested_file_path = os.path.join("static", "static", file_path)
        if os.path.exists(nested_file_path) and os.path.isfile(nested_file_path):
            return FileResponse(nested_file_path)
        
        # If neither exists, return 404
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=404,
            content={"error": "File not found", "path": path, "file_path": file_path, "full_file_path": full_file_path, "nested_file_path": nested_file_path}
        )
    
    response = await call_next(request)
    return response

@app.middleware("http")
async def multi_tenant_middleware(request: Request, call_next):
    """
    Multi-tenant middleware to handle subdomain-based tenant resolution.
    """
    # Extract subdomain from request
    host = request.headers.get("host", "").lower()
    
    # Parse subdomain
    subdomain = None
    if "." in host and not host.endswith(".herokuapp.com"):
        # Extract subdomain from custom domain
        parts = host.split(".")
        if len(parts) >= 3:  # subdomain.domain.tld
            subdomain = parts[0]
    
    # Add tenant context to request state
    request.state.tenant_context = {
        "host": host,
        "subdomain": subdomain,
        "organization_id": None
    }
    
    # Process request
    response = await call_next(request)
    
    return response


# Serve frontend for SPA routing - only for non-API routes
@app.get("/")
async def serve_root():
    """Serve frontend root."""
    if os.path.exists("static/index.html"):
        return FileResponse("static/index.html")
    return {"error": "Frontend not available"}

@app.get("/folders/{folder_id}")
async def serve_folder_page(folder_id: int):
    """Serve frontend for folder pages."""
    if os.path.exists("static/index.html"):
        return FileResponse("static/index.html")
    return {"error": "Frontend not available"}

@app.get("/folders/{folder_id}/documents")
async def serve_folder_documents_page(folder_id: int):
    """Serve frontend for folder documents pages."""
    if os.path.exists("static/index.html"):
        return FileResponse("static/index.html")
    return {"error": "Frontend not available"}

@app.get("/funds/{fund_id}")
async def serve_fund_page(fund_id: int):
    """Serve frontend for fund pages."""
    if os.path.exists("static/index.html"):
        return FileResponse("static/index.html")
    return {"error": "Frontend not available"}

@app.get("/login")
async def serve_login_page():
    """Serve frontend for login page."""
    if os.path.exists("static/index.html"):
        return FileResponse("static/index.html")
    return {"error": "Frontend not available"}

@app.get("/dashboard")
async def serve_dashboard_page():
    """Serve frontend for dashboard page."""
    if os.path.exists("static/index.html"):
        return FileResponse("static/index.html")
    return {"error": "Frontend not available"}

@app.get("/manifest.json")
async def serve_manifest():
    """Serve manifest.json for PWA."""
    manifest_path = "static/manifest.json"
    if os.path.exists(manifest_path):
        return FileResponse(manifest_path)
    return {"error": "Manifest not found"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
