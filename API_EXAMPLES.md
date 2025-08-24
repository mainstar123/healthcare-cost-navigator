# Healthcare Cost Navigator API Examples

This document provides comprehensive examples for using the Healthcare Cost Navigator API.

## Base URL
```
http://localhost:8000
```

## Authentication
Currently, the API does not require authentication for demo purposes.

## API Endpoints

### 1. Health Check
Check if the API is running.

```bash
curl -X GET "http://localhost:8000/health"
```

**Response:**
```json
{
  "status": "healthy"
}
```

### 2. Root Endpoint
Get API information and available endpoints.

```bash
curl -X GET "http://localhost:8000/"
```

**Response:**
```json
{
  "message": "Healthcare Cost Navigator API",
  "version": "1.0.0",
  "endpoints": {
    "providers": "/api/v1/providers",
    "ai_assistant": "/api/v1/ask"
  }
}
```

### 3. Provider Search

#### 3.1 Search by DRG Code
Find hospitals offering a specific MS-DRG procedure.

```bash
curl -X GET "http://localhost:8000/api/v1/providers?drg=470&limit=5"
```

**Response:**
```json
[
  {
    "provider_id": "330123",
    "provider_name": "MOUNT SINAI HOSPITAL",
    "provider_city": "NEW YORK",
    "provider_state": "NY",
    "provider_zip_code": "10029",
    "latitude": 40.7903,
    "longitude": -73.9471,
    "rating": 8.5,
    "procedures": [
      {
        "ms_drg_code": 470,
        "ms_drg_definition": "470 – Major Joint Replacement w/o MCC",
        "total_discharges": 1539,
        "average_covered_charges": 84621.0,
        "average_total_payments": 21515.0,
        "average_medicare_payments": 19024.0
      }
    ],
    "distance_km": null
  }
]
```

#### 3.2 Search by Location
Find hospitals within a specific radius of a ZIP code.

```bash
curl -X GET "http://localhost:8000/api/v1/providers?zip=10001&radius_km=40&limit=5"
```

#### 3.3 Search by Procedure Description
Find hospitals using natural language procedure descriptions.

```bash
curl -X GET "http://localhost:8000/api/v1/providers?drg=knee%20replacement&limit=5"
```

#### 3.4 Combined Search
Combine DRG code and location search.

```bash
curl -X GET "http://localhost:8000/api/v1/providers?drg=470&zip=10001&radius_km=40&limit=5"
```

#### 3.5 Search Parameters
- `drg`: MS-DRG code (e.g., "470") or description (e.g., "knee replacement")
- `zip`: ZIP code for location-based search
- `radius_km`: Search radius in kilometers (1-200, default: 50)
- `limit`: Maximum number of results (1-100, default: 20)

### 4. Provider Details
Get detailed information about a specific provider.

```bash
curl -X GET "http://localhost:8000/api/v1/providers/330123"
```

**Response:**
```json
{
  "provider_id": "330123",
  "provider_name": "MOUNT SINAI HOSPITAL",
  "provider_city": "NEW YORK",
  "provider_state": "NY",
  "provider_zip_code": "10029",
  "latitude": 40.7903,
  "longitude": -73.9471,
  "rating": 8.5,
  "procedures": [
    {
      "ms_drg_code": 470,
      "ms_drg_definition": "470 – Major Joint Replacement w/o MCC",
      "total_discharges": 1539,
      "average_covered_charges": 84621.0,
      "average_total_payments": 21515.0,
      "average_medicare_payments": 19024.0
    },
    {
      "ms_drg_code": 871,
      "ms_drg_definition": "871 – Septicemia or Severe Sepsis w/o MV 96+ Hours w MCC",
      "total_discharges": 245,
      "average_covered_charges": 125432.0,
      "average_total_payments": 45678.0,
      "average_medicare_payments": 39876.0
    }
  ],
  "distance_km": null
}
```

### 5. AI Assistant

#### 5.1 Ask a Question
Ask natural language questions about healthcare providers and procedures.

```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Who is cheapest for DRG 470 within 25 miles of 10001?"}'
```

