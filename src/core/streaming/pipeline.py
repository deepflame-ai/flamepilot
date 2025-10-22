"""Streaming pipeline for managing event flow and processing.

This module provides a comprehensive pipeline for handling streaming events,
including queuing, filtering, transformation, and delivery to consumers.
"""

import asyncio
import time
from typing import Any, Dict, List, Optional, Callable, AsyncGenerator, Set
from collections import deque
from dataclasses import dataclass

from .events import StreamingEvent, EventType, EventProcessor, get_event_processor


@dataclass
class PipelineConfig:
    """Configuration for the streaming pipeline."""
    max_queue_size: int = 1000
    batch_size: int = 10
    processing_timeout: float = 30.0
    enable_filtering: bool = True
    enable_transformation: bool = True
    enable_metrics: bool = True


class EventFilter:
    """Filter for streaming events."""

    def __init__(self):
        self.event_types: Set[EventType] = set()
        self.categories: Set[str] = set()
        self.min_priority: int = 0
        self.source_filter: Optional[str] = None
        self.custom_filters: List[Callable[[StreamingEvent], bool]] = []

    def add_event_type_filter(self, event_types: List[EventType]):
        """Add event type filter."""
        self.event_types.update(event_types)

    def add_category_filter(self, categories: List[str]):
        """Add category filter."""
        self.categories.update(categories)

    def set_min_priority(self, priority: int):
        """Set minimum priority filter."""
        self.min_priority = priority

    def set_source_filter(self, source: str):
        """Set source filter."""
        self.source_filter = source

    def add_custom_filter(self, filter_func: Callable[[StreamingEvent], bool]):
        """Add custom filter function."""
        self.custom_filters.append(filter_func)

    def matches(self, event: StreamingEvent) -> bool:
        """Check if event matches all filters."""
        # Event type filter
        if self.event_types and event.streaming_type not in self.event_types:
            return False

        # Category filter
        if self.categories and event.event_category not in self.categories:
            return False

        # Priority filter
        if event.priority < self.min_priority:
            return False

        # Source filter
        if self.source_filter and getattr(event, 'source', None) != self.source_filter:
            return False

        # Custom filters
        for filter_func in self.custom_filters:
            if not filter_func(event):
                return False

        return True


class EventTransformer:
    """Transformer for streaming events."""

    def __init__(self):
        self.transformers: List[Callable[[StreamingEvent], StreamingEvent]] = []

    def add_transformer(self, transformer: Callable[[StreamingEvent], StreamingEvent]):
        """Add event transformer."""
        self.transformers.append(transformer)

    def transform(self, event: StreamingEvent) -> StreamingEvent:
        """Apply all transformers to event."""
        transformed_event = event
        for transformer in self.transformers:
            try:
                transformed_event = transformer(transformed_event)
            except Exception as e:
                # Log error but continue with original event
                print(f"Event transformation error: {e}")
                break
        return transformed_event


