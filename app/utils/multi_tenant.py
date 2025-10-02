"""
Multi-tenant utilities for subdomain-based tenant resolution.
"""
from fastapi import Request, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.organization import Organization
from app.core.config import settings


def get_organization_from_subdomain(request: Request, db: Session) -> Organization:
    """
    Extract organization from subdomain or custom domain.
    
    Args:
        request: FastAPI request object
        db: Database session
    
    Returns:
        Organization: Organization for the current subdomain
    
    Raises:
        HTTPException: If organization not found
    """
    host = request.headers.get("host", "").lower()
    
    # Remove port if present
    if ":" in host:
        host = host.split(":")[0]
    
    # Check for custom domain first
    organization = db.query(Organization).filter(
        Organization.custom_domain == host
    ).first()
    
    if organization:
        return organization
    
    # Check for subdomain
    if host.endswith(f".{settings.BASE_DOMAIN}"):
        subdomain = host.replace(f".{settings.BASE_DOMAIN}", "")
        organization = db.query(Organization).filter(
            Organization.subdomain == subdomain
        ).first()
        
        if organization:
            return organization
    
    # Check if it's the main domain (for superuser access)
    if host == settings.BASE_DOMAIN:
        # Return a default organization or handle differently
        # For now, raise an error
        pass
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Organization not found for this subdomain"
    )


def validate_organization_access(user_org_id: int, target_org_id: int) -> bool:
    """
    Validate if user has access to target organization.
    
    Args:
        user_org_id: User's organization ID
        target_org_id: Target organization ID
    
    Returns:
        bool: True if access is allowed
    """
    return user_org_id == target_org_id


def get_tenant_context(request: Request, db: Session) -> dict:
    """
    Get tenant context from request.
    
    Args:
        request: FastAPI request object
        db: Database session
    
    Returns:
        dict: Tenant context information
    """
    try:
        organization = get_organization_from_subdomain(request, db)
        return {
            "organization_id": organization.id,
            "organization_name": organization.name,
            "subdomain": organization.subdomain,
            "custom_domain": organization.custom_domain
        }
    except HTTPException:
        return {
            "organization_id": None,
            "organization_name": None,
            "subdomain": None,
            "custom_domain": None
        }
