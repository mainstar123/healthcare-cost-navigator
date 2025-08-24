import logging
from datetime import datetime
from typing import Dict, Any

from loguru import logger

class ProviderDispatcher:
    """Dispatcher for processing provider data."""
    
    @staticmethod
    def process(data: Dict[str, Any]) -> Dict[str, Any]:
        """Process provider data."""
        try:
            document = data.get("document", {})
            
            # Clean and validate provider data
            processed_document = {
                "provider_id": str(document.get("provider_id", "")),
                "provider_name": document.get("provider_name", "").strip(),
                "provider_city": document.get("provider_city", "").strip(),
                "provider_state": document.get("provider_state", "").strip(),
                "provider_zip_code": str(document.get("provider_zip_code", "")),
                "latitude": document.get("latitude"),
                "longitude": document.get("longitude"),
                "created_at": document.get("created_at", datetime.utcnow()),
                "updated_at": document.get("updated_at", datetime.utcnow())
            }
            
            # Update the document in the data
            data["document"] = processed_document
            
            logger.info(f"Processed provider: {processed_document['provider_name']}")
            return data
            
        except Exception as e:
            logger.error(f"Error processing provider data: {e}")
            return data

class ProcedureDispatcher:
    """Dispatcher for processing procedure data."""
    
    @staticmethod
    def process(data: Dict[str, Any]) -> Dict[str, Any]:
        """Process procedure data."""
        try:
            document = data.get("document", {})
            
            # Clean and validate procedure data
            processed_document = {
                "provider_id": str(document.get("provider_id", "")),
                "ms_drg_code": int(document.get("ms_drg_code", 0)),
                "ms_drg_definition": document.get("ms_drg_definition", "").strip(),
                "total_discharges": int(document.get("total_discharges", 0)),
                "average_covered_charges": float(document.get("average_covered_charges", 0.0)),
                "average_total_payments": float(document.get("average_total_payments", 0.0)),
                "average_medicare_payments": float(document.get("average_medicare_payments", 0.0)),
                "created_at": document.get("created_at", datetime.utcnow()),
                "updated_at": document.get("updated_at", datetime.utcnow())
            }
            
            # Update the document in the data
            data["document"] = processed_document
            
            logger.info(f"Processed procedure: DRG {processed_document['ms_drg_code']} for provider {processed_document['provider_id']}")
            return data
            
        except Exception as e:
            logger.error(f"Error processing procedure data: {e}")
            return data

class RatingDispatcher:
    """Dispatcher for processing rating data."""
    
    @staticmethod
    def process(data: Dict[str, Any]) -> Dict[str, Any]:
        """Process rating data."""
        try:
            document = data.get("document", {})
            
            # Clean and validate rating data
            rating = float(document.get("rating", 5.0))
            # Ensure rating is within valid range
            rating = max(1.0, min(10.0, rating))
            
            processed_document = {
                "provider_id": str(document.get("provider_id", "")),
                "rating": rating,
                "created_at": document.get("created_at", datetime.utcnow()),
                "updated_at": document.get("updated_at", datetime.utcnow())
            }
            
            # Update the document in the data
            data["document"] = processed_document
            
            logger.info(f"Processed rating: {rating}/10 for provider {processed_document['provider_id']}")
            return data
            
        except Exception as e:
            logger.error(f"Error processing rating data: {e}")
            return data
