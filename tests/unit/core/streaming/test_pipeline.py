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
        assert filter_obj.categories == set()
        assert filter_obj.min_priority == 0
        assert filter_obj.source_filter is None
        assert filter_obj.custom_filters == []

    def test_event_type_filtering(self):
        """Test event type filtering."""
        filter_obj = EventFilter()
        filter_obj.add_event_type_filter(['tool_call_start', 'tool_call_complete'])

        assert 'tool_call_start' in filter_obj.event_types
        assert 'tool_call_complete' in filter_obj.event_types
        assert 'response_chunk' not in filter_obj.event_types

    def test_category_filtering(self):
        """Test category filtering."""
        filter_obj = EventFilter()
        filter_obj.add_category_filter(['agent_execution', 'system'])

        assert 'agent_execution' in filter_obj.categories
        assert 'system' in filter_obj.categories
        assert 'user' not in filter_obj.categories

    def test_priority_filtering(self):
        """Test priority filtering."""
        filter_obj = EventFilter()
        filter_obj.set_min_priority(5)

        assert filter_obj.min_priority == 5

    def test_source_filtering(self):
        """Test source filtering."""
        filter_obj = EventFilter()
        filter_obj.set_source_filter('agent')

        assert filter_obj.source_filter == 'agent'


class TestPipelineConfig:
    """Test PipelineConfig class."""

    def test_default_config(self):
        """Test default pipeline configuration."""
        config = PipelineConfig()
        assert config.max_queue_size == 1000
        assert config.batch_size == 10
        assert config.processing_timeout == 30.0
        assert config.enable_filtering is True
        assert config.enable_transformation is True
        assert config.enable_metrics is True

    def test_custom_config(self):
        """Test custom pipeline configuration."""
        config = PipelineConfig(
            max_queue_size=500,
            batch_size=5,
            processing_timeout=60.0,
            enable_filtering=False
        )
        assert config.max_queue_size == 500
        assert config.batch_size == 5
        assert config.processing_timeout == 60.0
        assert config.enable_filtering is False
        assert config.enable_transformation is True  # default
        assert config.enable_metrics is True  # default


class TestStreamingPipeline:
    """Test StreamingPipeline class."""

    def test_pipeline_creation(self):
        """Test pipeline creation."""
        pipeline = StreamingPipeline()
        assert pipeline is not None
        assert hasattr(pipeline, 'config')
        assert hasattr(pipeline, 'filters')
        assert hasattr(pipeline, 'consumers')

    def test_pipeline_with_custom_config(self):
        """Test pipeline with custom configuration."""
        config = PipelineConfig(max_queue_size=500)
        pipeline = StreamingPipeline(config)
        assert pipeline.config.max_queue_size == 500

    @pytest.mark.asyncio
    async def test_basic_event_publishing(self):
        """Test basic event publishing."""
        pipeline = StreamingPipeline()

        # Mock event
        mock_event = MagicMock()
        mock_event.streaming_type = 'tool_call_start'
        mock_event.event_category = 'agent_execution'

        # Mock consumer
        mock_consumer = AsyncMock()
        pipeline.add_consumer(mock_consumer)

        # Start processing
        await pipeline.start_processing()

        # Publish event
        await pipeline.publish_event(mock_event)

        # Wait a bit for processing
        await asyncio.sleep(0.1)

        # Stop processing
        await pipeline.stop_processing()

        # Check that consumer was called (this is approximate since async processing)
        assert mock_consumer.called

    def test_filter_matching(self):
        """Test filter matching."""
        filter_obj = EventFilter()
        filter_obj.add_event_type_filter(['tool_call_start'])

        # Mock events
        allowed_event = MagicMock()
        allowed_event.streaming_type = 'tool_call_start'

        blocked_event = MagicMock()
        blocked_event.streaming_type = 'response_chunk'

        # Test filtering
        assert filter_obj.matches(allowed_event) is True
        assert filter_obj.matches(blocked_event) is False