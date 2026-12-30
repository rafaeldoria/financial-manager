# Financial Manager

Financial Manager is a personal finance application for tracking account balances, recording income and expenses, and reviewing financial activity over time.

## Scope and current status

The application is in production. V1 was tagged `v1.0.0`; the improvements of [backlog 01](tasks-01.md) form `v1.1.0`. See the [changelog](CHANGELOG.md).

V1 covers user accounts, financial accounts and transfers, income and expenses, categories, dashboards, movement history, and deterministic balance projections for a selected period. It includes recurring entries and installments and uses BRL. Financial planning and AI are planned for after V1. [Requirements](REQUIREMENTS.md#mvp-scope)

## Stack and architecture

The frontend uses React, JavaScript, and Vite. The backend uses PHP, Laravel, and Composer. Docker Compose runs both applications and PostgreSQL 17 locally. During development, Vite proxies `/api` requests to Laravel, which connects to PostgreSQL on the Compose network.

The approved target is a domain-oriented Laravel modular monolith using Eloquent and PostgreSQL. The React SPA and JSON API will share an origin and use Laravel Sanctum session cookies with CSRF protection. [Architecture](ARCHITECTURE.md#to-be)

| Directory | Responsibility |
| --- | --- |
| `backend/` | Laravel JSON API and financial business logic. |
| `frontend/` | React browser interface and API integration. |
| `docker/` | Local startup script, Compose configuration, and Dockerfiles. |

## Repository setup

The root repository versions the shared documentation and global agent instructions. Backend, frontend, and Docker are managed as independent repositories. The root Git ignore rules exclude their directories. Clone and update each component directly, without Git submodules or Git subtree.

From the directory where you want to create the workspace, run these commands using an SSH key configured for GitHub.

```sh
git clone git@github.com:rafaeldoria/financial-manager.git financial-manager
cd financial-manager
git clone git@github.com:rafaeldoria/financial-manager-backend.git backend
git clone git@github.com:rafaeldoria/financial-manager-frontend.git frontend
git clone git@github.com:rafaeldoria/docker-build.git docker
```

## Run locally

Use a shell that can run `sh` scripts, Docker with a running daemon and the Compose plugin, and internet access for the first build. Compose expects `backend/`, `frontend/`, and `docker/` as siblings in the workspace. The startup script can scaffold missing applications and create missing `.env` files.

From `financial-manager/`, start or rebuild the environment.

```sh
./docker/start.sh
```

With the default ports, open <http://localhost:5173> for the application or <http://localhost:8000/api/health> to check the API directly. For environment settings and troubleshooting, see the README in the Docker checkout.

From the workspace root, stop the services while retaining the PostgreSQL volume.

```sh
docker compose --project-directory docker down
```

## Develop and test

Vite hot-reloads changes under `frontend/src/`. Laravel picks up changes under `backend/app/`, `backend/config/`, `backend/database/`, and `backend/routes/` on the next request. Rerun the startup script after changing lockfiles or other files copied into the images.

See the [backend README](backend/README.md#tests) for running PHPUnit with the dedicated PostgreSQL test database. The [frontend README](frontend/README.md#commands) lists the lint and build commands. Check affected interactions in the browser. [Development workflow and tests](DEVELOPMENT_RULES.md#9-development-workflow)

## Project documentation

- [REQUIREMENTS.md](REQUIREMENTS.md) defines V1 scope, business rules, and acceptance criteria.
- [ARCHITECTURE.md](ARCHITECTURE.md) describes the starter, the approved target, and open technical decisions.
- [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) describes implementation conventions and test expectations.
- [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) defines the frontend visual foundation, layouts, and shared UI patterns.
- [AGENTS.md](AGENTS.md) guides coding agents starting from the workspace root.
- [CHANGELOG.md](CHANGELOG.md) lists the changes of each release.
