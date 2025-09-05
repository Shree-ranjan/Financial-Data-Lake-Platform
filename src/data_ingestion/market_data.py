"""Market data ingestion from various financial APIs."""

import asyncio
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Union

import ccxt
import httpx
import pandas as pd
import structlog
import yfinance as yf
from alpha_vantage.timeseries import TimeSeries

from ..common.config import settings
from ..common.exceptions import DataIngestionException, ExternalAPIException, RateLimitException
from ..common.utils import RateLimiter, retry_async, sanitize_symbol, validate_symbol

logger = structlog.get_logger()


class BaseMarketDataProvider:
    """Base class for market data providers."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.rate_limiter = RateLimiter(max_calls=5, time_window=60)  # 5 calls per minute
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


class YahooFinanceProvider(BaseMarketDataProvider):
    """Yahoo Finance data provider."""
    
    def __init__(self):
        super().__init__()
        self.rate_limiter = RateLimiter(max_calls=100, time_window=60)  # More generous for Yahoo
    
    @retry_async(max_attempts=3, delay=1.0)
    async def get_stock_data(
        self,
        symbol: str,
        period: str = "1d",
        interval: str = "1m",
    ) -> Dict[str, Any]:
        """Get stock data from Yahoo Finance."""
        if not validate_symbol(symbol):
            raise DataIngestionException(f"Invalid symbol format: {symbol}")
        
        await self.rate_limiter.wait_for_slot()
        
        try:
            # Run in thread pool since yfinance is synchronous
            loop = asyncio.get_event_loop()
            ticker = await loop.run_in_executor(
                None, lambda: yf.Ticker(sanitize_symbol(symbol))
            )
            
            # Get historical data
            hist_data = await loop.run_in_executor(
                None, lambda: ticker.history(period=period, interval=interval)
            )
            
            if hist_data.empty:
                raise DataIngestionException(f"No data found for symbol: {symbol}")
            
            # Get company info
            try:
                info = await loop.run_in_executor(None, lambda: ticker.info)
            except Exception as e:
                logger.warning("Failed to get company info", symbol=symbol, error=str(e))
                info = {}
            
            # Convert to our standard format
            data = {
                "symbol": symbol.upper(),
                "provider": "yahoo_finance",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data_type": "stock_prices",
                "period": period,
                "interval": interval,
                "prices": [],
                "metadata": {
                    "company_name": info.get("longName", ""),
                    "sector": info.get("sector", ""),
                    "industry": info.get("industry", ""),
                    "market_cap": info.get("marketCap"),
                    "currency": info.get("currency", "USD"),
                }
            }
            
            # Convert price data
            for timestamp, row in hist_data.iterrows():
                price_data = {
                    "timestamp": timestamp.isoformat(),
                    "open": float(row["Open"]) if pd.notna(row["Open"]) else None,
                    "high": float(row["High"]) if pd.notna(row["High"]) else None,
                    "low": float(row["Low"]) if pd.notna(row["Low"]) else None,
                    "close": float(row["Close"]) if pd.notna(row["Close"]) else None,
                    "volume": int(row["Volume"]) if pd.notna(row["Volume"]) else None,
                }
                data["prices"].append(price_data)
            
            logger.info(
                "Successfully fetched Yahoo Finance data",
                symbol=symbol,
                records=len(data["prices"]),
            )
            
            return data
            
        except Exception as e:
            logger.error("Yahoo Finance API error", symbol=symbol, error=str(e))
            raise ExternalAPIException(
                f"Yahoo Finance API error for {symbol}: {str(e)}",
                api_name="yahoo_finance",
            )


class AlphaVantageProvider(BaseMarketDataProvider):
    """Alpha Vantage data provider."""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(api_key or settings.api_keys.alpha_vantage_api_key)
        if not self.api_key:
            raise DataIngestionException("Alpha Vantage API key is required")
        
        self.ts = TimeSeries(key=self.api_key, output_format='pandas')
        self.rate_limiter = RateLimiter(max_calls=5, time_window=60)  # 5 calls per minute
    
    @retry_async(max_attempts=3, delay=1.0)
    async def get_intraday_data(
        self,
        symbol: str,
        interval: str = "1min",
        outputsize: str = "compact",
    ) -> Dict[str, Any]:
        """Get intraday stock data from Alpha Vantage."""
        if not validate_symbol(symbol):
            raise DataIngestionException(f"Invalid symbol format: {symbol}")
        
        await self.rate_limiter.wait_for_slot()
        
        try:
            loop = asyncio.get_event_loop()
            
            # Run in thread pool since alpha_vantage is synchronous
            data, meta_data = await loop.run_in_executor(
                None,
                lambda: self.ts.get_intraday(
                    symbol=sanitize_symbol(symbol),
                    interval=interval,
                    outputsize=outputsize,
                )
            )
            
            if data.empty:
                raise DataIngestionException(f"No intraday data found for symbol: {symbol}")
            
            # Convert to our standard format
            result = {
                "symbol": symbol.upper(),
                "provider": "alpha_vantage",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data_type": "intraday_prices",
                "interval": interval,
                "prices": [],
                "metadata": dict(meta_data) if meta_data else {},
            }
            
            # Convert price data
            for timestamp, row in data.iterrows():
                price_data = {
                    "timestamp": timestamp.isoformat(),
                    "open": float(row["1. open"]),
                    "high": float(row["2. high"]),
                    "low": float(row["3. low"]),
                    "close": float(row["4. close"]),
                    "volume": int(row["5. volume"]),
                }
                result["prices"].append(price_data)
            
            logger.info(
                "Successfully fetched Alpha Vantage intraday data",
                symbol=symbol,
                records=len(result["prices"]),
            )
            
            return result
            
        except Exception as e:
            if "API call frequency" in str(e):
                raise RateLimitException(
                    f"Alpha Vantage rate limit exceeded for {symbol}",
                    api_name="alpha_vantage",
                    retry_after=60,
                )
            
            logger.error("Alpha Vantage API error", symbol=symbol, error=str(e))
            raise ExternalAPIException(
                f"Alpha Vantage API error for {symbol}: {str(e)}",
                api_name="alpha_vantage",
            )


class CryptoDataProvider(BaseMarketDataProvider):
    """Cryptocurrency data provider using CCXT."""
    
    def __init__(self, exchange_name: str = "binance"):
        super().__init__()
        self.exchange_name = exchange_name
        self.exchange = getattr(ccxt, exchange_name)({
            'apiKey': '',
            'secret': '',
            'timeout': 30000,
            'enableRateLimit': True,
        })
        self.rate_limiter = RateLimiter(max_calls=10, time_window=60)
    
    @retry_async(max_attempts=3, delay=1.0)
    async def get_crypto_data(
        self,
        symbol: str,
        timeframe: str = "1m",
        limit: int = 100,
    ) -> Dict[str, Any]:
        """Get cryptocurrency data."""
        await self.rate_limiter.wait_for_slot()
        
        try:
            loop = asyncio.get_event_loop()
            
            # Fetch OHLCV data
            ohlcv = await loop.run_in_executor(
                None,
                lambda: self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            )
            
            if not ohlcv:
                raise DataIngestionException(f"No crypto data found for symbol: {symbol}")
            
            # Get ticker info
            ticker = await loop.run_in_executor(
                None,
                lambda: self.exchange.fetch_ticker(symbol)
            )
            
            # Convert to our standard format
            result = {
                "symbol": symbol,
                "provider": f"ccxt_{self.exchange_name}",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data_type": "crypto_prices",
                "timeframe": timeframe,
                "prices": [],
                "metadata": {
                    "exchange": self.exchange_name,
                    "last_price": ticker.get("last"),
                    "bid": ticker.get("bid"),
                    "ask": ticker.get("ask"),
                    "volume": ticker.get("baseVolume"),
                    "quote_volume": ticker.get("quoteVolume"),
                }
            }
            
            # Convert OHLCV data
            for candle in ohlcv:
                timestamp_ms, open_price, high, low, close, volume = candle
                price_data = {
                    "timestamp": datetime.fromtimestamp(timestamp_ms / 1000, timezone.utc).isoformat(),
                    "open": float(open_price),
                    "high": float(high),
                    "low": float(low),
                    "close": float(close),
                    "volume": float(volume),
                }
                result["prices"].append(price_data)
            
            logger.info(
                "Successfully fetched crypto data",
                symbol=symbol,
                exchange=self.exchange_name,
                records=len(result["prices"]),
            )
            
            return result
            
        except Exception as e:
            logger.error("Crypto API error", symbol=symbol, exchange=self.exchange_name, error=str(e))
            raise ExternalAPIException(
                f"Crypto API error for {symbol} on {self.exchange_name}: {str(e)}",
                api_name=f"ccxt_{self.exchange_name}",
            )


class MarketDataIngester:
    """Main market data ingestion orchestrator."""
    
    def __init__(self):
        self.yahoo_provider = YahooFinanceProvider()
        self.alpha_vantage_provider = None
        self.crypto_provider = CryptoDataProvider()
        
        # Initialize Alpha Vantage if API key is available
        if settings.api_keys.alpha_vantage_api_key:
            self.alpha_vantage_provider = AlphaVantageProvider()
    
    async def close(self):
        """Close all providers."""
        await self.yahoo_provider.close()
        if self.alpha_vantage_provider:
            await self.alpha_vantage_provider.close()
        await self.crypto_provider.close()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def ingest_stock_data(
        self,
        symbols: List[str],
        provider: str = "yahoo",
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """Ingest stock data from specified provider."""
        results = []
        
        for symbol in symbols:
            try:
                if provider == "yahoo":
                    data = await self.yahoo_provider.get_stock_data(symbol, **kwargs)
                elif provider == "alpha_vantage" and self.alpha_vantage_provider:
                    data = await self.alpha_vantage_provider.get_intraday_data(symbol, **kwargs)
                else:
                    raise DataIngestionException(f"Unknown provider: {provider}")
                
                results.append(data)
                
            except Exception as e:
                logger.error(
                    "Failed to ingest stock data",
                    symbol=symbol,
                    provider=provider,
                    error=str(e),
                )
                # Continue with other symbols
                continue
        
        logger.info(
            "Stock data ingestion completed",
            provider=provider,
            requested_symbols=len(symbols),
            successful_ingestions=len(results),
        )
        
        return results
    
    async def ingest_crypto_data(
        self,
        symbols: List[str],
        exchange: str = "binance",
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """Ingest cryptocurrency data."""
        if exchange != self.crypto_provider.exchange_name:
            # Reinitialize with different exchange
            await self.crypto_provider.close()
            self.crypto_provider = CryptoDataProvider(exchange)
        
        results = []
        
        for symbol in symbols:
            try:
                data = await self.crypto_provider.get_crypto_data(symbol, **kwargs)
                results.append(data)
                
            except Exception as e:
                logger.error(
                    "Failed to ingest crypto data",
                    symbol=symbol,
                    exchange=exchange,
                    error=str(e),
                )
                continue
        
        logger.info(
            "Crypto data ingestion completed",
            exchange=exchange,
            requested_symbols=len(symbols),
            successful_ingestions=len(results),
        )
        
        return results
    
    async def ingest_all_data(
        self,
        stock_symbols: Optional[List[str]] = None,
        crypto_symbols: Optional[List[str]] = None,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Ingest data from all configured sources."""
        results = {
            "stocks": [],
            "crypto": [],
        }
        
        # Default symbols if none provided
        if stock_symbols is None:
            stock_symbols = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN"]
        
        if crypto_symbols is None:
            crypto_symbols = ["BTC/USDT", "ETH/USDT", "ADA/USDT", "DOT/USDT"]
        
        # Ingest data concurrently
        tasks = []
        
        if stock_symbols:
            tasks.append(self.ingest_stock_data(stock_symbols))
        
        if crypto_symbols:
            tasks.append(self.ingest_crypto_data(crypto_symbols))
        
        task_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        if stock_symbols:
            stock_result = task_results[0]
            if isinstance(stock_result, list):
                results["stocks"] = stock_result
            else:
                logger.error("Stock data ingestion failed", error=str(stock_result))
        
        if crypto_symbols:
            crypto_result = task_results[-1]
            if isinstance(crypto_result, list):
                results["crypto"] = crypto_result
            else:
                logger.error("Crypto data ingestion failed", error=str(crypto_result))
        
        return results