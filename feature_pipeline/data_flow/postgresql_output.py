import logging
from typing import Any, Dict

import asyncpg
from bytewax.outputs import DynamicSink, StatelessSinkPartition

logger = logging.getLogger(__name__)

class PostgreSQLOutput(DynamicSink):
    """PostgreSQL sink for Bytewax dataflow."""
    
    def __init__(self, host: str, database: str, user: str, password: str):
        self.host = host
        self.database = database
        self.user = user
        self.password = password

    def build(self, worker_index: int, worker_count: int) -> "PostgreSQLOutputPartition":
        """Build a partition for this sink."""
        return PostgreSQLOutputPartition(
            host=self.host,
            database=self.database,
            user=self.user,
            password=self.password
        )

class PostgreSQLOutputPartition(StatelessSinkPartition):
    """PostgreSQL sink partition."""
    
    def __init__(self, host: str, database: str, user: str, password: str):
        self.host = host
        self.database = database
        self.user = user
        self.password = password
        self.connection = None
        self._setup_connection()

    async def _setup_connection(self):
        """Setup PostgreSQL connection."""
        try:
            self.connection = await asyncpg.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password
            )
            logger.info(f"Connected to PostgreSQL database: {self.database}")
        except Exception as e:
            logger.error(f"Failed to connect to PostgreSQL: {e}")
            raise

    async def write_batch(self, items: list[tuple[str, Dict[str, Any]]]):
        """Write batch of items to PostgreSQL."""
        if not self.connection:
            await self._setup_connection()
        
        try:
            for key, data in items:
                collection = data.get("collection")
                operation_type = data.get("operation_type")
                document = data.get("document", {})
                
                if collection == "providers":
                    await self._upsert_provider(document)
                elif collection == "procedures":
                    await self._upsert_procedure(document)
                elif collection == "ratings":
                    await self._upsert_rating(document)
                    
        except Exception as e:
            logger.error(f"Error writing to PostgreSQL: {e}")
            # Reconnect if connection is lost
            await self._setup_connection()

    async def _upsert_provider(self, document: Dict[str, Any]):
        """Upsert provider record."""
        query = """
            INSERT INTO providers (
                provider_id, provider_name, provider_city, provider_state,
                provider_zip_code, latitude, longitude, created_at, updated_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ON CONFLICT (provider_id) DO UPDATE SET
                provider_name = EXCLUDED.provider_name,
                provider_city = EXCLUDED.provider_city,
                provider_state = EXCLUDED.provider_state,
                provider_zip_code = EXCLUDED.provider_zip_code,
                latitude = EXCLUDED.latitude,
                longitude = EXCLUDED.longitude,
                updated_at = EXCLUDED.updated_at
        """
        
        await self.connection.execute(
            query,
            document.get("provider_id"),
            document.get("provider_name"),
            document.get("provider_city"),
            document.get("provider_state"),
            document.get("provider_zip_code"),
            document.get("latitude"),
            document.get("longitude"),
            document.get("created_at"),
            document.get("updated_at")
        )

    async def _upsert_procedure(self, document: Dict[str, Any]):
        """Upsert procedure record."""
        query = """
            INSERT INTO procedures (
                provider_id, ms_drg_code, ms_drg_definition, total_discharges,
                average_covered_charges, average_total_payments, average_medicare_payments,
                created_at, updated_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ON CONFLICT (provider_id, ms_drg_code) DO UPDATE SET
                ms_drg_definition = EXCLUDED.ms_drg_definition,
                total_discharges = EXCLUDED.total_discharges,
                average_covered_charges = EXCLUDED.average_covered_charges,
                average_total_payments = EXCLUDED.average_total_payments,
                average_medicare_payments = EXCLUDED.average_medicare_payments,
                updated_at = EXCLUDED.updated_at
        """
        
        await self.connection.execute(
            query,
            document.get("provider_id"),
            document.get("ms_drg_code"),
            document.get("ms_drg_definition"),
            document.get("total_discharges"),
            document.get("average_covered_charges"),
            document.get("average_total_payments"),
            document.get("average_medicare_payments"),
            document.get("created_at"),
            document.get("updated_at")
        )

    async def _upsert_rating(self, document: Dict[str, Any]):
        """Upsert rating record."""
        query = """
            INSERT INTO ratings (provider_id, rating, created_at, updated_at)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (provider_id) DO UPDATE SET
                rating = EXCLUDED.rating,
                updated_at = EXCLUDED.updated_at
        """
        
        await self.connection.execute(
            query,
            document.get("provider_id"),
            document.get("rating"),
            document.get("created_at"),
            document.get("updated_at")
        )

    def close(self):
        """Close the PostgreSQL connection."""
        if self.connection:
            self.connection.close()
