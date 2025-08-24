from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

class ProcedureInfo(BaseModel):
    """Procedure information for a provider."""
    ms_drg_code: int
    ms_drg_definition: str
    total_discharges: int
    average_covered_charges: float
    average_total_payments: float
    average_medicare_payments: float

class ProviderResponse(BaseModel):
    """Provider response model."""
    provider_id: str
    provider_name: str
    provider_city: str
    provider_state: str
    provider_zip_code: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    rating: Optional[float] = Field(None, ge=1.0, le=10.0)
    procedures: List[ProcedureInfo] = []
    distance_km: Optional[float] = None
    
    class Config:
        from_attributes = True

class ProviderSearchResponse(BaseModel):
    """Provider search response with metadata."""
    providers: List[ProviderResponse]
    total_count: int
    search_params: dict
    execution_time_ms: float
