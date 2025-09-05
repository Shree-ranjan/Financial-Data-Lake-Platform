"""Unit tests for the data lake storage components."""

import pytest
import tempfile
from pathlib import Path
import polars as pl
from datetime import datetime, timezone

from src.data_lake.storage import LocalStorageBackend, StorageManager
from src.data_lake.partitioning import DatePartitionStrategy, SymbolPartitionStrategy, PartitionManager


class TestLocalStorageBackend:
    """Test the local storage backend."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir
    
    @pytest.fixture
    def storage_backend(self, temp_dir):
        """Create a local storage backend for testing."""
        return LocalStorageBackend(temp_dir)
    
    @pytest.mark.asyncio
    async def test_write_read_dict_data(self, storage_backend):
        """Test writing and reading dictionary data."""
        test_data = {
            "symbol": "AAPL",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "prices": [
                {"timestamp": "2024-01-01T10:00:00Z", "open": 100.0, "close": 105.0},
                {"timestamp": "2024-01-01T11:00:00Z", "open": 105.0, "close": 107.0},
            ],
            "metadata": {"provider": "test_provider"}
        }
        
        # Write data
        success = await storage_backend.write_data("test/data.parquet", test_data)
        assert success
        
        # Check file exists
        exists = await storage_backend.file_exists("test/data.parquet")
        assert exists
        
        # Read data back
        df = await storage_backend.read_data("test/data.parquet")
        assert len(df) == 2
        assert "timestamp" in df.columns
        assert "open" in df.columns
        assert "close" in df.columns
    
    @pytest.mark.asyncio
    async def test_write_read_dataframe(self, storage_backend):
        """Test writing and reading DataFrame data."""
        test_df = pl.DataFrame({
            "timestamp": ["2024-01-01T10:00:00Z", "2024-01-01T11:00:00Z"],
            "symbol": ["AAPL", "AAPL"],
            "open": [100.0, 105.0],
            "close": [105.0, 107.0],
        })
        
        # Write DataFrame
        success = await storage_backend.write_data("test/df_data.parquet", test_df)
        assert success
        
        # Read DataFrame back
        df = await storage_backend.read_data("test/df_data.parquet")
        assert len(df) == 2
        assert df["symbol"].unique().to_list() == ["AAPL"]
    
    @pytest.mark.asyncio
    async def test_list_files(self, storage_backend):
        """Test listing files."""
        # Write some test files
        test_data = {"test": "data"}
        await storage_backend.write_data("folder1/file1.json", test_data, format="json")
        await storage_backend.write_data("folder1/file2.json", test_data, format="json")
        await storage_backend.write_data("folder2/file3.json", test_data, format="json")
        
        # List all files
        all_files = await storage_backend.list_files("")
        assert len(all_files) >= 3
        
        # List files in specific folder
        folder1_files = await storage_backend.list_files("folder1")
        assert len(folder1_files) == 2


class TestPartitioningStrategies:
    """Test partitioning strategies."""
    
    def test_date_partition_strategy(self):
        """Test date-based partitioning."""
        strategy = DatePartitionStrategy()
        
        test_data = {
            "timestamp": "2024-03-15T14:30:00Z",
            "symbol": "AAPL"
        }
        
        path = strategy.generate_partition_path(test_data)
        assert "year=2024" in path
        assert "month=03" in path
        assert "day=15" in path
        
        # Test extracting partition info
        partition_info = strategy.extract_partition_info(path)
        assert partition_info["year"] == 2024
        assert partition_info["month"] == 3
        assert partition_info["day"] == 15
    
    def test_symbol_partition_strategy(self):
        """Test symbol-based partitioning."""
        strategy = SymbolPartitionStrategy()
        
        test_data = {"symbol": "AAPL"}
        path = strategy.generate_partition_path(test_data)
        assert "symbol=AAPL" in path
        
        # Test with DataFrame
        test_df = pl.DataFrame({"symbol": ["GOOGL"], "price": [100.0]})
        path = strategy.generate_partition_path(test_df)
        assert "symbol=GOOGL" in path


class TestPartitionManager:
    """Test the partition manager."""
    
    @pytest.fixture
    def partition_manager(self):
        """Create a partition manager for testing."""
        return PartitionManager()
    
    def test_generate_default_path(self, partition_manager):
        """Test generating paths with default strategy."""
        test_data = {
            "symbol": "TSLA",
            "data_type": "stock_prices",
            "timestamp": "2024-03-15T14:30:00Z",
            "provider": "yahoo_finance"
        }
        
        path = partition_manager.generate_path(test_data)
        
        # Should contain all partition components
        assert "data_type=stock_prices" in path
        assert "symbol=TSLA" in path
        assert "year=2024" in path
        assert "month=03" in path
        assert "day=15" in path
        assert path.endswith(".parquet")
    
    def test_extract_composite_partition_info(self, partition_manager):
        """Test extracting partition information from composite paths."""
        test_path = "data_type=crypto_prices/symbol=BTC-USDT/year=2024/month=03/day=15/file.parquet"
        
        partition_info = partition_manager.extract_partition_info(test_path)
        
        assert partition_info["data_type"] == "crypto_prices"
        assert partition_info["symbol"] == "BTC-USDT"
        assert partition_info["year"] == 2024
        assert partition_info["month"] == 3
        assert partition_info["day"] == 15


@pytest.mark.asyncio
async def test_storage_manager():
    """Test the storage manager."""
    manager = StorageManager()
    
    # Should have at least local backend
    local_backend = manager.get_backend("local")
    assert local_backend is not None
    
    # Test invalid backend
    with pytest.raises(Exception):
        manager.get_backend("invalid_backend")


if __name__ == "__main__":
    pytest.main([__file__])