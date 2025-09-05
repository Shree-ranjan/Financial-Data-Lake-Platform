"""Simple web dashboard for the Financial Data Lake Platform."""

import json
import random
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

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
app = FastAPI(title="Financial Data Lake - Dashboard")

# Initialize with sample data
print("🚀 Initializing Financial Data Lake Dashboard...")
for symbol in ["AAPL", "GOOGL", "MSFT", "TSLA"]:
    data_store["stocks"].extend(generate_stock_data(symbol, 20))

for symbol in ["BTC/USD", "ETH/USD", "ADA/USD"]:
    data_store["crypto"].extend(generate_crypto_data(symbol, 20))

print(f"📊 Generated {len(data_store['stocks'])} stock records")
print(f"💰 Generated {len(data_store['crypto'])} crypto records")

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page."""
    # Get latest data for each stock
    stock_summary = {}
    for item in data_store["stocks"]:
        symbol = item["symbol"]
        if symbol not in stock_summary or item["timestamp"] > stock_summary[symbol]["timestamp"]:
            stock_summary[symbol] = item
    
    # Get latest data for each crypto
    crypto_summary = {}
    for item in data_store["crypto"]:
        symbol = item["symbol"]
        if symbol not in crypto_summary or item["timestamp"] > crypto_summary[symbol]["timestamp"]:
            crypto_summary[symbol] = item
    
    # Create HTML dashboard
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Financial Data Lake Platform - Dashboard</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                margin: 0;
                padding: 20px;
                background-color: #f5f5f5;
            }}
            .header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 30px;
                border-radius: 15px;
                margin-bottom: 30px;
                text-align: center;
            }}
            .header h1 {{
                margin: 0;
                font-size: 2.5em;
                font-weight: 300;
            }}
            .header p {{
                margin: 10px 0 0 0;
                opacity: 0.9;
            }}
            .stats {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }}
            .stat-card {{
                background: white;
                padding: 25px;
                border-radius: 12px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                text-align: center;
            }}
            .stat-number {{
                font-size: 2.5em;
                font-weight: bold;
                color: #333;
                margin: 0;
            }}
            .stat-label {{
                color: #666;
                margin: 5px 0 0 0;
                font-size: 0.9em;
            }}
            .section {{
                background: white;
                border-radius: 12px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                margin-bottom: 30px;
                overflow: hidden;
            }}
            .section-header {{
                background: #333;
                color: white;
                padding: 20px;
                font-size: 1.3em;
                font-weight: 500;
            }}
            .data-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 1px;
                background: #eee;
            }}
            .data-item {{
                background: white;
                padding: 20px;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }}
            .symbol {{
                font-weight: bold;
                font-size: 1.1em;
                color: #333;
            }}
            .price {{
                font-size: 1.2em;
                font-weight: bold;
            }}
            .change {{
                padding: 5px 10px;
                border-radius: 20px;
                font-size: 0.9em;
                font-weight: bold;
            }}
            .positive {{
                background: #d4edda;
                color: #155724;
            }}
            .negative {{
                background: #f8d7da;
                color: #721c24;
            }}
            .neutral {{
                background: #e2e3e5;
                color: #383d41;
            }}
            .buttons {{
                text-align: center;
                margin: 30px 0;
            }}
            .btn {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 15px 30px;
                border: none;
                border-radius: 25px;
                font-size: 1em;
                cursor: pointer;
                margin: 0 10px;
                transition: transform 0.2s;
            }}
            .btn:hover {{
                transform: translateY(-2px);
            }}
            .footer {{
                text-align: center;
                margin-top: 50px;
                color: #666;
                font-size: 0.9em;
            }}
            .features {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 20px;
                margin: 30px 0;
            }}
            .feature {{
                background: white;
                padding: 20px;
                border-radius: 12px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                text-align: center;
            }}
            .feature-icon {{
                font-size: 2em;
                margin-bottom: 10px;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🏦 Financial Data Lake Platform</h1>
            <p>Real-time Data Analytics Dashboard | 100% Local Operation</p>
        </div>

        <div class="stats">
            <div class="stat-card">
                <div class="stat-number">{len(data_store["stocks"])}</div>
                <div class="stat-label">Stock Records</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{len(data_store["crypto"])}</div>
                <div class="stat-label">Crypto Records</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{len(stock_summary)}</div>
                <div class="stat-label">Stock Symbols</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{len(crypto_summary)}</div>
                <div class="stat-label">Crypto Pairs</div>
            </div>
        </div>

        <div class="section">
            <div class="section-header">📈 Stock Market Data</div>
            <div class="data-grid">
    """
    
    # Add stock data
    for symbol, data in stock_summary.items():
        change_class = "positive" if data["change"] > 0 else "negative" if data["change"] < 0 else "neutral"
        change_symbol = "+" if data["change"] > 0 else ""
        html_content += f"""
                <div class="data-item">
                    <div>
                        <div class="symbol">{symbol}</div>
                        <div style="color: #666; font-size: 0.9em;">Volume: {data["volume"]:,}</div>
                    </div>
                    <div style="text-align: right;">
                        <div class="price">${data["price"]}</div>
                        <div class="change {change_class}">{change_symbol}{data["change"]:.2f}%</div>
                    </div>
                </div>
        """
    
    html_content += """
            </div>
        </div>

        <div class="section">
            <div class="section-header">💰 Cryptocurrency Data</div>
            <div class="data-grid">
    """
    
    # Add crypto data
    for symbol, data in crypto_summary.items():
        change_class = "positive" if data["change"] > 0 else "negative" if data["change"] < 0 else "neutral"
        change_symbol = "+" if data["change"] > 0 else ""
        html_content += f"""
                <div class="data-item">
                    <div>
                        <div class="symbol">{symbol}</div>
                        <div style="color: #666; font-size: 0.9em;">Volume: {data["volume"]}</div>
                    </div>
                    <div style="text-align: right;">
                        <div class="price">${data["price"]:,.2f}</div>
                        <div class="change {change_class}">{change_symbol}{data["change"]:.2f}%</div>
                    </div>
                </div>
        """
    
    html_content += f"""
            </div>
        </div>

        <div class="features">
            <div class="feature">
                <div class="feature-icon">🚀</div>
                <h3>Real-time Processing</h3>
                <p>Live data generation and processing simulation</p>
            </div>
            <div class="feature">
                <div class="feature-icon">🏠</div>
                <h3>100% Local</h3>
                <p>No cloud dependencies, runs entirely on your machine</p>
            </div>
            <div class="feature">
                <div class="feature-icon">📊</div>
                <h3>Data Lake Architecture</h3>
                <p>Multi-zone storage with raw, curated, and analytics layers</p>
            </div>
            <div class="feature">
                <div class="feature-icon">⚡</div>
                <h3>High Performance</h3>
                <p>Optimized for fast data ingestion and retrieval</p>
            </div>
        </div>

        <div class="section">
            <div class="section-header">🔗 Platform Integration</div>
            <div style="padding: 30px; text-align: center;">
                <p style="font-size: 1.2em; margin-bottom: 30px;">Your platform includes enterprise-grade monitoring and visualization tools:</p>
                <div style="display: flex; justify-content: center; gap: 30px; flex-wrap: wrap;">
                    <div style="background: #f8f9fa; padding: 20px; border-radius: 10px; min-width: 200px;">
                        <h3 style="margin-top: 0; color: #333;">📊 Grafana Dashboard</h3>
                        <p>Professional monitoring and visualization</p>
                        <a href="http://localhost:3000" target="_blank" class="btn" style="text-decoration: none; display: inline-block; margin-top: 10px;">Access Grafana</a>
                        <p style="font-size: 0.9em; margin-top: 10px; color: #666;">User: admin | Pass: admin123</p>
                        <p style="font-size: 0.8em; color: #888;">DB: financial_data_lake</p>
                    </div>
                    <div style="background: #f8f9fa; padding: 20px; border-radius: 10px; min-width: 200px;">
                        <h3 style="margin-top: 0; color: #333;">🐳 Kafka UI</h3>
                        <p>Real-time streaming data management</p>
                        <a href="http://localhost:8082" target="_blank" class="btn" style="text-decoration: none; display: inline-block; margin-top: 10px; background: linear-gradient(135deg, #00c9ff 0%, #92fe9d 100%);">Access Kafka UI</a>
                        <p style="font-size: 0.9em; margin-top: 10px; color: #666;">Cluster: local | Bootstrap: kafka:29092</p>
                    </div>
                    <div style="background: #f8f9fa; padding: 20px; border-radius: 10px; min-width: 200px;">
                        <h3 style="margin-top: 0; color: #333;">💾 MinIO Console</h3>
                        <p>S3-compatible object storage</p>
                        <a href="http://localhost:9001" target="_blank" class="btn" style="text-decoration: none; display: inline-block; margin-top: 10px;">Access MinIO</a>
                        <p style="font-size: 0.9em; margin-top: 10px; color: #666;">User: minioadmin | Pass: minioadmin123</p>
                    </div>
                </div>
                <p style="margin-top: 30px; font-size: 0.9em; color: #666;">All services are running locally in Docker containers</p>
            </div>
        </div>

        <div class="buttons">
            <button class="btn" onclick="generateData('stocks')">Generate More Stock Data</button>
            <button class="btn" onclick="generateData('crypto')">Generate More Crypto Data</button>
            <button class="btn" onclick="window.location.reload()">Refresh Dashboard</button>
            <button class="btn" onclick="window.open('/docs', '_blank')">View API Docs</button>
            <button class="btn" onclick="window.open('http://localhost:3000', '_blank')" style="background: linear-gradient(135deg, #ff416c 0%, #ff4b2b 100%);">📊 Grafana Dashboard</button>
        </div>

        <div class="footer">
            <p><strong>Financial Data Lake Platform</strong> | Demo Mode | Last Updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC</p>
            <p>Perfect for portfolio demonstrations and technical interviews</p>
        </div>

        <script>
            async function generateData(type) {{
                const symbols = type === 'stocks' ? ['NVDA', 'AMD', 'INTC'] : ['LTC/USD', 'DOT/USD'];
                const response = await fetch(`/api/v1/generate/${{type}}?${{symbols.map(s => 'symbols=' + s).join('&')}}&count=20`, {{
                    method: 'POST'
                }});
                
                if (response.ok) {{
                    alert(`Generated new ${{type}} data! Refresh the page to see updates.`);
                }} else {{
                    alert('Error generating data');
                }}
            }}
        </script>
    </body>
    </html>
    """
    
    return HTMLResponse(content=html_content)

# API endpoints (same as before)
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
        }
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
        "total_generated": total_generated
    }

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 Financial Data Lake Platform - Dashboard")
    print("="*60)
    print("🌐 Dashboard: http://127.0.0.1:8002")
    print("📚 API Docs: http://127.0.0.1:8002/docs")
    print("✨ Features: Visual dashboard, real-time data, interactive")
    print("="*60)
    
    uvicorn.run(app, host="127.0.0.1", port=8002, log_level="info")