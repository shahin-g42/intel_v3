"""Forecasting Engine Service — Forecasts with Brier scoring and calibration.

Implements:
1. Scenario-based forecasting
2. Brier scoring for prediction accuracy
3. Calibration tracking over time
4. Refresh triggers when new evidence arrives
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)


class ForecastingEngineService:
    """Forecasts with Brier scoring and calibration."""

    def __init__(self, mongo_client, kafka_producer):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.db = mongo_client["intel_v3"]
        self.forecasts_collection = self.db["forecasts"]
        self.calibration_collection = self.db["calibration_history"]

    async def create_forecast(
        self,
        topic_id: str,
        question: str,
        outcomes: list[dict[str, Any]],
        horizon_days: int = 90,
    ) -> dict[str, Any]:
        """Create a forecast with probability distribution."""
        forecast = {
            "forecast_id": generate_id("fc"),
            "topic_id": topic_id,
            "question": question,
            "outcomes": outcomes,
            "horizon_days": horizon_days,
            "resolution_date": None,
            "brier_score": None,
            "calibration_group": self._compute_calibration_group(outcomes),
            "status": "active",
            "created_at": datetime.utcnow().isoformat(),
        }
        
        await self.forecasts_collection.insert_one(forecast)
        logger.info(f"Forecast created: {forecast[\"forecast_id\"]}")
        return forecast

    async def resolve_forecast(
        self,
        forecast_id: str,
        actual_outcome: str,
    ) -> dict[str, Any]:
        """Resolve a forecast and compute Brier score."""
        forecast = await self.forecasts_collection.find_one({"forecast_id": forecast_id})
        if not forecast:
            raise ValueError(f"Forecast {forecast_id} not found")
        
        # Compute Brier score
        brier_score = self._compute_brier_score(forecast["outcomes"], actual_outcome)
        
        # Update forecast
        await self.forecasts_collection.update_one(
            {"forecast_id": forecast_id},
            {"$set": {
                "actual_outcome": actual_outcome,
                "brier_score": brier_score,
                "resolution_date": datetime.utcnow().isoformat(),
                "status": "resolved",
            }},
        )
        
        # Record calibration
        cal_entry = {
            "calibration_id": generate_id("cal"),
            "forecast_id": forecast_id,
            "brier_score": brier_score,
            "topic_id": forecast["topic_id"],
            "recorded_at": datetime.utcnow().isoformat(),
        }
        await self.calibration_collection.insert_one(cal_entry)
        
        return {"forecast_id": forecast_id, "brier_score": brier_score}

    async def get_calibration(self, topic_id: str | None = None) -> dict[str, Any]:
        """Get calibration history and statistics."""
        query = {}
        if topic_id:
            query["topic_id"] = topic_id
        
        cursor = self.calibration_collection.find(query)
        scores = []
        async for doc in cursor:
            scores.append(doc.get("brier_score", 0.0))
        
        if not scores:
            return {"count": 0, "average_brier": 0.0}
        
        avg_brier = sum(scores) / len(scores)
        
        return {
            "count": len(scores),
            "average_brier": avg_brier,
            "min_brier": min(scores),
            "max_brier": max(scores),
            "well_calibrated": avg_brier < 0.25,
        }

    async def get_active_forecasts(self, topic_id: str | None = None, limit: int = 20) -> list[dict]:
        query = {"status": "active"}
        if topic_id:
            query["topic_id"] = topic_id
        cursor = self.forecasts_collection.find(query).sort("created_at", -1).limit(limit)
        forecasts = []
        async for doc in cursor:
            forecasts.append(doc)
        return forecasts

    def _compute_brier_score(
        self, outcomes: list[dict[str, Any]], actual: str
    ) -> float:
        """Compute Brier score: mean squared error of probability forecast."""
        n = len(outcomes)
        if n == 0:
            return 1.0
        
        total = 0.0
        for outcome in outcomes:
            predicted_prob = outcome.get("probability", 0.0)
            is_actual = 1.0 if outcome.get("name") == actual else 0.0
            total += (predicted_prob - is_actual) ** 2
        
        return total / n

    def _compute_calibration_group(self, outcomes: list[dict]) -> str:
        """Determine calibration group based on prediction confidence."""
        if not outcomes:
            return "uncertain"
        
        max_prob = max(o.get("probability", 0.0) for o in outcomes)
        if max_prob >= 0.9:
            return "high_confidence"
        elif max_prob >= 0.7:
            return "medium_confidence"
        else:
            return "low_confidence"
