# Financial Manager — Agent Guide

Financial Manager is a personal finance application for tracking account balances, recording income and expenses, and reviewing financial activity over time.

Always start Codex from the `financial-manager/` workspace root. Keep the sole copies of `AGENTS.md` and the shared project documents in the root repository.

## Project state and target

- `backend/` contains the Laravel JSON API. `frontend/` contains the React SPA built with Vite. `docker/` contains the Docker Compose setup for local development with MySQL. Each component has its own Git repository.
- The approved target is a domain-oriented Laravel modular monolith using Eloquent and MySQL. Serve the first-party React SPA and API under the same origin with Laravel Sanctum session cookies and CSRF protection.

## Where to look

Read the sections relevant to the task and inspect the affected files before making changes.

| Task | Reference and responsibility |
| --- | --- |
| Product behavior, financial rules, or acceptance criteria | [REQUIREMENTS.md](REQUIREMENTS.md) defines the approved scope, requirement IDs, business rules, and acceptance scenarios. |
| Module ownership, API boundaries, stack, or deployment | [ARCHITECTURE.md](ARCHITECTURE.md) describes the [current setup](ARCHITECTURE.md#as-is), [approved target](ARCHITECTURE.md#to-be), and open technical decisions. Start with [module responsibilities](ARCHITECTURE.md#application-modules-and-responsibilities) when a change crosses domains. |
| Implementation, code review, or tests | [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) provides backend, frontend, persistence, and security conventions, plus the [development workflow](DEVELOPMENT_RULES.md#9-development-workflow) and [test expectations](DEVELOPMENT_RULES.md#tests). Its status is ready for final approval. |
| Local startup or environment troubleshooting | [docker/README.md](docker/README.md) documents setup and startup. Check the actual manifests, lockfiles, and Compose configuration when versions or runtime settings matter. |
| Changes spanning frontend and backend | Check the affected requirements, current callers, and [communication rules](ARCHITECTURE.md#synchronous-and-asynchronous-communication). Preserve compatibility and coordinate breaking changes explicitly. The contract format and validation workflow are planning items. |

## Constraints

- Keep changes within the requested task and the approved V1 scope, FR-001 through FR-040 and FR-054. Recurring entries and installments are in V1. Financial planning and AI are post-V1.
- Prefer simple, readable code and native Laravel and React features. Add abstractions or dependencies only for a concrete need. Keep code, identifiers, and technical documentation in English.
- Each backend module owns its business rules and persistence. Route every cross-module read or write through the owning module's Public API using in-process dependency injection. Keep dependencies acyclic and restrict direct access to models and tables to their owning module.
- Keep authoritative financial calculations and business rules in Laravel. Use exact two-decimal BRL amounts, follow the user's stored IANA time zone and the applicable date rules, and apply both effects of each transfer in a single database transaction.
- Enforce validation, authorization, and user ownership on the server for relevant reads and writes. Keep secrets out of version control and sensitive data out of logs.

## Workspace autonomy

- Carry out simple, safe operations within the `financial-manager/` workspace when they are needed for the requested task. This includes inspecting files and Git status, editing in-scope files, running local checks, and reviewing diffs.
- Get user approval for destructive operations, material architecture changes, work outside the requested scope, commits, pushes, and Docker infrastructure changes. Use authorization already granted for the specific action. Follow the workspace and tool permission requirements.

## Implementation and validation

1. Identify the applicable acceptance criteria. Verify the Git root and tracking status before making changes. Make the smallest coherent change and preserve unrelated work.
2. Review the change against the acceptance criteria and follow the [test expectations](DEVELOPMENT_RULES.md#tests). Use a dedicated MySQL database for persistence tests, separate from the development database within the same MySQL instance.
3. Any feature that reads or writes private user data must include isolation tests with at least two users, even when the task does not mention FR-006. See [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md#tests) for the required coverage.
4. Report the checks you ran and their results. Identify any checks that did not run and explain why.

## Conflicts and open decisions

- Report conflicting sources before changing the affected behavior. Approved product and architectural decisions take precedence over draft development conventions.
- Ask for approval before making a new architectural decision or defining a material product requirement. Resolve **TBD (Planning)** items before implementing the affected feature.
- Resolve **TBD (Implementation)** details using the simplest approach consistent with the approved decisions. Record consequential choices in the appropriate reference document.
