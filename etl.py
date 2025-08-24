import os
import pandas as pd
import asyncpg
import random
from typing import List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class HealthcareETL:
    def __init__(self):
        self.postgres_host = os.getenv("POSTGRES_HOST", "localhost")
        self.postgres_db = os.getenv("POSTGRES_DB", "healthcare")
        self.postgres_user = os.getenv("POSTGRES_USER", "admin")
        self.postgres_password = os.getenv("POSTGRES_PASSWORD", "password")
        
    async def create_tables(self):
        """Create the required database tables."""
        conn = await asyncpg.connect(
            host=self.postgres_host,
            database=self.postgres_db,
            user=self.postgres_user,
            password=self.postgres_password
        )
        
        try:
            # Create providers table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS providers (
                    provider_id VARCHAR(20) PRIMARY KEY,
                    provider_name VARCHAR(255) NOT NULL,
                    provider_city VARCHAR(100) NOT NULL,
                    provider_state VARCHAR(10) NOT NULL,
                    provider_zip_code VARCHAR(10) NOT NULL,
                    latitude DECIMAL(10, 8),
                    longitude DECIMAL(11, 8),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create procedures table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS procedures (
                    id SERIAL PRIMARY KEY,
                    provider_id VARCHAR(20) REFERENCES providers(provider_id),
                    ms_drg_code INTEGER NOT NULL,
                    ms_drg_definition TEXT NOT NULL,
                    total_discharges INTEGER NOT NULL,
                    average_covered_charges DECIMAL(12, 2) NOT NULL,
                    average_total_payments DECIMAL(12, 2) NOT NULL,
                    average_medicare_payments DECIMAL(12, 2) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create ratings table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS ratings (
                    id SERIAL PRIMARY KEY,
                    provider_id VARCHAR(20) REFERENCES providers(provider_id),
                    rating INTEGER CHECK (rating >= 1 AND rating <= 10),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes for better performance
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_procedures_drg ON procedures(ms_drg_code)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_procedures_provider ON procedures(provider_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_ratings_provider ON ratings(provider_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_providers_zip ON providers(provider_zip_code)")
            
            print("Database tables created successfully")
            
        finally:
            await conn.close()
    
    def load_cms_data(self, csv_file_path: str) -> pd.DataFrame:
        """Load and clean CMS data from CSV file."""
        print(f"Loading CMS data from {csv_file_path}")
        
        try:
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
            
            # Extract MS-DRG code from definition if not present
            if 'ms_drg_code' not in df.columns and 'ms_drg_definition' in df.columns:
                df['ms_drg_code'] = df['ms_drg_definition'].str.extract(r'(\d+)').astype(int)
            
            print(f"Loaded {len(df)} records from CMS data")
            return df
            
        except FileNotFoundError:
            print(f"CSV file not found: {csv_file_path}")
            print("Creating mock data for demonstration...")
            return self.create_mock_data()
    
    def create_mock_data(self) -> pd.DataFrame:
        """Create mock CMS data for demonstration."""
        mock_data = []
        
        hospitals = [
            ("330123", "MOUNT SINAI HOSPITAL", "NEW YORK", "NY", "10029"),
            ("330456", "NYU LANGONE HOSPITAL", "NEW YORK", "NY", "10016"),
            ("330789", "NEW YORK-PRESBYTERIAN HOSPITAL", "NEW YORK", "NY", "10032"),
            ("330101", "LENOX HILL HOSPITAL", "NEW YORK", "NY", "10021"),
            ("330202", "ST LUKE'S ROOSEVELT HOSPITAL", "NEW YORK", "NY", "10025")
        ]
        
        procedures = [
            ("470", "470 – Major Joint Replacement w/o MCC"),
            ("871", "871 – Septicemia w/o MV 96+ hours w/o MCC"),
            ("292", "292 – Heart Failure & Shock w/o CC/MCC"),
            ("247", "247 – Perc Cardiovascular Proc w/o Coronary Artery Stent w/o MCC")
        ]
        
        for provider_id, provider_name, city, state, zip_code in hospitals:
            for drg_code, drg_definition in procedures:
                mock_data.append({
                    'provider_id': provider_id,
                    'provider_name': provider_name,
                    'provider_city': city,
                    'provider_state': state,
                    'provider_zip_code': zip_code,
                    'ms_drg_code': int(drg_code),
                    'ms_drg_definition': drg_definition,
                    'total_discharges': random.randint(100, 2000),
                    'average_covered_charges': random.uniform(50000, 150000),
                    'average_total_payments': random.uniform(15000, 50000),
                    'average_medicare_payments': random.uniform(12000, 40000)
                })
        
        return pd.DataFrame(mock_data)
    
    def generate_mock_ratings(self, provider_ids: List[str]) -> dict:
        """Generate mock star ratings (1-10) for providers."""
        ratings = {}
        for provider_id in provider_ids:
            # Generate realistic ratings with some variation
            base_rating = random.randint(6, 9)  # Most hospitals have decent ratings
            variation = random.randint(-1, 1)
            ratings[provider_id] = max(1, min(10, base_rating + variation))
        return ratings
    
    async def load_data_to_postgresql(self, df: pd.DataFrame):
        """Load data into PostgreSQL tables."""
        conn = await asyncpg.connect(
            host=self.postgres_host,
            database=self.postgres_db,
            user=self.postgres_user,
            password=self.postgres_password
        )
        
        try:
            # Load providers
            print("Loading providers...")
            providers_df = df[['provider_id', 'provider_name', 'provider_city', 'provider_state', 'provider_zip_code']].drop_duplicates()
            
            for _, row in providers_df.iterrows():
                await conn.execute("""
                    INSERT INTO providers (provider_id, provider_name, provider_city, provider_state, provider_zip_code)
                    VALUES ($1, $2, $3, $4, $5)
                    ON CONFLICT (provider_id) DO UPDATE SET
                        provider_name = EXCLUDED.provider_name,
                        provider_city = EXCLUDED.provider_city,
                        provider_state = EXCLUDED.provider_state,
                        provider_zip_code = EXCLUDED.provider_zip_code
                """, row['provider_id'], row['provider_name'], row['provider_city'], 
                     row['provider_state'], row['provider_zip_code'])
            
            # Load procedures
            print("Loading procedures...")
            for _, row in df.iterrows():
                await conn.execute("""
                    INSERT INTO procedures (provider_id, ms_drg_code, ms_drg_definition, 
                                          total_discharges, average_covered_charges, 
                                          average_total_payments, average_medicare_payments)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT DO NOTHING
                """, row['provider_id'], row['ms_drg_code'], row['ms_drg_definition'],
                     row['total_discharges'], row['average_covered_charges'],
                     row['average_total_payments'], row['average_medicare_payments'])
            
            # Generate and load ratings
            print("Loading ratings...")
            provider_ids = providers_df['provider_id'].tolist()
            ratings = self.generate_mock_ratings(provider_ids)
            
            for provider_id, rating in ratings.items():
                await conn.execute("""
                    INSERT INTO ratings (provider_id, rating)
                    VALUES ($1, $2)
                    ON CONFLICT DO NOTHING
                """, provider_id, rating)
            
            print("Data loaded successfully!")
            
        finally:
            await conn.close()

async def main():
    """Main ETL process."""
    etl = HealthcareETL()
    
    # Create tables
    await etl.create_tables()
    
    # Load data
    csv_file = "sample_prices_ny.csv"  # This file should be provided
    df = etl.load_cms_data(csv_file)
    
    # Load to PostgreSQL
    await etl.load_data_to_postgresql(df)
    
    print("ETL process completed successfully!")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
