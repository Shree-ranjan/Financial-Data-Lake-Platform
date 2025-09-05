"""Main FastAPI application for the financial data lake platform."""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import structlog
from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import polars as pl

from ..common.config import settings
from ..common.database import db_manager
from ..common.exceptions import FinancialDataLakeException
from ..data_ingestion.market_data import MarketDataIngester
from ..data_ingestion.news_feed import FinancialNewsIngester
from ..data_lake.catalog import DataLakeManager

# Configure logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Global components
market_ingester = None
news_ingester = None
data_lake = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    global market_ingester, news_ingester, data_lake
    
    # Startup
    logger.info("Starting Financial Data Lake Platform API")
    
    try:
        # Initialize database
        await db_manager.initialize()
        
        # Initialize data lake
        data_lake = DataLakeManager()
        
        # Initialize data ingesters
        market_ingester = MarketDataIngester()
        news_ingester = FinancialNewsIngester()
        
        logger.info("Application startup completed successfully")
        
        yield
        
    finally:
        # Shutdown
        logger.info("Shutting down application")
        
        if market_ingester:
            await market_ingester.close()
        if news_ingester:
            await news_ingester.close()
        
        await db_manager.close()
        
        logger.info("Application shutdown completed")


# Create FastAPI app
app = FastAPI(
    title="Financial Data Lake Platform API",
    description="A comprehensive financial data lake and real-time analytics platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.api.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(FinancialDataLakeException)
async def financial_exception_handler(request, exc: FinancialDataLakeException):
    """Handle financial data lake exceptions."""
    logger.error(
        "Financial data lake exception",
        error_code=exc.error_code,
        message=exc.message,
        details=exc.details,
    )
    return JSONResponse(
        status_code=400,
        content={
            "error": exc.error_code or "FINANCIAL_DATA_LAKE_ERROR",
            "message": exc.message,
            "details": exc.details,
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """Handle general exceptions."""
    logger.error("Unhandled exception", error=str(exc))
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": "An internal server error occurred",
        }
    )


# Health check endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
    }