class EventConsumer:
    """Consumer for streaming events."""

    def __init__(self, name: str):
        self.name = name
        self.filter = EventFilter()
        self.transformer = EventTransformer()
        self.event_handler: Optional[Callable[[StreamingEvent], Any]] = None
        self.async_handler: Optional[Callable[[StreamingEvent], Any]] = None
        self.is_active = True
        self.processed_count = 0
        self.error_count = 0

    def set_filter(self, filter: EventFilter):
        """Set event filter."""
        self.filter = filter

    def set_transformer(self, transformer: EventTransformer):
        """Set event transformer."""
        self.transformer = transformer

    def set_handler(self, handler: Callable[[StreamingEvent], Any]):
        """Set synchronous event handler."""
        self.event_handler = handler
        self.async_handler = None

    def set_async_handler(self, handler: Callable[[StreamingEvent], Any]):
        """Set asynchronous event handler."""
        self.async_handler = handler
        self.event_handler = None

    async def consume(self, event: StreamingEvent) -> bool:
        """Consume an event if it matches the filter."""
        if not self.is_active:
            return False

        if not self.filter.matches(event):
            return False

        try:
            # Apply transformations
            transformed_event = self.transformer.transform(event)

            # Handle the event
            if self.async_handler:
                await self.async_handler(transformed_event)
            elif self.event_handler:
                # Run sync handler in thread pool
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, self.event_handler, transformed_event)

            self.processed_count += 1
            return True

        except Exception as e:
            self.error_count += 1
            print(f"Event consumer '{self.name}' error: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """Get consumer statistics."""
        return {
            'name': self.name,
            'is_active': self.is_active,
            'processed_count': self.processed_count,
            'error_count': self.error_count,
            'success_rate': self.processed_count / max(1, self.processed_count + self.error_count)
        }


class StreamingPipeline:
    """Main streaming pipeline for event processing."""

    def __init__(self, config: Optional[PipelineConfig] = None):
        self.config = config or PipelineConfig()
        self.event_queue: asyncio.Queue[StreamingEvent] = asyncio.Queue(maxsize=self.config.max_queue_size)
        self.consumers: List[EventConsumer] = []
        self.event_processor = get_event_processor()
        self.is_running = False
        self.processing_task: Optional[asyncio.Task] = None

        # Metrics
        self.events_received = 0
        self.events_processed = 0
        self.events_filtered = 0
        self.processing_errors = 0

    def add_consumer(self, consumer: EventConsumer):
        """Add an event consumer."""
        self.consumers.append(consumer)

    def remove_consumer(self, name: str):
        """Remove a consumer by name."""
        self.consumers = [c for c in self.consumers if c.name != name]

    async def publish_event(self, event: StreamingEvent):
        """Publish an event to the pipeline."""
        try:
            # Validate event
            validation_result = self.event_processor.validate_event(event)
            if not validation_result.is_valid:
                print(f"Invalid event: {', '.join(validation_result.errors)}")
                return

            await asyncio.wait_for(
                self.event_queue.put(event),
                timeout=self.config.processing_timeout
            )
            self.events_received += 1

        except asyncio.TimeoutError:
            print("Event queue full, dropping event")
        except Exception as e:
            print(f"Error publishing event: {e}")

    async def start_processing(self):
        """Start the event processing loop."""
        if self.is_running:
            return

        self.is_running = True
        self.processing_task = asyncio.create_task(self._process_events())

    async def stop_processing(self):
        """Stop the event processing loop."""
        self.is_running = False
        if self.processing_task:
            self.processing_task.cancel()
            try:
                await self.processing_task
            except asyncio.CancelledError:
                pass

    async def _process_events(self):
        """Main event processing loop."""
        while self.is_running:
            try:
                # Get batch of events
                events = []
                for _ in range(self.config.batch_size):
                    try:
                        event = await asyncio.wait_for(
                            self.event_queue.get(),
                            timeout=0.1
                        )
                        events.append(event)
                    except asyncio.TimeoutError:
                        break

                if not events:
                    await asyncio.sleep(0.01)  # Small delay when no events
                    continue

                # Process events
                await self._process_event_batch(events)

            except Exception as e:
                self.processing_errors += 1
                print(f"Event processing error: {e}")
                await asyncio.sleep(0.1)  # Brief pause on error

    async def _process_event_batch(self, events: List[StreamingEvent]):
        """Process a batch of events."""
        for event in events:
            await self._process_single_event(event)
            self.events_processed += 1

    async def _process_single_event(self, event: StreamingEvent):
        """Process a single event through all consumers."""
        delivered = False

        for consumer in self.consumers:
            if await consumer.consume(event):
                delivered = True

        if not delivered:
            self.events_filtered += 1

    def get_metrics(self) -> Dict[str, Any]:
        """Get pipeline metrics."""
        return {
            'events_received': self.events_received,
            'events_processed': self.events_processed,
            'events_filtered': self.events_filtered,
            'processing_errors': self.processing_errors,
            'queue_size': self.event_queue.qsize(),
            'is_running': self.is_running,
            'consumer_stats': [c.get_stats() for c in self.consumers]
        }

    async def wait_for_empty_queue(self, timeout: float = 10.0):
        """Wait for the event queue to be empty."""
        start_time = time.time()
        while not self.event_queue.empty() and (time.time() - start_time) < timeout:
            await asyncio.sleep(0.01)

    def create_display_consumer(self, display_func: Callable[[StreamingEvent], None]) -> EventConsumer:
        """Create a consumer for displaying events."""
        consumer = EventConsumer("display_consumer")
        consumer.set_handler(display_func)
        return consumer

    def create_logging_consumer(self, log_func: Callable[[StreamingEvent], None]) -> EventConsumer:
        """Create a consumer for logging events."""
        consumer = EventConsumer("logging_consumer")
        consumer.set_handler(log_func)
        return consumer

    def create_metrics_consumer(self, metrics_func: Callable[[StreamingEvent], None]) -> EventConsumer:
        """Create a consumer for collecting metrics."""
        consumer = EventConsumer("metrics_consumer")
        consumer.set_handler(metrics_func)
        return consumer


class EventStream:
    """Stream interface for consuming events."""

    def __init__(self, pipeline: StreamingPipeline, filter: Optional[EventFilter] = None):
        self.pipeline = pipeline
        self.filter = filter or EventFilter()
        self._queue: asyncio.Queue[StreamingEvent] = asyncio.Queue()
        self._consumer = EventConsumer(f"stream_{id(self)}")
        self._consumer.set_filter(self.filter)
        self._consumer.set_async_handler(self._enqueue_event)
        self.pipeline.add_consumer(self._consumer)

    async def _enqueue_event(self, event: StreamingEvent):
        """Enqueue event for streaming."""
        await self._queue.put(event)

    def __aiter__(self):
        return self

    async def __anext__(self) -> StreamingEvent:
        """Get next event from stream."""
        try:
            return await self._queue.get()
        except asyncio.CancelledError:
            raise StopAsyncIteration

    async def close(self):
        """Close the event stream."""
        self.pipeline.remove_consumer(self._consumer.name)


# Global pipeline instance
_pipeline = StreamingPipeline()


def get_streaming_pipeline() -> StreamingPipeline:
    """Get the global streaming pipeline instance."""
    return _pipeline


async def publish_event(event: StreamingEvent):
    """Convenience function to publish an event to the global pipeline."""
    await _pipeline.publish_event(event)


__all__ = [
    "PipelineConfig",
    "EventFilter",
    "EventTransformer",
    "EventConsumer",
    "StreamingPipeline",
    "EventStream",
    "get_streaming_pipeline",
    "publish_event"
]