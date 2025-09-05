"""Simple demo API that can run without heavy dependencies."""

import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import random

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Simple configuration
class Settings:
    def __init__(self):
        self.api_host = "127.0.0.1"
        self.api_port = 8000
        self.data_dir = project_root / "data"
        self.data_dir.mkdir(exist_ok=True)

settings = Settings()

# Global data storage (in-memory for demo)
data_store = {
    "raw": [],
    "curated": [],
    "analytics": []
}

# Sample data generators
def generate_sample_stock_data(symbol: str, num_records: int = 100) -> List[Dict[str, Any]]:
    """Generate sample stock price data."""
    base_price = random.uniform(50, 500)
    data = []
    
    for i in range(num_records):
        timestamp = datetime.now(timezone.utc).replace(
            hour=9 + i // 10,
            minute=(i * 6) % 60,
            second=0,
            microsecond=0
        )
        
        # Random walk for price
        price_change = random.uniform(-0.05, 0.05)
        base_price *= (1 + price_change)
        
        data.append({
            "symbol": symbol.upper(),
            "timestamp": timestamp.isoformat(),
            "open": round(base_price * random.uniform(0.995, 1.005), 2),
            "high": round(base_price * random.uniform(1.0, 1.02), 2),
            "low": round(base_price * random.uniform(0.98, 1.0), 2),
            "close": round(base_price, 2),
            "volume": random.randint(10000, 1000000),
            "provider": "demo_generator",
            "data_type": "stock_prices"
        })
    
    return data

def generate_sample_crypto_data(symbol: str, num_records: int = 100) -> List[Dict[str, Any]]:
    """Generate sample cryptocurrency data."""
    base_price = random.uniform(100, 50000)
    data = []
    
    for i in range(num_records):
        timestamp = datetime.now(timezone.utc).replace(
            hour=i // 4,
            minute=(i * 15) % 60,
            second=0,
            microsecond=0
        )
        
        # More volatile for crypto
        price_change = random.uniform(-0.1, 0.1)
        base_price *= (1 + price_change)
        
        data.append({
            "symbol": symbol.upper(),
            "timestamp": timestamp.isoformat(),
            "open": round(base_price * random.uniform(0.99, 1.01), 2),
            "high": round(base_price * random.uniform(1.0, 1.05), 2),
            "low": round(base_price * random.uniform(0.95, 1.0), 2),
            "close": round(base_price, 2),
            "volume": round(random.uniform(0.1, 100), 4),
            "provider": "demo_generator",
            "data_type": "crypto_prices"
        })
    
    return data

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    print("🚀 Starting Financial Data Lake Demo API")
    print("📁 Data directory:", settings.data_dir)
    
    # Create sample data zones
    for zone in ["raw", "curated", "analytics"]:
        zone_dir = settings.data_dir / zone
        zone_dir.mkdir(exist_ok=True)
    
    # Pre-populate with some sample data
    print("📊 Generating sample data...")
    for symbol in ["AAPL", "GOOGL", "MSFT"]:
        sample_data = generate_sample_stock_data(symbol, 50)
        data_store["raw"].extend(sample_data)
    
    for symbol in ["BTC/USD", "ETH/USD"]:
        sample_data = generate_sample_crypto_data(symbol, 30)
        data_store["raw"].extend(sample_data)
    
    print(f"✅ Generated {len(data_store['raw'])} sample records")
    
    yield
    
    print("🛑 Shutting down demo API")

# Create FastAPI app
app = FastAPI(
    title="Financial Data Lake Platform - Demo API",
    description="Demo version of the financial data lake platform (no external dependencies)",
    version="1.0.0-demo",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0-demo",
        "mode": "demo",
        "dependencies": "minimal"
    }

@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "components": {
            "api": "healthy",
            "data_store": "healthy",
            "file_system": "healthy",
        },
        "data_summary": {
            "raw_records": len(data_store["raw"]),
            "curated_records": len(data_store["curated"]),
            "analytics_records": len(data_store["analytics"]),
        }
    }

# Demo data generation endpoints
@app.post("/api/v1/demo/generate-sample-data")
async def generate_sample_data(
    stock_symbols: List[str] = Query(default=["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN"]),
    crypto_symbols: List[str] = Query(default=["BTC/USD", "ETH/USD", "ADA/USD"]),
    records_per_symbol: int = Query(default=100),
):
    """Generate sample data for demonstration."""
    total_generated = 0
    
    # Generate stock data
    for symbol in stock_symbols:
        sample_data = generate_sample_stock_data(symbol, records_per_symbol)
        data_store["raw"].extend(sample_data)
        total_generated += len(sample_data)
    
    # Generate crypto data
    for symbol in crypto_symbols:
        sample_data = generate_sample_crypto_data(symbol, records_per_symbol)
        data_store["raw"].extend(sample_data)
        total_generated += len(sample_data)
    
    return {
        "message": "Sample data generated successfully",
        "stock_symbols": stock_symbols,
        "crypto_symbols": crypto_symbols,
        "records_generated": total_generated,
        "total_records": len(data_store["raw"])
    }

