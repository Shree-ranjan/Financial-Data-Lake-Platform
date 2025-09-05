"""Storage abstraction layer for the data lake."""

import asyncio
import os
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import boto3
import polars as pl
import structlog
from botocore.exceptions import ClientError, NoCredentialsError

from ..common.config import settings
from ..common.exceptions import StorageException
from ..common.utils import calculate_hash, safe_json_serialize

logger = structlog.get_logger()


class StorageBackend(ABC):
    """Abstract base class for storage backends."""
    
    @abstractmethod
    async def write_data(
        self,
        path: str,
        data: Union[Dict[str, Any], pl.DataFrame],
        format: str = "parquet",
        **kwargs,
    ) -> bool:
        """Write data to storage."""
        pass
    
    @abstractmethod
    async def read_data(
        self,
        path: str,
        format: str = "parquet",
        **kwargs,
    ) -> Union[Dict[str, Any], pl.DataFrame]:
        """Read data from storage."""
        pass
    
    @abstractmethod
    async def list_files(self, prefix: str) -> List[str]:
        """List files with given prefix."""
        pass
    
    @abstractmethod
    async def delete_file(self, path: str) -> bool:
        """Delete a file."""
        pass
    
    @abstractmethod
    async def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        pass


class LocalStorageBackend(StorageBackend):
    """Local filesystem storage backend."""
    
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    async def write_data(
        self,
        path: str,
        data: Union[Dict[str, Any], pl.DataFrame],
        format: str = "parquet",
        **kwargs,
    ) -> bool:
        """Write data to local filesystem."""
        try:
            full_path = self.base_path / path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            if isinstance(data, dict):
                if format == "json":
                    # Write JSON data
                    with open(full_path.with_suffix(".json"), "w") as f:
                        f.write(safe_json_serialize(data))
                else:
                    # Convert dict to DataFrame for other formats
                    if "prices" in data and isinstance(data["prices"], list):
                        # Handle market data format
                        df = pl.DataFrame(data["prices"])
                        # Add metadata as columns
                        for key, value in data.get("metadata", {}).items():
                            if value is not None:
                                df = df.with_columns(pl.lit(value).alias(f"meta_{key}"))
                        df = df.with_columns(pl.lit(data.get("symbol", "")).alias("symbol"))
                        df = df.with_columns(pl.lit(data.get("provider", "")).alias("provider"))
                    else:
                        df = pl.DataFrame([data])
                    
                    await self._write_dataframe(full_path, df, format, **kwargs)
            
            elif isinstance(data, pl.DataFrame):
                await self._write_dataframe(full_path, data, format, **kwargs)
            
            else:
                raise StorageException(f"Unsupported data type: {type(data)}")
            
            logger.debug("Data written to local storage", path=str(full_path))
            return True
            
        except Exception as e:
            logger.error("Failed to write data to local storage", path=path, error=str(e))
            raise StorageException(f"Failed to write data: {str(e)}")
    
    async def _write_dataframe(
        self,
        full_path: Path,
        df: pl.DataFrame,
        format: str,
        **kwargs,
    ):
        """Write DataFrame to file."""
        loop = asyncio.get_event_loop()
        
        if format == "parquet":
            await loop.run_in_executor(
                None,
                lambda: df.write_parquet(str(full_path.with_suffix(".parquet")), **kwargs)
            )
        elif format == "csv":
            await loop.run_in_executor(
                None,
                lambda: df.write_csv(str(full_path.with_suffix(".csv")), **kwargs)
            )
        elif format == "json":
            await loop.run_in_executor(
                None,
                lambda: df.write_json(str(full_path.with_suffix(".json")), **kwargs)
            )
        else:
            raise StorageException(f"Unsupported format: {format}")
    
    async def read_data(
        self,
        path: str,
        format: str = "parquet",
        **kwargs,
    ) -> pl.DataFrame:
        """Read data from local filesystem."""
        try:
            full_path = self.base_path / path
            
            if not full_path.exists():
                raise StorageException(f"File not found: {path}")
            
            loop = asyncio.get_event_loop()
            
            if format == "parquet":
                df = await loop.run_in_executor(
                    None,
                    lambda: pl.read_parquet(str(full_path), **kwargs)
                )
            elif format == "csv":
                df = await loop.run_in_executor(
                    None,
                    lambda: pl.read_csv(str(full_path), **kwargs)
                )
            elif format == "json":
                df = await loop.run_in_executor(
                    None,
                    lambda: pl.read_json(str(full_path), **kwargs)
                )
            else:
                raise StorageException(f"Unsupported format: {format}")
            
            logger.debug("Data read from local storage", path=str(full_path))
            return df
            
        except Exception as e:
            logger.error("Failed to read data from local storage", path=path, error=str(e))
            raise StorageException(f"Failed to read data: {str(e)}")
    
    async def list_files(self, prefix: str) -> List[str]:
        """List files with given prefix."""
        try:
            prefix_path = self.base_path / prefix
            files = []
            
            if prefix_path.is_dir():
                for file_path in prefix_path.rglob("*"):
                    if file_path.is_file():
                        relative_path = file_path.relative_to(self.base_path)
                        files.append(str(relative_path))
            
            return files
            
        except Exception as e:
            logger.error("Failed to list files", prefix=prefix, error=str(e))
            raise StorageException(f"Failed to list files: {str(e)}")
    
    async def delete_file(self, path: str) -> bool:
        """Delete a file."""
        try:
            full_path = self.base_path / path
            if full_path.exists():
                full_path.unlink()
                logger.debug("File deleted", path=str(full_path))
                return True
            return False
            
        except Exception as e:
            logger.error("Failed to delete file", path=path, error=str(e))
            raise StorageException(f"Failed to delete file: {str(e)}")
    
    async def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        full_path = self.base_path / path
        return full_path.exists()


