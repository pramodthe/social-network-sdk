# Repository Guidelines

## Project Structure & Module Organization

This repository is currently empty, so keep the structure simple as the SDK grows. Place implementation code under `src/`, public exports in `src/index.*`, tests under `tests/` or as `*.test.*`, and examples under `examples/`. Use `docs/` for contributor documentation and `assets/` only for static files.

Recommended layout:

```text
src/          SDK source modules
tests/        Unit and integration tests
examples/     Minimal runnable usage examples
docs/         Design notes and API documentation
```

## Build, Test, and Development Commands

No package manifest or build tool is present yet. When adding one, document commands here and keep them stable.

Expected commands for a JavaScript or TypeScript SDK:

```bash
npm install      # Install dependencies
npm run build    # Compile distributable output
npm test         # Run the test suite
npm run lint     # Check style and static analysis
```

If this becomes a non-Node project, replace these with the project’s actual toolchain commands.

## Coding Style & Naming Conventions

Prefer small modules with explicit exports. Use descriptive file names such as `client.ts`, `auth.ts`, or `profiles.test.ts`. Keep public APIs documented near their implementation. Use two-space indentation for TypeScript/JavaScript, `camelCase` for variables and functions, `PascalCase` for classes and types, and `UPPER_SNAKE_CASE` for constants.

Add a formatter and linter early, such as Prettier and ESLint, and avoid mixing formatting with feature work.

## Testing Guidelines

Add tests with each behavior change. Unit tests should cover pure logic and request construction; integration tests should cover SDK calls against mocked or local services. Name tests after the behavior, for example `client.test.ts` or `creates-profile.test.ts`.

Keep tests deterministic. Do not require live credentials unless the test is explicitly marked as integration-only and documented.

## Commit & Pull Request Guidelines

This directory is not currently a Git repository, so no local commit history is available. Use clear, imperative commit messages such as `Add profile client` or `Fix auth token refresh`.

Pull requests should include a summary, testing notes, linked issues when applicable, and screenshots or logs for user-visible changes. Keep PRs focused on one concern.

## Security & Configuration Tips

Never commit secrets, API keys, or local environment files. Use `.env.example` to document required variables and keep real values in `.env` or the deployment environment. Validate external inputs at SDK boundaries and avoid logging tokens or personally identifiable data.
