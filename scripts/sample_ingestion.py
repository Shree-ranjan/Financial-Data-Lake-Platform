"""Sample data ingestion script to test the platform."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from data_ingestion.market_data import MarketDataIngester
from data_lake.catalog import DataLakeManager

async def main():
    """Sample ingestion workflow."""
    print("🚀 Starting Financial Data Lake Platform Demo")
    
    # Initialize components
    data_lake = DataLakeManager()
    
    async with MarketDataIngester() as market_ingester:
        # Ingest sample stock data
        print("📈 Ingesting stock data...")
        stock_data = await market_ingester.ingest_stock_data(
            symbols=["AAPL", "GOOGL"],
            provider="yahoo",
            period="1d"
        )
        
        # Store in data lake
        for data_batch in stock_data:
            result = await data_lake.ingest_data(
                data=data_batch,
                zone="raw",
                metadata={"source": "yahoo_finance"}
            )
            
            if result["success"]:
                print(f"✅ Stored {data_batch.get('symbol')} data at: {result['result']['path']}")
            else:
                print(f"❌ Failed to store {data_batch.get('symbol')}: {result.get('error')}")
    
    # Query data back
    print("\n📊 Querying stored data...")
    df = await data_lake.query_data(zone="raw")
    print(f"📋 Retrieved {len(df)} records from data lake")
    
    # Get zone statistics
    stats = await data_lake.get_zone_statistics("raw")
    print(f"📈 Zone statistics: {stats['total_files']} files, {len(stats['symbols'])} symbols")
    
    print("\n🎉 Demo completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())