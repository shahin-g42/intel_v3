"""Intel V3 — Super Intelligence Platform.

Convenience entrypoint for running the full stack or individual services.
"""

import subprocess
import sys
from pathlib import Path

COMPOSE_DIR = Path(__file__).parent

TOPOLOGY_MAP = {
    "full": "docker-compose.yml",
    "dev": "docker-compose.dev.yml",
    "ai": "docker-compose.ai.yml",
}


def main() -> None:
    """Run docker compose with the selected topology."""
    topology = sys.argv[1] if len(sys.argv) > 1 else "dev"
    compose_file = TOPOLOGY_MAP.get(topology)

    if not compose_file:
        print(f"Unknown topology: {topology}")
        print(f"Available: {', '.join(TOPOLOGY_MAP.keys())}")
        sys.exit(1)

    cmd = ["docker", "compose", "-f", str(COMPOSE_DIR / compose_file)]
    if len(sys.argv) > 2:
        cmd.extend(sys.argv[2:])
    else:
        cmd.extend(["up", "--build", "-d"])

    print(f"Starting Intel V3 ({topology} topology)...")
    subprocess.run(cmd, cwd=COMPOSE_DIR, check=True)


if __name__ == "__main__":
    main()