# Data ingestion endpoints (demo versions)
@app.post("/api/v1/ingest/stocks")
async def ingest_stock_data(
    background_tasks: BackgroundTasks,
    symbols: List[str] = Query(..., description="Stock symbols to ingest"),
    provider: str = Query("demo", description="Data provider"),
    records_per_symbol: int = Query(50, description="Number of records per symbol"),
):
    """Demo stock data ingestion."""
    background_tasks.add_task(_ingest_stocks_demo, symbols, records_per_symbol)
    
    return {
        "message": "Demo stock data ingestion started",
        "symbols": symbols,
        "provider": "demo_generator",
        "status": "in_progress",
    }

async def _ingest_stocks_demo(symbols: List[str], records_per_symbol: int):
    """Background task for demo stock ingestion."""
    await asyncio.sleep(1)  # Simulate processing time
    
    for symbol in symbols:
        sample_data = generate_sample_stock_data(symbol, records_per_symbol)
        data_store["raw"].extend(sample_data)
        print(f"✅ Generated {len(sample_data)} records for {symbol}")

@app.post("/api/v1/ingest/crypto")
async def ingest_crypto_data(
    background_tasks: BackgroundTasks,
    symbols: List[str] = Query(..., description="Crypto symbols to ingest"),
    exchange: str = Query("demo", description="Crypto exchange"),
    records_per_symbol: int = Query(50, description="Number of records per symbol"),
):
    """Demo crypto data ingestion."""
    background_tasks.add_task(_ingest_crypto_demo, symbols, records_per_symbol)
    
    return {
        "message": "Demo crypto data ingestion started",
        "symbols": symbols,
        "exchange": "demo_generator",
        "status": "in_progress",
    }

async def _ingest_crypto_demo(symbols: List[str], records_per_symbol: int):
    """Background task for demo crypto ingestion."""
    await asyncio.sleep(1)  # Simulate processing time
    
    for symbol in symbols:
        sample_data = generate_sample_crypto_data(symbol, records_per_symbol)
        data_store["raw"].extend(sample_data)
        print(f"✅ Generated {len(sample_data)} records for {symbol}")

# Data query endpoints
@app.get("/api/v1/data/{zone}")
async def query_data(
    zone: str,
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
    data_type: Optional[str] = Query(None, description="Filter by data type"),
    limit: Optional[int] = Query(100, description="Maximum number of records"),
):
    """Query data from the data lake."""
    if zone not in data_store:
        raise HTTPException(status_code=404, detail=f"Zone '{zone}' not found")
    
    # Apply filters
    filtered_data = data_store[zone]
    
    if symbol:
        filtered_data = [d for d in filtered_data if d.get("symbol", "").upper() == symbol.upper()]
    
    if data_type:
        filtered_data = [d for d in filtered_data if d.get("data_type") == data_type]
    
    # Apply limit
    if limit:
        filtered_data = filtered_data[-limit:]  # Get most recent records
    
    return {
        "zone": zone,
        "filters": {"symbol": symbol, "data_type": data_type},
        "total_records": len(filtered_data),
        "data": filtered_data,
    }

@app.get("/api/v1/data/list")
async def list_available_data():
    """List all available data."""
    symbols = set()
    data_types = set()
    
    for record in data_store["raw"]:
        if "symbol" in record:
            symbols.add(record["symbol"])
        if "data_type" in record:
            data_types.add(record["data_type"])
    
    return {
        "available_symbols": sorted(list(symbols)),
        "available_data_types": sorted(list(data_types)),
        "zone_summary": {
            zone: len(records) for zone, records in data_store.items()
        },
        "total_records": sum(len(records) for records in data_store.values())
    }

@app.get("/api/v1/statistics/{zone}")
async def get_zone_statistics(zone: str):
    """Get statistics for a data lake zone."""
    if zone not in data_store:
        raise HTTPException(status_code=404, detail=f"Zone '{zone}' not found")
    
    records = data_store[zone]
    
    # Calculate statistics
    symbols = {}
    data_types = {}
    
    for record in records:
        symbol = record.get("symbol", "unknown")
        data_type = record.get("data_type", "unknown")
        
        symbols[symbol] = symbols.get(symbol, 0) + 1
        data_types[data_type] = data_types.get(data_type, 0) + 1
    
    return {
        "zone": zone,
        "total_records": len(records),
        "symbols": symbols,
        "data_types": data_types,
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }

# Analytics endpoints
@app.get("/api/v1/analytics/summary")
async def get_analytics_summary():
    """Get analytics summary across all zones."""
    summary = {}
    
    for zone_name, records in data_store.items():
        symbols = set(r.get("symbol") for r in records if r.get("symbol"))
        data_types = set(r.get("data_type") for r in records if r.get("data_type"))
        
        summary[zone_name] = {
            "total_records": len(records),
            "unique_symbols": len(symbols),
            "unique_data_types": len(data_types),
            "symbols": sorted(list(symbols)),
            "data_types": sorted(list(data_types)),
        }
    
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "zones": summary,
        "platform_info": {
            "mode": "demo",
            "dependencies": "minimal",
            "features": [
                "Sample data generation",
                "In-memory storage",
                "REST API endpoints",
                "Real-time data simulation",
                "Multi-zone data lake architecture"
            ]
        }
    }

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting Financial Data Lake Demo API")
    print(f"🌐 API will be available at: http://{settings.api_host}:{settings.api_port}")
    print(f"📚 API documentation: http://{settings.api_host}:{settings.api_port}/docs")
    print("💡 This is a demo version with minimal dependencies")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )