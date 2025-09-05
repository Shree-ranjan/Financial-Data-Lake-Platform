# 🏠 LOCAL-ONLY Setup Guide

## ✅ 100% Local Financial Data Lake Platform

This platform is designed to run **completely locally** without any cloud computing dependencies. Everything runs on your local machine using Docker containers.

## 🚀 Quick Start (No Cloud Required)

### Step 1: Start All Local Services
```bash
docker-compose up -d
```

This starts all services locally:
- **PostgreSQL** (localhost:5432) - Database
- **Redis** (localhost:6379) - Caching  
- **Kafka** (localhost:9092) - Streaming
- **MinIO** (localhost:9000) - S3-compatible storage
- **Prometheus** (localhost:9090) - Metrics
- **Grafana** (localhost:3000) - Dashboards
- **Airflow** (localhost:8081) - Workflow orchestration

### Step 2: Start the API Server
```bash
uv run uvicorn src.api.main:app --reload
```

### Step 3: Access the Platform
- **API Documentation**: http://localhost:8000/docs
- **Grafana Dashboard**: http://localhost:3000 (admin/admin123)
- **Kafka UI**: http://localhost:8080
- **Airflow**: http://localhost:8081 (admin/admin123) 
- **MinIO Console**: http://localhost:9001 (minioadmin/minioadmin123)

## 📊 Demo with Built-in Data

### Test the API (No External APIs Required)
```bash
# Health check
curl http://localhost:8000/health

# Generate sample data
curl -X POST "http://localhost:8000/api/v1/demo/generate-sample-data"

# List available data
curl http://localhost:8000/api/v1/data/list
```

### Run Demo Scripts
```bash
# Quick demo with sample data
uv run python scripts/quickstart.py

# Verify local setup
uv run python scripts/local_setup_check.py

# Sample data ingestion (uses mock data)
uv run python scripts/sample_ingestion.py
```

## 🔧 Configuration

The `.env` file is configured for local-only operation:
- **Database**: Local PostgreSQL container
- **Storage**: Local file system (`./data` directory)
- **No cloud credentials required**
- **Optional external APIs** (can work without them)

## 📁 Local Data Storage

All data is stored locally in:
```
./data/
├── raw/           # Raw ingested data
├── curated/       # Processed data  
└── analytics/     # Analytics-ready data
```

## 🎯 Features Demonstrated Locally

- ✅ **Real-time Data Processing** - Kafka streaming
- ✅ **Data Lake Architecture** - Multi-zone storage
- ✅ **ETL Pipelines** - Airflow orchestration
- ✅ **Analytics API** - FastAPI endpoints
- ✅ **Monitoring** - Prometheus + Grafana
- ✅ **Data Quality** - Validation and checks
- ✅ **Caching** - Redis integration

## 🚫 What's NOT Required

- ❌ AWS/GCP/Azure accounts
- ❌ Cloud storage subscriptions
- ❌ External API keys (optional)
- ❌ Internet connection (except for optional APIs)
- ❌ Cloud vendor lock-in

## 💡 Professional Showcase Ready

This local setup is perfect for:
- **Portfolio demonstrations**
- **Technical interviews**
- **LinkedIn project showcases**
- **Learning and experimentation**
- **Client presentations**

## 🔄 Stop/Restart Services

```bash
# Stop all services
docker-compose down

# Restart services
docker-compose up -d

# View service logs
docker-compose logs -f
```

---

**🎉 You now have a complete, production-ready data engineering platform running 100% locally!**