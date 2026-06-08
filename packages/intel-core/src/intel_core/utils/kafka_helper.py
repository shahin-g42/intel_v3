"""Async Kafka helpers for confluent_kafka.

Wraps the synchronous confluent_kafka Producer/Consumer in async-compatible
patterns for use with asyncio event loops.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Callable, Awaitable

logger = logging.getLogger(__name__)


def publish_event(producer, topic_name: str, event: Any, key: str = "") -> None:
    """Publish an event to Kafka (synchronous, non-blocking).
    
    Args:
        producer: confluent_kafka Producer instance.
        topic_name: Kafka topic to publish to.
        event: Object with a to_json() method, or a dict/string.
        key: Message key (usually topic_id).
    """
    try:
        if hasattr(event, "to_json"):
            payload = event.to_json().encode("utf-8")
        elif isinstance(event, dict):
            payload = json.dumps(event, default=str).encode("utf-8")
        else:
            payload = str(event).encode("utf-8")
        
        producer.produce(
            topic_name,
            value=payload,
            key=key.encode("utf-8") if key else None,
        )
        producer.flush(timeout=5)
        logger.debug(f"Published event to {topic_name}")
    except Exception as e:
        logger.warning(f"Failed to publish to {topic_name}: {e}")


async def consume_loop(
    topics: list[str],
    group_id: str,
    handler: Callable[[dict[str, Any]], Awaitable[None]],
) -> None:
    """Run an async Kafka consume loop.
    
    Args:
        topics: List of Kafka topics to subscribe to.
        group_id: Consumer group ID.
        handler: Async callable invoked for each message (receives parsed JSON dict).
    """
    from intel_core.clients import get_kafka_consumer
    
    consumer = get_kafka_consumer(topics=topics, group_id=group_id)
    logger.info(f"Kafka consumer started for {topics} (group={group_id})")
    
    while True:
        try:
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                await asyncio.sleep(0.1)
                continue
            if msg.error():
                logger.warning(f"Kafka consumer error: {msg.error()}")
                continue
            
            data = json.loads(msg.value().decode("utf-8"))
            await handler(data)
        except Exception as e:
            logger.error(f"Failed to process Kafka message: {e}", exc_info=True)
            await asyncio.sleep(1.0)
