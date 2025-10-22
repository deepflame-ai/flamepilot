"""Streaming event system for real-time agent execution monitoring.

This module provides comprehensive streaming event handling including:
- Event definitions and validation
- Pipeline processing and queuing
- Display formatting and progress tracking
- Consumer patterns for event handling
"""

from .events import (
    EventType,
    EventMetadata,
    StreamingEvent,
    EventValidationResult,
    EventProcessor,
    get_event_processor,
    validate_event
)

from .pipeline import (
    PipelineConfig,
    EventFilter,
    EventTransformer,
    EventConsumer,
    StreamingPipeline,
    EventStream,
    get_streaming_pipeline,
    publish_event
)

from .display import (
    EventDisplay,
    ProgressTracker,
    get_event_display,
    display_event
)

__all__ = [
    # Events
    "EventType",
    "EventMetadata",
    "StreamingEvent",
    "EventValidationResult",
    "EventProcessor",
    "get_event_processor",
    "validate_event",

    # Pipeline
    "PipelineConfig",
    "EventFilter",
    "EventTransformer",
    "EventConsumer",
    "StreamingPipeline",
    "EventStream",
    "get_streaming_pipeline",
    "publish_event",

    # Display
    "EventDisplay",
    "ProgressTracker",
    "get_event_display",
    "display_event"
]