import os
from typing import Optional

import opik
from loguru import logger

from core.config import settings

def setup_opik_monitoring():
    """Setup Opik monitoring for prompt tracking."""
    try:
        if settings.opik_api_key:
            opik.init(
                api_key=settings.opik_api_key,
                project_name=settings.opik_project_name
            )
            logger.info("Opik monitoring initialized successfully")
        else:
            logger.warning("Opik API key not provided, monitoring disabled")
    except Exception as e:
        logger.error(f"Failed to initialize Opik monitoring: {e}")

def track_prompt(
    prompt: str,
    response: str,
    metadata: Optional[dict] = None,
    tags: Optional[list] = None
):
    """Track a prompt and response with Opik."""
    try:
        if settings.opik_api_key:
            opik.track(
                name="ai_assistant_interaction",
                input_data={"prompt": prompt},
                output_data={"response": response},
                metadata=metadata or {},
                tags=tags or []
            )
            logger.debug("Prompt tracked with Opik")
    except Exception as e:
        logger.error(f"Failed to track prompt with Opik: {e}")

def track_search_query(
    query: str,
    results: list,
    metadata: Optional[dict] = None,
    tags: Optional[list] = None
):
    """Track a search query with Opik."""
    try:
        if settings.opik_api_key:
            opik.track(
                name="provider_search",
                input_data={"query": query},
                output_data={"results_count": len(results)},
                metadata=metadata or {},
                tags=tags or []
            )
            logger.debug("Search query tracked with Opik")
    except Exception as e:
        logger.error(f"Failed to track search query with Opik: {e}")
