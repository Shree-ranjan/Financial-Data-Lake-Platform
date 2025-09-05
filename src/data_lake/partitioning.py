"""Data partitioning strategies for the data lake."""

import re
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import polars as pl
import structlog

from ..common.exceptions import StorageException
from ..common.utils import sanitize_symbol

logger = structlog.get_logger()


class PartitionStrategy(ABC):
    """Abstract base class for partitioning strategies."""
    
    @abstractmethod
    def generate_partition_path(
        self,
        data: Union[Dict[str, Any], pl.DataFrame],
        base_path: str = "",
    ) -> str:
        """Generate partition path for the given data."""
        pass
    
    @abstractmethod
    def extract_partition_info(self, path: str) -> Dict[str, Any]:
        """Extract partition information from a path."""
        pass


class DatePartitionStrategy(PartitionStrategy):
    """Partition data by date (year/month/day)."""
    
    def __init__(self, date_column: str = "timestamp"):
        self.date_column = date_column
    
    def generate_partition_path(
        self,
        data: Union[Dict[str, Any], pl.DataFrame],
        base_path: str = "",
    ) -> str:
        """Generate date-based partition path."""
        try:
            # Extract date from data
            if isinstance(data, dict):
                timestamp_str = data.get(self.date_column) or data.get("timestamp")
                if not timestamp_str:
                    timestamp_str = datetime.now(timezone.utc).isoformat()
                
                if isinstance(timestamp_str, str):
                    timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
                else:
                    timestamp = timestamp_str
            
            elif isinstance(data, pl.DataFrame):
                if self.date_column in data.columns:
                    # Get the first timestamp (assuming all rows have same date)
                    timestamp_val = data[self.date_column].first()
                    if isinstance(timestamp_val, str):
                        timestamp = datetime.fromisoformat(timestamp_val.replace("Z", "+00:00"))
                    else:
                        timestamp = timestamp_val
                else:
                    timestamp = datetime.now(timezone.utc)
            
            else:
                timestamp = datetime.now(timezone.utc)
            
            # Ensure timezone info
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            
            # Generate partition path: year=YYYY/month=MM/day=DD
            year = timestamp.year
            month = timestamp.month
            day = timestamp.day
            
            partition_path = f"year={year}/month={month:02d}/day={day:02d}"
            
            if base_path:
                return f"{base_path}/{partition_path}"
            return partition_path
            
        except Exception as e:
            logger.error("Failed to generate date partition path", error=str(e))
            # Fallback to current date
            now = datetime.now(timezone.utc)
            partition_path = f"year={now.year}/month={now.month:02d}/day={now.day:02d}"
            if base_path:
                return f"{base_path}/{partition_path}"
            return partition_path
    
    def extract_partition_info(self, path: str) -> Dict[str, Any]:
        """Extract date partition information from path."""
        pattern = r"year=(\d{4})/month=(\d{2})/day=(\d{2})"
        match = re.search(pattern, path)
        
        if match:
            year, month, day = match.groups()
            return {
                "year": int(year),
                "month": int(month),
                "day": int(day),
                "date": f"{year}-{month}-{day}",
            }
        
        return {}


class SymbolPartitionStrategy(PartitionStrategy):
    """Partition data by financial symbol."""
    
    def __init__(self, symbol_column: str = "symbol"):
        self.symbol_column = symbol_column
    
    def generate_partition_path(
        self,
        data: Union[Dict[str, Any], pl.DataFrame],
        base_path: str = "",
    ) -> str:
        """Generate symbol-based partition path."""
        try:
            # Extract symbol from data
            if isinstance(data, dict):
                symbol = data.get(self.symbol_column) or data.get("symbol", "UNKNOWN")
            elif isinstance(data, pl.DataFrame):
                if self.symbol_column in data.columns:
                    symbol = data[self.symbol_column].first()
                else:
                    symbol = "UNKNOWN"
            else:
                symbol = "UNKNOWN"
            
            # Sanitize symbol for filesystem
            clean_symbol = sanitize_symbol(str(symbol))
            partition_path = f"symbol={clean_symbol}"
            
            if base_path:
                return f"{base_path}/{partition_path}"
            return partition_path
            
        except Exception as e:
            logger.error("Failed to generate symbol partition path", error=str(e))
            partition_path = "symbol=UNKNOWN"
            if base_path:
                return f"{base_path}/{partition_path}"
            return partition_path
    
    def extract_partition_info(self, path: str) -> Dict[str, Any]:
        """Extract symbol partition information from path."""
        pattern = r"symbol=([^/]+)"
        match = re.search(pattern, path)
        
        if match:
            symbol = match.group(1)
            return {"symbol": symbol}
        
        return {}


class DataTypePartitionStrategy(PartitionStrategy):
    """Partition data by data type."""
    
    def __init__(self, data_type_column: str = "data_type"):
        self.data_type_column = data_type_column
    
    def generate_partition_path(
        self,
        data: Union[Dict[str, Any], pl.DataFrame],
        base_path: str = "",
    ) -> str:
        """Generate data type partition path."""
        try:
            # Extract data type from data
            if isinstance(data, dict):
                data_type = data.get(self.data_type_column) or data.get("data_type", "unknown")
            elif isinstance(data, pl.DataFrame):
                if self.data_type_column in data.columns:
                    data_type = data[self.data_type_column].first()
                else:
                    data_type = "unknown"
            else:
                data_type = "unknown"
            
            # Clean data type for filesystem
            clean_data_type = str(data_type).lower().replace(" ", "_")
            partition_path = f"data_type={clean_data_type}"
            
            if base_path:
                return f"{base_path}/{partition_path}"
            return partition_path
            
        except Exception as e:
            logger.error("Failed to generate data type partition path", error=str(e))
            partition_path = "data_type=unknown"
            if base_path:
                return f"{base_path}/{partition_path}"
            return partition_path
    
    def extract_partition_info(self, path: str) -> Dict[str, Any]:
        """Extract data type partition information from path."""
        pattern = r"data_type=([^/]+)"
        match = re.search(pattern, path)
        
        if match:
            data_type = match.group(1)
            return {"data_type": data_type}
        
        return {}


