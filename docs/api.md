# API Reference Guide

## Financial Data Lake Platform API

### Base URL
```
http://localhost:8000
```

### Authentication
Currently, the API does not require authentication. In production, implement JWT-based authentication.

## Health Check Endpoints

### GET /health
Basic health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0"
}
```

### GET /health/detailed
Detailed health check with component status.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "components": {
    "api": "healthy",
    "database": "healthy",
    "data_lake": "healthy",
    "market_ingester": "healthy",
    "news_ingester": "healthy"
  }
}
```

## Data Ingestion Endpoints

### POST /api/v1/ingest/stocks
Ingest stock market data.

**Parameters:**
- `symbols` (required): List of stock symbols (e.g., ["AAPL", "GOOGL"])
- `provider` (optional): Data provider ("yahoo" or "alpha_vantage", default: "yahoo")
- `period` (optional): Data period (default: "1d")
- `interval` (optional): Data interval (default: "1h")

**Example:**
```bash
curl -X POST "http://localhost:8000/api/v1/ingest/stocks?symbols=AAPL&symbols=GOOGL&provider=yahoo"
```

**Response:**
```json
{
  "message": "Stock data ingestion started",
  "symbols": ["AAPL", "GOOGL"],
  "provider": "yahoo",
  "status": "in_progress"
}
```

### POST /api/v1/ingest/crypto
Ingest cryptocurrency data.

**Parameters:**
- `symbols` (required): List of crypto symbols (e.g., ["BTC/USDT", "ETH/USDT"])
- `exchange` (optional): Crypto exchange (default: "binance")
- `timeframe` (optional): Timeframe (default: "1h")
- `limit` (optional): Number of records (default: 100)

**Example:**
```bash
curl -X POST "http://localhost:8000/api/v1/ingest/crypto?symbols=BTC/USDT&symbols=ETH/USDT"
```

## Data Query Endpoints

### GET /api/v1/data/{zone}
Query data from a specific data lake zone.

**Parameters:**
- `zone` (path): Zone name ("raw", "curated", or "analytics")
- `symbol` (optional): Filter by symbol
- `data_type` (optional): Filter by data type
- `date` (optional): Filter by date (YYYY-MM-DD format)
- `limit` (optional): Maximum number of records (default: 1000)

**Example:**
```bash
curl "http://localhost:8000/api/v1/data/raw?symbol=AAPL&limit=100"
```

**Response:**
```json
{
  "zone": "raw",
  "filters": {"symbol": "AAPL"},
  "total_records": 50,
  "data": [
    {
      "timestamp": "2024-01-15T10:00:00Z",
      "symbol": "AAPL",
      "open": 185.50,
      "high": 187.20,
      "low": 184.80,
      "close": 186.75,
      "volume": 1500000
    }
  ]
}
```

### GET /api/v1/statistics/{zone}
Get statistics for a data lake zone.

**Example:**
```bash
curl "http://localhost:8000/api/v1/statistics/raw"
```

**Response:**
```json
{
  "zone": "raw",
  "total_files": 25,
  "file_types": {
    ".parquet": 20,
    ".json": 5
  },
  "data_types": ["stock_prices", "crypto_prices"],
  "symbols": ["AAPL", "GOOGL", "BTC/USDT"],
  "date_range": {
    "earliest": "2024-01-01",
    "latest": "2024-01-15"
  }
}
```

## Analytics Endpoints

### GET /api/v1/analytics/summary
Get analytics summary across all zones.

**Response:**
```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "zones": {
    "raw": {
      "total_files": 25,
      "symbols": ["AAPL", "GOOGL"],
      "data_types": ["stock_prices"]
    },
    "curated": {
      "total_files": 10,
      "symbols": ["AAPL"],
      "data_types": ["cleaned_prices"]
    },
    "analytics": {
      "total_files": 5,
      "symbols": ["AAPL"],
      "data_types": ["aggregated_metrics"]
    }
  }
}
```

## Error Responses

### 400 Bad Request
```json
{
  "error": "INVALID_PARAMETER",
  "message": "Invalid symbol format",
  "details": {"symbol": "INVALID_SYMBOL"}
}
```

### 500 Internal Server Error
```json
{
  "error": "INTERNAL_SERVER_ERROR",
  "message": "An internal server error occurred"
}
```

## Rate Limits
- Stock data ingestion: 10 requests per minute
- Crypto data ingestion: 20 requests per minute
- Data queries: 100 requests per minute

## Data Formats

### Stock Price Data
```json
{
  "timestamp": "2024-01-15T10:00:00Z",
  "symbol": "AAPL",
  "open": 185.50,
  "high": 187.20,
  "low": 184.80,
  "close": 186.75,
  "volume": 1500000,
  "provider": "yahoo_finance"
}
```

### Cryptocurrency Data
```json
{
  "timestamp": "2024-01-15T10:00:00Z",
  "symbol": "BTC/USDT",
  "open": 42500.00,
  "high": 43200.00,
  "low": 42100.00,
  "close": 42800.00,
  "volume": 1250.5,
  "provider": "ccxt_binance"
}
```