# Financial Manager Architecture

## AS-IS

`backend/`, `frontend/`, and `docker/` are independent Git repositories. The backend and frontend repositories each track their source, manifest, and lockfile. The root repository tracks shared documentation and global agent instructions and ignores all three component directories. [Repository setup](README.md#repository-setup) · [Root ignore rules](.gitignore) · [Local development guide](docker/README.md)

### Technology stack

Versions below come from manifests, lockfiles, and local Docker configuration. On 2026-11-30, `docker ps` listed no running containers and Docker Compose could not access the daemon socket. The versions actually running in the project remain unverified.

| Component | Declared or resolved version | Source |
| --- | --- | --- |
| PHP and Composer | PHP `^8.3` in the manifest. Locked Symfony packages require PHP `>=8.4.1`, excluding PHP 8.3 and 8.4.0 despite the manifest constraint. Docker defaults to `php:cli` and uses `composer:2`. | [Manifest](backend/composer.json), [lockfile](backend/composer.lock), [Dockerfile](docker/backend.Dockerfile) |
| Laravel | `^13.17` declared and `13.44.1` resolved. | [Manifest](backend/composer.json), [lockfile](backend/composer.lock) |
| React frontend | JavaScript with JSX. React and React DOM `19.3.1`, Vite `8.3.8`, and the Vite React plugin `6.3.0`. | [Manifest](frontend/package.json), [lockfile](frontend/package-lock.json) |
| Node.js and npm | The frontend image uses `node:lts-bookworm-slim` and runs `npm ci`. Vite requires Node `^20.19.0` or `>=22.12.0`. The image leaves the exact Node and npm versions floating. | [Dockerfile](docker/frontend.Dockerfile), [lockfile](frontend/package-lock.json) |
| Database | PostgreSQL 17 with the pinned `postgres:17-alpine` image, locally and in CI. Laravel connects through `pdo_pgsql`. | [Compose](docker/compose.yaml), [Dockerfile](docker/backend.Dockerfile), [environment example](backend/.env.example) |
| Local orchestration | Docker Compose. The CLI available during review was `5.8.1`. | [Compose](docker/compose.yaml) |
| Development tools | PHPUnit `12.5.45`, Laravel Pint `1.32.3`, Larastan `3.15.0` with PHPStan `2.3.7`, and Oxlint `1.94.0`, resolved in the lockfiles. | [Backend lockfile](backend/composer.lock), [frontend lockfile](frontend/package-lock.json) |

### Style, organization, and responsibilities

The local starter uses a client-server architecture. React renders the browser UI, Laravel serves a JSON API, and PostgreSQL provides the database connection.

| Path | Responsibility today |
| --- | --- |
| `frontend/` | Renders an environment health screen. The Vite development server proxies `/api` requests to Laravel. |
| `backend/` | Registers API routes in `routes/api.php` and renders API errors as JSON. `GET /api/health` runs `SELECT 1` and returns HTTP 503 when that query fails. Identity exposes `GET /api/time-zones` to provide the IANA time zone options for profile forms. |
| `docker/` | Builds and runs the three local services. `start.sh` can generate missing frontend and backend directories. Compose uses health checks to order startup. |

```mermaid
flowchart LR
    Browser["Browser running React"] -->|HTTP GET /api/health| Vite["Vite development server and proxy"]
    Vite -->|HTTP /api/health| Laravel["Laravel JSON API"]
    Laravel -->|SQL SELECT 1| PostgreSQL["PostgreSQL 17"]
    PostgreSQL --- Volume["Named Docker volume"]
```

### Communication and persistence

- **Synchronous.** The frontend uses HTTP through Vite. Laravel queries PostgreSQL and returns the result in the same request. All three services use the default Compose network. Compose binds the frontend and backend ports to localhost. PostgreSQL has no published host port. [Vite config](frontend/vite.config.js) · [Health route](backend/routes/api.php) · [Compose](docker/compose.yaml)
- **Asynchronous.** The local configuration sets `QUEUE_CONNECTION=sync`. The repository contains no application worker, scheduler configuration, or background workflow. [Environment example](backend/.env.example) · [Compose](docker/compose.yaml)
- **Persistence.** PostgreSQL uses the `postgres-data` named volume. Local cache and session drivers use files. PHPUnit uses a dedicated database and a non-superuser test role in the same instance. `PUBLIC` access to the other databases is revoked, so the test role cannot reach the development database. [Compose](docker/compose.yaml) · [Backend test setup](backend/README.md#tests)

### Production topology

The application is in production with real data. State recorded on 2026-12-28 ([verification record](tasks-01.md#verification-record--2026-12-28)).

| Part | Where | Deploy trigger |
| --- | --- | --- |
| SPA | Vercel, `fm.it-rod.com`. `vercel.json` proxies `/api` and `/sanctum/csrf-cookie` to `fm-api.it-rod.com`, so the browser sees one origin. | Commit on `main` (Vercel Git integration). |
| API | Fly.io `financial-manager-backend`, `iad`, one `shared-cpu-1x` 512 MB machine without a volume, Nginx and PHP-FPM in one container. The machine stops when idle and starts on demand. | Push to `main`, after CI. The release command runs `migrate --force`. |
| Database | Neon PostgreSQL 17, Free plan, `production` branch, AWS `us-east-1`, direct endpoint with TLS through the `DB_URL` secret. 6-hour history window; compute scales to zero after 5 idle minutes. | — |

Production sessions are stored in the database with a 7-day idle lifetime, so they survive machine stops and deploys. See [Sessions and production operation](#sessions-and-production-operation).

## TO-BE

The target is a domain-oriented Modular Monolith built with native Laravel features, with React as its web client. V1 covers FR-001 through FR-040 and the deterministic projected balance (FR-054). Development starts with the foundation and basic financial workflows, followed by more complex capabilities such as recurring entries and installment purchases within V1. Frontend and API are served under the same origin for the first-party SPA session. API contract consistency must be maintained across the independent repositories. Production runs on the [current topology](#production-topology). The contract maintenance workflow is **TBD (Planning)**. [V1 scope](REQUIREMENTS.md#mvp-scope) · [Roadmap](REQUIREMENTS.md#outside-the-mvp-scope)

### Application modules and responsibilities

| Logical area | Responsibility | Requirements |
| --- | --- | --- |
| Web UI | Present sign-in, profile, and financial workflows. Display current and projected balances distinctly and label pending entries as overdue, due today, or future. Submit user actions and show their outcomes. | FR-001–FR-040, FR-054 |
| Identity and access (`Identity`) | Handle unique email registration and verification, email-and-password authentication, link-based password recovery to the verified email, profile and password flows, and establish the identity used for ownership checks. Store the user's IANA time zone in the profile; the browser can suggest its initial value. | FR-001–FR-006 |
| Accounts and transfers (`Accounts`) | Manage financial accounts, opening, current, and projected balances, account lifecycle, and transfers between a user's accounts. | FR-007–FR-011, FR-054 |
| Income, expenses, and categories (`Entries`) | Manage entries, their statuses and dates, history, recurring entries, installments, and category assignment. | FR-012–FR-028 |
| Dashboard and reporting (`Reporting`) | Provide account and monthly summaries, charts, grouped expenses, and movement queries. | FR-029–FR-040 |
| Financial planning | Provide category budgets, goals, and projections in a future release. | FR-042–FR-046 |
| AI | Provide conversational queries and actions, document Q&A, and interaction history in a future release. | FR-047–FR-053 |

Each backend module owns its business rules and persistence. Controllers coordinate HTTP requests, and Form Requests validate input. Actions or Services implement operations with business rules and enforce financial invariants for all callers, including Jobs. Models and Eloquent handle persistence, relationships, and queries. Simple CRUD can use Eloquent directly within the owning module under the same authorization and data isolation rules.

Use native Laravel modularization without external modularization packages initially. Start with `app/Modules/{ModuleName}` and add internal directories as needed. Keep routes, migrations, configuration, and tests in their conventional locations. Validate the physical layout and placement of public operations during the first cross-domain flow. The module boundary applies from the start.

The Laravel API enforces FR-006 on every read and write of user-owned financial data. It scopes queries to the authenticated user and checks ownership of supplied account, entry, and custom category IDs. This applies to lists, dashboards, reports, and writes such as transfers, where both accounts must belong to the user. Verify these paths with data for two users, including direct API requests. [Data isolation requirements](REQUIREMENTS.md#non-functional-requirements)

```mermaid
flowchart LR
    User["User"] --> Web["React web UI"]
    subgraph Backend["Laravel application"]
        Core["Identity, accounts, entries, categories, reporting"]
        Core -.-> Planning["Financial planning (future)"]
    end
    Web -->|Application requests| Core
    Core --> Data["Financial data"]
    Web -.-> AI["AI layer (future)"]
    AI -. Financial queries .-> Core
    AI -. Entry creation request after user confirmation .-> Core
```

The diagram shows responsibilities and interactions. Dotted lines denote roadmap capabilities. The interface and deployment boundaries for those capabilities are **TBD (Planning)** for the post-V1 scope.

### Synchronous and asynchronous communication

- **Internal calls.** Use Public API + Dependency Injection. Each module exposes authorized operations for other modules to call in-process. Laravel's service container can inject a concrete operation directly. Introduce PHP interfaces and bindings only for a concrete need. A concrete need is a dependency cycle: the consumer module declares the interface in its Public API, and the provider module implements it and binds it in its service provider (`Entries` declares `EntryAccounts`, which `Accounts` implements). All cross-module reads and writes use this boundary. Direct access to another module's models, tables, or implementation, internal HTTP calls, and circular dependencies are prohibited.
- **Browser requests.** The current HTTP request-response flow provides the baseline for interactive application requests. Use Laravel Sanctum's first-party SPA authentication with server-managed sessions, cookies, and Laravel CSRF protection. Serve the React frontend and API under the same origin. Users register and authenticate with unique, verified email addresses and passwords; password recovery uses a link sent to the verified email. Keep authentication framework-native; JWT, refresh tokens, and custom authentication mechanisms are not part of V1. Production routing is recorded in the [production topology](#production-topology). Session and CSRF cookies keep `Secure` and `SameSite=Lax`, and the session cookie keeps `HttpOnly`; other production security configuration is **TBD (Implementation)**. Maintain compatible API contracts between the repositories; the contract format and validation workflow are **TBD (Planning)**.
- **Execution models.** Email delivery configuration for password recovery (FR-003) is **TBD (Implementation)**. Resolve recurring occurrences through a requested end date, including eligible earlier entries that are still pending, and create each finite installment set in one transaction (FR-015, FR-020, FR-021, FR-054). Follow the [schedule and rounding rules](REQUIREMENTS.md#business-rules). A recurring series starts at most 10 years before today, which bounds the occurrences one preparation creates. One preparation resolves at most 1,000 scheduled dates and a failure leaves nothing behind. When the limit is reached it keeps its progress and answers `complete: false`, and the client repeats the request until `complete` is true. Projection endpoints respond `422` with `code: projection_not_prepared` while an active series has occurrences through the period end that were not prepared, so an incomplete projection is never returned as definitive. Execution needs for future document processing (FR-052) are **TBD (Planning)** for the post-V1 scope.
- **Asynchronous processing.** Use Laravel Events when other parts of the application need notification and Queues when work needs asynchronous execution. Keep financial operations requiring immediate consistency synchronous, with database transactions and concurrency protection appropriate to the operation.

### Sessions and production operation

Approved on 2026-12-28. Implementation status is in [tasks-01.md](tasks-01.md).

- **Database sessions.** Production stores sessions with Laravel's `database` driver in the standard `sessions` table, so they survive machine stops and deploys. The idle lifetime is 7 days, renewed by Laravel's native sliding expiration, with no absolute cap (D1). Add no keep-alive polling and no custom tokens. A password reset ends the user's other sessions. Local development keeps file sessions.
- **Client address.** Per-client rate limiting resolves the real client address through the Vercel → Fly.io chain; a forged `X-Forwarded-For` must not change it (D3). Laravel takes the connecting address from Fly.io's `Fly-Client-IP`, and takes the visitor from Vercel's `X-Real-IP` only when the request carries a secret shared by Vercel and the API. The secret is needed because the API also accepts direct requests and Vercel publishes no fixed egress addresses. [Configuration](backend/README.md#client-address)
- **Cold start.** The machine keeps stopping when idle. Nginx starts only after PHP-FPM accepts connections (D2).
- **Verification.** Production is verified with a dedicated test user created by the owner, and writes happen only in that user's data (D14).
- **Change safety.** Deploys, production data access, restores, and configuration changes require the owner's [authorization](tasks-01.md#20-authorization). API changes are additive, migrations are expand-only, the backend deploys before the frontend, and recovery relies exclusively on Neon's native recovery, without an independent backup (D16) ([compatibility and migration rules](tasks-01.md#22-compatibility-and-deploy)).

### Approved extensions

[Approved extension rules](REQUIREMENTS.md#approved-extension-rules) stay within the existing modules:

- `Identity` owns the optional profile data and its own profile endpoint; `GET /api/user` keeps its response (D10, D15).
- `Accounts` owns the card settings and the due date rule, exposed by a read-only endpoint (D4, D5).
- `Entries` owns the repetition of a credit card expense, which creates ordinary entries without a schedule (D17).
- `Entries` owns the payment method and expense filters. It checks the account card requirement only through the `EntryAccounts` Public API (D6–D9).
- `Reporting` owns the Cash Flow filters and page size (D12).
- Page sizes and status values are accepted by the API as optional parameters; absent parameters keep today's response (D11, D13).
- Category ordering is client-side only; the API order does not change.

### Data persistence

The core financial data covers users, accounts, transfers, income and expenses, and categories. Recurrences and installments belong to the entry workflows. Dashboards and reports use the financial records and the approved rules for balances and reporting.

V1 uses BRL as the single currency throughout the domain. Use exact fixed-point values with two decimal places for storage and arithmetic. Preserve the exact amounts at the API boundary. Any multi-currency model belongs to future work when that capability is in scope. [Monetary rules](REQUIREMENTS.md#business-rules)

Income and expense records retain the expected receipt or payment date and separately record the actual date on receipt or payment. Both dates are retained after settlement for historical analysis and identification of late settlement. This applies to manual entries, recurring occurrences, and installments.

The Laravel core calculates both balances. The current balance includes only completed movements and uses actual receipt and payment dates for income and expenses (FR-008).

Period queries use inclusive calendar dates in the user's time zone and cover the full start and end days (FR-036, FR-054).

The Laravel core uses one set of eligibility rules for the dashboard's monthly totals (FR-030, FR-031). It counts only received income and paid expenses by their actual receipt or payment dates within the user's local calendar month. Manual entries, recurring occurrences, and installments use the same rules. Internal transfers, pending entries, and account opening balances are excluded, including opening balances for accounts created during the month.

The monthly result (FR-032) is the displayed income total minus the displayed expense total for that month. The core derives the result directly from those totals. Current and projected balances follow their own account and period rules. A change in consolidated balance compares the consolidated balance at two dates. Comparing planned and actual totals is a potential post-V1 enhancement. [Dashboard requirements](REQUIREMENTS.md#financial-dashboard)

For the projected balance (FR-054), the core calculates the actual balance at the start of the period from the account's opening balance and only movements completed before the selected start date. It applies completed movements in the period and selects pending income and expenses by their expected dates, including entries from earlier periods that are still open. Each movement contributes at most once. After receipt or payment, an entry contributes only under the actual-date rules for completed movements. [Balance rules](REQUIREMENTS.md#business-rules)

The projection covers each eligible occurrence from recorded schedules through the selected end date, including earlier open occurrences. The core counts an occurrence once when both a schedule and a recorded entry refer to it, and honors individual corrections and deletions. A pending occurrence stays pending when its expected date arrives. [Forecast scenarios](REQUIREMENTS.md#scheduled-movement-forecast-acceptance-scenarios)

Recurring schedules use a weekly, monthly, or yearly frequency, a start date, and an optional end date. An installment plan uses a purchase total, installment count, and first date. The core derives monthly installment amounts that sum exactly to the recorded total using fixed-point arithmetic.

For series edits and cancellations, the UI previews the affected pending occurrences before confirmation. For a series with no end date, the preview identifies the scope by effective date and schedule criteria. The core applies confirmed changes only to pending occurrences dated today or later in the user's time zone. It rechecks eligibility when applying the change and uses the resulting schedule and movement records for projections and balances. Overdue and settled occurrences remain subject to the individual correction rules. [Schedule scenarios](REQUIREMENTS.md#schedule-setup-and-change-acceptance-scenarios)

Pending-entry labels are derived for display by comparing the expected date with today's date in the user's saved IANA time zone. The browser may suggest the initial value, and the user can change it in profile settings. Dates before, on, and after today correspond to overdue, due today, and future, respectively. The labels apply only to pending entries and are independent of the selected period. [Pending-entry rules](REQUIREMENTS.md#business-rules)

Record, edit, or delete each transfer and its associated writes in a single database transaction so both account effects commit or roll back together (FR-011). The amount moved out of the source equals the amount moved into the destination, so the effects offset each other in the consolidated balance across all accounts (FR-029).

The Laravel core permits account deletion only when the account has no financial links. It checks for a zero balance and the absence of open commitments before archival, and blocks new entries and transfers on archived accounts until reactivation (FR-010). Historical queries and calculations continue to use retained movement records and their original account references under the applicable period rules (FR-029).

Apply corrections directly to movement records after enforcing account state and confirmation rules. Confirm deletion before writing. Use the resulting records for history, balances, projections, and indicators in all affected periods. Require reactivation before a correction changes financial records linked to an archived account. [Correction scenarios](REQUIREMENTS.md#movement-correction-acceptance-scenarios)

Paid expenses and transfers can produce negative balances. The UI warns and asks for confirmation, and the core enforces confirmation before committing an operation that would result in a negative balance (FR-011, FR-022). The core checks account state and the resulting balance when recording the movement, so a prior UI check cannot bypass the write rules. The transfer keeps its single transaction after confirmation. The domain records real financial activity. Overdraft limit management is outside V1.

Use Eloquent and PostgreSQL for persistence. Email uniqueness is case-insensitive through a unique index on `lower(email)`, and the application stores and looks up emails in lowercase. Production uses Neon PostgreSQL 17 ([production topology](#production-topology)). Schema, migrations, and calculated-balance persistence are **TBD (Implementation)**. See [business rules](REQUIREMENTS.md#business-rules).

### Test strategy

Use PHPUnit and native Laravel testing features. Unit tests for isolated rules can run without a database. All persistence tests use a dedicated PostgreSQL test database and a non-superuser test role isolated from the development database. V1 has no minimum coverage percentage. [Backend test setup](backend/README.md#tests)

### Movement history

The general history shows one item per transfer with its amount, source account, and destination account (FR-035). An individual account shows the transfer as an outflow for the source or an inflow for the destination. Filtering by account matches either side (FR-038). These presentation and query rules apply independently of the persistence strategy.

The history query supports All movements, Income, Expenses, and Transfers (FR-039). It applies all active filters together, including account and period. All movements applies the other active filters without restricting the type.

The history period filter uses one date per movement (FR-036). It uses the expected date for pending entries, the actual receipt or payment date for completed entries, and the operation date for transfers. Each matching movement appears once. The entry details show the original expected date and the actual date after settlement (FR-012, FR-017). The projected balance applies its carry-forward rule independently of the history filter (FR-054). [History requirements](REQUIREMENTS.md#queries-and-reporting)

### AI boundary

AI is a separate logical layer on the roadmap. Its responsibilities are interpreting natural-language requests, presenting answers and suggestions, supporting financial document questions, and showing interaction history. The Laravel core enforces ownership restrictions on financial data accessed through this layer (FR-006). The layer submits a conversational request to create income or an expense to the core only after the user confirms it (FR-051).

The interaction contract with the core application and AI provider, process boundaries, and storage and retention for documents and interaction history are **TBD (Planning)** for the post-V1 scope.

## Architectural decisions and trade-offs

| Status | Decision or open point | Rationale and trade-off |
| --- | --- | --- |
| Open-item classification | **Planning** items are resolved during implementation planning. **Implementation** items are resolved during development using established practices and the approved requirements. | Keeps product and operational choices explicit while delegating low-level technical details. |
| Established locally | React web UI and Laravel JSON API with a PostgreSQL connection. | Separates UI and API responsibilities. The setup has separate frontend and backend dependencies and an HTTP boundary to maintain. |
| Approved database | PostgreSQL 17 (`postgres:17-alpine`, pinned) replaced MySQL as the only database for local development, tests, and CI. Email uniqueness uses a functional unique index on `lower(email)` without extensions. Tests use a dedicated database and a non-superuser role in the same instance, with `PUBLIC` access revoked so the role cannot reach the development database. CI provisions the same kind of role. [Migration plan](docs/plans/MIGRATION_POSTGRESQL.md) | One database engine everywhere, explicit role isolation that a test can verify, and no data migration because the project was not in production at the time. It is [in production](#production-topology) now, so later schema changes preserve data. Raw SQL and case- and accent-insensitive matching are written for PostgreSQL, and no compatibility layer is kept. |
| Established locally | Docker Compose runs the three services with health checks and a persistent database volume. | Provides one local startup path and checks readiness. Development depends on Docker, and floating image tags can introduce build differences. |
| Established locally | File-based cache and sessions, and synchronous queue configuration. | The local baseline has fewer processes to run. Work sent to the sync queue would execute in the calling process. |
| Approved production change | Store production sessions in the database with a 7-day idle lifetime, and keep Fly.io auto-stop while fixing the cold start (D1, D2). | Sessions survive stops and deploys without an always-on machine. Each authenticated request uses the database, and the first request after idle still waits for the machine to start. |
| Approved V1 behavior | Calculate a deterministic projected balance in the core from the actual opening balance. Include earlier pending income and expenses while they are open, counting each movement at most once. | The forecast reflects accumulated commitments and expected receipts in the closing balance. |
| Roadmap scope | Financial planning and AI are planned for after V1. | Core workflows can be delivered independently. |
| Approved logical design | Keep AI responsibilities in a logical layer that uses the Laravel core for financial queries and confirmed writes. | The core applies the same ownership rules to AI-assisted requests. The deployment boundary remains open. |
| Approved target direction | Separate repositories for the Laravel backend and React frontend, each with its own source and lockfile; preserve the independent Docker repository. Serve the first-party SPA and API under the same origin, with Laravel Sanctum session-cookie authentication and CSRF protection. | Supports independent pipelines and deployment while retaining browser session and CSRF protections provided by Laravel. The API contract must stay consistent across repositories. |
| Planned frontend foundation | Use Tailwind CSS (MIT) with the existing React and Vite toolchain. Define shared theme tokens in CSS and build the layouts and UI primitives in React. Adopt the styling setup in [FRONTEND-001](TASKS.md#frontend-001--establish-frontend-foundation). | Keeps styling in the frontend build and supports a consistent interface guided by the [design system](DESIGN_SYSTEM.md). |
| **TBD (Planning)** | Supported runtime versions, API contract format and consistency workflow, and background-processing needs. | Runtime compatibility and production integration should be settled against operational needs. The current PHP declaration is lower than the lockfile minimum. |
| **TBD (Implementation)** | Schema and migrations, calculated-balance persistence, and implementation of required background processing. | These technical details follow the approved financial rules and the needs identified during planning. The root ignore rules currently exclude the generated application directories. |
