# Financial Manager — Development Rules

> Status: Ready for final approval.

## 1. Purpose and sources of truth

These rules guide human developers and coding agents working on Financial Manager. They complement, rather than replace, the approved `REQUIREMENTS.md` (product behavior) and `ARCHITECTURE.md` (architecture and technical decisions).

- Preserve the approved V1 scope and business rules. Do not reinterpret requirements or silently resolve material product or architectural decisions.
- Resolve Planning TBDs before implementing the affected feature; resolve Implementation TBDs using the simplest suitable approach. Record consequential choices in the appropriate document.
- If sources conflict, report the conflict before changing the affected behavior. Do not treat a draft convention in this file as overriding an approved decision.

## 2. Engineering principles

- Prefer simplicity, readability, explicit behavior and maintainability over architectural purity.
- Stay close to Laravel and React conventions and the dependencies already installed.
- Organize business functionality by domain, with cohesive modules and clear responsibilities.
- Use SOLID, DRY and separation of concerns pragmatically. Avoid premature abstraction; duplication is preferable to an incorrect abstraction.
- Do not introduce full DDD, Clean Architecture, hexagonal architecture, CQRS, event sourcing, microservices or a custom framework merely to follow a pattern.
- A simple endpoint should not require a chain of interfaces, repositories, DTOs and services without a concrete reason.
- Add a layer, dependency or design pattern only when it solves an identified problem.
- Keep code, identifiers and technical documentation in English. Follow the existing project's formatting and naming conventions.

## 3. Backend — Laravel modular monolith

### Module boundaries and layout

