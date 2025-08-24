import time
from typing import List, Optional, Dict, Any
from geopy.geocoders import Nominatim
from loguru import logger

from models.provider import ProviderResponse, ProcedureInfo

class ProviderService:
    """Service for provider-related database operations."""
    
    def __init__(self, connection):
        self.conn = connection
        self.geolocator = Nominatim(user_agent="healthcare_cost_navigator")

    async def search_providers(
        self,
        drg: Optional[str] = None,
        zip_code: Optional[str] = None,
        radius_km: int = 50,
        limit: int = 20
    ) -> List[ProviderResponse]:
        """Search for providers based on criteria."""
        start_time = time.time()
        
        try:
            # Build the query
            query_parts = []
            params = []
            param_count = 0
            
            # Base query
            base_query = """
                SELECT DISTINCT
                    p.provider_id,
                    p.provider_name,
                    p.provider_city,
                    p.provider_state,
                    p.provider_zip_code,
                    p.latitude,
                    p.longitude,
                    r.rating
                FROM providers p
                LEFT JOIN ratings r ON p.provider_id = r.provider_id
            """
            
            # Add DRG filter
            if drg:
                if drg.isdigit():
                    # Search by DRG code
                    query_parts.append("EXISTS (SELECT 1 FROM procedures pr WHERE pr.provider_id = p.provider_id AND pr.ms_drg_code = $%d)" % (param_count + 1))
                    params.append(int(drg))
                    param_count += 1
                else:
                    # Search by DRG description
                    query_parts.append("EXISTS (SELECT 1 FROM procedures pr WHERE pr.provider_id = p.provider_id AND pr.ms_drg_definition ILIKE $%d)" % (param_count + 1))
                    params.append(f"%{drg}%")
                    param_count += 1
            
            # Add location filter
            if zip_code:
                # Get coordinates for ZIP code
                zip_coords = await self._get_zip_coordinates(zip_code)
                if zip_coords:
                    lat, lon = zip_coords
                    query_parts.append("""
                        calculate_distance($%d, $%d, p.latitude, p.longitude) <= $%d
                    """ % (param_count + 1, param_count + 2, param_count + 3))
                    params.extend([lat, lon, radius_km])
                    param_count += 3
            
            # Build final query
            if query_parts:
                base_query += " WHERE " + " AND ".join(query_parts)
            
            base_query += " ORDER BY r.rating DESC NULLS LAST, p.provider_name LIMIT $%d" % (param_count + 1)
            params.append(limit)
            
            # Execute query
            rows = await self.conn.fetch(base_query, *params)
            
            # Process results
            providers = []
            for row in rows:
                provider = ProviderResponse(
                    provider_id=row['provider_id'],
                    provider_name=row['provider_name'],
                    provider_city=row['provider_city'],
                    provider_state=row['provider_state'],
                    provider_zip_code=row['provider_zip_code'],
                    latitude=row['latitude'],
                    longitude=row['longitude'],
                    rating=row['rating']
                )
                
                # Get procedures for this provider
                if drg:
                    procedures = await self._get_provider_procedures(provider.provider_id, drg)
                    provider.procedures = procedures
                
                # Calculate distance if ZIP code provided
                if zip_code and zip_coords:
                    provider.distance_km = await self._calculate_distance(
                        zip_coords[0], zip_coords[1],
                        provider.latitude, provider.longitude
                    )
                
                providers.append(provider)
            
            execution_time = (time.time() - start_time) * 1000
            logger.info(f"Provider search completed in {execution_time:.2f}ms")
            
            return providers
            
        except Exception as e:
            logger.error(f"Error searching providers: {e}")
            raise

    async def get_provider_by_id(self, provider_id: str) -> Optional[ProviderResponse]:
        """Get provider by ID with all procedures."""
        try:
            # Get provider info
            provider_query = """
                SELECT 
                    p.provider_id,
                    p.provider_name,
                    p.provider_city,
                    p.provider_state,
                    p.provider_zip_code,
                    p.latitude,
                    p.longitude,
                    r.rating
                FROM providers p
                LEFT JOIN ratings r ON p.provider_id = r.provider_id
                WHERE p.provider_id = $1
            """
            
            provider_row = await self.conn.fetchrow(provider_query, provider_id)
            if not provider_row:
                return None
            
            provider = ProviderResponse(
                provider_id=provider_row['provider_id'],
                provider_name=provider_row['provider_name'],
                provider_city=provider_row['provider_city'],
                provider_state=provider_row['provider_state'],
                provider_zip_code=provider_row['provider_zip_code'],
                latitude=provider_row['latitude'],
                longitude=provider_row['longitude'],
                rating=provider_row['rating']
            )
            
            # Get all procedures for this provider
            procedures_query = """
                SELECT 
                    ms_drg_code,
                    ms_drg_definition,
                    total_discharges,
                    average_covered_charges,
                    average_total_payments,
                    average_medicare_payments
                FROM procedures
                WHERE provider_id = $1
                ORDER BY average_total_payments ASC
            """
            
            procedure_rows = await self.conn.fetch(procedures_query, provider_id)
            provider.procedures = [
                ProcedureInfo(
                    ms_drg_code=row['ms_drg_code'],
                    ms_drg_definition=row['ms_drg_definition'],
                    total_discharges=row['total_discharges'],
                    average_covered_charges=row['average_covered_charges'],
                    average_total_payments=row['average_total_payments'],
                    average_medicare_payments=row['average_medicare_payments']
                )
                for row in procedure_rows
            ]
            
            return provider
            
        except Exception as e:
            logger.error(f"Error getting provider {provider_id}: {e}")
            raise

    async def _get_provider_procedures(self, provider_id: str, drg: str) -> List[ProcedureInfo]:
        """Get procedures for a provider matching DRG criteria."""
        try:
            if drg.isdigit():
                query = """
                    SELECT 
                        ms_drg_code,
                        ms_drg_definition,
                        total_discharges,
                        average_covered_charges,
                        average_total_payments,
                        average_medicare_payments
                    FROM procedures
                    WHERE provider_id = $1 AND ms_drg_code = $2
                    ORDER BY average_total_payments ASC
                """
                rows = await self.conn.fetch(query, provider_id, int(drg))
            else:
                query = """
                    SELECT 
                        ms_drg_code,
                        ms_drg_definition,
                        total_discharges,
                        average_covered_charges,
                        average_total_payments,
                        average_medicare_payments
                    FROM procedures
                    WHERE provider_id = $1 AND ms_drg_definition ILIKE $2
                    ORDER BY average_total_payments ASC
                """
                rows = await self.conn.fetch(query, provider_id, f"%{drg}%")
            
            return [
                ProcedureInfo(
                    ms_drg_code=row['ms_drg_code'],
                    ms_drg_definition=row['ms_drg_definition'],
                    total_discharges=row['total_discharges'],
                    average_covered_charges=row['average_covered_charges'],
                    average_total_payments=row['average_total_payments'],
                    average_medicare_payments=row['average_medicare_payments']
                )
                for row in rows
            ]
            
        except Exception as e:
            logger.error(f"Error getting procedures for provider {provider_id}: {e}")
            return []

    async def _get_zip_coordinates(self, zip_code: str) -> Optional[tuple]:
        """Get coordinates for a ZIP code."""
        try:
            location = self.geolocator.geocode(f"{zip_code}, USA")
            if location:
                return (location.latitude, location.longitude)
            return None
        except Exception as e:
            logger.warning(f"Could not geocode ZIP {zip_code}: {e}")
            return None

    async def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> Optional[float]:
        """Calculate distance between two points."""
        try:
            if lat1 and lon1 and lat2 and lon2:
                query = "SELECT calculate_distance($1, $2, $3, $4) as distance"
                result = await self.conn.fetchval(query, lat1, lon1, lat2, lon2)
                return result
            return None
        except Exception as e:
            logger.warning(f"Error calculating distance: {e}")
            return None
