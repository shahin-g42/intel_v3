"""Interface Agent (Jarvis) — Celery tasks."""

from interface_agent.workers import celery_app


@celery_app.task(name="interface-agent.process")
def process(payload: dict) -> dict:
    """Process incoming work item."""
    # TODO: implement task logic
    return {"status": "processed", "service": "interface-agent"}
