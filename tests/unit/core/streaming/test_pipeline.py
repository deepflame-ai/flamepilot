"""Unit tests for streaming pipeline."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from src.core.streaming.pipeline import (
    EventFilter, PipelineConfig, StreamingPipeline
)


class TestEventFilter:
    """Test EventFilter class."""

    def test_basic_filter_creation(self):
        """Test basic filter creation."""
        filter_obj = EventFilter()
        assert filter_obj.event_types == set()
        assert filter_obj.source_filter is None
        assert filter_obj.custom_filters == []

    def test_event_type_filtering(self):
        """Test event type filtering."""
        filter_obj = EventFilter()
        filter_obj.add_event_type_filter(['tool_call_start', 'tool_call_complete'])

        assert 'tool_call_start' in filter_obj.event_types
        assert 'tool_call_complete' in filter_obj.event_types
        assert 'response_chunk' not in filter_obj.event_types

    def test_source_filtering(self):
        """Test source filtering."""
        filter_obj = EventFilter()
        filter_obj.set_source_filter('agent')

        assert filter_obj.source_filter == 'agent'


class TestPipelineConfig:
    """Test PipelineConfig class."""

    def test_default_config(self):
        """Test default config."""
        config = PipelineConfig()
        assert config.max_queue_size == 1000
        assert config.batch_size == 10
        assert config.processing_timeout == 30.0
        assert config.enable_filtering is True
        assert config.enable_transformation is True
        assert config.enable_metrics is True

    def test_custom_config(self):
        """Test custom config."""
        config = PipelineConfig(
            max_queue_size=500,
            batch_size=5,
            processing_timeout=15.0,
            enable_filtering=False
        )
        assert config.max_queue_size == 500
        assert config.batch_size == 5
        assert config.processing_timeout == 15.0
        assert config.enable_filtering is False
        assert config.enable_transformation is True
        assert config.enable_metrics is True


class TestStreamingPipeline:
    """Test StreamingPipeline class."""

    def test_pipeline_creation(self):
        """Test pipeline creation."""
        pipeline = StreamingPipeline()
        assert pipeline is not None
        assert hasattr(pipeline, 'config')
        assert hasattr(pipeline, 'consumers')
        assert pipeline.events_received == 0
        assert pipeline.events_processed == 0
        assert pipeline.events_filtered == 0
        assert pipeline.processing_errors == 0
        assert pipeline.is_running is False

    def test_pipeline_with_custom_config(self):
        """Test pipeline with custom config."""
        custom_config = PipelineConfig(max_queue_size=500, batch_size=5)
        pipeline = StreamingPipeline(config=custom_config)
        assert pipeline.config.max_queue_size == 500
        assert pipeline.config.batch_size == 5

    @pytest.mark.asyncio
    async def test_basic_event_publishing(self):
        """Test basic event publishing."""
        pipeline = StreamingPipeline()

        # Create a proper event with required fields
        from src.core.streaming.events import StreamingEvent
        event = StreamingEvent.create_tool_call_start(
            tool_name='test_tool',
            tool_args={'arg1': 'value1'},
            author='test'
        )

        # Check event is valid and received
        from src.core.streaming.events import validate_event
        validation = validate_event(event)
        assert validation.is_valid, f"Event validation failed: {validation.errors}"

        # Publish event (should not fail)
        await pipeline.publish_event(event)

        # Check that event was received
        assert pipeline.events_received == 1

    def test_filter_matching(self):
        """Test filter matching."""
        filter_obj = EventFilter()
        filter_obj.add_event_type_filter(['tool_call_start'])

        # Create proper events
        from src.core.streaming.events import StreamingEvent
        allowed_event = StreamingEvent.create_tool_call_start(
            tool_name='test_tool',
            tool_args={'arg1': 'value1'},
            author='test'
        )

        blocked_event = StreamingEvent.create_response_chunk(
            text='test response',
            author='test'
        )

        assert filter_obj.matches(allowed_event) is True
        assert filter_obj.matches(blocked_event) is False

