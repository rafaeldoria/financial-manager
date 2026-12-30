# Financial Manager — Agent Guide

Financial Manager is a personal finance application for tracking account balances, recording income and expenses, and reviewing financial activity over time.

Always start Codex from the `financial-manager/` workspace root. Keep the sole copies of `AGENTS.md` and the shared project documents in the root repository.

## Project state and target

- `backend/` contains the Laravel JSON API. `frontend/` contains the React SPA built with Vite. `docker/` contains the Docker Compose setup for local development with PostgreSQL 17. Each component has its own Git repository.
- The approved target is a domain-oriented Laravel modular monolith using Eloquent and PostgreSQL. Serve the first-party React SPA and API under the same origin with Laravel Sanctum session cookies and CSRF protection.

## Where to look

Read the sections relevant to the task and inspect the affected files before making changes.

| Task | Reference and responsibility |
| --- | --- |
| Development task and status | [TASKS.md](TASKS.md) organizes implementation work by task ID. |
| Product behavior, financial rules, or acceptance criteria | [REQUIREMENTS.md](REQUIREMENTS.md) defines the approved scope, requirement IDs, business rules, and acceptance scenarios. |
| Module ownership, API boundaries, stack, or deployment | [ARCHITECTURE.md](ARCHITECTURE.md) describes the [current setup](ARCHITECTURE.md#as-is), [approved target](ARCHITECTURE.md#to-be), and open technical decisions. Start with [module responsibilities](ARCHITECTURE.md#application-modules-and-responsibilities) when a change crosses domains. |
| Implementation, code review, or tests | [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) provides backend, frontend, persistence, and security conventions, plus the [development workflow](DEVELOPMENT_RULES.md#9-development-workflow) and [test expectations](DEVELOPMENT_RULES.md#tests). Its status is ready for final approval. |
| Frontend tasks and reviews | Read [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) before working on or reviewing the frontend. It defines the visual foundation and shared UI patterns. |
| Local startup or environment troubleshooting | [docker/README.md](docker/README.md) documents setup and startup. Check the actual manifests, lockfiles, and Compose configuration when versions or runtime settings matter. |
| Changes spanning frontend and backend | Check the affected requirements, current callers, and [communication rules](ARCHITECTURE.md#synchronous-and-asynchronous-communication). Preserve compatibility and coordinate breaking changes explicitly. The contract format and validation workflow are planning items. |

## Constraints

- Keep changes within the requested task and the approved V1 scope, FR-001 through FR-040 and FR-054. Recurring entries and installments are in V1. Financial planning and AI are post-V1.
- Prefer simple, readable code and native Laravel and React features. Add abstractions or dependencies only for a concrete need. Keep code, identifiers, and technical documentation in English.
- Each backend module owns its business rules and persistence. Route every cross-module read or write through the owning module's Public API using in-process dependency injection. Keep dependencies acyclic and restrict direct access to models and tables to their owning module.
- Keep authoritative financial calculations and business rules in Laravel. Use exact two-decimal BRL amounts, follow the user's stored IANA time zone and the applicable date rules, and apply both effects of each transfer in a single database transaction.
- Enforce validation, authorization, and user ownership on the server for relevant reads and writes. Keep secrets out of version control and sensitive data out of logs.

## Workspace autonomy

- Make simple, safe, reversible technical decisions within the requested scope and carry out the resulting work autonomously. Preserve and isolate preexisting changes. Record consequential technical decisions in the appropriate project reference.
- Ask the user to resolve undefined business decisions, approve material architecture changes or destructive operations, and address risks that cannot be resolved safely. Obtain authorization before expanding scope, committing, or pushing. Use authorization already granted for the specific action, and follow workspace and tool permissions.
- A request to execute a task with commit, push, and pull request authorizes those operations for that task, so do not ask for them again. It does not authorize merges, destructive operations, production access, or infrastructure changes.

## Implementation and validation

1. Identify the applicable acceptance criteria. Verify the Git root and tracking status before making changes. Make the smallest coherent change and preserve unrelated work.
2. Review the change against the acceptance criteria and follow the [test expectations](DEVELOPMENT_RULES.md#tests). Use a dedicated PostgreSQL database and a non-superuser test role for persistence tests, separate from the development database within the same PostgreSQL instance. The test role must not reach the development database.
3. Any feature that reads or writes private user data must include isolation tests with at least two users, even when the task does not mention FR-006. See [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md#tests) for the required coverage.
4. Report the checks you ran and their results. Identify any checks that did not run and explain why.

## Backlog workflow

Choose one delivery mode at the start of the requested work. **Individual** handles one task through delivery before another begins. **Consolidated** handles multiple requested tasks from the same module sequentially, with implementation, validation, and applicable reviews completed for each task before proceeding. In consolidated mode, get one human approval for the combined delivery after all task reviews and validations pass. Preserve each task's ID and review/test results in the task records or delivery notes.

1. Find the requested task by ID in [TASKS.md](TASKS.md). Read its scope, dependencies, and acceptance criteria. Consult the relevant requirements, architecture, development rules, and affected code. Confirm dependencies are complete and resolve applicable planning decisions before implementation.
2. Set the task to `In Progress` when implementation begins. Implement only its scope.
3. Run the required tests and validations, then obtain approval from the applicable reviewers under [Code review](#code-review).
4. In individual mode, follow [Task delivery](#task-delivery) before starting another task. In consolidated mode, proceed to the next explicitly requested task in the same module after the current task passes its validations and reviews. Deliver the combined work under [Task delivery](#task-delivery) after all requested tasks pass. Do not start tasks outside the requested set.

## Code review

After implementation and the applicable validations, ask Codex to delegate the review to `backend-reviewer` for changes in `backend/` and `frontend-reviewer` for changes in `frontend/`. Invoke only reviewers for components changed by the task. Pass the task scope, the component's diff or base ref, and the validation results, including any checks that could not run. Each component has its own Git diff. From the workspace root, use `git -C backend` or `git -C frontend` and include new task files and staged changes as applicable. Exclude unrelated work.

Wait for the relevant reviewers before marking the task complete. Fix `BLOCKING` findings, rerun the applicable validations, and ask the affected reviewer to review the updated diff. `WARNING` and `SUGGESTION` findings do not prevent approval.

### Instructions for both reviewers

- Review the scoped implementation diff first. Consult callers, tests, and the relevant project references above as needed. Ground findings in approved requirements, architecture, existing conventions, and observable behavior. Stay in review mode and leave workspace files untouched.
- Apply KISS, DRY, and YAGNI pragmatically. Prefer readable, maintainable code and reuse that serves a current need. Flag unnecessary duplication, premature abstractions, unnecessary dependencies, and out-of-scope implementation when you can explain their impact.
- Look for security issues, performance problems, regressions, and missing relevant tests. Consider the validation results and avoid repeating findings already reported by automated tools. Keep unrelated refactors and personal preferences out of the review.
- List findings in severity order. For each, give its severity, workspace-relative file and line, the problem and concrete evidence, the impact, and the simplest recommended fix. Use `BLOCKING` for a concrete issue that must be fixed before delivery, `WARNING` for a relevant issue that can ship, and `SUGGESTION` for an optional improvement.
- Use `CHANGES REQUESTED` as the final verdict when at least one finding is `BLOCKING`. Otherwise, use `APPROVED`, including when there are no findings. State any material gaps in what you could verify.

### Manual invocation

Start a new Codex session from the workspace root and ask for the relevant agent by name. For example, `Use backend-reviewer to review the Identity changes in backend against HEAD. Here are the PHPUnit, Pint, and Larastan results: …` For a frontend change, ask for `frontend-reviewer` and provide the applicable frontend checks. The project agent definitions are in [`.codex/agents/`](.codex/agents/).

## Task delivery

When commit and push are in scope, automatically use [`commit-and-push`](.agents/skills/commit-and-push/SKILL.md) after all applicable reviewers return `APPROVED` and all required tests and validations pass for the final task changes. Follow the authorization rules under [Workspace autonomy](#workspace-autonomy).

In consolidated mode, do not create or reconstruct a branch or commit for each task. Use one task branch per affected repository and one commit per repository for the combined module changes. Before delivery, confirm the final per-repository diff contains only the requested task scopes and matches the reviewed and validated changes. Existing approvals and checks remain valid when the code is unchanged and the task-level traceability confirms they cover the final diff. Include the task IDs in the commit message or body and in the backlog delivery record. Update the backlog and commit the root changes as part of the same consolidated delivery.

For backlog tasks, prepare the `Done` update after implementation, required validations, reviewer approvals, and any required delivery of component changes. Validate the final status edit and include it in the task's planned root repository commit, together with any other root changes for the task.

Treat `Done` as final only after verifying the required commits and pushes, including delivery of the root status update. While authorization is pending or a required commit or push has failed or remains unverified, report the task as `In Progress` and state what remains. If the commit succeeded but the push failed, keep the local commit, report its hash, and follow the skill's retry checks before pushing it again.

## Conflicts and open decisions

- Report conflicting sources before changing the affected behavior. Approved product and architectural decisions take precedence over draft development conventions.
- Resolve applicable **TBD (Planning)** and **TBD (Implementation)** items before implementing the affected behavior. Apply [Workspace autonomy](#workspace-autonomy) to determine which decisions require user input.
