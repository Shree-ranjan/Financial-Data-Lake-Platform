"""Custom exceptions for the financial data lake platform."""

from typing import Any, Dict, Optional


class FinancialDataLakeException(Exception):
    """Base exception for financial data lake platform."""
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class DataIngestionException(FinancialDataLakeException):
    """Exception raised during data ingestion."""
    pass


class DataValidationException(FinancialDataLakeException):
    """Exception raised during data validation."""
    pass


class DataProcessingException(FinancialDataLakeException):
    """Exception raised during data processing."""
    pass


class StorageException(FinancialDataLakeException):
    """Exception raised during storage operations."""
    pass


class APIException(FinancialDataLakeException):
    """Exception raised in API operations."""
    pass


class ConfigurationException(FinancialDataLakeException):
    """Exception raised for configuration issues."""
    pass


class ExternalAPIException(FinancialDataLakeException):
    """Exception raised when external API calls fail."""
    
    def __init__(
        self,
        message: str,
        api_name: str,
        status_code: Optional[int] = None,
        response_data: Optional[Dict[str, Any]] = None,
        **kwargs,
    ):
        self.api_name = api_name
        self.status_code = status_code
        self.response_data = response_data or {}
        
        details = kwargs.get("details", {})
        details.update({
            "api_name": api_name,
            "status_code": status_code,
            "response_data": response_data,
        })
        
        super().__init__(message, details=details, **kwargs)


class RateLimitException(ExternalAPIException):
    """Exception raised when rate limits are exceeded."""
    
    def __init__(
        self,
        message: str,
        api_name: str,
        retry_after: Optional[int] = None,
        **kwargs,
    ):
        self.retry_after = retry_after
        details = kwargs.get("details", {})
        details["retry_after"] = retry_after
        super().__init__(message, api_name, details=details, **kwargs)


class DataQualityException(FinancialDataLakeException):
    """Exception raised when data quality checks fail."""
    
    def __init__(
        self,
        message: str,
        failed_checks: Optional[list] = None,
        data_summary: Optional[Dict[str, Any]] = None,
        **kwargs,
    ):
        self.failed_checks = failed_checks or []
        self.data_summary = data_summary or {}
        
        details = kwargs.get("details", {})
        details.update({
            "failed_checks": self.failed_checks,
            "data_summary": self.data_summary,
        })
        
        super().__init__(message, details=details, **kwargs)