**Response:**
```json
{
  "answer": "Based on the data, the cheapest hospital for DRG 470 (Major Joint Replacement) within 25 miles of 10001 is Mount Sinai Hospital with an average total payment of $21,515. Other affordable options include NYU Langone Medical Center at $23,456 and NewYork-Presbyterian Hospital at $24,789.",
  "sources": [
    {
      "provider_name": "MOUNT SINAI HOSPITAL",
      "ms_drg_definition": "470 – Major Joint Replacement w/o MCC",
      "average_total_payments": 21515.0
    }
  ],
  "confidence": 0.8
}
```

#### 5.2 Example Questions
Here are some example questions you can ask:

**Cost-related:**
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the cheapest hospital for knee replacement near me?"}'
```

**Quality-related:**
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Which hospitals have the best ratings for heart surgery?"}'
```

**Location-based:**
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Find hospitals offering DRG 470 within 30 miles of 10001"}'
```

**Comparison:**
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Compare costs between Mount Sinai and NYU Langone for cardiac procedures"}'
```

**Volume-based:**
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Which hospitals perform the most knee replacements in NYC?"}'
```

#### 5.3 Get Example Questions
Get a list of example questions the AI assistant can answer.

```bash
curl -X GET "http://localhost:8000/api/v1/ask/examples"
```

**Response:**
```json
{
  "message": "Example questions for the AI assistant",
  "examples": [
    {
      "category": "Cost-related",
      "examples": [
        "What's the cheapest hospital for knee replacement near me?",
        "Who has the lowest cost for DRG 470 within 30 miles of 10001?",
        "What's the average cost for heart surgery in NYC?"
      ]
    },
    {
      "category": "Quality-related",
      "examples": [
        "Which hospitals have the best ratings for heart surgery?",
        "Find hospitals with high ratings for cardiac procedures",
        "What are the top-rated hospitals for knee replacement?"
      ]
    }
  ]
}
```

## Error Handling

### 1. Invalid Parameters
```bash
curl -X GET "http://localhost:8000/api/v1/providers?radius_km=300"
```

**Response:**
```json
{
  "detail": "Radius must be between 1 and 200 km"
}
```

### 2. Provider Not Found
```bash
curl -X GET "http://localhost:8000/api/v1/providers/nonexistent"
```

**Response:**
```json
{
  "detail": "Provider not found"
}
```

### 3. Empty Question
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": ""}'
```

**Response:**
```json
{
  "detail": "Question cannot be empty"
}
```

### 4. Non-Healthcare Question
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the weather today?"}'
```

**Response:**
```json
{
  "answer": "I can only help with healthcare pricing and quality information. Please ask about medical procedures, costs, or hospital ratings.",
  "confidence": 0.9
}
```

## Complete Example Workflow

Here's a complete example workflow:

### 1. Check API Health
```bash
curl -X GET "http://localhost:8000/health"
```

### 2. Search for Knee Replacement Providers
```bash
curl -X GET "http://localhost:8000/api/v1/providers?drg=470&zip=10001&radius_km=40&limit=5"
```

### 3. Get Details for a Specific Provider
```bash
curl -X GET "http://localhost:8000/api/v1/providers/330123"
```

### 4. Ask AI Assistant for Recommendations
```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Who is cheapest for DRG 470 within 25 miles of 10001?"}'
```

### 5. Get Example Questions
```bash
curl -X GET "http://localhost:8000/api/v1/ask/examples"
```

## Testing with Demo Script

Run the comprehensive demo script:

```bash
python demo.py
```

This will test all endpoints and provide detailed output.

## Rate Limiting

The API includes basic rate limiting for AI assistant queries. Wait 1 second between requests to avoid hitting limits.

## Data Sources

The API uses:
- CMS (Centers for Medicare & Medicaid Services) data for provider and procedure information
- Mock ratings data (1-10 scale) for quality metrics
- Geocoding for location-based searches

## Support

For issues or questions, check the logs:
```bash
docker-compose logs inference_pipeline
```