@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check with component status."""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "components": {
            "api": "healthy",
            "database": "unknown",
            "data_lake": "unknown",
            "market_ingester": "unknown",
            "news_ingester": "unknown",
        }
    }
    
    # Check database
    try:
        async with db_manager.session() as session:
            await session.execute("SELECT 1")
        health_status["components"]["database"] = "healthy"
    except Exception as e:
        health_status["components"]["database"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check data lake
    try:
        if data_lake:
            await data_lake.get_zone_statistics("raw")
            health_status["components"]["data_lake"] = "healthy"
        else:
            health_status["components"]["data_lake"] = "not_initialized"
    except Exception as e:
        health_status["components"]["data_lake"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    return health_status


# Data ingestion endpoints
@app.post("/api/v1/ingest/stocks")
async def ingest_stock_data(
    background_tasks: BackgroundTasks,
    symbols: List[str] = Query(..., description="Stock symbols to ingest"),
    provider: str = Query("yahoo", description="Data provider"),
    period: str = Query("1d", description="Data period"),
    interval: str = Query("1h", description="Data interval"),
):
    """Ingest stock market data."""
    try:
        logger.info("Stock data ingestion requested", symbols=symbols, provider=provider)
        
        # Start background ingestion
        background_tasks.add_task(
            _ingest_stocks_background,
            symbols,
            provider,
            period,
            interval,
        )
        
        return {
            "message": "Stock data ingestion started",
            "symbols": symbols,
            "provider": provider,
            "status": "in_progress",
        }
        
    except Exception as e:
        logger.error("Failed to start stock ingestion", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


async def _ingest_stocks_background(
    symbols: List[str],
    provider: str,
    period: str,
    interval: str,
):
    """Background task for stock data ingestion."""
    try:
        if not market_ingester:
            logger.error("Market ingester not initialized")
            return
        
        # Ingest stock data
        stock_data = await market_ingester.ingest_stock_data(
            symbols=symbols,
            provider=provider,
            period=period,
            interval=interval,
        )
        
        # Store in data lake
        for data_batch in stock_data:
            result = await data_lake.ingest_data(
                data=data_batch,
                zone="raw",
                metadata={
                    "source": provider,
                    "data_category": "equity_prices",
                    "ingestion_type": "api_request",
                }
            )
            
            if result["success"]:
                logger.info(
                    "Stock data stored successfully",
                    symbol=data_batch.get("symbol"),
                    path=result["result"]["path"]
                )
            else:
                logger.error(
                    "Failed to store stock data",
                    symbol=data_batch.get("symbol"),
                    error=result.get("error")
                )
        
        logger.info("Background stock ingestion completed", symbols=symbols)
        
    except Exception as e:
        logger.error("Background stock ingestion failed", symbols=symbols, error=str(e))


@app.post("/api/v1/ingest/crypto")
async def ingest_crypto_data(
    background_tasks: BackgroundTasks,
    symbols: List[str] = Query(..., description="Crypto symbols to ingest"),
    exchange: str = Query("binance", description="Crypto exchange"),
    timeframe: str = Query("1h", description="Timeframe"),
    limit: int = Query(100, description="Number of records"),
):
    """Ingest cryptocurrency data."""
    try:
        logger.info("Crypto data ingestion requested", symbols=symbols, exchange=exchange)
        
        # Start background ingestion
        background_tasks.add_task(
            _ingest_crypto_background,
            symbols,
            exchange,
            timeframe,
            limit,
        )
        
        return {
            "message": "Crypto data ingestion started",
            "symbols": symbols,
            "exchange": exchange,
            "status": "in_progress",
        }
        
    except Exception as e:
        logger.error("Failed to start crypto ingestion", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


async def _ingest_crypto_background(
    symbols: List[str],
    exchange: str,
    timeframe: str,
    limit: int,
):
    """Background task for crypto data ingestion."""
    try:
        if not market_ingester:
            logger.error("Market ingester not initialized")
            return
        
        # Ingest crypto data
        crypto_data = await market_ingester.ingest_crypto_data(
            symbols=symbols,
            exchange=exchange,
            timeframe=timeframe,
            limit=limit,
        )
        
        # Store in data lake
        for data_batch in crypto_data:
            result = await data_lake.ingest_data(
                data=data_batch,
                zone="raw",
                metadata={
                    "source": f"ccxt_{exchange}",
                    "data_category": "crypto_prices",
                    "ingestion_type": "api_request",
                }
            )
            
            if result["success"]:
                logger.info(
                    "Crypto data stored successfully",
                    symbol=data_batch.get("symbol"),
                    path=result["result"]["path"]
                )
            else:
                logger.error(
                    "Failed to store crypto data",
                    symbol=data_batch.get("symbol"),
                    error=result.get("error")
                )
        
        logger.info("Background crypto ingestion completed", symbols=symbols)
        
    except Exception as e:
        logger.error("Background crypto ingestion failed", symbols=symbols, error=str(e))


# Data query endpoints
@app.get("/api/v1/data/{zone}")
async def query_data(
    zone: str,
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
    data_type: Optional[str] = Query(None, description="Filter by data type"),
    date: Optional[str] = Query(None, description="Filter by date (YYYY-MM-DD)"),
    limit: Optional[int] = Query(1000, description="Maximum number of records"),
):
    """Query data from the data lake."""
    try:
        logger.info("Data query requested", zone=zone, symbol=symbol, data_type=data_type)
        
        # Build filters
        filters = {}
        if symbol:
            filters["symbol"] = symbol.upper()
        if data_type:
            filters["data_type"] = data_type
        if date:
            filters["date"] = date
        
        # Query data
        df = await data_lake.query_data(
            zone=zone,
            filters=filters,
            limit=limit,
        )
        
        # Convert to records for JSON response
        if len(df) > 0:
            records = df.to_dicts()
        else:
            records = []
        
        return {
            "zone": zone,
            "filters": filters,
            "total_records": len(records),
            "data": records,
        }
        
    except Exception as e:
        logger.error("Data query failed", zone=zone, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/statistics/{zone}")
async def get_zone_statistics(zone: str):
    """Get statistics for a data lake zone."""
    try:
        stats = await data_lake.get_zone_statistics(zone)
        return stats
        
    except Exception as e:
        logger.error("Failed to get zone statistics", zone=zone, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# Analytics endpoints
@app.get("/api/v1/analytics/summary")
async def get_analytics_summary():
    """Get analytics summary across all zones."""
    try:
        summary = {}
        
        for zone_name in ["raw", "curated", "analytics"]:
            try:
                zone_stats = await data_lake.get_zone_statistics(zone_name)
                summary[zone_name] = zone_stats
            except Exception as e:
                logger.warning("Failed to get stats for zone", zone=zone_name, error=str(e))
                summary[zone_name] = {"error": str(e)}
        
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "zones": summary,
        }
        
    except Exception as e:
        logger.error("Failed to get analytics summary", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api.host,
        port=settings.api.port,
        log_level=settings.monitoring.log_level.lower(),
    )