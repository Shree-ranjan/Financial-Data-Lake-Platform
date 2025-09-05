"""Data lake orchestrator - main entry point for data lake operations."""

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

import polars as pl
import structlog

from .partitioning import PartitionManager
from .storage import StorageManager
from ..common.exceptions import StorageException
from ..common.utils import calculate_hash, generate_correlation_id

logger = structlog.get_logger()


class DataLakeZone:
    """Represents a data lake zone (Raw, Curated, Analytics)."""
    
    def __init__(self, name: str, base_path: str):
        self.name = name
        self.base_path = base_path


class DataLakeManager:
    """Main data lake management orchestrator."""
    
    def __init__(self):
        self.storage_manager = StorageManager()
        self.partition_manager = PartitionManager()
        
        # Define data lake zones
        self.zones = {
            "raw": DataLakeZone("raw", "raw"),
            "curated": DataLakeZone("curated", "curated"), 
            "analytics": DataLakeZone("analytics", "analytics"),
        }
        
        self.default_backend = "local"
        self.default_format = "parquet"
    
    async def ingest_data(
        self,
        data: Union[Dict[str, Any], pl.DataFrame, List[Dict[str, Any]]],
        zone: str = "raw",
        backend: str = None,
        format: str = None,
        partition_strategy: str = "default",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Ingest data into the data lake."""
        backend = backend or self.default_backend
        format = format or self.default_format
        correlation_id = generate_correlation_id()
        
        logger.info(
            "Starting data ingestion",
            correlation_id=correlation_id,
            zone=zone,
            backend=backend,
            format=format,
        )
        
        try:
            # Validate zone
            if zone not in self.zones:
                raise StorageException(f"Unknown zone: {zone}")
            
            # Get storage backend
            storage_backend = self.storage_manager.get_backend(backend)
            zone_info = self.zones[zone]
            
            # Handle batch data (list of records)
            if isinstance(data, list):
                results = []
                for i, record in enumerate(data):
                    try:
                        result = await self._ingest_single_record(
                            record,
                            zone_info,
                            storage_backend,
                            format,
                            partition_strategy,
                            metadata,
                            f"{correlation_id}_{i}",
                        )
                        results.append(result)
                    except Exception as e:
                        logger.error(
                            "Failed to ingest record",
                            correlation_id=correlation_id,
                            record_index=i,
                            error=str(e),
                        )
                        results.append({
                            "success": False,
                            "error": str(e),
                            "record_index": i,
                        })
                
                successful_ingestions = sum(1 for r in results if r.get("success", False))
                
                return {
                    "correlation_id": correlation_id,
                    "success": successful_ingestions > 0,
                    "total_records": len(data),
                    "successful_ingestions": successful_ingestions,
                    "failed_ingestions": len(data) - successful_ingestions,
                    "results": results,
                }
            
            # Handle single record
            else:
                result = await self._ingest_single_record(
                    data,
                    zone_info,
                    storage_backend,
                    format,
                    partition_strategy,
                    metadata,
                    correlation_id,
                )
                
                return {
                    "correlation_id": correlation_id,
                    "success": result.get("success", False),
                    "result": result,
                }
                
        except Exception as e:
            logger.error(
                "Data ingestion failed",
                correlation_id=correlation_id,
                error=str(e),
            )
            return {
                "correlation_id": correlation_id,
                "success": False,
                "error": str(e),
            }
    
    async def _ingest_single_record(
        self,
        data: Union[Dict[str, Any], pl.DataFrame],
        zone_info: DataLakeZone,
        storage_backend,
        format: str,
        partition_strategy: str,
        metadata: Optional[Dict[str, Any]],
        correlation_id: str,
    ) -> Dict[str, Any]:
        """Ingest a single data record."""
        try:
            # Add ingestion metadata
            enriched_data = self._enrich_data(data, metadata, correlation_id)
            
            # Generate partition path
            storage_path = self.partition_manager.generate_path(
                enriched_data,
                strategy=partition_strategy,
                base_path=zone_info.base_path,
            )
            
            # Write to storage
            success = await storage_backend.write_data(
                storage_path,
                enriched_data,
                format=format,
            )
            
            if success:
                # Calculate data hash for integrity
                data_hash = calculate_hash(enriched_data)
                
                logger.info(
                    "Data ingested successfully",
                    correlation_id=correlation_id,
                    path=storage_path,
                    zone=zone_info.name,
                    data_hash=data_hash,
                )
                
                return {
                    "success": True,
                    "path": storage_path,
                    "zone": zone_info.name,
                    "data_hash": data_hash,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            else:
                raise StorageException("Failed to write data to storage")
                
        except Exception as e:
            logger.error(
                "Failed to ingest single record",
                correlation_id=correlation_id,
                error=str(e),
            )
            return {
                "success": False,
                "error": str(e),
                "correlation_id": correlation_id,
            }
    
    def _enrich_data(
        self,
        data: Union[Dict[str, Any], pl.DataFrame],
        metadata: Optional[Dict[str, Any]],
        correlation_id: str,
    ) -> Union[Dict[str, Any], pl.DataFrame]:
        """Enrich data with ingestion metadata."""
        ingestion_metadata = {
            "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "ingestion_version": "1.0",
        }
        
        if metadata:
            ingestion_metadata.update(metadata)
        
        if isinstance(data, dict):
            enriched_data = data.copy()
            enriched_data["_metadata"] = ingestion_metadata
            return enriched_data
        
        elif isinstance(data, pl.DataFrame):
            # Add metadata as columns
            enriched_df = data.clone()
            for key, value in ingestion_metadata.items():
                enriched_df = enriched_df.with_columns(
                    pl.lit(value).alias(f"_meta_{key}")
                )
            return enriched_df
        
        return data
    
    async def query_data(
        self,
        zone: str = "analytics",
        filters: Optional[Dict[str, Any]] = None,
        backend: str = None,
        limit: Optional[int] = None,
    ) -> pl.DataFrame:
        """Query data from the data lake."""
        backend = backend or self.default_backend
        
        try:
            # Validate zone
            if zone not in self.zones:
                raise StorageException(f"Unknown zone: {zone}")
            
            # Get storage backend
            storage_backend = self.storage_manager.get_backend(backend)
            zone_info = self.zones[zone]
            
            # List files in the zone
            files = await storage_backend.list_files(zone_info.base_path)
            
            if not files:
                logger.warning("No files found in zone", zone=zone)
                return pl.DataFrame()
            
            # Filter files based on criteria
            filtered_files = self._filter_files(files, filters)
            
            if not filtered_files:
                logger.warning("No files match the filters", zone=zone, filters=filters)
                return pl.DataFrame()
            
            # Limit files if specified
            if limit:
                filtered_files = filtered_files[:limit]
            
            # Read and combine data
            dfs = []
            for file_path in filtered_files:
                try:
                    df = await storage_backend.read_data(file_path)
                    dfs.append(df)
                except Exception as e:
                    logger.warning(
                        "Failed to read file",
                        file_path=file_path,
                        error=str(e),
                    )
                    continue
            
            if not dfs:
                return pl.DataFrame()
            
            # Combine all DataFrames
            combined_df = pl.concat(dfs, how="diagonal")
            
            logger.info(
                "Data query completed",
                zone=zone,
                files_read=len(dfs),
                total_rows=len(combined_df),
            )
            
            return combined_df
            
        except Exception as e:
            logger.error("Data query failed", zone=zone, error=str(e))
            raise StorageException(f"Failed to query data: {str(e)}")
    
    def _filter_files(
        self,
        files: List[str],
        filters: Optional[Dict[str, Any]],
    ) -> List[str]:
        """Filter files based on criteria."""
        if not filters:
            return files
        
        filtered_files = []
        
        for file_path in files:
            # Extract partition info from path
            partition_info = self.partition_manager.extract_partition_info(file_path)
            
            # Check if file matches filters
            matches = True
            for key, value in filters.items():
                if key in partition_info:
                    if partition_info[key] != value:
                        matches = False
                        break
                else:
                    # For non-partition filters, could add more logic here
                    continue
            
            if matches:
                filtered_files.append(file_path)
        
        return filtered_files
    
    async def get_zone_statistics(self, zone: str, backend: str = None) -> Dict[str, Any]:
        """Get statistics for a data lake zone."""
        backend = backend or self.default_backend
        
        try:
            if zone not in self.zones:
                raise StorageException(f"Unknown zone: {zone}")
            
            storage_backend = self.storage_manager.get_backend(backend)
            zone_info = self.zones[zone]
            
            # List all files in the zone
            files = await storage_backend.list_files(zone_info.base_path)
            
            # Calculate statistics
            stats = {
                "zone": zone,
                "total_files": len(files),
                "file_types": {},
                "partitions": {},
                "data_types": set(),
                "symbols": set(),
                "date_range": {"earliest": None, "latest": None},
            }
            
            for file_path in files:
                # File type
                file_ext = Path(file_path).suffix.lower()
                stats["file_types"][file_ext] = stats["file_types"].get(file_ext, 0) + 1
                
                # Partition info
                partition_info = self.partition_manager.extract_partition_info(file_path)
                
                if "data_type" in partition_info:
                    stats["data_types"].add(partition_info["data_type"])
                
                if "symbol" in partition_info:
                    stats["symbols"].add(partition_info["symbol"])
                
                if "date" in partition_info:
                    date_str = partition_info["date"]
                    if stats["date_range"]["earliest"] is None or date_str < stats["date_range"]["earliest"]:
                        stats["date_range"]["earliest"] = date_str
                    if stats["date_range"]["latest"] is None or date_str > stats["date_range"]["latest"]:
                        stats["date_range"]["latest"] = date_str
            
            # Convert sets to lists for JSON serialization
            stats["data_types"] = list(stats["data_types"])
            stats["symbols"] = list(stats["symbols"])
            
            logger.info("Zone statistics calculated", zone=zone, stats=stats)
            return stats
            
        except Exception as e:
            logger.error("Failed to get zone statistics", zone=zone, error=str(e))
            raise StorageException(f"Failed to get zone statistics: {str(e)}")
    
    async def cleanup_zone(
        self,
        zone: str,
        older_than_days: int,
        backend: str = None,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        """Clean up old data from a zone."""
        backend = backend or self.default_backend
        
        try:
            if zone not in self.zones:
                raise StorageException(f"Unknown zone: {zone}")
            
            storage_backend = self.storage_manager.get_backend(backend)
            zone_info = self.zones[zone]
            
            # This would implement cleanup logic
            # For now, return placeholder
            return {
                "zone": zone,
                "dry_run": dry_run,
                "files_to_delete": 0,
                "space_to_free": "0 MB",
            }
            
        except Exception as e:
            logger.error("Zone cleanup failed", zone=zone, error=str(e))
            raise StorageException(f"Failed to cleanup zone: {str(e)}")