class S3StorageBackend(StorageBackend):
    """AWS S3 storage backend."""
    
    def __init__(
        self,
        bucket_name: str,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        region_name: str = "us-east-1",
    ):
        self.bucket_name = bucket_name
        self.region_name = region_name
        
        try:
            self.s3_client = boto3.client(
                "s3",
                aws_access_key_id=aws_access_key_id,
                aws_secret_access_key=aws_secret_access_key,
                region_name=region_name,
            )
            
            # Check if bucket exists
            self._ensure_bucket_exists()
            
        except NoCredentialsError:
            raise StorageException("AWS credentials not found")
        except Exception as e:
            raise StorageException(f"Failed to initialize S3 client: {str(e)}")
    
    def _ensure_bucket_exists(self):
        """Ensure the S3 bucket exists."""
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            if error_code == "404":
                # Bucket doesn't exist, create it
                try:
                    if self.region_name == "us-east-1":
                        self.s3_client.create_bucket(Bucket=self.bucket_name)
                    else:
                        self.s3_client.create_bucket(
                            Bucket=self.bucket_name,
                            CreateBucketConfiguration={"LocationConstraint": self.region_name}
                        )
                    logger.info("S3 bucket created", bucket=self.bucket_name)
                except Exception as create_error:
                    raise StorageException(f"Failed to create S3 bucket: {str(create_error)}")
            else:
                raise StorageException(f"Failed to access S3 bucket: {str(e)}")
    
    async def write_data(
        self,
        path: str,
        data: Union[Dict[str, Any], pl.DataFrame],
        format: str = "parquet",
        **kwargs,
    ) -> bool:
        """Write data to S3."""
        try:
            # Convert data to bytes
            if isinstance(data, dict):
                if format == "json":
                    content = safe_json_serialize(data).encode("utf-8")
                    content_type = "application/json"
                else:
                    # Convert to DataFrame first
                    if "prices" in data and isinstance(data["prices"], list):
                        df = pl.DataFrame(data["prices"])
                        for key, value in data.get("metadata", {}).items():
                            if value is not None:
                                df = df.with_columns(pl.lit(value).alias(f"meta_{key}"))
                        df = df.with_columns(pl.lit(data.get("symbol", "")).alias("symbol"))
                        df = df.with_columns(pl.lit(data.get("provider", "")).alias("provider"))
                    else:
                        df = pl.DataFrame([data])
                    
                    content, content_type = await self._dataframe_to_bytes(df, format, **kwargs)
            
            elif isinstance(data, pl.DataFrame):
                content, content_type = await self._dataframe_to_bytes(data, format, **kwargs)
            
            else:
                raise StorageException(f"Unsupported data type: {type(data)}")
            
            # Add file extension if not present
            if not any(path.endswith(ext) for ext in [".parquet", ".csv", ".json"]):
                path = f"{path}.{format}"
            
            # Upload to S3
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.s3_client.put_object(
                    Bucket=self.bucket_name,
                    Key=path,
                    Body=content,
                    ContentType=content_type,
                )
            )
            
            logger.debug("Data written to S3", bucket=self.bucket_name, path=path)
            return True
            
        except Exception as e:
            logger.error("Failed to write data to S3", path=path, error=str(e))
            raise StorageException(f"Failed to write data to S3: {str(e)}")
    
    async def _dataframe_to_bytes(
        self,
        df: pl.DataFrame,
        format: str,
        **kwargs,
    ) -> tuple[bytes, str]:
        """Convert DataFrame to bytes."""
        import io
        
        loop = asyncio.get_event_loop()
        
        if format == "parquet":
            buffer = io.BytesIO()
            await loop.run_in_executor(
                None,
                lambda: df.write_parquet(buffer, **kwargs)
            )
            return buffer.getvalue(), "application/octet-stream"
        
        elif format == "csv":
            csv_str = await loop.run_in_executor(
                None,
                lambda: df.write_csv(**kwargs)
            )
            return csv_str.encode("utf-8"), "text/csv"
        
        elif format == "json":
            json_str = await loop.run_in_executor(
                None,
                lambda: df.write_json(**kwargs)
            )
            return json_str.encode("utf-8"), "application/json"
        
        else:
            raise StorageException(f"Unsupported format: {format}")
    
    async def read_data(
        self,
        path: str,
        format: str = "parquet",
        **kwargs,
    ) -> pl.DataFrame:
        """Read data from S3."""
        try:
            # Download from S3
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.s3_client.get_object(Bucket=self.bucket_name, Key=path)
            )
            
            content = response["Body"].read()
            
            # Parse content based on format
            import io
            
            if format == "parquet":
                df = await loop.run_in_executor(
                    None,
                    lambda: pl.read_parquet(io.BytesIO(content), **kwargs)
                )
            elif format == "csv":
                df = await loop.run_in_executor(
                    None,
                    lambda: pl.read_csv(io.BytesIO(content), **kwargs)
                )
            elif format == "json":
                df = await loop.run_in_executor(
                    None,
                    lambda: pl.read_json(io.BytesIO(content), **kwargs)
                )
            else:
                raise StorageException(f"Unsupported format: {format}")
            
            logger.debug("Data read from S3", bucket=self.bucket_name, path=path)
            return df
            
        except ClientError as e:
            if e.response["Error"]["Code"] == "NoSuchKey":
                raise StorageException(f"File not found: {path}")
            else:
                raise StorageException(f"S3 error: {str(e)}")
        except Exception as e:
            logger.error("Failed to read data from S3", path=path, error=str(e))
            raise StorageException(f"Failed to read data from S3: {str(e)}")
    
    async def list_files(self, prefix: str) -> List[str]:
        """List files with given prefix."""
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.s3_client.list_objects_v2(
                    Bucket=self.bucket_name,
                    Prefix=prefix,
                )
            )
            
            files = []
            for obj in response.get("Contents", []):
                files.append(obj["Key"])
            
            return files
            
        except Exception as e:
            logger.error("Failed to list files in S3", prefix=prefix, error=str(e))
            raise StorageException(f"Failed to list files: {str(e)}")
    
    async def delete_file(self, path: str) -> bool:
        """Delete a file from S3."""
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.s3_client.delete_object(Bucket=self.bucket_name, Key=path)
            )
            
            logger.debug("File deleted from S3", bucket=self.bucket_name, path=path)
            return True
            
        except Exception as e:
            logger.error("Failed to delete file from S3", path=path, error=str(e))
            raise StorageException(f"Failed to delete file: {str(e)}")
    
    async def file_exists(self, path: str) -> bool:
        """Check if file exists in S3."""
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.s3_client.head_object(Bucket=self.bucket_name, Key=path)
            )
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            else:
                raise StorageException(f"Error checking file existence: {str(e)}")


