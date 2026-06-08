"""Simulation Toolkit — OASIS simulation launch, agent interview, report generation."""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from agno.tools import Toolkit

logger = structlog.get_logger()


class SimulationToolkit(Toolkit):
    """OASIS social simulation toolkit (MiroFish 5-stage pattern).

    Provides: launch_simulation, interview_agent, get_simulation_status,
    generate_report.
    """

    def __init__(self) -> None:
        super().__init__(name="simulation")
        self.register(self.launch_simulation)
        self.register(self.interview_agent)
        self.register(self.get_simulation_status)
        self.register(self.get_simulation_results)

    async def launch_simulation(
        self,
        topic_id: str,
        platform: str = "dual",
        num_agents: int = 50,
        num_rounds: int = 10,
    ) -> dict[str, Any]:
        """Launch an OASIS social simulation for a topic.

        Args:
            topic_id: Topic to simulate.
            platform: Platform type ("twitter", "reddit", "dual").
            num_agents: Number of simulation agents.
            num_rounds: Number of simulation rounds.

        Returns:
            Simulation job details.
        """
        simulation_id = str(uuid.uuid4())
        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            doc = {
                "simulation_id": simulation_id,
                "topic_id": topic_id,
                "platform": platform,
                "num_agents": num_agents,
                "num_rounds": num_rounds,
                "status": "pending",
                "agent_profiles": [],
            }
            await db.simulations.insert_one(doc)
            logger.info("simulation.launched", simulation_id=simulation_id)
            return {"success": True, "simulation_id": simulation_id, "status": "pending"}
        except Exception as e:
            logger.error("launch_simulation.failed", error=str(e))
            return {"success": False, "error": str(e)}

    async def interview_agent(
        self, simulation_id: str, agent_id: str, question: str
    ) -> dict[str, Any]:
        """Interview a simulation agent about their beliefs/decisions.

        Args:
            simulation_id: Active simulation.
            agent_id: Agent to interview.
            question: Question to ask.

        Returns:
            Agent's response and belief state.
        """
        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            # Store interview request; worker will process via OASIS INTERVIEW action
            interview_id = str(uuid.uuid4())
            await db.agent_interviews.insert_one({
                "interview_id": interview_id,
                "simulation_id": simulation_id,
                "agent_id": agent_id,
                "question": question,
                "status": "pending",
            })
            return {"success": True, "interview_id": interview_id, "status": "pending"}
        except Exception as e:
            logger.error("interview_agent.failed", error=str(e))
            return {"success": False, "error": str(e)}

    async def get_simulation_status(self, simulation_id: str) -> dict[str, Any]:
        """Get the status of a simulation run.

        Args:
            simulation_id: Simulation to check.

        Returns:
            Current simulation status.
        """
        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            sim = await db.simulations.find_one({"simulation_id": simulation_id})
            if not sim:
                return {"found": False}
            return {
                "found": True,
                "status": sim.get("status"),
                "rounds_completed": sim.get("rounds_completed", 0),
                "num_agents": sim.get("num_agents"),
            }
        except Exception as e:
            return {"found": False, "error": str(e)}

    async def get_simulation_results(self, simulation_id: str) -> dict[str, Any]:
        """Get results from a completed simulation.

        Args:
            simulation_id: Completed simulation.

        Returns:
            Simulation results and insights.
        """
        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            sim = await db.simulations.find_one({"simulation_id": simulation_id})
            if not sim:
                return {"found": False}
            return {
                "found": True,
                "results": sim.get("results", {}),
                "insights": sim.get("insights", []),
                "status": sim.get("status"),
            }
        except Exception as e:
            return {"found": False, "error": str(e)}
