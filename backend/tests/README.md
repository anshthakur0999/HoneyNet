# Backend Test Suite

Comprehensive test suite for the IoT Honeypot Network backend API.

## Test Structure

```
tests/
├── conftest.py              # Shared fixtures and test configuration
├── test_routers/            # API endpoint tests
│   ├── test_honeypots.py    # Honeypot management endpoints
│   ├── test_attacks.py      # Attack event endpoints
│   └── test_analytics.py    # Analytics and dashboard endpoints
├── test_services/           # Service layer tests
│   ├── test_attack_logger.py    # Attack logging service
│   └── test_docker_manager.py   # Docker container management
├── test_models/             # Database model tests
│   └── test_models.py       # SQLAlchemy models
└── test_integration/        # Integration tests
    └── (future WebSocket tests)
```

## Installation

Install test dependencies:

```bash
pip install -r requirements-test.txt
```

## Running Tests

### Run all tests
```bash
pytest
```

### Run with coverage
```bash
pytest --cov=app --cov-report=html --cov-report=term
```

### Run specific test file
```bash
pytest tests/test_routers/test_honeypots.py
```

### Run specific test class
```bash
pytest tests/test_routers/test_honeypots.py::TestHoneypotsRouter
```

### Run specific test
```bash
pytest tests/test_routers/test_honeypots.py::TestHoneypotsRouter::test_create_honeypot
```

### Run tests by marker
```bash
pytest -m asyncio
pytest -m unit
pytest -m integration
```

### Run with verbose output
```bash
pytest -v
```

### Run with output capture disabled (see print statements)
```bash
pytest -s
```

## Test Coverage

The test suite covers:

### API Endpoints (test_routers/)
- ✅ Honeypot CRUD operations
- ✅ Honeypot start/stop operations
- ✅ Container log retrieval
- ✅ Attack event logging and retrieval
- ✅ Attack filtering and pagination
- ✅ Attacker profile management
- ✅ Dashboard analytics
- ✅ Geographic distribution
- ✅ Attack type statistics
- ✅ Time-based analytics

### Services (test_services/)
- ✅ Attack event logging
- ✅ Attacker profile creation and updates
- ✅ Threat score calculation
- ✅ Geolocation detection
- ✅ Docker container lifecycle management
- ✅ Container status monitoring
- ✅ Image building
- ✅ Orphaned container cleanup

### Models (test_models/)
- ✅ Honeypot model CRUD
- ✅ Attack event model CRUD
- ✅ Attacker profile model
- ✅ System log model
- ✅ Cascade delete operations
- ✅ Enum types (HoneypotType, HoneypotStatus)

### Test Scenarios
- ✅ Positive test cases (happy path)
- ✅ Negative test cases (error handling)
- ✅ Input validation (Pydantic schemas)
- ✅ HTTP status codes (200, 201, 400, 404, 422, 500)
- ✅ Database transactions and rollback
- ✅ Mocked external dependencies (Docker, Redis)
- ✅ Parametrized tests for multiple scenarios

## Fixtures

### Database Fixtures
- `async_engine` - Async SQLAlchemy engine with in-memory SQLite
- `async_session` - Async database session with transaction rollback
- `sample_honeypot` - Pre-created honeypot for testing
- `sample_attack_event` - Pre-created attack event for testing

### Client Fixtures
- `client` - AsyncClient for API testing with dependency overrides
- `test_settings` - Test configuration settings

### Mock Fixtures
- `mock_docker_client` - Mocked Docker client for container operations

## Writing New Tests

### Example Test Structure

```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
class TestMyFeature:
    """Test cases for my feature."""
    
    async def test_my_endpoint(self, client: AsyncClient):
        """Test description."""
        response = await client.get("/api/my-endpoint")
        assert response.status_code == 200
        assert response.json()["key"] == "value"
    
    @pytest.mark.parametrize("input,expected", [
        ("value1", "result1"),
        ("value2", "result2"),
    ])
    async def test_with_parameters(self, client: AsyncClient, input, expected):
        """Test with multiple scenarios."""
        response = await client.post("/api/endpoint", json={"input": input})
        assert response.json()["result"] == expected
```

## Continuous Integration

Tests are designed to run in CI/CD pipelines:
- No external dependencies required (uses in-memory SQLite)
- Docker operations are mocked
- Fast execution time
- Deterministic results

## Troubleshooting

### Import errors
Make sure you're running pytest from the `backend/` directory:
```bash
cd backend
pytest
```

### Async warnings
The `pytest.ini` file configures `asyncio_mode = auto` to handle async tests properly.

### Database errors
Tests use in-memory SQLite with transaction rollback, so each test is isolated.

