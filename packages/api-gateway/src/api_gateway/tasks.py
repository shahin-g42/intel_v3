"""API Gateway — Celery tasks."""

from api_gateway.workers import celery_app


@celery_app.task(name="api-gateway.process")
def process(payload: dict) -> dict:
    """Process incoming work item."""
    # TODO: implement task logic
    return {"status": "processed", "service": "api-gateway"}
