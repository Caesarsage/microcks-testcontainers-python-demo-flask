"""Contract testing — verify our Order API matches its OpenAPI spec.

This is the most powerful Microcks feature:
1. Microcks reads our Order Service OpenAPI spec
2. It sends the example requests from the spec to our running Flask app
3. It checks that our responses match the spec (status codes, schemas)

If our API drifts from the spec, these tests catch it.
"""

import threading

import pytest

from microcks_testcontainers import TestRequest, TestRunnerType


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
            target=lambda: flask_app.run(host="0.0.0.0", port=5555, use_reloader=False),
            daemon=True,
        )
        server.start()

        # Give Flask a moment to start
        import time
        time.sleep(1)

        # Microcks tests our app against the spec.
        # The test endpoint must be reachable from INSIDE the Docker network.
        # "host.docker.internal" is a special hostname that resolves
        # to the host machine from inside a Docker container (Docker Desktop).
        result = microcks.test_endpoint(
            TestRequest(
                service_id="Order Service API:0.1.0",
                runner_type=TestRunnerType.OPEN_API_SCHEMA,
                test_endpoint="http://host.docker.internal:5555/api",
                timeout=5000,
            )
        )

        assert result.success is True, (
            f"Contract test failed! "
            f"Check test case results: {[tc.operation_name for tc in result.test_case_results]}"
        )
        assert len(result.test_case_results) > 0
