# 🏠 Financial Data Lake Platform - LOCAL SETUP

## ✅ 100% Local Operation (No Cloud Required!)

This financial data lake platform is designed to run **completely locally** without any cloud computing dependencies. Perfect for portfolio demonstrations, learning, and development.

## 🚀 Quick Start (Working Demo)

### Option 1: Beautiful Dashboard (Recommended)
```bash
# Run the visual dashboard (no dependencies)
uv run python dashboard.py
```

**Access the dashboard:**
- **Web Dashboard**: http://127.0.0.1:8002
- **API Documentation**: http://127.0.0.1:8002/docs

### Option 2: Simple Demo API
```bash
# Run the lightweight demo API (no dependencies)
uv run python simple_demo.py
```

**Access the demo:**
- **API**: http://127.0.0.1:8001
- **Documentation**: http://127.0.0.1:8001/docs
- **Health Check**: http://127.0.0.1:8001/health

### Option 2: Full Platform with Docker
```bash
# 1. Start all local services
docker-compose up -d

# 2. Wait for services to start (30-60 seconds)

# 3. Start the API (when dependencies are available)
uv run python start_api.py
```

## 📊 Demo Features

The dashboard includes:

- ✅ **Beautiful visual interface** - Professional dashboard design
- ✅ **Real-time data simulation** - Stock and crypto price generation
- ✅ **Interactive elements** - Buttons to generate new data
- ✅ **REST API endpoints** - Complete API with documentation
- ✅ **Multi-asset support** - Stocks (AAPL, GOOGL, MSFT, TSLA) and Crypto (BTC, ETH, ADA)
- ✅ **Zero dependencies** - No external APIs or databases required
- ✅ **Instant startup** - Ready in seconds

## 🔧 Available Endpoints

### Core Endpoints
- `GET /` - Main dashboard page
- `GET /api/v1/summary` - Complete data summary
- `GET /docs` - Interactive API documentation

### Data Endpoints
- `GET /api/v1/stocks` - Stock market data
- `GET /api/v1/crypto` - Cryptocurrency data
- `POST /api/v1/generate/{data_type}` - Generate new sample data

### Example API Calls
```bash
# Get platform summary
curl http://127.0.0.1:8002/api/v1/summary

# Get stock data for AAPL
curl "http://127.0.0.1:8002/api/v1/stocks?symbol=AAPL&limit=10"

# Get crypto data
curl "http://127.0.0.1:8002/api/v1/crypto?symbol=BTC/USD&limit=10"

# Generate new data
curl -X POST "http://127.0.0.1:8002/api/v1/generate/stocks?symbols=NVDA&symbols=AMD&count=50"
```

## 🐳 Full Docker Setup (Optional)

For the complete experience with all services:

```bash
# Start all local services
docker-compose up -d
```

This provides:
- **PostgreSQL** (localhost:5432) - Database
- **Redis** (localhost:6379) - Caching
- **Kafka** (localhost:9092) - Streaming
- **MinIO** (localhost:9000) - S3-compatible storage
- **Prometheus** (localhost:9090) - Metrics
- **Grafana** (localhost:3000) - Dashboards (admin/admin123)
- **Airflow** (localhost:8081) - Workflow orchestration (admin/admin123)

## 💡 Why This Setup is Perfect

### ✅ No Cloud Required
- Zero AWS/GCP/Azure dependencies
- No cloud storage costs
- No internet connection required
- No API keys needed for basic demo

### ✅ Portfolio Ready
- Professional-grade architecture
- Modern tech stack demonstration
- Real-time capabilities
- Comprehensive API documentation

### ✅ Interview Friendly
- Quick to start and demonstrate
- Easy to explain and walk through
- Shows data engineering best practices
- Demonstrates API design skills

### ✅ Learning Focused
- No complex setup barriers
- Safe to experiment with
- All code visible and modifiable
- Educational value without costs

## 🎯 Demo Scenarios

### Scenario 1: Basic Portfolio Demo
1. Start dashboard: `uv run python dashboard.py`
2. Open browser: http://127.0.0.1:8002
3. Show interactive dashboard features
4. Demonstrate data generation

### Scenario 2: Technical Interview
1. Explain the architecture and design decisions
2. Show the code structure and patterns
3. Demonstrate data ingestion and processing
4. Discuss scalability and production considerations

### Scenario 3: Full Platform Demo
1. Start Docker services: `docker-compose up -d`
2. Access all dashboards and interfaces
3. Show monitoring, streaming, and data lake concepts
4. Demonstrate enterprise-grade capabilities

## 📁 Project Structure

```
financial-data-lake-platform/
├── dashboard.py             # ⭐ Beautiful visual dashboard
├── simple_demo.py          # Simple API demo
├── start_api.py            # Full API startup script
├── start_demo.py           # Demo startup script
├── LOCAL_SETUP.md          # Local setup guide
├── .env                    # Local configuration
├── docker-compose.yml      # All local services
├── src/                    # Source code
│   ├── api/               # API layer
│   ├── data_ingestion/    # Data ingestion
│   ├── data_lake/         # Data lake management
│   └── common/            # Shared utilities
└── scripts/               # Utility scripts
```

## 🚫 What's NOT Required

- ❌ AWS/GCP/Azure accounts
- ❌ Cloud storage subscriptions  
- ❌ External API keys (for basic demo)
- ❌ Complex installation processes
- ❌ Internet connection (for basic demo)
- ❌ Production infrastructure

---

**🎉 You now have a complete, professional-grade financial data platform running 100% locally!**

**Perfect for showcasing your data engineering skills on LinkedIn, GitHub, and in technical interviews.**