Each module owns its business rules and persistence. Use the domain responsibilities in [Architecture](ARCHITECTURE.md#application-modules-and-responsibilities). Every cross-module read or write goes through the owning module's Public API. Direct access to another module's models, tables, or internal implementation is prohibited. Circular dependencies are prohibited.

Start with `app/Modules/{ModuleName}`. Create `Http/Controllers`, `Http/Requests`, `Models`, `Actions`, `Services`, or `PublicApi` only as a module needs them. Keep routes, migrations, configuration, and tests in conventional Laravel locations. A module can use Laravel's existing providers. Validate directory layout and placement of public operations in the first cross-domain flow. Use native Laravel features without external modularization packages initially.

### Component responsibilities

| Component | Responsibility |
| --- | --- |
| Form Request | Validate and normalize HTTP input. |
| Controller | Receive the HTTP request, coordinate execution and return the response. |
| Action or Service | Implement a business operation and enforce its invariants for Controllers, Jobs, and authorized module callers. |
| Model and Eloquent | Handle persistence, relationships, casts, and queries within the owning module. |
| Policy or Gate | Authorize access to resources and operations. |

Simple CRUD can use Eloquent directly within the owning module while enforcing authorization and user isolation. Centralize complex rules and financial invariants in the owning operation so every caller receives the same checks. Introduce an Action, Service, query object, repository, or other abstraction only when the operation warrants it.

## 4. Module communication and integrations

- For synchronous calls between modules, use Public API + Dependency Injection. Call authorized public operations in-process through Laravel's service container. The container can inject a concrete class directly. Introduce an interface or binding only when needed.
- Use Laravel Events when other parts of the application need notification. Use Queues when work needs asynchronous execution. Keep financial operations requiring immediate consistency synchronous.
- Dispatch queued work that depends on committed data after commit. Make retryable side effects safe to repeat and define failure handling proportionate to the use case.
- Isolate external integrations behind a focused client or adapter when this improves testability or limits coupling.

## 5. Persistence and financial correctness

- Use PostgreSQL and Eloquent by default. Use migrations for schema changes; enforce integrity with appropriate database constraints and indexes, and index foreign key columns that queries use, since PostgreSQL does not create those indexes. Avoid raw SQL unless there is a clear benefit; when needed, write it for PostgreSQL only.
- Emails are unique regardless of case through a unique index on `lower(email)`. Store and look up emails in lowercase at every entry point. Description search ignores case and accents through `Entry::descriptionContains`, which escapes `%` and `_`.
- Use exact monetary representations (e.g. integer cents or fixed-precision decimals), never binary floating-point arithmetic for authoritative monetary calculations. Follow the approved BRL-only, two-decimal V1 rules.
- Keep financial calculations in the Laravel core. Do not duplicate authoritative rules in React or in the AI layer.
- Reuse queries, filters, and business rules when current features share their purpose and constraints. Preserve distinct rules such as the dates used for history and projections. Extract shared code when a current use case warrants it.
- Keep projected and actual amounts distinct. Respect the approved rules for outstanding items, recurring entries, installments, archived accounts, corrections and transfers. See `REQUIREMENTS.md` for the complete behavior and acceptance criteria.
- Use database transactions for atomic operations. Create, edit, or delete a transfer and apply both account effects in one transaction. Protect concurrent writes against lost updates and duplicate occurrences.
- Resolve today's date, the current time, and the business time zone in one shared helper, never in scattered `now()` or `config()` calls.
- Preserve the approved user timezone and date semantics. Treat business dates as dates where no time of day is needed; handle timestamp boundaries consistently with the user's stored IANA timezone.
- Avoid N+1 queries and unbounded reads; paginate interactive histories.
- Do not decide in advance whether balances must be stored or derived, or how future occurrences must be materialized. Select balance persistence during implementation and the occurrence generation strategy during planning.

## 6. API, authentication and security

- Use conventional Laravel HTTP routing, validation, status codes and consistent response/error shapes. Adopt the API conventions agreed during implementation planning; do not invent a custom protocol.
- Treat all client input as untrusted. Enforce validation, authorization and business invariants on the server regardless of client-side checks.
- Use the approved Laravel Sanctum SPA authentication with sessions, cookies and CSRF protection, using the approved same-origin deployment. Do not introduce JWT, custom token flows or custom authentication mechanisms without a new approved requirement.
- Follow the approved email/password, verified-email and password-recovery rules. Prefer Laravel-provided mechanisms.
- Enforce user ownership on every relevant read and write, including direct resource IDs, filters, relationships and both accounts of a transfer. Do not trust a client-supplied user ID as proof of ownership.
- Use framework protection against injection, mass-assignment vulnerabilities and common web attacks.
- Handle database exceptions once in `bootstrap/app.php`: log only the error codes and never render SQL, bindings, or exception details. Do not add per-controller `try/catch` for this.
- Rate-limit authentication by address and by account, and rate-limit authenticated API traffic per user, with Laravel's native limiters. Configure trusted proxies and secure session cookies explicitly for production.
- Keep credentials and secrets outside version control. Never log passwords, session cookies, credentials or unnecessary financial/personal information. Return safe errors to clients and retain useful diagnostic context internally.
- Preserve API compatibility between independently versioned frontend and backend. Coordinate breaking changes explicitly; the detailed contract format remains a planning decision.

## 7. Frontend — React

- Follow the existing React toolchain and use a pragmatic feature/domain-oriented organization when it improves cohesion. Confirm the concrete folder structure and conventions against the repository before adopting them.
- Keep components focused on presentation and interaction. Extract reusable components, hooks and API clients only when the behavior warrants reuse or separation.
- Centralize reusable HTTP/authentication behavior without building an unnecessary abstraction framework. Components call the API only through the shared client, which owns CSRF, `X-Session-Context`, status classification (401, 403, 404, 409/419, 422, 429 with `Retry-After`, other failures) and URLs. The SPA stays same-origin and has no API base URL setting.
- Never resend a financial write automatically after an unknown outcome. A creation carries a client-generated `submission_id` that is reused for retries of the same submission and replaced only when the server reports it belongs to different details.
- Show a refusal that needs the user's decision (for example `negative_balance`) as a confirmation, and resend with the confirmation. Never treat a refusal as success, and never show an incomplete projection as final.
- Share formatting (money, dates, business time zone), page states, dialogs, and class strings instead of copying them per page. Remove unused code, styles, and assets in the change that makes them unused.
- Treat the backend as the authority for financial values, permissions and business validation. Client-side calculations and validation may support interaction, but must not override server results.
- Handle loading, empty, success and error states. Prevent accidental duplicate submissions and show required confirmation/warning flows.
- Follow the [design system](DESIGN_SYSTEM.md) for visual consistency and accessibility. Reuse existing tokens, layouts, and components before introducing new variants or page-specific styles.
- Add state management libraries, UI frameworks, and other dependencies only for an identified need. Prefer permissive licenses such as MIT.

## 8. AI boundary

- Keep the AI layer logically separate from the deterministic financial core. V1 core features must work without an LLM or AI service.
- AI must use explicit application capabilities to access financial information; it must not bypass authorization or business invariants through direct database writes.
- Prefer read-only capabilities during initial AI exploration. For future AI-assisted writes, obtain user confirmation and execute changes through the same authorized core operations used by ordinary application requests.
- Treat model output and retrieved content as untrusted. Validate inputs and outputs at the application boundary. Never use generated text as the authoritative source of balances or financial rules.
- Do not add AI frameworks or infrastructure before the relevant roadmap increment. Keep AI-specific dependencies out of unrelated business modules where practical.

## 9. Development workflow

1. **Understand.** Read the relevant requirements, architecture, development rules, and repository instructions. Identify acceptance criteria and verify the actual Git root and tracking status before implementing or versioning changes.
2. **Plan.** Choose the simplest solution that meets the requirement. Simple tasks need no formal plan. Resolve material product or architecture decisions with the user and handle low-impact implementation choices within the approved constraints.
3. **Implement.** Make the smallest coherent change. Preserve unrelated work and keep refactoring within scope. Keep environment setup reproducible and shared configuration free of secrets and machine-specific paths. Coordinate changes across repositories. Obtain authorization for Git commits, pushes, destructive operations, or changes to Docker infrastructure.
4. **Validate.** Review the diff against the acceptance criteria, run relevant project checks, and check for regressions. Cover bug fixes with regression tests. Use the test strategy below. GitHub Actions runs the backend and frontend validation jobs independently on pull requests targeting `main` and on pushes to `main`. Require `Backend validation` in the backend repository and `Frontend validation` in the frontend repository before merging. Run applicable Playwright checks locally.
5. **Conclude.** Summarize changes and validation results. Identify any check that could not run and explain why. Update documentation only when behavior, setup, or an approved decision has changed in a way readers need to know.

### Tests

- Use PHPUnit and native Laravel testing features. Use database-free unit tests for isolated rules and Laravel feature tests for API behavior. Every test that depends on persistence uses a dedicated PostgreSQL test database and a non-superuser role isolated from development. Tests that commit rows clean up with `DELETE` in foreign-key order and keep the global categories seeded by the migrations; do not truncate with `CASCADE`. See the [backend test setup](backend/README.md#tests). V1 has no minimum coverage percentage.
- Prioritize financial rules, balances, transfers, atomicity, integrity, and concurrency in critical writes. Cover invalid inputs and failure paths, and test dates, precision, schedules, and historical corrections when affected.
- Derive expected values from the approved requirements and acceptance criteria, never from the current output, and check that a critical test fails when its rule is broken. Test lock-dependent writes with real concurrent PostgreSQL connections in separate processes, not with sequential calls.
- Share fixtures and sign-in helpers through `tests/Concerns` instead of copying them between test classes.
- Test authentication and authorization. For features subject to FR-006, use at least two users and verify isolation on the relevant API reads and writes, including requests that supply another user's IDs.
- Frontend: use Vitest and React Testing Library (`npm test`), which run in the frontend CI job along with lint and build. Playwright stays local and outside CI. Replace `fetch` with the shared fake API and assert the requests sent and each documented answer; do not mock the modules under test.
- Frontend tests derive expected values from the requirements and the backend contract, never from current output. Cover positive, negative, and boundary cases and the states loading, error, success, and empty. A behavior change needs a test that fails when its rule is broken: check this by temporarily breaking the rule. Avoid snapshots, assertions on internal state, and coverage targets.
- Cover for every affected flow: each HTTP status it can receive (including 429 and its wait), confirmation of negative balances for creation, edit, and deletion across one or several accounts, duplicate submissions and retries with the same `submission_id`, stale responses after navigation, and session changes between tabs.
- Use the project's existing lint, format, type, build, and test tools as applicable. Agree on new tooling only when needed.
