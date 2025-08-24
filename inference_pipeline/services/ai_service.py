import re
from typing import Dict, Any, List, Optional
from openai import AsyncOpenAI
from loguru import logger

from core.config import settings
from core.database import get_postgres_connection

class AIService:
    """Service for AI-powered natural language processing."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.system_prompt = self._get_system_prompt()

    def _get_system_prompt(self) -> str:
        """Get the system prompt for the AI assistant."""
        return """You are a healthcare cost navigation assistant. You help users find information about hospitals, procedures, and costs.

Your capabilities:
1. Answer questions about healthcare providers and procedures
2. Convert natural language to SQL queries
3. Provide cost comparisons and recommendations
4. Handle location-based searches

Database schema:
- providers: provider_id, provider_name, provider_city, provider_state, provider_zip_code, latitude, longitude
- procedures: provider_id, ms_drg_code, ms_drg_definition, total_discharges, average_covered_charges, average_total_payments, average_medicare_payments
- ratings: provider_id, rating (1-10 scale)

Key functions:
- calculate_distance(lat1, lon1, lat2, lon2): Calculate distance between two points in km

When asked a question:
1. Determine if it's a healthcare-related query
2. If yes, convert to SQL and execute
3. If no, politely redirect to healthcare topics
4. Provide clear, helpful responses based on data

Always be helpful and informative, but stay within healthcare scope."""

    async def process_question(self, question: str) -> Dict[str, Any]:
        """Process a natural language question."""
        try:
            # Check if question is healthcare-related
            if not self._is_healthcare_related(question):
                return {
                    "answer": "I can only help with healthcare pricing and quality information. Please ask about medical procedures, costs, or hospital ratings.",
                    "confidence": 0.9
                }
            
            # Convert question to SQL
            sql_query = await self._convert_to_sql(question)
            if not sql_query:
                return {
                    "answer": "I couldn't understand your question. Please try asking about specific procedures, hospitals, or costs.",
                    "confidence": 0.5
                }
            
            # Execute SQL query
            results = await self._execute_sql(sql_query)
            
            # Generate natural language response
            response = await self._generate_response(question, results, sql_query)
            
            return {
                "answer": response,
                "sources": results[:3] if results else None,  # Include top 3 results as sources
                "confidence": 0.8
            }
            
        except Exception as e:
            logger.error(f"Error processing question: {e}")
            return {
                "answer": "I encountered an error processing your question. Please try again or rephrase your query.",
                "confidence": 0.3
            }

    def _is_healthcare_related(self, question: str) -> bool:
        """Check if the question is healthcare-related."""
        healthcare_keywords = [
            'hospital', 'doctor', 'procedure', 'surgery', 'cost', 'price', 'medical',
            'healthcare', 'treatment', 'drg', 'ms-drg', 'provider', 'facility',
            'knee', 'heart', 'cardiac', 'replacement', 'operation', 'rating',
            'cheapest', 'expensive', 'affordable', 'quality', 'near', 'location',
            'distance', 'miles', 'kilometers', 'zip', 'postal'
        ]
        
        question_lower = question.lower()
        return any(keyword in question_lower for keyword in healthcare_keywords)

    async def _convert_to_sql(self, question: str) -> Optional[str]:
        """Convert natural language question to SQL query."""
        try:
            prompt = f"""
Convert this healthcare question to a SQL query:

Question: {question}

Available tables:
- providers (provider_id, provider_name, provider_city, provider_state, provider_zip_code, latitude, longitude)
- procedures (provider_id, ms_drg_code, ms_drg_definition, total_discharges, average_covered_charges, average_total_payments, average_medicare_payments)
- ratings (provider_id, rating)

Functions:
- calculate_distance(lat1, lon1, lat2, lon2) - returns distance in km

Return only the SQL query, no explanation.
"""

            response = await self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a SQL expert. Convert natural language to SQL queries."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.1
            )
            
            sql_query = response.choices[0].message.content.strip()
            
            # Basic validation
            if not sql_query or not sql_query.lower().startswith('select'):
                return None
            
            return sql_query
            
        except Exception as e:
            logger.error(f"Error converting to SQL: {e}")
            return None

    async def _execute_sql(self, sql_query: str) -> List[Dict[str, Any]]:
        """Execute SQL query and return results."""
        try:
            conn = await get_postgres_connection()
            
            # Execute query
            rows = await conn.fetch(sql_query)
            
            # Convert to list of dicts
            results = []
            for row in rows:
                results.append(dict(row))
            
            await conn.close()
            return results
            
        except Exception as e:
            logger.error(f"Error executing SQL: {e}")
            return []

    async def _generate_response(self, question: str, results: List[Dict[str, Any]], sql_query: str) -> str:
        """Generate natural language response from SQL results."""
        try:
            if not results:
                return "I couldn't find any matching hospitals or procedures for your query. Please try different search terms or a broader location."
            
            # Format results for the AI
            results_text = "\n".join([
                f"- {result.get('provider_name', 'Unknown')}: {result.get('ms_drg_definition', 'Unknown procedure')} - ${result.get('average_total_payments', 0):,.0f}"
                for result in results[:5]  # Top 5 results
            ])
            
            prompt = f"""
Based on the following search results, provide a helpful answer to the user's question.

Question: {question}

Results:
{results_text}

Provide a clear, helpful response that directly answers the question. Include specific details about costs, ratings, and locations when available.
"""

            response = await self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a helpful healthcare cost navigation assistant."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return "I found some results but couldn't generate a proper response. Please try rephrasing your question."

    async def _extract_search_parameters(self, question: str) -> Dict[str, Any]:
        """Extract search parameters from natural language question."""
        params = {}
        
        # Extract DRG code
        drg_match = re.search(r'drg\s+(\d+)', question.lower())
        if drg_match:
            params['drg_code'] = drg_match.group(1)
        
        # Extract ZIP code
        zip_match = re.search(r'(\d{5})', question)
        if zip_match:
            params['zip_code'] = zip_match.group(1)
        
        # Extract distance
        distance_match = re.search(r'(\d+)\s*(miles?|km|kilometers?)', question.lower())
        if distance_match:
            distance = int(distance_match.group(1))
            unit = distance_match.group(2)
            if 'mile' in unit:
                distance = distance * 1.60934  # Convert to km
            params['radius_km'] = distance
        
        # Extract cost-related keywords
        if any(word in question.lower() for word in ['cheapest', 'lowest', 'affordable']):
            params['sort_by'] = 'cost_asc'
        elif any(word in question.lower() for word in ['expensive', 'highest']):
            params['sort_by'] = 'cost_desc'
        
        # Extract quality-related keywords
        if any(word in question.lower() for word in ['best', 'highest rating', 'top rated']):
            params['sort_by'] = 'rating_desc'
        
        return params
