# Healthcare Cost Navigator MVP

A basic, functional web service that enables patients to search for hospitals offering MS-DRG procedures, view estimated prices & quality ratings, and interact with an AI assistant for natural language queries.

## Features

- **Hospital Search**: Search hospitals by DRG code, ZIP code, and radius
- **AI Assistant**: Natural language interface for healthcare queries
- **Database Schema**: Efficient PostgreSQL schema with proper indexes
- **ETL Pipeline**: Data loading and processing from CMS data

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- OpenAI API Key (optional for enhanced AI features)

### Setup

1. **Clone and setup environment**:
```bash
git clone <repository>
cd healthcare-cost-navigator
cp env.example .env
# Edit .env with your OpenAI API key (optional)
```

2. **Start services with Docker Compose**:
```bash
docker-compose -f mvp_docker-compose.yml up -d
```

3. **Run ETL to load data** (if you have the CMS CSV file):
```bash
# Place sample_prices_ny.csv in the project directory
python etl.py
```

4. **Start the MVP application**:
```bash
python mvp_app.py
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Health Check
```bash
curl -X GET "http://localhost:8000/health"
```

### Search Hospitals
```bash
# Search by DRG code
curl "http://localhost:8000/providers?drg=470&limit=5"

# Search by location
curl "http://localhost:8000/providers?zip=10001&radius_km=40"

# Search by procedure description
curl "http://localhost:8000/providers?drg=knee%20replacement&limit=5"

# Combined search
curl "http://localhost:8000/providers?drg=470&zip=10001&radius_km=40"
```

### AI Assistant
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Who is cheapest for DRG 470 within 25 miles of 10001?"}'
```

## Example AI Prompts

The AI assistant can answer the following types of questions:

1. **Cost-related**: "What's the cheapest hospital for knee replacement near me?"
2. **Quality-related**: "Which hospitals have the best ratings for heart surgery?"
3. **Location-based**: "Find hospitals offering DRG 470 within 30 miles of 10001"
4. **Comparison**: "Compare costs between Mount Sinai and NYU Langone for cardiac procedures"
5. **Volume-based**: "Which hospitals perform the most knee replacements in NYC?"

## Database Schema

### Providers Table
- `provider_id` (PK): CMS ID for the hospital
- `provider_name`: Hospital name
- `provider_city`: Hospital city
- `provider_state`: Hospital state
- `provider_zip_code`: Hospital ZIP code
- `latitude`, `longitude`: Geographic coordinates

### Procedures Table
- `id` (PK): Auto-generated ID
- `provider_id` (FK): Reference to providers
- `ms_drg_code`: MS-DRG procedure code
- `ms_drg_definition`: Procedure description
- `total_discharges`: Volume indicator
- `average_covered_charges`: Avg. hospital bill
- `average_total_payments`: Total paid
- `average_medicare_payments`: Medicare portion

### Ratings Table
- `id` (PK): Auto-generated ID
- `provider_id` (FK): Reference to providers
- `rating`: Star rating (1-10)
- `created_at`: Timestamp

## Architecture Decisions

### Technology Stack
- **FastAPI**: Modern, fast web framework with automatic API documentation
- **PostgreSQL**: Robust relational database with excellent performance
- **asyncpg**: High-performance async PostgreSQL driver
- **Pydantic**: Data validation and serialization

### Database Design
- **Normalized Schema**: Separate tables for providers, procedures, and ratings
- **Proper Indexes**: Indexes on frequently queried columns for performance
- **Foreign Keys**: Referential integrity between tables

### API Design
- **RESTful Endpoints**: Standard HTTP methods and status codes
- **Query Parameters**: Flexible search with optional filters
- **JSON Responses**: Consistent response format

### Trade-offs
- **Simplicity over Complexity**: MVP focuses on core functionality
- **Mock Data**: Uses mock data when real CMS data is unavailable
- **Basic AI**: Simple keyword-based responses (can be enhanced with OpenAI)

## Testing

Run the tests:
```bash
pytest
```

Test API endpoints:
```bash
# Health check
curl -X GET "http://localhost:8000/health"

# Provider search
curl -X GET "http://localhost:8000/providers?drg=470&zip=10001&radius_km=40"

# AI assistant
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Who is cheapest for DRG 470 within 25 miles of 10001?"}'
```

## Development

### Project Structure
```
healthcare-cost-navigator/
├── mvp_app.py              # Main FastAPI application
├── etl.py                  # ETL script for data loading
├── mvp_requirements.txt    # Python dependencies
├── mvp_docker-compose.yml  # Docker Compose setup
├── mvp_Dockerfile         # Docker configuration
└── MVP_README.md          # This file
```

### Running Locally
```bash
# Install dependencies
pip install -r mvp_requirements.txt

# Set up environment variables
export POSTGRES_HOST=localhost
export POSTGRES_DB=healthcare
export POSTGRES_USER=admin
export POSTGRES_PASSWORD=password

# Run the application
python mvp_app.py
```

## Notes

- This MVP uses mock data for demonstration purposes
- The AI assistant provides basic responses based on keyword matching
- For production use, integrate with real CMS data and OpenAI API
- Distance calculations are simplified (exact ZIP code matching)
- Additional features like authentication, rate limiting, and advanced AI can be added as needed
