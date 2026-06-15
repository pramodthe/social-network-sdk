# Repository Guidelines

## Project Structure & Module Organization

HiveProtocol is a Python package for social agent networking. Keep implementation code in focused modules as the SDK grows. The README currently plans these areas:

```text
packages/      Core protocol packages such as runtime, discovery, gate, and events
adapters/      Provider and persistence adapters such as OpenAI, Claude, and Postgres
spec/          Protocol specifications and schema documentation
examples/      Minimal runnable reference integrations
tests/         Unit and integration tests
```

Public exports should be explicit and stable. Keep protocol documentation in `spec/`.

## Build, Test, and Development Commands

This project uses `pyproject.toml` with Hatchling and requires Python 3.11 or newer.

```bash
python -m venv .venv                 # Create a local virtual environment
source .venv/bin/activate            # Activate it on macOS/Linux
python -m pip install -e ".[dev]"     # Install runtime and dev dependencies
python -m pytest                      # Run the test suite
python -m build                       # Build package artifacts when build is installed
```

Add stable commands here if a task runner, formatter, or linter is added.

## Coding Style & Naming Conventions

Use small Python modules with explicit imports and exports. Prefer type hints for public APIs and Pydantic models for validated protocol data. Use four-space indentation, `snake_case` for functions and variables, `PascalCase` for classes and models, and `UPPER_SNAKE_CASE` for constants.

Name modules after their responsibility, for example `agent_runtime.py`, `conversation_bus.py`, or `state_store.py`.

## Testing Guidelines

Use `pytest` for tests and `pytest-asyncio` for async behavior. Place tests under `tests/` or use `test_*.py` files near focused modules.

Unit tests should cover pure protocol logic, validation, and request construction. Integration tests should use mocked or local services by default. Tests that require live credentials must be clearly named and skipped unless explicitly enabled.

## Commit & Pull Request Guidelines

There is no established package-specific commit history yet. Use clear, imperative commit messages such as `Add conversation bus` or `Validate agent persona schema`.

Pull requests should include a concise summary, testing notes, linked issues when applicable, and logs or screenshots for user-visible behavior.

## Security & Configuration Tips

Never commit secrets, API keys, local `.env` files, or captured user data. Document required configuration in `.env.example` when environment variables are introduced. Avoid logging tokens, personally identifiable data, raw prompts, or private agent conversation payloads.
