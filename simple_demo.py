"""Ultra-simple demo API for the Financial Data Lake Platform."""

import json
import random
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware


# Simple in-memory data store
data_store = {
    "stocks": [],
    "crypto": [],
    "news": []
}

def generate_stock_data(symbol: str, count: int = 50) -> List[Dict[str, Any]]:
    """Generate sample stock data."""
    base_price = random.uniform(50, 500)
    data = []
    
    for i in range(count):
        # Simple random walk
        price_change = random.uniform(-0.02, 0.02)
        base_price *= (1 + price_change)
        
        data.append({
            "symbol": symbol.upper(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "price": round(base_price, 2),
            "volume": random.randint(1000, 100000),
            "change": round(price_change * 100, 2),
            "source": "demo_generator"
        })
    
    return data

def generate_crypto_data(symbol: str, count: int = 50) -> List[Dict[str, Any]]:
    """Generate sample crypto data."""
    base_price = random.uniform(100, 50000)
    data = []
    
    for i in range(count):
        # More volatile for crypto
        price_change = random.uniform(-0.05, 0.05)
        base_price *= (1 + price_change)
        
        data.append({
            "symbol": symbol.upper(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "price": round(base_price, 2),
            "volume": round(random.uniform(0.1, 100), 4),
            "change": round(price_change * 100, 2),
            "source": "demo_generator"
        })
    
    return data

# Create FastAPI app
app = FastAPI(
    title="Financial Data Lake - Simple Demo",
    description="Minimal demo of the financial data lake platform",
    version="1.0.0-simple",
)

# Add CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize with sample data
print("🚀 Initializing Financial Data Lake Demo...")
for symbol in ["AAPL", "GOOGL", "MSFT", "TSLA"]:
    data_store["stocks"].extend(generate_stock_data(symbol, 20))

for symbol in ["BTC/USD", "ETH/USD", "ADA/USD"]:
    data_store["crypto"].extend(generate_crypto_data(symbol, 20))

print(f"📊 Generated {len(data_store['stocks'])} stock records")
print(f"💰 Generated {len(data_store['crypto'])} crypto records")

@app.get("/")
async def root():
    """Root endpoint with platform information."""
    return {
        "message": "Financial Data Lake Platform - Demo API",
        "version": "1.0.0-simple",
        "status": "running",
        "features": [
            "Real-time data simulation",
            "Stock and crypto data",
            "RESTful API endpoints",
            "No external dependencies"
        ],
        "endpoints": {
            "health": "/health",
            "documentation": "/docs",
            "data_summary": "/api/v1/summary",
            "stock_data": "/api/v1/stocks",
            "crypto_data": "/api/v1/crypto"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data_counts": {
            "stocks": len(data_store["stocks"]),
            "crypto": len(data_store["crypto"]),
            "total": len(data_store["stocks"]) + len(data_store["crypto"])
        }
    }

@app.get("/api/v1/summary")
async def get_summary():
    """Get data summary."""
    stock_symbols = set(item["symbol"] for item in data_store["stocks"])
    crypto_symbols = set(item["symbol"] for item in data_store["crypto"])
    
    return {
        "platform": "Financial Data Lake Platform",
        "mode": "demo",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data_summary": {
            "stocks": {
                "count": len(data_store["stocks"]),
                "symbols": sorted(list(stock_symbols))
            },
            "crypto": {
                "count": len(data_store["crypto"]),
                "symbols": sorted(list(crypto_symbols))
            }
        },
        "capabilities": [
            "Multi-asset data ingestion",
            "Real-time data generation",
            "REST API access",
            "Data lake architecture simulation",
            "Portfolio-ready demonstration"
        ]
    }

@app.get("/api/v1/stocks")
async def get_stocks(
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
    limit: int = Query(50, description="Number of records to return")
):
    """Get stock data."""
    data = data_store["stocks"]
    
    if symbol:
        data = [item for item in data if item["symbol"] == symbol.upper()]
    
    # Get latest records
    data = data[-limit:] if limit else data
    
    return {
        "data_type": "stocks",
        "symbol_filter": symbol,
        "record_count": len(data),
        "data": data
    }

@app.get("/api/v1/crypto")
async def get_crypto(
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
    limit: int = Query(50, description="Number of records to return")
):
    """Get crypto data."""
    data = data_store["crypto"]
    
    if symbol:
        data = [item for item in data if item["symbol"] == symbol.upper()]
    
    # Get latest records
    data = data[-limit:] if limit else data
    
    return {
        "data_type": "crypto",
        "symbol_filter": symbol,
        "record_count": len(data),
        "data": data
    }

@app.post("/api/v1/generate/{data_type}")
async def generate_data(
    data_type: str,
    symbols: List[str] = Query(..., description="Symbols to generate data for"),
    count: int = Query(50, description="Number of records per symbol")
):
    """Generate new sample data."""
    if data_type not in ["stocks", "crypto"]:
        return {"error": "Invalid data type. Use 'stocks' or 'crypto'"}
    
    total_generated = 0
    
    for symbol in symbols:
        if data_type == "stocks":
            new_data = generate_stock_data(symbol, count)
            data_store["stocks"].extend(new_data)
        else:
            new_data = generate_crypto_data(symbol, count)
            data_store["crypto"].extend(new_data)
        
        total_generated += len(new_data)
    
    return {
        "message": f"Generated {data_type} data",
        "symbols": symbols,
        "records_per_symbol": count,
        "total_generated": total_generated,
        "new_totals": {
            "stocks": len(data_store["stocks"]),
            "crypto": len(data_store["crypto"])
        }
    }

if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "="*60)
    print("🚀 Financial Data Lake Platform - Simple Demo")
    print("="*60)
    print("🌐 API Server: http://127.0.0.1:8000")
    print("📚 Documentation: http://127.0.0.1:8000/docs")
    print("✨ Features: No external dependencies, instant startup")
    print("="*60)
    
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")