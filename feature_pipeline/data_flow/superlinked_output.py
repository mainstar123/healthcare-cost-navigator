import logging
from typing import Any, Dict

import superlinked.framework as sl
from bytewax.outputs import DynamicSink, StatelessSinkPartition

logger = logging.getLogger(__name__)

class SuperlinkedOutput(DynamicSink):
    """Superlinked sink for Bytewax dataflow."""
    
    def __init__(self):
        # Initialize Superlinked schema and index
        self._setup_superlinked()

    def _setup_superlinked(self):
        """Setup Superlinked schema and index."""
        # Define healthcare schema
        class HealthcareSchema(sl.Schema):
            id: sl.IdField
            provider_id: sl.String
            provider_name: sl.String
            provider_city: sl.String
            provider_state: sl.String
            provider_zip_code: sl.String
            ms_drg_code: sl.Integer
            ms_drg_definition: sl.String
            total_discharges: sl.Integer
            average_covered_charges: sl.Float
            average_total_payments: sl.Float
            average_medicare_payments: sl.Float
            rating: sl.Float
            latitude: sl.Float
            longitude: sl.Float

        self.healthcare = HealthcareSchema()

        # Define similarity spaces
        self.provider_name_space = sl.TextSimilaritySpace(
            text=self.healthcare.provider_name, 
            model="Alibaba-NLP/gte-large-en-v1.5"
        )
        
        self.procedure_space = sl.TextSimilaritySpace(
            text=self.healthcare.ms_drg_definition, 
            model="Alibaba-NLP/gte-large-en-v1.5"
        )
        
        self.cost_minimizer_space = sl.NumberSpace(
            number=self.healthcare.average_total_payments, 
            min_value=0.0, 
            max_value=1000000, 
            mode=sl.Mode.MINIMUM
        )
        
        self.rating_maximizer_space = sl.NumberSpace(
            number=self.healthcare.rating, 
            min_value=1.0, 
            max_value=10.0, 
            mode=sl.Mode.MAXIMUM
        )

        # Create index
        self.healthcare_index = sl.Index(
            spaces=[
                self.provider_name_space,
                self.procedure_space,
                self.cost_minimizer_space,
                self.rating_maximizer_space,
            ],
            fields=[
                self.healthcare.provider_id,
                self.healthcare.provider_name,
                self.healthcare.ms_drg_code,
                self.healthcare.average_total_payments,
                self.healthcare.rating,
            ],
        )

        # Initialize executor
        self.executor = sl.RestExecutor(
            sources=[],
            indices=[self.healthcare_index],
            queries=[],
            vector_database=sl.InMemoryVectorDatabase()
        )

    def build(self, worker_index: int, worker_count: int) -> "SuperlinkedOutputPartition":
        """Build a partition for this sink."""
        return SuperlinkedOutputPartition(self.executor, self.healthcare)

class SuperlinkedOutputPartition(StatelessSinkPartition):
    """Superlinked sink partition."""
    
    def __init__(self, executor, schema):
        self.executor = executor
        self.schema = schema

    def write_batch(self, items: list[tuple[str, Dict[str, Any]]]):
        """Write batch of items to Superlinked."""
        try:
            for key, data in items:
                collection = data.get("collection")
                document = data.get("document", {})
                
                if collection in ["providers", "procedures"]:
                    # Create healthcare record for Superlinked
                    healthcare_record = self._create_healthcare_record(document, data)
                    if healthcare_record:
                        # Add to Superlinked index
                        self.executor.add_to_index(self.schema, healthcare_record)
                        
        except Exception as e:
            logger.error(f"Error writing to Superlinked: {e}")

    def _create_healthcare_record(self, document: Dict[str, Any], data: Dict[str, Any]) -> Dict[str, Any]:
        """Create healthcare record for Superlinked."""
        try:
            # Base record
            record = {
                "id": f"{document.get('provider_id', '')}_{document.get('ms_drg_code', '')}",
                "provider_id": document.get("provider_id", ""),
                "provider_name": document.get("provider_name", ""),
                "provider_city": document.get("provider_city", ""),
                "provider_state": document.get("provider_state", ""),
                "provider_zip_code": document.get("provider_zip_code", ""),
                "ms_drg_code": document.get("ms_drg_code", 0),
                "ms_drg_definition": document.get("ms_drg_definition", ""),
                "total_discharges": document.get("total_discharges", 0),
                "average_covered_charges": document.get("average_covered_charges", 0.0),
                "average_total_payments": document.get("average_total_payments", 0.0),
                "average_medicare_payments": document.get("average_medicare_payments", 0.0),
                "rating": document.get("rating", 5.0),  # Default rating
                "latitude": document.get("latitude", 0.0),
                "longitude": document.get("longitude", 0.0),
            }
            
            return record
            
        except Exception as e:
            logger.error(f"Error creating healthcare record: {e}")
            return None

    def close(self):
        """Close the Superlinked connection."""
        pass
