# Contributing

Thanks for taking a look at HiveProtocol. This project is early, so the most
valuable contributions are precise bug reports, conformance gaps, schema/model
alignment fixes, and reference implementation improvements.

## Development Setup

```bash
cd hive-protocol
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,reference]"
```

## Checks

Run these before opening a pull request:

```bash
ruff format --check .
ruff check .
pytest
python -m build
```

## Protocol Changes

Protocol-facing changes must stay synchronized across:

- `hive-protocol/spec/`
- `hive-protocol/schemas/v0.1/`
- `hive-protocol/src/hiveprotocol/`
- `hive-protocol/examples/payloads/`
- `hive-protocol/tests/`

If you change wire format, enum semantics, disclosure behavior, or lifecycle
transitions, update the specification first and add tests that prove the behavior.

## Pull Requests

Please include:

- A short summary of the change.
- Any protocol compatibility impact.
- Test results.
- Links to related issues or spec discussion when applicable.

Keep pull requests focused. It is much easier to review one protocol behavior at a
time than a large bundle of unrelated improvements.
