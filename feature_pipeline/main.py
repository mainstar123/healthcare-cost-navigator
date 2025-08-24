import json
import logging
import os
from datetime import datetime
from typing import Dict, Any

import bytewax.operators as op
from bytewax.dataflow import Dataflow
from dotenv import load_dotenv
from loguru import logger

from data_flow.rabbitmq_source import RabbitMQSource
from data_flow.postgresql_output import PostgreSQLOutput
from data_flow.superlinked_output import SuperlinkedOutput
from data_logic.dispatchers import (
    ProviderDispatcher,
    ProcedureDispatcher,
    RatingDispatcher,
)

# Load environment variables
load_dotenv()

# Configure logging
logger.add("logs/feature_pipeline.log", rotation="1 day", retention="7 days")

class HealthcareFeaturePipeline:
    def __init__(self):
        self.postgresql_host = os.getenv("POSTGRES_HOST", "localhost")
        self.postgresql_db = os.getenv("POSTGRES_DB", "healthcare")
        self.postgresql_user = os.getenv("POSTGRES_USER", "admin")
        self.postgresql_password = os.getenv("POSTGRES_PASSWORD", "password")
        
        self.rabbitmq_host = os.getenv("RABBITMQ_HOST", "localhost")
        self.rabbitmq_user = os.getenv("RABBITMQ_USER", "admin")
        self.rabbitmq_pass = os.getenv("RABBITMQ_PASS", "password")
        self.rabbitmq_queue = os.getenv("RABBITMQ_QUEUE", "healthcare_changes")
        
        # Initialize outputs
        self.postgresql_output = PostgreSQLOutput(
            host=self.postgresql_host,
            database=self.postgresql_db,
            user=self.postgresql_user,
            password=self.postgresql_password
        )
        
        self.superlinked_output = SuperlinkedOutput()

    def create_dataflow(self) -> Dataflow:
        """Create the Bytewax dataflow."""
        flow = Dataflow("Healthcare Feature Pipeline")
        
        # Input stream from RabbitMQ
        stream = op.input("rabbitmq_input", flow, RabbitMQSource(
            host=self.rabbitmq_host,
            user=self.rabbitmq_user,
            password=self.rabbitmq_pass,
            queue=self.rabbitmq_queue
        ))
        
        # Parse JSON messages
        stream = op.map("parse_json", stream, self.parse_message)
        
        # Route messages based on collection type
        stream = op.map("route_messages", stream, self.route_message)
        
        # Process providers
        provider_stream = op.filter("filter_providers", stream, self.is_provider_message)
        provider_stream = op.map("process_providers", provider_stream, ProviderDispatcher.process)
        op.output("postgresql_providers", provider_stream, self.postgresql_output)
        op.output("superlinked_providers", provider_stream, self.superlinked_output)
        
        # Process procedures
        procedure_stream = op.filter("filter_procedures", stream, self.is_procedure_message)
        procedure_stream = op.map("process_procedures", procedure_stream, ProcedureDispatcher.process)
        op.output("postgresql_procedures", procedure_stream, self.postgresql_output)
        op.output("superlinked_procedures", procedure_stream, self.superlinked_output)
        
        # Process ratings
        rating_stream = op.filter("filter_ratings", stream, self.is_rating_message)
        rating_stream = op.map("process_ratings", rating_stream, RatingDispatcher.process)
        op.output("postgresql_ratings", rating_stream, self.postgresql_output)
        
        return flow

    def parse_message(self, message: str) -> Dict[str, Any]:
        """Parse JSON message from RabbitMQ."""
        try:
            data = json.loads(message)
            logger.info(f"Parsed message: {data.get('collection', 'unknown')} - {data.get('operation_type', 'unknown')}")
            return data
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON message: {e}")
            return {"error": "invalid_json", "message": message}

    def route_message(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Route message to appropriate processor."""
        if "error" in data:
            return data
        
        collection = data.get("collection")
        operation_type = data.get("operation_type")
        
        # Add routing information
        data["routing"] = {
            "collection": collection,
            "operation_type": operation_type,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return data

    def is_provider_message(self, data: Dict[str, Any]) -> bool:
        """Check if message is for providers collection."""
        return data.get("collection") == "providers" and "error" not in data

    def is_procedure_message(self, data: Dict[str, Any]) -> bool:
        """Check if message is for procedures collection."""
        return data.get("collection") == "procedures" and "error" not in data

    def is_rating_message(self, data: Dict[str, Any]) -> bool:
        """Check if message is for ratings collection."""
        return data.get("collection") == "ratings" and "error" not in data

    def run(self):
        """Run the feature pipeline."""
        logger.info("Starting Healthcare Feature Pipeline")
        
        try:
            flow = self.create_dataflow()
            
            # Run the dataflow
            from bytewax.execution import run_main
            run_main(flow)
            
        except Exception as e:
            logger.error(f"Feature pipeline failed: {e}")
            raise

def main():
    """Main function to run the feature pipeline."""
    pipeline = HealthcareFeaturePipeline()
    pipeline.run()

if __name__ == "__main__":
    main()