class CompositePartitionStrategy(PartitionStrategy):
    """Composite partitioning using multiple strategies."""
    
    def __init__(self, strategies: List[PartitionStrategy]):
        if not strategies:
            raise ValueError("At least one partition strategy is required")
        self.strategies = strategies
    
    def generate_partition_path(
        self,
        data: Union[Dict[str, Any], pl.DataFrame],
        base_path: str = "",
    ) -> str:
        """Generate composite partition path."""
        path_components = []
        
        for strategy in self.strategies:
            partition_part = strategy.generate_partition_path(data, "")
            if partition_part:
                path_components.append(partition_part)
        
        partition_path = "/".join(path_components)
        
        if base_path:
            return f"{base_path}/{partition_path}"
        return partition_path
    
    def extract_partition_info(self, path: str) -> Dict[str, Any]:
        """Extract composite partition information from path."""
        partition_info = {}
        
        for strategy in self.strategies:
            strategy_info = strategy.extract_partition_info(path)
            partition_info.update(strategy_info)
        
        return partition_info


class PartitionManager:
    """Partition management for the data lake."""
    
    def __init__(self):
        self.strategies = {
            "date": DatePartitionStrategy(),
            "symbol": SymbolPartitionStrategy(),
            "data_type": DataTypePartitionStrategy(),
        }
        
        # Default composite strategy: data_type/symbol/date
        self.default_strategy = CompositePartitionStrategy([
            self.strategies["data_type"],
            self.strategies["symbol"],
            self.strategies["date"],
        ])
    
    def register_strategy(self, name: str, strategy: PartitionStrategy):
        """Register a new partition strategy."""
        self.strategies[name] = strategy
        logger.info("Partition strategy registered", name=name)
    
    def get_strategy(self, name: str) -> PartitionStrategy:
        """Get partition strategy by name."""
        if name not in self.strategies:
            raise StorageException(f"Partition strategy '{name}' not found")
        return self.strategies[name]
    
    def generate_path(
        self,
        data: Union[Dict[str, Any], pl.DataFrame],
        strategy: str = "default",
        base_path: str = "",
        filename: Optional[str] = None,
    ) -> str:
        """Generate complete storage path with partitioning."""
        try:
            # Get partition strategy
            if strategy == "default":
                partition_strategy = self.default_strategy
            else:
                partition_strategy = self.get_strategy(strategy)
            
            # Generate partition path
            partition_path = partition_strategy.generate_partition_path(data, base_path)
            
            # Add filename if provided
            if filename:
                return f"{partition_path}/{filename}"
            
            # Generate filename based on data
            filename = self._generate_filename(data)
            return f"{partition_path}/{filename}"
            
        except Exception as e:
            logger.error("Failed to generate partitioned path", error=str(e))
            # Fallback to simple timestamp-based path
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            if base_path:
                return f"{base_path}/unknown/{timestamp}.parquet"
            return f"unknown/{timestamp}.parquet"
    
    def _generate_filename(self, data: Union[Dict[str, Any], pl.DataFrame]) -> str:
        """Generate filename based on data characteristics."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        
        try:
            if isinstance(data, dict):
                symbol = data.get("symbol", "unknown")
                provider = data.get("provider", "unknown")
                data_type = data.get("data_type", "unknown")
            elif isinstance(data, pl.DataFrame):
                symbol = data.get_column("symbol").first() if "symbol" in data.columns else "unknown"
                provider = data.get_column("provider").first() if "provider" in data.columns else "unknown"
                data_type = data.get_column("data_type").first() if "data_type" in data.columns else "unknown"
            else:
                symbol = provider = data_type = "unknown"
            
            # Sanitize components
            symbol = sanitize_symbol(str(symbol))
            provider = str(provider).replace(" ", "_").lower()
            data_type = str(data_type).replace(" ", "_").lower()
            
            filename = f"{symbol}_{provider}_{data_type}_{timestamp}.parquet"
            return filename
            
        except Exception as e:
            logger.warning("Failed to generate specific filename", error=str(e))
            return f"data_{timestamp}.parquet"
    
    def extract_partition_info(
        self,
        path: str,
        strategy: str = "default",
    ) -> Dict[str, Any]:
        """Extract partition information from path."""
        try:
            if strategy == "default":
                partition_strategy = self.default_strategy
            else:
                partition_strategy = self.get_strategy(strategy)
            
            return partition_strategy.extract_partition_info(path)
            
        except Exception as e:
            logger.error("Failed to extract partition info", path=path, error=str(e))
            return {}
    
    def list_partitions(
        self,
        storage_backend,
        base_path: str = "",
        strategy: str = "default",
    ) -> List[Dict[str, Any]]:
        """List all partitions and their metadata."""
        try:
            # This would be implemented to scan storage and return partition info
            # For now, return empty list as placeholder
            return []
            
        except Exception as e:
            logger.error("Failed to list partitions", error=str(e))
            return []