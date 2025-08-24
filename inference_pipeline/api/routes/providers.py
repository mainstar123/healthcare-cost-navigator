from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from loguru import logger

from core.database import get_postgres_connection
from core.opik_monitoring import track_search_query
from models.provider import ProviderResponse
from services.provider_service import ProviderService

router = APIRouter()

@router.get("/providers", response_model=List[ProviderResponse])
async def search_providers(
    drg: Optional[str] = Query(None, description="MS-DRG code or description to search for"),
    zip_code: Optional[str] = Query(None, description="ZIP code for location-based search"),
    radius_km: Optional[int] = Query(50, description="Search radius in kilometers"),
    limit: Optional[int] = Query(20, description="Maximum number of results to return")
):
    """
    Search for healthcare providers offering specific procedures.
    
    - **drg**: MS-DRG code (e.g., "470") or description (e.g., "knee replacement")
    - **zip_code**: ZIP code for location-based search
    - **radius_km**: Search radius in kilometers (default: 50, max: 200)
    - **limit**: Maximum number of results (default: 20, max: 100)
    """
    try:
        # Validate parameters
        if radius_km and (radius_km < 1 or radius_km > 200):
            raise HTTPException(status_code=400, detail="Radius must be between 1 and 200 km")
        
        if limit and (limit < 1 or limit > 100):
            raise HTTPException(status_code=400, detail="Limit must be between 1 and 100")
        
        # Get database connection
        conn = await get_postgres_connection()
        
        # Create service and search
        service = ProviderService(conn)
        results = await service.search_providers(
            drg=drg,
            zip_code=zip_code,
            radius_km=radius_km,
            limit=limit
        )
        
        # Track search query
        track_search_query(
            query=f"drg={drg}, zip={zip_code}, radius={radius_km}",
            results=results,
            metadata={
                "drg": drg,
                "zip_code": zip_code,
                "radius_km": radius_km,
                "limit": limit
            },
            tags=["provider_search"]
        )
        
        logger.info(f"Found {len(results)} providers for search: drg={drg}, zip={zip_code}")
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching providers: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        if 'conn' in locals():
            await conn.close()

@router.get("/providers/{provider_id}", response_model=ProviderResponse)
async def get_provider(provider_id: str):
    """
    Get detailed information about a specific healthcare provider.
    
    - **provider_id**: CMS provider ID
    """
    try:
        conn = await get_postgres_connection()
        service = ProviderService(conn)
        provider = await service.get_provider_by_id(provider_id)
        
        if not provider:
            raise HTTPException(status_code=404, detail="Provider not found")
        
        return provider
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting provider {provider_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        if 'conn' in locals():
            await conn.close()
