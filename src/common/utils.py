"""Utility functions and helpers."""

import asyncio
import hashlib
import json
import time
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, TypeVar, Union

import structlog

logger = structlog.get_logger()

T = TypeVar("T")


def generate_correlation_id() -> str:
    """Generate a unique correlation ID for request tracing."""
    timestamp = str(int(time.time() * 1000000))
    return hashlib.md5(timestamp.encode()).hexdigest()[:12]


def serialize_datetime(dt: datetime) -> str:
    """Serialize datetime to ISO format string."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def deserialize_datetime(dt_str: str) -> datetime:
    """Deserialize ISO format string to datetime."""
    return datetime.fromisoformat(dt_str)


def safe_json_serialize(obj: Any) -> str:
    """Safely serialize object to JSON with datetime handling."""
    def default_serializer(o):
        if isinstance(o, datetime):
            return serialize_datetime(o)
        raise TypeError(f"Object of type {type(o)} is not JSON serializable")
    
    return json.dumps(obj, default=default_serializer, ensure_ascii=False)


def safe_json_deserialize(json_str: str) -> Any:
    """Safely deserialize JSON string."""
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.error("Failed to deserialize JSON", error=str(e), json_str=json_str[:100])
        raise


def retry_async(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,),
) -> Callable:
    """Async retry decorator with exponential backoff."""
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        logger.warning(
                            "Retry attempt failed",
                            function=func.__name__,
                            attempt=attempt + 1,
                            max_attempts=max_attempts,
                            error=str(e),
                            delay=current_delay,
                        )
                        await asyncio.sleep(current_delay)
                        current_delay *= backoff_factor
                    else:
                        logger.error(
                            "All retry attempts failed",
                            function=func.__name__,
                            max_attempts=max_attempts,
                            error=str(e),
                        )
            
            raise last_exception
        return wrapper
    return decorator


def batch_list(items: List[T], batch_size: int) -> List[List[T]]:
    """Split a list into batches of specified size."""
    if batch_size <= 0:
        raise ValueError("Batch size must be positive")
    
    return [items[i:i + batch_size] for i in range(0, len(items), batch_size)]


def flatten_dict(
    d: Dict[str, Any],
    parent_key: str = "",
    sep: str = ".",
) -> Dict[str, Any]:
    """Flatten a nested dictionary."""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def calculate_hash(data: Union[str, bytes, Dict[str, Any]]) -> str:
    """Calculate SHA-256 hash of data."""
    if isinstance(data, dict):
        data = safe_json_serialize(data)
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(data).hexdigest()


class RateLimiter:
    """Simple rate limiter implementation."""
    
    def __init__(self, max_calls: int, time_window: float):
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = []
    
    async def acquire(self) -> bool:
        """Acquire permission to make a call."""
        now = time.time()
        
        # Remove old calls outside the time window
        self.calls = [call_time for call_time in self.calls if now - call_time < self.time_window]
        
        if len(self.calls) < self.max_calls:
            self.calls.append(now)
            return True
        
        return False
    
    async def wait_for_slot(self) -> None:
        """Wait until a slot becomes available."""
        while not await self.acquire():
            await asyncio.sleep(0.1)


class CircuitBreaker:
    """Circuit breaker implementation for external service calls."""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: float = 60.0,
        expected_exception: type = Exception,
    ):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.expected_exception = expected_exception
        self.failure_count = 0
        self.last_failure_time = 0
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection."""
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise e
    
    def _on_success(self):
        """Handle successful call."""
        self.failure_count = 0
        self.state = "CLOSED"
    
    def _on_failure(self):
        """Handle failed call."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"


def format_currency(amount: float, currency: str = "USD") -> str:
    """Format currency amount for display."""
    if currency == "USD":
        return f"${amount:,.2f}"
    else:
        return f"{amount:,.2f} {currency}"


def format_percentage(value: float, decimal_places: int = 2) -> str:
    """Format percentage value for display."""
    return f"{value:.{decimal_places}f}%"


def sanitize_symbol(symbol: str) -> str:
    """Sanitize stock symbol for safe usage."""
    return symbol.upper().strip().replace(".", "-")


def validate_symbol(symbol: str) -> bool:
    """Validate stock symbol format."""
    sanitized = sanitize_symbol(symbol)
    return (
        len(sanitized) >= 1 and
        len(sanitized) <= 10 and
        sanitized.replace("-", "").isalnum()
    )