import json
import logging
import os
from datetime import datetime

import pika
from bson import json_util
from dotenv import load_dotenv
from pymongo import MongoClient

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HealthcareCDC:
    def __init__(self):
        self.mongodb_uri = os.getenv("MONGODB_URI", "mongodb://admin:password@localhost:27017/healthcare?authSource=admin")
        self.rabbitmq_host = os.getenv("RABBITMQ_HOST", "localhost")
        self.rabbitmq_user = os.getenv("RABBITMQ_USER", "admin")
        self.rabbitmq_pass = os.getenv("RABBITMQ_PASS", "password")
        self.rabbitmq_queue = os.getenv("RABBITMQ_QUEUE", "healthcare_changes")
        
        # Initialize MongoDB connection
        self.mongo_client = MongoClient(self.mongodb_uri)
        self.db = self.mongo_client.healthcare
        
        # Initialize RabbitMQ connection
        credentials = pika.PlainCredentials(self.rabbitmq_user, self.rabbitmq_pass)
        self.rabbitmq_connection = pika.BlockingConnection(
            pika.ConnectionParameters(host=self.rabbitmq_host, credentials=credentials)
        )
        self.channel = self.rabbitmq_connection.channel()
        self.channel.queue_declare(queue=self.rabbitmq_queue, durable=True)

    def publish_to_rabbitmq(self, collection_name: str, operation_type: str, document: dict) -> None:
        """Publish document change to RabbitMQ."""
        try:
            message = {
                'operation_type': operation_type,
                'collection': collection_name,
                'document': document,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            self.channel.basic_publish(
                exchange='',
                routing_key=self.rabbitmq_queue,
                body=json.dumps(message, default=json_util.default),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # make message persistent
                )
            )
            
            logger.info(f"Published {operation_type} operation for {collection_name} to RabbitMQ")
            
        except Exception as e:
            logger.error(f"Error publishing to RabbitMQ: {e}")

    def stream_changes(self):
        """Stream MongoDB changes to RabbitMQ."""
        logger.info("Starting CDC stream for healthcare collections")
        
        try:
            # Watch changes in all collections
            collections = ['providers', 'procedures', 'ratings']
            
            for collection_name in collections:
                logger.info(f"Watching changes in {collection_name} collection")
                
                # Watch changes in the collection
                changes = self.db[collection_name].watch([
                    {
                        "$match": {
                            "operationType": {
                                "$in": ["insert", "update", "replace", "delete"]
                            }
                        }
                    }
                ])
                
                for change in changes:
                    try:
                        operation_type = change["operationType"]
                        
                        if operation_type in ["insert", "update", "replace"]:
                            # For insert/update operations, use the full document
                            if "fullDocument" in change:
                                document = change["fullDocument"]
                            elif "updateDescription" in change and "updatedFields" in change["updateDescription"]:
                                # For updates, we need to reconstruct the document
                                document_id = change["documentKey"]["_id"]
                                document = self.db[collection_name].find_one({"_id": document_id})
                            else:
                                continue
                        elif operation_type == "delete":
                            # For delete operations, use the document key
                            document = {"_id": change["documentKey"]["_id"]}
                        else:
                            continue
                        
                        # Remove MongoDB ObjectId and convert to string
                        if "_id" in document:
                            document["_id"] = str(document["_id"])
                        
                        # Publish to RabbitMQ
                        self.publish_to_rabbitmq(collection_name, operation_type, document)
                        
                    except Exception as e:
                        logger.error(f"Error processing change in {collection_name}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Error in CDC stream: {e}")
            raise
        finally:
            # Close connections
            self.mongo_client.close()
            self.rabbitmq_connection.close()

def main():
    """Main function to run CDC."""
    cdc = HealthcareCDC()
    cdc.stream_changes()

if __name__ == "__main__":
    main()
