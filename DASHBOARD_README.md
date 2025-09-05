# 📊 Financial Data Lake Platform - Dashboard

## 🎯 Visual Dashboard for Your Data Lake Platform

This dashboard provides a beautiful, interactive visualization of your financial data lake platform - perfect for showcasing your skills!

## 🚀 Quick Start

```bash
# Run the dashboard
uv run python dashboard.py
```

**Access the dashboard:**
- **Web Dashboard**: http://127.0.0.1:8002
- **API Documentation**: http://127.0.0.1:8002/docs

## 🐳 Docker Services Running

Your platform includes enterprise-grade services running in Docker:

- **Grafana Dashboard**: http://localhost:3000 (admin/admin123)
- **Kafka UI**: http://localhost:8082
- **MinIO Console**: http://localhost:9001 (minioadmin/minioadmin123)
- **PostgreSQL**: localhost:5440 (Internal: postgres:5432)
- **Redis**: localhost:6379

> **Note**: If you encounter Kafka UI errors, check [KAFKA_TROUBLESHOOTING.md](KAFKA_TROUBLESHOOTING.md) for solutions.

## 🎨 Features

### ✅ Visual Dashboard
- **Modern UI Design** - Clean, professional interface
- **Real-time Data Display** - Live stock and crypto prices
- **Color-coded Indicators** - Green/red for price movements
- **Responsive Layout** - Works on all devices

### ✅ Interactive Elements
- **Generate New Data** - Buttons to create more sample data
- **Refresh Dashboard** - Update with latest information
- **API Documentation** - Direct link to technical docs

### ✅ Key Metrics Display
- **Data Statistics** - Record counts and symbol information
- **Latest Prices** - Current market values
- **Price Changes** - Percentage movements with visual indicators

## 🖥️ Dashboard Sections

### 📈 Stock Market Data
- Real-time stock prices for major symbols (AAPL, GOOGL, MSFT, TSLA)
- Volume information
- Price change indicators

### 💰 Cryptocurrency Data  
- Crypto prices for major pairs (BTC/USD, ETH/USD, ADA/USD)
- Trading volume
- Volatility indicators

### 🚀 Platform Features
- Real-time processing capabilities
- 100% local operation (no cloud required)
- Data lake architecture visualization
- High-performance design

## 🎯 Perfect For

### ✅ Portfolio Showcase
- **Professional Appearance** - Impressive visual design
- **Technical Demonstration** - Shows real skills
- **Easy to Explain** - Clear architecture representation

### ✅ Technical Interviews  
- **Interactive Demo** - Engage interviewers
- **Real Data** - Working platform example
- **Modern Tech** - FastAPI, responsive design

### ✅ Client Presentations
- **Business Value** - Clear data insights
- **Professional Quality** - Ready for stakeholders
- **No Setup Required** - Instant demonstration

### ✅ Monitoring & Operations
- **Grafana Integration** - Professional monitoring dashboard
- **Real-time Metrics** - System performance visualization
- **Alerting Capabilities** - Operational awareness

## 🛠️ Technical Details

### Built With
- **FastAPI** - Modern Python web framework
- **Pure HTML/CSS/JS** - No external dependencies
- **Responsive Design** - Works on all screen sizes
- **Real-time Simulation** - Live data generation

### API Endpoints
All dashboard functionality is backed by REST API endpoints:
- `GET /` - Main dashboard page
- `GET /api/v1/summary` - Data summary
- `GET /api/v1/stocks` - Stock data
- `GET /api/v1/crypto` - Crypto data
- `POST /api/v1/generate/{type}` - Generate new data

## 🚀 Next Steps

1. **Click the preview button** to see your dashboard!
2. **Try the "Generate More Data" buttons** to see real-time updates
3. **Visit the API docs** to understand the underlying technology
4. **Showcase on LinkedIn** - Perfect for data engineering portfolios

---

**🎉 Your professional-grade financial data platform with beautiful dashboard is ready!**