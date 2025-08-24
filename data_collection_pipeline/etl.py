import json
import logging
import os
import random
from datetime import datetime
from typing import Dict, List

import pandas as pd
import pika
from bson import json_util
from dotenv import load_dotenv
from geopy.geocoders import Nominatim
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HealthcareETL:
    def __init__(self):
        self.mongodb_uri = os.getenv("MONGODB_URI", "mongodb://admin:password@localhost:27017/healthcare?authSource=admin")
        self.rabbitmq_host = os.getenv("RABBITMQ_HOST", "localhost")
        self.rabbitmq_user = os.getenv("RABBITMQ_USER", "admin")
        self.rabbitmq_pass = os.getenv("RABBITMQ_PASS", "password")
        self.rabbitmq_queue = os.getenv("RABBITMQ_QUEUE", "healthcare_changes")
        
        # Initialize connections
        self.mongo_client = MongoClient(self.mongodb_uri)
        self.db = self.mongo_client.healthcare
        
        # Initialize RabbitMQ connection
        credentials = pika.PlainCredentials(self.rabbitmq_user, self.rabbitmq_pass)
        self.rabbitmq_connection = pika.BlockingConnection(
            pika.ConnectionParameters(host=self.rabbitmq_host, credentials=credentials)
        )
        self.channel = self.rabbitmq_connection.channel()
        self.channel.queue_declare(queue=self.rabbitmq_queue, durable=True)
        
        # Initialize geocoder
        self.geolocator = Nominatim(user_agent="healthcare_cost_navigator")

    def load_cms_data(self, csv_file_path: str) -> pd.DataFrame:
        """Load and clean CMS data from CSV file."""
        logger.info(f"Loading CMS data from {csv_file_path}")
        
        # Read CSV file
        df = pd.read_csv(csv_file_path)
        
        # Clean column names
        df.columns = df.columns.str.lower().str.replace(' ', '_')
        
        # Handle missing values
        df = df.fillna({
            'provider_zip_code': '00000',
            'total_discharges': 0,
            'average_covered_charges': 0,
            'average_total_payments': 0,
            'average_medicare_payments': 0
        })
        
        # Convert numeric columns
        numeric_columns = [
            'total_discharges', 'average_covered_charges', 
            'average_total_payments', 'average_medicare_payments'
        ]
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        
        # Extract MS-DRG code from definition
        df['ms_drg_code'] = df['ms_drg_definition'].str.extract(r'(\d+)').astype(int)
        
        logger.info(f"Loaded {len(df)} records from CMS data")
        return df

    def get_coordinates(self, zip_code: str, city: str, state: str) -> tuple:
        """Get latitude and longitude for a location."""
        try:
            location_str = f"{zip_code}, {city}, {state}"
            location = self.geolocator.geocode(location_str)
            if location:
                return location.latitude, location.longitude
            else:
                # Fallback to city/state
                location = self.geolocator.geocode(f"{city}, {state}")
                if location:
                    return location.latitude, location.longitude
        except Exception as e:
            logger.warning(f"Could not geocode {zip_code}: {e}")
        
        return None, None

    def generate_mock_ratings(self, provider_ids: List[str]) -> Dict[str, int]:
        """Generate mock star ratings (1-10) for providers."""
        ratings = {}
        for provider_id in provider_ids:
            # Generate realistic ratings with some variation
            base_rating = random.randint(6, 9)  # Most hospitals have decent ratings
            variation = random.randint(-1, 1)
            ratings[provider_id] = max(1, min(10, base_rating + variation))
        return ratings

    def load_providers_to_mongodb(self, df: pd.DataFrame) -> List[str]:
        """Load unique providers to MongoDB and return provider IDs."""
        logger.info("Loading providers to MongoDB")
        
        # Get unique providers
        providers_df = df[['provider_id', 'provider_name', 'provider_city', 'provider_state', 'provider_zip_code']].drop_duplicates()
        
        provider_ids = []
        for _, row in providers_df.iterrows():
            try:
                # Get coordinates
                lat, lon = self.get_coordinates(
                    str(row['provider_zip_code']), 
                    row['provider_city'], 
                    row['provider_state']
                )
                
                provider_doc = {
                    'provider_id': str(row['provider_id']),
                    'provider_name': row['provider_name'],
                    'provider_city': row['provider_city'],
                    'provider_state': row['provider_state'],
                    'provider_zip_code': str(row['provider_zip_code']),
                    'latitude': lat,
                    'longitude': lon,
                    'created_at': datetime.utcnow(),
                    'updated_at': datetime.utcnow()
                }
                
                # Insert with upsert to handle duplicates
                self.db.providers.update_one(
                    {'provider_id': provider_doc['provider_id']},
                    {'$set': provider_doc},
                    upsert=True
                )
                
                provider_ids.append(provider_doc['provider_id'])
                
                # Publish to RabbitMQ
                self.publish_to_rabbitmq('providers', provider_doc)
                
            except Exception as e:
                logger.error(f"Error loading provider {row['provider_id']}: {e}")
        
        logger.info(f"Loaded {len(provider_ids)} providers to MongoDB")
        return provider_ids

    def load_procedures_to_mongodb(self, df: pd.DataFrame) -> None:
        """Load procedures to MongoDB."""
        logger.info("Loading procedures to MongoDB")
        
        for _, row in df.iterrows():
            try:
                procedure_doc = {
                    'provider_id': str(row['provider_id']),
                    'ms_drg_code': int(row['ms_drg_code']),
                    'ms_drg_definition': row['ms_drg_definition'],
                    'total_discharges': int(row['total_discharges']),
                    'average_covered_charges': float(row['average_covered_charges']),
                    'average_total_payments': float(row['average_total_payments']),
                    'average_medicare_payments': float(row['average_medicare_payments']),
                    'created_at': datetime.utcnow(),
                    'updated_at': datetime.utcnow()
                }
                
                # Insert with upsert to handle duplicates
                self.db.procedures.update_one(
                    {
                        'provider_id': procedure_doc['provider_id'],
                        'ms_drg_code': procedure_doc['ms_drg_code']
                    },
                    {'$set': procedure_doc},
                    upsert=True
                )
                
                # Publish to RabbitMQ
                self.publish_to_rabbitmq('procedures', procedure_doc)
                
            except Exception as e:
                logger.error(f"Error loading procedure for provider {row['provider_id']}: {e}")

    def load_ratings_to_mongodb(self, provider_ids: List[str]) -> None:
        """Load mock ratings to MongoDB."""
        logger.info("Loading ratings to MongoDB")
        
        ratings = self.generate_mock_ratings(provider_ids)
        
        for provider_id, rating in ratings.items():
            try:
                rating_doc = {
                    'provider_id': provider_id,
                    'rating': rating,
                    'created_at': datetime.utcnow(),
                    'updated_at': datetime.utcnow()
                }
                
                # Insert with upsert to handle duplicates
                self.db.ratings.update_one(
                    {'provider_id': rating_doc['provider_id']},
                    {'$set': rating_doc},
                    upsert=True
                )
                
                # Publish to RabbitMQ
                self.publish_to_rabbitmq('ratings', rating_doc)
                
            except Exception as e:
                logger.error(f"Error loading rating for provider {provider_id}: {e}")

    def publish_to_rabbitmq(self, collection_name: str, document: dict) -> None:
        """Publish document change to RabbitMQ."""
        try:
            message = {
                'operation_type': 'insert',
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
            
        except Exception as e:
            logger.error(f"Error publishing to RabbitMQ: {e}")

    def run_etl(self, csv_file_path: str) -> None:
        """Run the complete ETL process."""
        logger.info("Starting ETL process")
        
        try:
            # Load and clean data
            df = self.load_cms_data(csv_file_path)
            
            # Load providers
            provider_ids = self.load_providers_to_mongodb(df)
            
            # Load procedures
            self.load_procedures_to_mongodb(df)
            
            # Load ratings
            self.load_ratings_to_mongodb(provider_ids)
            
            logger.info("ETL process completed successfully")
            
        except Exception as e:
            logger.error(f"ETL process failed: {e}")
            raise
        finally:
            # Close connections
            self.mongo_client.close()
            self.rabbitmq_connection.close()

def main():
    """Main function to run ETL."""
    # Default CSV file path
    csv_file_path = os.getenv("CSV_FILE_PATH", "data/MUP_INP_RY24_P03_V10_DY22_PrvSvc.csv")
    
    if not os.path.exists(csv_file_path):
        logger.error(f"CSV file not found: {csv_file_path}")
        return
    
    etl = HealthcareETL()
    etl.run_etl(csv_file_path)

if __name__ == "__main__":
    main()
