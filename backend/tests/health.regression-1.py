from __future__ import annotations

import asyncio
import inspect
import sys
from pathlib import Path

from fastapi.routing import APIRoute

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import create_app


def main() -> None:
    # Regression: ISSUE-001 - backend missing GET /health endpoint
    # Found by /qa on 2026-05-09
    # Report: .gstack/qa-reports/qa-report-localhost-2026-05-09.md
    app = create_app()
    health_route = next(
        (
            route
            for route in app.routes
            if isinstance(route, APIRoute)
            and route.path == "/health"
            and "GET" in route.methods
        ),
        None,
    )

    assert health_route is not None, "Expected GET /health to be registered."

    result = health_route.endpoint()
    if inspect.isawaitable(result):
        result = asyncio.run(result)

    assert result == {"status": "ok"}, result
    print("HEALTH_ROUTE_OK")


if __name__ == "__main__":
    main()
