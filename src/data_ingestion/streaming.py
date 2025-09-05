"""Real-time streaming data ingestion using Kafka."""

import asyncio
import json
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

import structlog
from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError

from ..common.config import settings
from ..common.exceptions import DataIngestionException
from ..common.utils import safe_json_serialize, safe_json_deserialize

logger = structlog.get_logger()


class StreamingProducer:
    """Kafka producer for streaming financial data."""
    
    def __init__(self):
        self.producer = None
        self.config = {
            'bootstrap_servers': settings.kafka.bootstrap_servers.split(','),
            'value_serializer': lambda v: json.dumps(v).encode('utf-8'),
            'key_serializer': lambda k: k.encode('utf-8') if k else None,
            'acks': 'all',  # Wait for all replicas
            'retries': 3,
            'max_in_flight_requests_per_connection': 1,  # Ensure ordering
            'compression_type': 'gzip',
        }
    
    async def start(self):
        """Start the Kafka producer."""
        try:
            # Run in thread pool since KafkaProducer is synchronous
            loop = asyncio.get_event_loop()
            self.producer = await loop.run_in_executor(
                None, lambda: KafkaProducer(**self.config)
            )
            logger.info("Kafka producer started successfully")
        except Exception as e:
            logger.error("Failed to start Kafka producer", error=str(e))
            raise DataIngestionException(f"Failed to start Kafka producer: {str(e)}")
    
    async def stop(self):
        """Stop the Kafka producer."""
        if self.producer:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self.producer.close)
            self.producer = None
            logger.info("Kafka producer stopped")
    
    async def send_market_data(
        self,
        symbol: str,
        data: Dict[str, Any],
        partition_key: Optional[str] = None,
    ) -> bool:
        """Send market data to Kafka topic."""
        if not self.producer:
            raise DataIngestionException("Producer not started")
        
        try:
            # Add metadata
            enriched_data = {
                **data,
                "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
                "symbol": symbol,
            }
            
            key = partition_key or symbol
            topic = settings.kafka.topic_market_data
            
            # Send to Kafka
            loop = asyncio.get_event_loop()
            future = await loop.run_in_executor(
                None,
                lambda: self.producer.send(
                    topic,
                    value=enriched_data,
                    key=key,
                )
            )
            
            # Wait for send to complete
            await loop.run_in_executor(None, future.get, 30)  # 30 second timeout
            
            logger.debug(
                "Market data sent to Kafka",
                symbol=symbol,
                topic=topic,
                key=key,
            )
            
            return True
            
        except Exception as e:
            logger.error(
                "Failed to send market data to Kafka",
                symbol=symbol,
                error=str(e),
            )
            return False
    
    async def send_news_data(
        self,
        data: Dict[str, Any],
        partition_key: Optional[str] = None,
    ) -> bool:
        """Send news data to Kafka topic."""
        if not self.producer:
            raise DataIngestionException("Producer not started")
        
        try:
            # Add metadata
            enriched_data = {
                **data,
                "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
            }
            
            key = partition_key or "news"
            topic = settings.kafka.topic_news
            
            # Send to Kafka
            loop = asyncio.get_event_loop()
            future = await loop.run_in_executor(
                None,
                lambda: self.producer.send(
                    topic,
                    value=enriched_data,
                    key=key,
                )
            )
            
            # Wait for send to complete
            await loop.run_in_executor(None, future.get, 30)
            
            logger.debug(
                "News data sent to Kafka",
                topic=topic,
                key=key,
            )
            
            return True
            
        except Exception as e:
            logger.error("Failed to send news data to Kafka", error=str(e))
            return False


