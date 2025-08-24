# Healthcare Cost Navigator (MVP)

A microservice-based web application that enables patients to search for hospitals offering MS-DRG procedures, view estimated prices & quality ratings, and interact with an AI assistant for natural language queries.

## Architecture

The application follows a 3-pipeline microservice architecture:

1. **Data Collection Pipeline**: ETL process to load CMS data into MongoDB with CDC to RabbitMQ
2. **Feature Pipeline**: Real-time processing with Bytewax to sync MongoDB → PostgreSQL + Superlinked
3. **Inference Pipeline**: FastAPI REST API with PostgreSQL queries and AI assistant

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- OpenAI API Key

### Setup

1. **Clone and setup environment**:
```bash
git clone <repository>
cd healthcare-cost-navigator
cp .env.example .env
# Edit .env with your OpenAI API key
```

2. **Start services**:
```bash
docker-compose up -d
```

3. **Run ETL to load data**:
```bash
python data_collection_pipeline/etl.py
```

4. **Start feature pipeline**:
```bash
python feature_pipeline/main.py
```

5. **Start inference API**:
```bash
python inference_pipeline/main.py
```

## API Endpoints

### Search Hospitals
```bash
curl "http://localhost:8000/providers?drg=470&zip=10001&radius_km=40"
```

### AI Assistant
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Who is cheapest for DRG 470 within 25 miles of 10001?"}'
```

## Example AI Prompts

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

### Microservice Benefits
- **Scalability**: Each pipeline can scale independently
- **Fault Isolation**: Issues in one service don't affect others
- **Technology Flexibility**: Different services can use optimal tech stacks

### CDC with RabbitMQ
- **Real-time Sync**: Changes in MongoDB immediately propagate to PostgreSQL
- **Reliability**: Message queue ensures no data loss
- **Decoupling**: Loose coupling between data sources and consumers

### Superlinked Integration
- **Semantic Search**: Advanced text similarity for procedure matching
- **Multi-modal**: Combines structured data with semantic search
- **Performance**: Optimized vector operations for healthcare queries

### Trade-offs
- **Complexity**: More moving parts than monolithic architecture
- **Latency**: Multiple service hops add some latency
- **Operational Overhead**: More services to monitor and maintain

## Monitoring

The application uses Opik for prompt monitoring and evaluation:
- Tracks all AI assistant interactions
- Evaluates response quality and relevance
- Provides insights into user query patterns

## Development

### Project Structure
```
healthcare-cost-navigator/
├── data_collection_pipeline/    # ETL and CDC
├── feature_pipeline/           # Bytewax streaming
├── inference_pipeline/         # FastAPI REST API
├── docker-compose.yml          # Service orchestration
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

### Testing
```bash
# Run all tests
pytest

# Test specific pipeline
pytest data_collection_pipeline/
pytest feature_pipeline/
pytest inference_pipeline/
```

## License

MIT License