class StorageManager:
    """Storage management orchestrator."""
    
    def __init__(self):
        self.backends = {}
        self._initialize_backends()
    
    def _initialize_backends(self):
        """Initialize storage backends based on configuration."""
        # Always initialize local storage
        local_path = settings.data_lake.local_storage_path
        self.backends["local"] = LocalStorageBackend(local_path)
        
        # Initialize S3 if configured
        if (settings.data_lake.aws_access_key_id and 
            settings.data_lake.aws_secret_access_key):
            try:
                self.backends["s3"] = S3StorageBackend(
                    bucket_name=settings.data_lake.bucket,
                    aws_access_key_id=settings.data_lake.aws_access_key_id,
                    aws_secret_access_key=settings.data_lake.aws_secret_access_key,
                    region_name=settings.data_lake.aws_region,
                )
                logger.info("S3 storage backend initialized")
            except Exception as e:
                logger.warning("Failed to initialize S3 backend", error=str(e))
    
    def get_backend(self, backend_name: str = "local") -> StorageBackend:
        """Get storage backend by name."""
        if backend_name not in self.backends:
            raise StorageException(f"Storage backend '{backend_name}' not available")
        return self.backends[backend_name]
    
    async def write_to_all_backends(
        self,
        path: str,
        data: Union[Dict[str, Any], pl.DataFrame],
        format: str = "parquet",
        **kwargs,
    ) -> Dict[str, bool]:
        """Write data to all available backends."""
        results = {}
        
        for backend_name, backend in self.backends.items():
            try:
                success = await backend.write_data(path, data, format, **kwargs)
                results[backend_name] = success
            except Exception as e:
                logger.error(
                    "Failed to write to backend",
                    backend=backend_name,
                    path=path,
                    error=str(e),
                )
                results[backend_name] = False
        
        return results