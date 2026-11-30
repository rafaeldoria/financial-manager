# Financial Manager

Financial Manager is a personal finance application for tracking account balances, recording income and expenses, and reviewing financial activity over time.

## V1 scope and current status

The planned V1 covers user accounts, financial accounts and transfers, income and expenses, categories, dashboards, movement history, and deterministic balance projections for a selected period. It includes recurring entries and installments and uses BRL. Financial planning and AI are planned for after V1. [Requirements](REQUIREMENTS.md#mvp-scope)

The current starter exposes `GET /api/health`, which checks the MySQL connection. The React screen displays the result. Authentication and financial workflows are planned.

## Stack and architecture

The frontend uses React, JavaScript, and Vite. The backend uses PHP, Laravel, and Composer. Docker Compose runs both applications and MySQL locally. During development, Vite proxies `/api` requests to Laravel, which connects to MySQL on the Compose network.

The approved target is a domain-oriented Laravel modular monolith using Eloquent and MySQL. The React SPA and JSON API will share an origin and use Laravel Sanctum session cookies with CSRF protection. [Architecture](ARCHITECTURE.md#to-be)

| Directory | Responsibility |
| --- | --- |
| `backend/` | Laravel JSON API and financial business logic. |
| `frontend/` | React browser interface and API integration. |
| `docker/` | Local startup script, Compose configuration, and Dockerfiles. |

## Repository setup

The root repository versions the shared documentation and global agent instructions. Backend, frontend, and Docker are managed as independent repositories. The root Git ignore rules exclude their directories. Clone and update each component directly, without Git submodules or Git subtree.

After the root documentation is published, clone the root and Docker repositories using an SSH key configured for GitHub.

```sh
git clone git@github.com:rafaeldoria/financial-manager.git financial-manager
cd financial-manager
git clone git@github.com:rafaeldoria/docker-build.git docker
```

When the backend and frontend repository URLs are available, clone them from the workspace root as `backend/` and `frontend/`. Replace the placeholders with the confirmed SSH or HTTPS URLs.

```sh
git clone '<backend-repository-url>' backend
git clone '<frontend-repository-url>' frontend
```

The backend and frontend are currently local starters. Keep existing component directories in place when configuring an existing workspace. For a fresh workspace without the application checkouts, the Docker startup script can generate local starters.

## Run locally

Use a shell that can run `sh` scripts, Docker with a running daemon and the Compose plugin, and internet access for the first build. Compose expects `backend/`, `frontend/`, and `docker/` as siblings in the workspace. The startup script can scaffold missing applications and create missing `.env` files.

From `financial-manager/`, start or rebuild the environment.

```sh
./docker/start.sh
```

With the default ports, open <http://localhost:5173> for the health screen or <http://localhost:8000/api/health> to check the API directly. For environment settings and troubleshooting, see the README in the Docker checkout.

From the workspace root, stop the services while retaining the MySQL volume.

```sh
docker compose --project-directory docker down
```

## Develop and test

Vite hot-reloads changes under `frontend/src/`. Laravel picks up changes under `backend/app/`, `backend/config/`, `backend/database/`, and `backend/routes/` on the next request. Rerun the startup script after changing lockfiles or other files copied into the images.

See the README in each application checkout for component commands. The backend uses PHPUnit and Laravel testing tools. Persistence tests require a dedicated MySQL database separate from development within the same instance. That test setup is pending. The frontend has lint and build scripts. Check affected interactions in the browser. [Development workflow and tests](DEVELOPMENT_RULES.md#9-development-workflow)

## Project documentation

- [REQUIREMENTS.md](REQUIREMENTS.md) defines V1 scope, business rules, and acceptance criteria.
- [ARCHITECTURE.md](ARCHITECTURE.md) describes the starter, the approved target, and open technical decisions.
- [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) describes implementation conventions and test expectations.
- [AGENTS.md](AGENTS.md) guides coding agents starting from the workspace root.