class StreamingConsumer:
    """Kafka consumer for processing streaming financial data."""
    
    def __init__(
        self,
        topics: List[str],
        group_id: Optional[str] = None,
        message_handler: Optional[Callable] = None,
    ):
        self.topics = topics
        self.group_id = group_id or settings.kafka.consumer_group
        self.message_handler = message_handler
        self.consumer = None
        self.running = False
        
        self.config = {
            'bootstrap_servers': settings.kafka.bootstrap_servers.split(','),
            'group_id': self.group_id,
            'value_deserializer': lambda m: json.loads(m.decode('utf-8')) if m else None,
            'key_deserializer': lambda k: k.decode('utf-8') if k else None,
            'auto_offset_reset': 'latest',  # Start from latest messages
            'enable_auto_commit': True,
            'auto_commit_interval_ms': 1000,
        }
    
    async def start(self):
        """Start the Kafka consumer."""
        try:
            loop = asyncio.get_event_loop()
            self.consumer = await loop.run_in_executor(
                None, lambda: KafkaConsumer(*self.topics, **self.config)
            )
            self.running = True
            logger.info(
                "Kafka consumer started successfully",
                topics=self.topics,
                group_id=self.group_id,
            )
        except Exception as e:
            logger.error("Failed to start Kafka consumer", error=str(e))
            raise DataIngestionException(f"Failed to start Kafka consumer: {str(e)}")
    
    async def stop(self):
        """Stop the Kafka consumer."""
        self.running = False
        if self.consumer:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self.consumer.close)
            self.consumer = None
            logger.info("Kafka consumer stopped")
    
    async def consume_messages(self):
        """Consume messages from Kafka topics."""
        if not self.consumer or not self.running:
            raise DataIngestionException("Consumer not started")
        
        loop = asyncio.get_event_loop()
        
        try:
            while self.running:
                # Poll for messages
                message_batch = await loop.run_in_executor(
                    None, lambda: self.consumer.poll(timeout_ms=1000)
                )
                
                if not message_batch:
                    await asyncio.sleep(0.1)
                    continue
                
                # Process each message
                for topic_partition, messages in message_batch.items():
                    for message in messages:
                        try:
                            await self._process_message(message)
                        except Exception as e:
                            logger.error(
                                "Failed to process message",
                                topic=message.topic,
                                partition=message.partition,
                                offset=message.offset,
                                error=str(e),
                            )
                
                await asyncio.sleep(0.01)  # Small delay to prevent busy waiting
                
        except Exception as e:
            logger.error("Error in message consumption loop", error=str(e))
            raise
    
    async def _process_message(self, message):
        """Process a single Kafka message."""
        try:
            data = {
                "topic": message.topic,
                "partition": message.partition,
                "offset": message.offset,
                "timestamp": message.timestamp,
                "key": message.key,
                "value": message.value,
                "headers": dict(message.headers or []),
            }
            
            logger.debug(
                "Processing Kafka message",
                topic=message.topic,
                key=message.key,
                offset=message.offset,
            )
            
            # Call message handler if provided
            if self.message_handler:
                await self.message_handler(data)
            
        except Exception as e:
            logger.error(
                "Error processing message",
                topic=message.topic,
                error=str(e),
            )
            raise


class RealTimeDataStreamer:
    """Real-time data streaming orchestrator."""
    
    def __init__(self):
        self.producer = StreamingProducer()
        self.consumers = {}
        self.running = False
    
    async def start(self):
        """Start the streaming system."""
        await self.producer.start()
        self.running = True
        logger.info("Real-time data streamer started")
    
    async def stop(self):
        """Stop the streaming system."""
        self.running = False
        
        # Stop all consumers
        for consumer in self.consumers.values():
            await consumer.stop()
        
        # Stop producer
        await self.producer.stop()
        
        logger.info("Real-time data streamer stopped")
    
    async def stream_market_data(
        self,
        market_data_ingester,
        symbols: List[str],
        interval_seconds: int = 60,
    ):
        """Stream market data continuously."""
        logger.info(
            "Starting market data streaming",
            symbols=symbols,
            interval_seconds=interval_seconds,
        )
        
        while self.running:
            try:
                # Ingest data from all symbols
                data_batches = await market_data_ingester.ingest_stock_data(symbols)
                
                # Send each batch to Kafka
                for data_batch in data_batches:
                    symbol = data_batch.get("symbol")
                    success = await self.producer.send_market_data(symbol, data_batch)
                    
                    if success:
                        logger.debug("Market data streamed", symbol=symbol)
                    else:
                        logger.warning("Failed to stream market data", symbol=symbol)
                
                # Wait for next interval
                await asyncio.sleep(interval_seconds)
                
            except Exception as e:
                logger.error("Error in market data streaming", error=str(e))
                await asyncio.sleep(10)  # Wait before retrying
    
    async def stream_news_data(
        self,
        news_ingester,
        interval_seconds: int = 300,  # 5 minutes
    ):
        """Stream news data continuously."""
        logger.info("Starting news data streaming", interval_seconds=interval_seconds)
        
        while self.running:
            try:
                # Ingest news data
                news_batches = await news_ingester.ingest_financial_news()
                
                # Send each batch to Kafka
                for news_batch in news_batches:
                    success = await self.producer.send_news_data(news_batch)
                    
                    if success:
                        logger.debug("News data streamed")
                    else:
                        logger.warning("Failed to stream news data")
                
                # Wait for next interval
                await asyncio.sleep(interval_seconds)
                
            except Exception as e:
                logger.error("Error in news data streaming", error=str(e))
                await asyncio.sleep(30)  # Wait before retrying
    
    def add_consumer(
        self,
        name: str,
        topics: List[str],
        message_handler: Callable,
        group_id: Optional[str] = None,
    ):
        """Add a new consumer for processing streaming data."""
        consumer = StreamingConsumer(
            topics=topics,
            group_id=group_id,
            message_handler=message_handler,
        )
        self.consumers[name] = consumer
        logger.info("Consumer added", name=name, topics=topics)
    
    async def start_consumer(self, name: str):
        """Start a specific consumer."""
        if name not in self.consumers:
            raise DataIngestionException(f"Consumer '{name}' not found")
        
        consumer = self.consumers[name]
        await consumer.start()
        
        # Start consuming in background
        asyncio.create_task(consumer.consume_messages())
        
        logger.info("Consumer started", name=name)
    
    async def stop_consumer(self, name: str):
        """Stop a specific consumer."""
        if name in self.consumers:
            await self.consumers[name].stop()
            logger.info("Consumer stopped", name=name)