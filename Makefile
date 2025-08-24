.PHONY: help setup start stop clean logs test

help: ## Show this help message
	@echo "Healthcare Cost Navigator - Available Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

setup: ## Initial setup of the project
	@echo "Setting up Healthcare Cost Navigator..."
	cp env.example .env
	@echo "Please edit .env file with your API keys and configuration"
	@echo "Then run: make start"

start: ## Start all services with Docker Compose
	@echo "Starting Healthcare Cost Navigator services..."
	docker-compose up -d
	@echo "Services started. API available at http://localhost:8000"

stop: ## Stop all services
	@echo "Stopping Healthcare Cost Navigator services..."
	docker-compose down

restart: ## Restart all services
	@echo "Restarting Healthcare Cost Navigator services..."
	docker-compose restart

clean: ## Clean up all containers and volumes
	@echo "Cleaning up Healthcare Cost Navigator..."
	docker-compose down -v --remove-orphans
	docker system prune -f

logs: ## Show logs from all services
	docker-compose logs -f

logs-data: ## Show logs from data collection pipeline
	docker-compose logs -f data_collection

logs-feature: ## Show logs from feature pipeline
	docker-compose logs -f feature_pipeline

logs-inference: ## Show logs from inference pipeline
	docker-compose logs -f inference_pipeline

etl: ## Run ETL process to load data
	@echo "Running ETL process..."
	docker-compose exec data_collection python etl.py

cdc: ## Start CDC (Change Data Capture) process
	@echo "Starting CDC process..."
	docker-compose exec data_collection python cdc.py

test: ## Run tests
	@echo "Running tests..."
	pytest

test-api: ## Test API endpoints
	@echo "Testing API endpoints..."
	curl -X GET "http://localhost:8000/health"
	curl -X GET "http://localhost:8000/api/v1/providers?drg=470&zip=10001&radius_km=40"
	curl -X POST "http://localhost:8000/api/v1/ask" \
		-H "Content-Type: application/json" \
		-d '{"question": "Who is cheapest for DRG 470 within 25 miles of 10001?"}'

build: ## Build all Docker images
	@echo "Building Docker images..."
	docker-compose build

status: ## Show status of all services
	@echo "Service Status:"
	docker-compose ps

db-migrate: ## Run database migrations
	@echo "Running database migrations..."
	docker-compose exec postgresql psql -U admin -d healthcare -f /docker-entrypoint-initdb.d/001_create_tables.sql

db-reset: ## Reset database (WARNING: This will delete all data)
	@echo "WARNING: This will delete all data!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker-compose down -v; \
		docker-compose up -d postgresql mongodb rabbitmq redis; \
		sleep 10; \
		make db-migrate; \
		echo "Database reset complete"; \
	else \
		echo "Database reset cancelled"; \
	fi

monitor: ## Monitor system resources
	@echo "Monitoring system resources..."
	docker stats

backup: ## Create backup of data
	@echo "Creating backup..."
	docker-compose exec postgresql pg_dump -U admin healthcare > backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "Backup created"

restore: ## Restore from backup file
	@echo "Restoring from backup..."
	@read -p "Enter backup filename: " filename; \
	docker-compose exec -T postgresql psql -U admin healthcare < $$filename
	@echo "Restore complete"
