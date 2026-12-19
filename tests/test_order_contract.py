"""Contract testing — verify our Order API matches its OpenAPI spec.

This is the most powerful Microcks feature:
1. Microcks reads our Order Service OpenAPI spec
2. It sends the example requests from the spec to our running Flask app
3. It checks that our responses match the spec (status codes, schemas)

If our API drifts from the spec, these tests catch it.
"""

import threading
import time

import pytest
import requests

from microcks_testcontainers import TestRequest, TestRunnerType

APP_PORT = 5555


def wait_until_healthy(url: str, timeout: float = 10.0) -> None:
    """Poll the health endpoint until Flask answers, instead of sleeping."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if requests.get(url, timeout=1).ok:
                return
        except requests.ConnectionError:
            pass
        time.sleep(0.1)
    raise RuntimeError(f"Flask did not answer on {url} within {timeout}s")


def broken_promises(result) -> list[str]:
    """One readable line per spec example that our API failed to honour."""
    return [
        f"  {case.operation_name} · example '{step.request_name}': {step.message.strip()}"
        for case in result.test_case_results
        for step in case.test_step_results
        if not step.success
    ]


@pytest.mark.integration
class TestOrderServiceContract:

    def test_openapi_contract(self, flask_app, microcks):
        """Verify our Flask app conforms to the Order Service OpenAPI spec.

        Steps:
        1. Start our Flask app on a local port
        2. Tell Microcks to test our app against the spec
        3. Assert the contract test passes
        """
        # Start Flask on a background thread so Microcks can reach it
        server = threading.Thread(
            target=lambda: flask_app.run(host="0.0.0.0", port=APP_PORT, use_reloader=False),
            daemon=True,
        )
        server.start()
        wait_until_healthy(f"http://localhost:{APP_PORT}/health")

        # Microcks tests our app against the spec.
        # The test endpoint must be reachable from INSIDE the Docker network.
        # "host.docker.internal" is a special hostname that resolves
        # to the host machine from inside a Docker container. Docker Desktop
        # provides it; on Linux, conftest.py maps it to the host gateway.
        result = microcks.test_endpoint(
            TestRequest(
                service_id="Order Service API:0.1.0",
                runner_type=TestRunnerType.OPEN_API_SCHEMA,
                test_endpoint=f"http://host.docker.internal:{APP_PORT}/api",
                timeout=5000,
            )
        )

        # Say which example broke the contract and why, without a traceback.
        broken = broken_promises(result)
        if broken:
            pytest.fail(
                "Contract broken: the API no longer matches order-service-openapi.yaml\n"
                + "\n".join(broken),
                pytrace=False,
            )

        assert result.success is True
        assert len(result.test_case_results) > 0
