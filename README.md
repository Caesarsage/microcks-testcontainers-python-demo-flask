# Flask + Microcks Testcontainers Demo

A simple Order Service built with Flask, demonstrating how to use `microcks-testcontainers` for:
- **Mocking** third-party APIs (Pastry API) during tests
- **Contract testing** your own API against its OpenAPI specification

## The Application

An Order Service that:
1. Receives order requests via `POST /api/orders`
2. Calls an external **Pastry API** to check if products are available
3. Returns the created order (201) or an error if a product is unavailable (422)

## Project Structure

```
flask-demo/
├── .github/workflows/
│   └── contract-tests.yml  # Runs the same tests on every pull request
├── app/
│   ├── main.py            # Flask app factory and routes
│   ├── models.py           # Order, Pastry, ProductQuantity dataclasses
│   ├── order_service.py    # Business logic (availability checks)
│   └── pastry_client.py    # HTTP client for the Pastry API
├── tests/
│   ├── conftest.py              # Microcks container + Flask fixtures
│   ├── test_pastry_client.py    # Test the Pastry API client against mock
│   ├── test_order_api.py        # Test the Order API endpoints
│   └── test_order_contract.py   # Contract test: does our API match the spec?
└── test-resources/
    ├── order-service-openapi.yaml            # Our API spec
    └── third-parties/
        └── apipastries-openapi.yaml          # Third-party Pastry API spec
```

## Running

You need Python 3.10+ and a running Docker.

```bash
# Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-test.txt

# Run the tests (a throwaway Microcks container starts and stops by itself)
pytest -v -m integration

# Run the app locally (needs a real Pastry API or Microcks running)
python -m app.main
```

The first run pulls the Microcks image, so it takes about a minute. Later runs take a few seconds.

## Break the contract yourself

This is the demo from the talk *Break the Contract, Not Production*.

1. In `app/models.py`, rename the `"customerId"` key in `Order.to_dict()` to `"customer_id"`.
2. In `tests/test_order_api.py`, update the assertion to `data["customer_id"]`, as you would when "fixing" the test after a rename.
3. Run the tests again:

   ```bash
   pytest -v -m integration
   ```

Our own tests pass, because we changed them together with the code. The contract test fails, because the OpenAPI spec still promises `customerId`:

```
Contract broken: the API no longer matches order-service-openapi.yaml
  POST /orders · example 'valid_order': required property 'customerId' not found
```

To undo the change:

```bash
git restore app/models.py tests/test_order_api.py
```

## Inspecting results in the Microcks UI

By default the Microcks container is removed when the tests end. Set `KEEP_MICROCKS=1` to leave it running on port 8585:

```bash
KEEP_MICROCKS=1 pytest -v -m integration
```

The test summary prints the UI address and a direct link to the contract test result, where you can see each request Microcks sent, the response it got, and why it failed. Remove the container when you are done:

```bash
docker rm -f microcks-demo
```

## Continuous integration

`.github/workflows/contract-tests.yml` runs the same tests on every pull request. GitHub's Ubuntu runners have Docker preinstalled, so there is no Microcks server to host. Make the `contract-tests` check required in your branch protection rules so a broken contract cannot be merged.

On Linux, a container cannot resolve `host.docker.internal` by default. `tests/conftest.py` maps it to the host gateway so Microcks can call the Flask app on the runner.
