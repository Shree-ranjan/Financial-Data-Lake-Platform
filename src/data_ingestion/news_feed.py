"""News feed ingestion from financial news APIs."""

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
import structlog

from ..common.config import settings
from ..common.exceptions import DataIngestionException, ExternalAPIException, RateLimitException
from ..common.utils import RateLimiter, retry_async

logger = structlog.get_logger()


class NewsAPIProvider:
    """News API provider for financial news."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.api_keys.news_api_key
        if not self.api_key:
            raise DataIngestionException("News API key is required")
        
        self.base_url = "https://newsapi.org/v2"
        self.rate_limiter = RateLimiter(max_calls=100, time_window=3600)  # 100 calls per hour
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    @retry_async(max_attempts=3, delay=1.0)
    async def get_financial_news(
        self,
        query: str = "financial markets",
        language: str = "en",
        sort_by: str = "publishedAt",
        page_size: int = 50,
    ) -> Dict[str, Any]:
        """Get financial news from News API."""
        await self.rate_limiter.wait_for_slot()
        
        params = {
            "q": query,
            "language": language,
            "sortBy": sort_by,
            "pageSize": page_size,
            "apiKey": self.api_key,
        }
        
        try:
            response = await self.client.get(f"{self.base_url}/everything", params=params)
            
            if response.status_code == 429:
                raise RateLimitException(
                    "News API rate limit exceeded",
                    api_name="news_api",
                    retry_after=3600,
                )
            
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") != "ok":
                raise ExternalAPIException(
                    f"News API error: {data.get('message', 'Unknown error')}",
                    api_name="news_api",
                    response_data=data,
                )
            
            # Convert to our standard format
            result = {
                "provider": "news_api",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data_type": "financial_news",
                "query": query,
                "total_results": data.get("totalResults", 0),
                "articles": [],
            }
            
            for article in data.get("articles", []):
                article_data = {
                    "title": article.get("title", ""),
                    "description": article.get("description", ""),
                    "content": article.get("content", ""),
                    "url": article.get("url", ""),
                    "source": {
                        "id": article.get("source", {}).get("id"),
                        "name": article.get("source", {}).get("name"),
                    },
                    "author": article.get("author"),
                    "published_at": article.get("publishedAt"),
                    "url_to_image": article.get("urlToImage"),
                }
                result["articles"].append(article_data)
            
            logger.info(
                "Successfully fetched financial news",
                query=query,
                articles_count=len(result["articles"]),
            )
            
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error("News API HTTP error", status_code=e.response.status_code, error=str(e))
            raise ExternalAPIException(
                f"News API HTTP error: {e.response.status_code}",
                api_name="news_api",
                status_code=e.response.status_code,
            )
        except Exception as e:
            logger.error("News API error", error=str(e))
            raise ExternalAPIException(
                f"News API error: {str(e)}",
                api_name="news_api",
            )
    
    @retry_async(max_attempts=3, delay=1.0)
    async def get_top_headlines(
        self,
        category: str = "business",
        country: str = "us",
        page_size: int = 50,
    ) -> Dict[str, Any]:
        """Get top financial headlines."""
        await self.rate_limiter.wait_for_slot()
        
        params = {
            "category": category,
            "country": country,
            "pageSize": page_size,
            "apiKey": self.api_key,
        }
        
        try:
            response = await self.client.get(f"{self.base_url}/top-headlines", params=params)
            
            if response.status_code == 429:
                raise RateLimitException(
                    "News API rate limit exceeded",
                    api_name="news_api",
                    retry_after=3600,
                )
            
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") != "ok":
                raise ExternalAPIException(
                    f"News API error: {data.get('message', 'Unknown error')}",
                    api_name="news_api",
                    response_data=data,
                )
            
            # Convert to our standard format
            result = {
                "provider": "news_api",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data_type": "top_headlines",
                "category": category,
                "country": country,
                "total_results": data.get("totalResults", 0),
                "articles": [],
            }
            
            for article in data.get("articles", []):
                article_data = {
                    "title": article.get("title", ""),
                    "description": article.get("description", ""),
                    "content": article.get("content", ""),
                    "url": article.get("url", ""),
                    "source": {
                        "id": article.get("source", {}).get("id"),
                        "name": article.get("source", {}).get("name"),
                    },
                    "author": article.get("author"),
                    "published_at": article.get("publishedAt"),
                    "url_to_image": article.get("urlToImage"),
                }
                result["articles"].append(article_data)
            
            logger.info(
                "Successfully fetched top headlines",
                category=category,
                country=country,
                articles_count=len(result["articles"]),
            )
            
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error("News API HTTP error", status_code=e.response.status_code, error=str(e))
            raise ExternalAPIException(
                f"News API HTTP error: {e.response.status_code}",
                api_name="news_api",
                status_code=e.response.status_code,
            )
        except Exception as e:
            logger.error("News API error", error=str(e))
            raise ExternalAPIException(
                f"News API error: {str(e)}",
                api_name="news_api",
            )


class FinancialNewsIngester:
    """Financial news ingestion orchestrator."""
    
    def __init__(self):
        self.news_provider = None
        if settings.api_keys.news_api_key:
            self.news_provider = NewsAPIProvider()
    
    async def close(self):
        """Close all providers."""
        if self.news_provider:
            await self.news_provider.close()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def ingest_financial_news(
        self,
        queries: Optional[List[str]] = None,
        include_headlines: bool = True,
    ) -> List[Dict[str, Any]]:
        """Ingest financial news from various sources."""
        if not self.news_provider:
            logger.warning("No news API provider configured")
            return []
        
        if queries is None:
            queries = [
                "stock market",
                "cryptocurrency",
                "federal reserve",
                "inflation",
                "GDP",
                "unemployment",
                "earnings report",
                "merger acquisition",
            ]
        
        results = []
        
        # Fetch news for each query
        for query in queries:
            try:
                news_data = await self.news_provider.get_financial_news(query=query)
                results.append(news_data)
                
                # Add small delay between requests
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(
                    "Failed to ingest news",
                    query=query,
                    error=str(e),
                )
                continue
        
        # Fetch top headlines if requested
        if include_headlines:
            try:
                headlines = await self.news_provider.get_top_headlines()
                results.append(headlines)
            except Exception as e:
                logger.error("Failed to ingest top headlines", error=str(e))
        
        logger.info(
            "News ingestion completed",
            queries=len(queries),
            successful_ingestions=len(results),
        )
        
        return results
    
    async def ingest_symbol_specific_news(
        self,
        symbols: List[str],
    ) -> List[Dict[str, Any]]:
        """Ingest news specific to stock symbols."""
        if not self.news_provider:
            logger.warning("No news API provider configured")
            return []
        
        results = []
        
        for symbol in symbols:
            try:
                # Create symbol-specific query
                query = f"{symbol} stock earnings financial"
                news_data = await self.news_provider.get_financial_news(query=query)
                
                # Add symbol metadata
                news_data["target_symbol"] = symbol
                news_data["query_type"] = "symbol_specific"
                
                results.append(news_data)
                
                # Add delay between requests
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(
                    "Failed to ingest symbol-specific news",
                    symbol=symbol,
                    error=str(e),
                )
                continue
        
        logger.info(
            "Symbol-specific news ingestion completed",
            symbols=len(symbols),
            successful_ingestions=len(results),
        )
        
        return results