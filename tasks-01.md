# Improvement Backlog 01

Planned on 2026-12-28. Each task records its status in [section 5](#5-tasks).

**The application is in production with real data.** Every task must keep existing data, stay backward compatible, and avoid regressions.

**No operation on real data, no restore, and no production deploy happens without the owner's explicit authorization** ([section 2.0](#20-authorization)). Approving this plan authorizes none of them and does not start implementation.

This file holds the scope, acceptance criteria, and status of this stage. [TASKS.md](TASKS.md) stays as the V1 record. The workflow of [AGENTS.md](AGENTS.md) applies unchanged. When delegating a review, pass the task text from this file.

## 1. Current state

### 1.1 Production topology

| Part | Where | Deploy trigger |
| --- | --- | --- |
| SPA | Vercel, `fm.it-rod.com`. `vercel.json` rewrites `/api` and `/sanctum/csrf-cookie` to `fm-api.it-rod.com`. | Commit on `main` (Vercel Git integration). |
| API | Fly.io `financial-manager-backend`, `iad`, one `shared-cpu-1x` 512 MB machine, no volume. | Push to `main`, after CI (`flyctl deploy --ha=false`). `release_command` runs `migrate --force`. |
| Database | Neon PostgreSQL 17, Free plan, `production` branch, AWS `us-east-1`, 6-hour history window. Reached through the `DB_URL` secret. | — |

### 1.2 Findings

| ID | Finding | Evidence | Not verified |
| --- | --- | --- | --- |
| F1 | Session idle lifetime is 120 minutes (framework default). | Production cookies answer `Max-Age=7200`. | — |
| F2 | Sessions are files on the machine root filesystem. A stopped Fly machine restarts with a clean filesystem, so **each auto-stop and each deploy signs every user out**. | `fly.toml` (`SESSION_DRIVER=file`, `auto_stop_machines`, `min_machines_running = 0`), no volume, [Fly docs](https://fly.io/docs/reference/suspend-resume/). | Not reproduced with a signed-in user. |
| F3 | The machine auto-stops after a few idle minutes (5–7 min after start in the logs: 3 stops in 38 min) and takes 2.1–2.4 s to become reachable. | Fly logs and machine events, 2026-12-28. | — |
| F4 | During a cold start, Nginx accepts requests before PHP-FPM is listening. `GET /api/user` from `/login` failed with `connect() failed (111) ... upstream: fastcgi://127.0.0.1:9000`. This is one cause of **"We could not check your session"**. | Fly log 2026-12-28T17:42:06Z; `start-server` in `backend/Dockerfile`. | Response status seen by the browser (Nginx returns 502 for this error). Whether other causes exist. |
| F5 | The SPA shows that message for any failure other than 401 (network, 429, 5xx) and never retries. | `frontend/src/identity/session.js`, `HomePage.jsx`, `LoginPage.jsx`, `VerifyEmailPage.jsx`. | — |
| F8 | CI is green on the current `main` of both repositories. | `gh run list`, check runs. | Local suites were not run during planning. |

## 2. Rules for every task

### 2.0 Authorization

The owner's explicit authorization is required **before each of these, every time**, naming the action and its target. An authorization does not carry over to another action, target, or task.

| Area | Actions |
| --- | --- |
| Production data | Any connection to the production database, including read-only queries and checksums. Dumps, exports, and copies of data, including a Neon branch or snapshot of production. |
| Restore | Any restore, whether into a new branch, another database, or in place. |
| Deploy | Merge into `main` of `backend/` or `frontend/`, manual deploy, redeploy, or rollback on Fly.io or Vercel, and every production migration. |
| Configuration | Changes to secrets, environment values, or settings on Neon, Fly.io, Vercel, or GitHub. |
| Production use | Creating the test user (D14) and any write made with it. |

Without authorization, the step waits and the task stays `In Progress`. Secrets and connection strings are never printed, logged, or committed.

### 2.1 Execution (one task at a time, individual mode)

1. Set the task to `In Progress`. Implement only its scope on one branch per affected repository.
2. Write automated tests from the acceptance criteria. Features touching private data need two-user isolation tests.
3. Run all gates:
   - Backend: `docker compose --project-directory docker exec backend composer test`, then `composer lint` and `composer analyse`.
   - Frontend (in `frontend/`): `npm run lint`, `npm test`, `npm run build`.
   - Keyboard check at mobile and desktop widths in both themes for UI changes.
4. Review with `backend-reviewer` and/or `frontend-reviewer`.
5. Fix `BLOCKING` findings, rerun gates, review again.
6. Deliver with [`commit-and-push`](.agents/skills/commit-and-push/SKILL.md). **Merging into `main` deploys to production and needs explicit authorization** (2.0).
7. Check CI/CD: GitHub Actions validation and deploy job (backend), GitHub Actions and Vercel deployment (frontend).
8. Run the post-deploy checks of the task, with the authorization of 2.0. Mark `Done` only after they pass.

### 2.2 Compatibility and deploy

- **Backend first, frontend second.** Merge the frontend only after the backend deploy is verified.
- API changes are additive. A request from the previous SPA version must behave as before.
- Migrations are **new files** and expand-only: nullable columns, or `NOT NULL` with a constant default. No column or table is dropped, renamed, or retyped. No data backfill.
- Never run `migrate:fresh`, `migrate:rollback`, or `db:wipe` in production. The `migrate:fresh` note in the backend README applies to local databases only.
- The previous backend version must keep working on the new schema, so that a code rollback needs no database change.
- New fields enter the `submission_id` fingerprint only when the request sends them. Otherwise a retry that started before a deploy is rejected as a different submission.

### 2.3 Migration gate (tasks with a migration)

A merge into backend `main` runs the migration (`release_command`), so every step before the deploy happens **before the merge**. Recovery relies exclusively on Neon's native recovery; no independent backup is taken (D16).

1. [OPS-001](#ops-001--production-safety-baseline) is `Done`.
2. Rehearsal: on a local database at the current `main` schema, load legacy-shaped rows, apply the new migration, and confirm that the data checksums do not change.
3. Every production migration, immediately before the merge (each action needs [2.0](#20-authorization)):
   1. Run the data checksum query below and store its output outside the repositories.
   2. Record the current Fly release image.
4. **Once, before the next production migration** (not recorded for the first one, SESSION-002):
   1. Restore a past point into a **new branch**. Never restore over the production branch for a test.
   2. Confirm that the restore succeeds, with row counts and checksums matching the source.
   3. Write the restore procedure and the time it took, without hosts or credentials in the repositories.
5. After every migration deploy, run the data checksums again. A difference is explained only by rows the owner or a user changed (`updated_at` after the deploy).

If the restore test fails, the migration does not proceed.

The checksum query covers `users`, `accounts`, `categories`, `entries`, `transfers`, `recurring_series`, and `installment_plans`, over the columns that exist before the migration, for example:

```sql
SELECT count(*), sum(amount),
       md5(string_agg(row(id, user_id, account_id, category_id, type, amount, description,
                          expected_date, actual_date, is_credit_card, purchase_date)::text, ',' ORDER BY id))
FROM entries WHERE id <= :max_id_before;
```

Branches, snapshots, and restored databases hold real personal data. Restrict access, and delete test copies after use, with authorization.

### 2.4 Recovery

| Failure | Action |
| --- | --- |
| CI fails | Do not merge without green CI (enforced by the `main` ruleset). A failed backend CI deploys nothing. |
| Image build or `release_command` fails | The deploy aborts and the previous release stays. Check `fly releases` and `fly logs`, confirm the schema state, fix forward. |
| API regression after deploy | `fly releases --image`, then `fly deploy --image <previous image>`, or revert the code and push. Keep the migration file and leave the new columns in place. |
| SPA regression after deploy | Vercel [instant rollback](https://vercel.com/docs/instant-rollback). On Hobby, only to the immediately previous deployment. It turns off production auto-assignment until a deployment is promoted again. |
| Data damaged or lost | Stop writes. Within the 6-hour history window, create a Neon branch at a point before the failure. Compare, then recover rows or switch the application only after the owner approves. An in-place restore discards later writes. After the window there is no independent copy to restore (D16). |

Every action in this table needs the authorization of 2.0.

### 2.5 Deploy prerequisites

Verifications deferred from OPS-001. They are read-only and change no setting.

| Before | Verify |
| --- | --- |
| First backend deploy | The current Fly release image is still available for rollback. |
| First frontend deploy | Vercel plan, current deployment ID, how far [instant rollback](https://vercel.com/docs/instant-rollback) reaches, and whether [Deployment Checks](https://vercel.com/docs/deployment-checks) is available. |
| Every production migration | Data checksums and current Fly release image ([2.3](#23-migration-gate-tasks-with-a-migration), step 3). |
| Next production migration | Neon restore test (2.3, step 4). |

## 3. Approved decisions

Approved by the owner on 2026-12-28. D4 was changed by the owner; D1–D15 were otherwise approved as recommended. D16 was decided after SESSION-002 and replaces the independent backup planned before production migrations.

| ID | Decision | Applies to |
| --- | --- | --- |
| D1 | Session idle lifetime of 7 days, renewed by activity. No absolute cap. | SESSION-002 |
| D2 | Keep Fly `auto_stop` and fix the cold start failure (F4). | SESSION-001 |
| D3 | Per-client rate limiting must use the real client address behind the proxies, in this stage. | SESSION-002 |
| D4 | **When an account has a credit card, Due Day and Best Purchase Day are mandatory.** | CARD-001 |
| D5 | The due date rule of [CARD-001](#card-001--account-credit-card-settings-and-due-date-rule), including month-end clamping and equal days. | CARD-001 |
| D6 | The payment method is required in the new-expense form and optional in the API. Existing expenses show "Not informed". | CARD-002 |
| D7 | Existing expenses stay editable, including card expenses on accounts without card settings. The account setting is enforced only when a request sends `payment_method=credit_card` and creates or changes that combination. No account is switched on automatically. | CARD-002 |
| D8 | Installment plans and recurring series get no payment method selector and no automatic dates. | CARD-002 |
| D9 | Editing replaces the due date only when the user changes purchase date, account, or method in that form and has not typed the due date. | CARD-002 |
| D10 | Sex: `female`, `male`, or empty. State and City: free text. | PROFILE-001 |
| D11 | Default page size 25 in the SPA. The API keeps 20 when `per_page` is absent. | EXPENSES-001 |
| D12 | The Cash Flow purchase date filter narrows the selected month. | CASHFLOW-006 |
| D13 | Expense status filter values: `pending`, `paid`. | EXPENSES-001 |
| D14 | Production is verified with a dedicated test user created by the owner. Writes happen only in that user's data. | All |
| D15 | The "Account" menu page is the profile section and moves to `/account`. | PROFILE-001 |
| D16 | **Recovery relies exclusively on Neon's native recovery.** No independent backup is taken, including before production migrations. | Tasks with a migration |
| D17 | A credit card expense can be repeated monthly into independent pending expenses, up to 120 at a time. Added on 2026-12-29 at the owner's request. | CARD-003 |

### Conflicts with approved documents

| Conflict | Handling |
| --- | --- |
| [REQUIREMENTS.md](REQUIREMENTS.md#credit-card-purchases-in-v1) excludes card settings and automatic due dates. | The approved request changes it. Record in SCOPE-001. |
| AGENTS.md limits scope to FR-001–FR-040 and FR-054. | Record the new fields and filters as approved extensions in SCOPE-001. |
| FR-004 requires a user-editable time zone, which does not exist. TASKS.md says per-user time zones are outside V1. | Out of scope here. PROFILE-001 does not add it. Owner to reconcile later. |
| ARCHITECTURE.md lists production topology as TBD; the MySQL migration plan says the project is not in production. | SCOPE-001 records section 1.1. |

## 4. Order and dependencies

| # | Task | Repositories | Migration | Depends on |
| --- | --- | --- | --- | --- |
| 1 | OPS-001 Production safety baseline | none | No | — |
| 2 | SCOPE-001 Record approved scope | root | No | — |
| 3 | SESSION-001 Cold start readiness | backend | No | — |
| 4 | SESSION-002 Persistent sessions | backend | Yes | OPS-001, SESSION-001 |
| 5 | SESSION-003 Errors and retries | frontend | No | — |
| 6 | PASSWORD-001 Show and hide password | frontend | No | — |
| 7 | CATEGORIES-004 Category ordering | frontend | No | — |
| 8 | PROFILE-001 Optional profile data | backend, frontend | Yes | OPS-001, SCOPE-001 |
| 9 | CARD-001 Card settings and due date | backend, frontend | Yes | OPS-001, SCOPE-001 |
| 10 | CARD-002 Payment method on expenses | backend, frontend | Yes | CARD-001, CATEGORIES-004 |
| 11 | EXPENSES-001 List, page size, filters | backend, frontend | No | CATEGORIES-004, SCOPE-001 |
| 12 | CASHFLOW-006 Filter, page size, edit links | backend, frontend | No | EXPENSES-001, SCOPE-001 |
| 13 | CARD-003 Repeat a credit card expense | backend, frontend | No | CARD-001, CARD-002 |

SCOPE-001 and each status update also touch the root repository.

## 5. Tasks

### OPS-001 — Production safety baseline

- **Status** Done (2026-12-28)
- **Scope** Read-only verification. No code, no connection to the production database, no backup or dump, no restore, and no change to infrastructure or settings. Backups and restore tests run with the migrations ([2.3](#23-migration-gate-tasks-with-a-migration)). Pending platform checks are [deploy prerequisites](#25-deploy-prerequisites).
  1. **Neon configuration:** plan, region, PostgreSQL major version, production branch, `DB_URL` endpoint type (checked without printing the value), and compute scale-to-zero.
  2. **Backup availability:** history window and snapshots, with their limits.
  3. **Recovery mechanisms:** current Fly image and Vercel deployment.
  4. **CI/CD security:** controls that protect `main`, secrets, and deploys.
- **Acceptance Criteria**
  - The Neon configuration and backup limits are recorded.
  - The owner decided how to handle the history window: infrastructure unchanged, and an independent backup before every production migration (later replaced by D16).
  - The current Fly image and the last reported Vercel deployment are recorded.
  - The CI/CD controls to preserve are recorded. No vulnerability detail or sensitive value is written to the public repositories.
  - Verifications not completed here are listed as prerequisites of the deploy they protect.

#### Verification record — 2026-12-28

**Neon** (plan, version, branch, region, and history window confirmed by the owner)

| Item | Result |
| --- | --- |
| Plan and region | Free, AWS `us-east-1` (Fly runs in `iad`). |
| PostgreSQL | 17, the same major version as local and CI. |
| Production branch | `production`. |
| `DB_URL` | Direct endpoint (not pooled), TLS required. |
| History window | 6 hours. |
| Snapshots ([Free plan limits](https://neon.com/docs/introduction/plans)) | One manual snapshot, no schedule. |
| Scale to zero ([Free plan](https://neon.com/docs/introduction/scale-to-zero)) | After 5 idle minutes, cannot be disabled. |

**Deploy targets**

- Fly.io: current release v8, image tag `deployment-01M9V4Y6DK3R04KVG77K7MXZJQ`; previous v7, `deployment-01M9K76FQ5T038TRNPQ166XMY5`.
- Vercel: last reported deployment is frontend commit `908f6ac` (GitHub commit status).

**CI/CD controls to preserve**

- `main` of root, backend, and frontend requires a pull request and squash merge, and blocks force push and deletion. Backend and frontend also require their CI check on an up-to-date branch.
- Workflow token is read-only, actions are pinned by commit SHA, and checkout does not persist credentials.
- The backend deploys only on a push to `main`, after validation, one deploy at a time.
- Secret scanning and push protection are enabled.

### SCOPE-001 — Record approved scope

- **Status** Done (2026-12-28)
- **Scope** Update `REQUIREMENTS.md` (FR-004 profile fields, account card settings, payment method, due date rule, list filters and page sizes, category ordering) and `ARCHITECTURE.md` (production topology, database sessions). No code.
- **Acceptance Criteria** Each decision D1–D15 appears in the owning document, and no statement contradicts this backlog. The database is recorded as Neon PostgreSQL.
- **Delivery record** 2026-12-28. [REQUIREMENTS.md](REQUIREMENTS.md#approved-extensions) and [ARCHITECTURE.md](ARCHITECTURE.md#sessions-and-production-operation) record the scope. Checked: each of D1–D15 is referenced in one of them, relative links and anchors resolve, and `git diff --check` passes. No code changed, so the backend and frontend gates and reviewers do not apply.

### SESSION-001 — Cold start readiness

- **Status** Done (2026-12-28)
- **Scope** In `backend/Dockerfile`, start Nginx only after PHP-FPM accepts connections, with a bounded wait that exits on failure. Keep graceful shutdown. Optionally add an HTTP check on `/fpm-ping` to `fly.toml`. Apply D2.
- **Acceptance Criteria**
  - A request sent at any moment after container start is refused at connection level or answered by the application, never with 502.
  - If PHP-FPM does not start, the container exits with an error.
  - `SIGTERM` still stops both processes cleanly.
- **Test Scenarios** CI does not build the image before the deploy job, so build it locally. Request `/api/user` in a tight loop while the container starts, several times. Stop the container and check the exit code. Run the existing suite.
- **Post-deploy** Let the machine auto-stop, open `/login`, repeat at least 5 times. No `connect() failed` in `fly logs`.
- **Rollback** Previous image. No data involved.
- **Delivery record** 2026-12-28. Backend [PR #22](https://github.com/rafaeldoria/financial-manager-backend/pull/22), squash merged as `2ace588`.
  - Change: `start-server` starts Nginx only after PHP-FPM accepts connections, with a bounded wait; a stop signal during startup exits cleanly. The optional `/fpm-ping` check was not added.
  - Validation: the new `tests/Container/cold-start.sh` failed with 502 on the previous image and passes on the new one. `composer test` (209 tests), `composer lint`, `composer analyse`, and CI passed. `backend-reviewer`: `APPROVED`, no `BLOCKING` or `WARNING` findings.
  - Deploy: Fly.io release v9, image `deployment-01MAZ0S0SZFH83KWRY1530K432`. The release command reported `Nothing to migrate.` Rollback image: v8, `deployment-01M9V4Y6DK3R04KVG77K7MXZJQ`.
  - Post-deploy (19:10–19:37 UTC): 5 cold starts after auto-stop, each opening `/login` signed out in headless Chrome. The sign-in form appeared every time (4.7–6.0 s), `/api/user` answered 401, no response was 5xx, and `fly logs` showed no `connect() failed`.

### SESSION-002 — Persistent sessions and longer lifetime

- **Status** Done (2026-12-28)
- **Scope** Add Laravel's standard `sessions` table. In `fly.toml`, set `SESSION_DRIVER=database` and `SESSION_LIFETIME` (D1). Renewal is Laravel's native sliding expiration; add no keep-alive polling and no custom tokens. Apply D3: resolve the client address through the Vercel → Fly chain, and prove that a forged `X-Forwarded-For` does not change it. Extension approved by the owner on 2026-12-28: Vercel sends a shared secret with proxied `/api` requests (frontend `vercel.json`), because the API also accepts direct requests. The secret is `ORIGIN_SECRET` on Fly.io and Vercel.
- **Acceptance Criteria**
  - A session survives a machine stop/start and a deploy.
  - A request before expiry renews the session and both cookies. After the idle lifetime, protected requests answer 401.
  - Cookies keep `Secure`, `SameSite=Lax`, and `HttpOnly` on the session cookie. Login still regenerates the session ID.
  - Logout still makes the old cookie useless (IDENTITY-003).
  - After a password reset, the user's other sessions stop working. Verify it, using Laravel's native mechanism if a change is needed. Another user's sessions are unaffected.
  - With D3: two client addresses get separate rate limit buckets.
- **Test Scenarios** Feature tests with the `database` driver (the suite uses `array`): persistence, renewal just before expiry, expiry just after it, logout, password reset with two sessions and two users, CSRF rejection.
- **Compatibility** Users sign in once after this deploy. This already happens on every deploy today.
- **Post-deploy** Cookie `Max-Age` matches D1. Sign in with the test user, wait for auto-stop, reload: still signed in.
- **Rollback** Previous image. The unused `sessions` table stays. Users sign in again.
- **Delivery record** 2026-12-28. Backend [PR #23](https://github.com/rafaeldoria/financial-manager-backend/pull/23), squash merged as `46d0307`. Frontend [PR #23](https://github.com/rafaeldoria/financial-manager-frontend/pull/23), squash merged as `cc63c5e`.
  - Validation: backend `composer test` (230 tests), `composer lint`, `composer analyse`, and CI passed; frontend lint, 346 tests, build, and CI passed. `backend-reviewer` and `frontend-reviewer`: `APPROVED`, no `BLOCKING` findings.
  - Rehearsal (2.3, step 2): data checksums identical before and after the migration on local legacy-shaped rows. The production image was also checked against a local database: the session survived stop/start and a new container.
  - Password reset needed no code change: Sanctum's `AuthenticateSession` already ends the other sessions; a test now covers it.
  - Deploy: Fly.io release v10, image `deployment-01MAZ6NAJAB4P9M4A9RD3CPBE1`; the release command (`migrate --force`) completed and `ORIGIN_SECRET` is deployed. Rollback image: v9, `deployment-01MAZ0S0SZFH83KWRY1530K432`. The Vercel deployment succeeded.
  - Recovery: no independent backup was taken (D16). No production data checksum comparison or restore test is recorded.
  - Manual validation: the owner validated the application in production and reported that everything works.
  - Client address (D3), checked in production with `GET /api/time-zones`, which does not use the database: requests from one machine through `fm.it-rod.com` and directly to `fm-api.it-rod.com` shared one rate limit bucket, and forged `X-Forwarded-For`, `X-Real-IP`, and `X-Origin-Secret` did not open another. Two different client networks were not compared in production; automated tests cover their separate buckets.

### SESSION-003 — Authentication and communication errors

- **Status** Done (2026-12-28)
- **Scope** In the shared client only: a timeout and a bounded retry with backoff for reads (`GET` and the CSRF cookie) on network failure, timeout, 502, 503, and 504. **Writes are never retried automatically.** The timeout must cover a Fly cold start plus a Neon compute wake (setting recorded in OPS-001). Reuse one session check for Home, Login, and Verify Email. Show distinct messages.
- **Acceptance Criteria**

  | Condition | Behavior |
  | --- | --- |
  | Transient failure, then success | The page loads with no error shown. A status text says it is reconnecting. |
  | Offline or unreachable after retries | Message about the connection, with "Try again". |
  | 500, or 502/503/504 after retries | Message that the server is unavailable, with "Try again". 500 is not retried. |
  | 429 | Shows the wait from `Retry-After`. No retry. |
  | 401 | Sign-in view, not an error. |
  | 409 or 419 | Existing reload-session view. |
  | Write with unknown outcome | Says it could not confirm the save and asks to check the history before retrying. |

- **Test Scenarios** Fake API for each row, including the number of requests sent, a write failing with 502 sent exactly once, a creation retried by the user with the same `submission_id`, and no state update after navigation.
- **Post-deploy** Open the app after an auto-stop; check offline behavior in the browser.
- **Delivery record** 2026-12-28. Frontend [PR #24](https://github.com/rafaeldoria/financial-manager-frontend/pull/24), squash merged as `9f0a93d`.
  - Change: reads are tried three times on a network failure, a 15-second timeout, 502, 503, or 504, waiting 1 s and 3 s; writes are never retried. With a connection that hangs, the final message appears after about 49 s. Identity forms keep their own messages, and `POST` previews and preparations are not retried.
  - Validation, as recorded in the PR: lint, 405 tests, and build passed; `frontend-reviewer`: `APPROVED`, no `BLOCKING` findings. CI and the Vercel deployment succeeded on the merge commit.
  - Manual validation: the owner validated the application in production and reported that everything works.

### PASSWORD-001 — Show and hide password

- **Status** Done (2026-12-28)
- **Scope** One shared password field used by Login, Registration, and Reset Password (the only password forms today). Frontend only.
- **Acceptance Criteria**
  - Hidden by default. The toggle is a `type="button"` control with an accessible name and state, reachable by keyboard.
  - Toggling keeps the value and does not submit. It is disabled while the form is pending.
  - `name`, `autocomplete`, hint, error association, and focus on invalid field keep working.
- **Test Scenarios** For each form: toggle twice, value kept, request body unchanged.
- **Delivery record** 2026-12-28. Frontend [PR #21](https://github.com/rafaeldoria/financial-manager-frontend/pull/21), commit `3b98ff3`, merged into `main` as `519bece`. Login, Registration, and Reset Password share `PasswordField`. `npm run lint`, `npm test` (324 tests), `npm run build`, and CI pass; the new tests failed when rules were broken on purpose; the keyboard check passed at 320, 375, and 1280 px in both themes against a local fake API; `frontend-reviewer` approved. The owner approved the manual validation. The task defines no post-deploy check.

### CATEGORIES-004 — Category ordering

- **Status** Done (2026-12-28)
- **Scope** Client side only. Sortable Name, Type, and Origin columns in the category table. One shared helper orders category options in the expense, income, recurrence, installment, and Cash Flow selectors. The API order does not change.
- **Acceptance Criteria**
  - Each column toggles ascending and descending, exposes `aria-sort`, and breaks ties by name. The initial order stays as today.
  - Selectors are alphabetical, ignoring case and accents.
  - The predefined "Other expenses" (matched by `origin` and name, not ID) is last in every selector that lists expense categories, including the mixed Cash Flow filter. A custom category with that name sorts normally. "Other income" sorts alphabetically.
  - Edit forms keep the saved category selected.
- **Test Scenarios** Accented and mixed-case custom names; new, renamed, and deleted categories while sorted; empty list; another user's categories absent.
- **Delivery record** 2026-12-28. Frontend [PR #22](https://github.com/rafaeldoria/financial-manager-frontend/pull/22), commit `5d1fdd5`.
  - Change: the category table sorts by Name, Type, or Origin, with name ascending as the tie-breaker in both directions. The five category selectors share one ordering helper. No API change. Renaming happens on its own page, so the list returns to the initial order afterwards.
  - Validation: `npm run lint`, `npm test` (346 tests), `npm run build`, and CI pass; the new tests failed when rules were broken on purpose; the keyboard check passed at 320, 375, and 1280 px in both themes against a local fake API. `frontend-reviewer`: `APPROVED`, no `BLOCKING` or `WARNING` findings. Isolation between users stays in the unchanged backend; the backend gates were not run.
  - Deploy: squash merged into `main` as `2e4b50f`. CI on `main` passed and Vercel reported the deployment completed. `fm.it-rod.com` serves the new bundle (public static files read only; no sign-in and no API request).
  - The owner approved the manual validation. The task defines no post-deploy check.

### PROFILE-001 — Optional profile data

- **Status** Done (2026-12-28)
- **Scope** Nullable columns on `users`: `full_name`, `sex`, `birth_date`, `city`, `state`. New `GET` and `PATCH /api/profile` under the verified-session middleware. New `/account` page showing the email and the form (D10, D15).
- **Acceptance Criteria**
  - All fields are optional. Each can be saved, changed, and cleared. An omitted field is unchanged.
  - Text is trimmed and limited to 255 characters; `birth_date` is a valid date from 1900-01-01 up to today in the business time zone.
  - `email`, `password`, and verification state cannot be changed through this endpoint.
  - `GET /api/user` keeps its current response. Profile values are never logged.
  - Existing users have empty fields and keep working.
- **Test Scenarios** Two users; guest 401, unverified 403, missing CSRF or session context rejected; partial update; clearing; invalid sex and date; mass-assignment attempt.
- **Post-deploy** Checksums of `users` unchanged; save and clear the test user's profile.
- **Rollback** Previous images. Columns stay.
- **Delivery record** 2026-12-28. Backend [PR #24](https://github.com/rafaeldoria/financial-manager-backend/pull/24), squash merged as `9b08297`. Frontend [PR #25](https://github.com/rafaeldoria/financial-manager-frontend/pull/25), squash merged as `b5cc733`, after the backend.
  - Change: five nullable columns on `users`, `GET` and `PATCH /api/profile`, and the `/account` page. A signed-in user who opens `/login` is sent to `/account`.
  - Validation: backend `composer test` (265 tests), `composer lint`, `composer analyse`, and CI passed; frontend lint, 431 tests, build, and CI passed; the keyboard check passed at 320, 375, and 1280 px in both themes against a local backend. `backend-reviewer` and `frontend-reviewer`: `APPROVED`, no `BLOCKING` findings.
  - Rehearsal (2.3, step 2): data checksums identical before and after the migration on local data created through the previous API, and the previous release kept working on the new schema.
  - Deploy: the owner reported that the production migration ran successfully. The Fly.io release was not recorded.
  - Recovery: no independent backup (D16). No production data checksum comparison or restore test is recorded.
  - Manual validation: the owner validated the application in production and reported that everything works. Saving and clearing the test user's profile is not recorded separately.
  - Existing behavior, not changed: after signing in, the application ends on the Account page instead of the dashboard.

### CARD-001 — Account credit card settings and due date rule

- **Status** Done (2026-12-29)
- **Scope** `accounts`: `has_credit_card boolean not null default false`, `card_due_day` and `card_best_purchase_day` nullable, 1–31, with a database check that both days exist when `has_credit_card` is true (D4). Existing rows are `false`, so the check accepts them without any data change. Expose them in account responses, accept them on create and update, and add the form controls. The rule lives in `Accounts`, with a read-only `GET /api/accounts/{id}/card-due-date?purchase_date=YYYY-MM-DD`. Pix and Debit Card are available on every account and need no column.
- **Due date rule** (D5). A day past the end of a month means its last day.
  1. Cycle month: the purchase month if the purchase date is before that month's best purchase day, otherwise the next month.
  2. Due month: the cycle month if `due_day >= best_day` (configured values), otherwise the month after it.
  3. Due date: `due_day` in the due month.

  | Due | Best | Purchase | Expected date |
  | --- | --- | --- | --- |
  | 10 | 3 | 2027-01-02 / 01-03 / 01-04 | 2027-01-10 / 02-10 / 02-10 |
  | 10 | 3 | 2027-12-03 | 2028-01-10 |
  | 5 | 28 | 2027-01-27 / 01-28 | 2027-02-05 / 03-05 |
  | 5 | 28 | 2027-12-28 | 2028-02-05 |
  | 31 | 20 | 2027-02-10 / 2028-02-10 | 2027-02-28 / 2028-02-29 |
  | 10 | 29 | 2028-02-28 / 02-29 | 2028-03-10 / 04-10 |
  | 10 | 29 | 2027-02-28 | 2027-04-10 |
  | 10 | 31 | 2027-02-27 / 02-28 | 2027-03-10 / 04-10 |
  | 30 | 31 | 2027-02-27 / 02-28 | 2027-03-30 / 04-30 |
  | 10 | 10 | 2027-01-09 / 01-10 | 2027-01-10 / 02-10 |

- **Acceptance Criteria**
  - Existing accounts read `has_credit_card=false` with empty days. Balances and history do not change, and nothing forces them to be configured.
  - With a credit card, both days are mandatory: a create or update that would leave the card on without both answers 422 with field errors and changes nothing. The form marks both as required when the card is on. Enabling the card needs both days unless they are already stored.
  - Accounts without a card need neither day. Renaming them or editing their balance works as today.
  - The due date is always after the purchase date.
  - A `PATCH` with only card fields is valid; a rename or balance edit without them keeps them, including from the previous SPA. Turning the card off keeps the stored days.
  - Saving card settings changes no entry.
  - The endpoint answers 404 for another user's account and 422 for an account without a card or with an invalid date.
- **Test Scenarios** Unit test with the table above, plus an exhaustive check of all day pairs over a leap and a common year. Two users; validation bounds; enabling with none, one, and both days; removing a day while the card is on; disabling and enabling again; old request bodies on accounts with and without a card.
- **Post-deploy** Checksums of `accounts` (existing columns) unchanged; configure the test user's account.
- **Rollback** Previous images. Columns stay.
- **Delivery record** 2026-12-28. Backend [PR #25](https://github.com/rafaeldoria/financial-manager-backend/pull/25), squash merged by the owner as `5a44996`. Frontend [PR #26](https://github.com/rafaeldoria/financial-manager-frontend/pull/26), squash merged as `a8408f7`, after the backend.
  - Change: card settings on accounts, the due date rule in `Accounts` with its read-only endpoint, and the form controls.
  - Validation: backend `composer test` (308 tests), `composer lint`, `composer analyse`, and CI passed; frontend lint, 440 tests, build, and CI passed. `backend-reviewer` and `frontend-reviewer`: `APPROVED`, no `BLOCKING` findings. Keyboard check at 375 and 1280 px in both themes against a local backend.
  - Rehearsal (2.3, step 2): data checksums identical before and after the migration on local legacy-shaped rows. The previous backend tests passed on the new schema.
  - Deploy: the GitHub Actions deploy job succeeded and Vercel reported success. The Fly.io release was not recorded.
  - Recovery: no independent backup (D16). No production data checksum comparison or restore test is recorded.
  - Production validation (2026-12-29): the owner checked it and asked to mark the task `Done`. The post-deploy checks are not recorded as run.

### CARD-002 — Payment method on expenses

- **Status** Done (2026-12-29)
- **Scope** `entries.payment_method` nullable, storing only `pix` or `debit_card`. `is_credit_card` stays the single source for credit card. The API field `payment_method` reads `credit_card` when the flag is set, else the stored value, else `null`. No backfill. The expense form replaces the card checkbox with a method selector, shows Credit Card only for card accounts (and for an expense that already is one), and suggests the due date from the CARD-001 endpoint. Details show the method.
- **Write rules**
  - `credit_card` sets the flag and clears the column; `pix`/`debit_card` clear the flag and set the column.
  - Without `payment_method` (old SPA): `is_credit_card=true` behaves as today; `false` keeps a stored Pix or Debit value.
  - Conflicting `payment_method` and `is_credit_card` answer 422. Income rejects the field.
  - The card requirement follows D7 and crosses modules only through the `EntryAccounts` Public API.
- **Acceptance Criteria**
  - Pix and Debit expenses keep today's behavior, including a manual due date and an optional purchase date.
  - Credit Card requires a purchase date (current rule) and fills the due date, which the user can override. The saved value is the one sent.
  - On an account without a card (an existing card expense), no date is suggested and the due date stays as stored or typed.
  - Changing account card settings, bulk payment, or a schedule edit never recalculates an existing due date.
  - A replayed pre-deploy submission still returns the original record.
  - Balances, projections, Cash Flow, Dashboard, and bulk payment give the same figures as before.
- **Existing expenses stay editable** (D7)
  - A card expense on an account without card settings reads as Credit Card. Its description, amount, category, dates, and status can be edited, and it can be paid, bulk-paid, and deleted, **without configuring the account**.
  - Its edit form keeps Credit Card listed and selected. Saving without touching the method changes neither method nor flag.
  - An expense shown as "Not informed" can be saved without choosing a method (D6 applies to new expenses only).
  - Only choosing Credit Card for an expense, or moving a card expense to another account, requires that account to have a card, and only when the request sends `payment_method` (D7).
  - Archived account and negative balance rules apply as today.
- **Test Scenarios** Existing card expense on an unconfigured account edited, paid, bulk-paid, and deleted through both the previous and the new request shape, plus its edit form; "Not informed" expense edited; moving a card expense to accounts with and without a card. Each method on create and edit; old payloads; switching method; method not allowed by account; foreign and archived account; manual override kept across purchase date changes; slow or failed suggestion does not overwrite input or block saving; installment edit keeps the method; fingerprint replay without the new field; two users.
- **Post-deploy** Checksums of `entries` unchanged; create one Pix and one card expense with the test user.
- **Rollback** Previous images. Because the flag stays authoritative, rows written by the old version remain consistent.
- **Delivery record** 2026-12-28. Backend [PR #27](https://github.com/rafaeldoria/financial-manager-backend/pull/27), squash merged by the owner as `a97f555`. Frontend [PR #28](https://github.com/rafaeldoria/financial-manager-frontend/pull/28), squash merged as `6d655ba`, after the backend.
  - Change: the optional payment method on expenses, the method selector with the due date suggestion, and the method in the details.
  - Validation: backend `composer test` (332 tests), `composer lint`, `composer analyse`, and CI passed; frontend lint, 468 tests, build, and CI passed. `backend-reviewer`: `APPROVED`. `frontend-reviewer`: one `BLOCKING` finding fixed, then `APPROVED`. Keyboard check of the new-expense form at 375 and 1280 px in both themes against a local backend.
  - Integration with EXPENSES-001: the frontend conflict in `EntriesPage.jsx` (imports only) was resolved in the EXPENSES-001 session; CARD-002 changes stayed identical to the reviewed ones, and lint, 492 tests, build, and CI passed.
  - Rehearsal (2.3, step 2): data checksums identical before and after the migration on local legacy-shaped rows. The CARD-001 backend tests passed on the new schema.
  - Deploy: the GitHub Actions deploy job succeeded and Vercel reported success. The Fly.io release was not recorded.
  - Recovery: no independent backup (D16). No production data checksum comparison or restore test is recorded.
  - Production validation (2026-12-29): the owner checked it and asked to mark the task `Done`. The post-deploy checks are not recorded as run.

### CARD-003 — Repeat Credit Card Expense

- **Status** Done (2026-12-30)
- **Scope** A "Repeat expense" action on the details of a Credit Card expense. A dialog asks for the number of repetitions and previews the due dates and the additional total before confirmation. `GET /api/expenses/{id}/repetitions?count=N` previews and `POST` on the same path creates, both in `Entries` (D17). No migration.
- **Rules**
  - Each new expense keeps the description, amount, account, category, payment method, and purchase date of the original. It is pending, with no payment date, and has no link to the original or to the others.
  - Due dates fall in the following months, counted from the original due date: the same day, or the last day of a shorter month (the monthly schedule rule). The card settings are not applied again.
  - The quantity is an integer from 1 to 120, the installment limit.
  - Repeating does not create a new choice of method (D7), so a card expense on an account without card settings can be repeated. An archived account accepts no new expense.
- **Acceptance Criteria**
  - The action appears only for Credit Card expenses, pending or paid, on active accounts. The API refuses any other expense, and creates nothing on an archived account (the preview does not check the account).
  - R$ 204,00 due 08/01/2027 repeated 5 times creates 5 more expenses due 08/02, 08/03, 08/04, 08/05, and 08/06/2027, totaling R$ 1.020,00, as previewed.
  - The original expense does not change. Each new one can be edited and deleted on its own, and balances do not change.
  - Creation is atomic. A retry of the same submission creates nothing more.
  - A confirmation creates exactly what was previewed; if the original or its repetitions changed meanwhile, it creates nothing and asks for a new preview. A due date that already has an identical card expense is flagged before confirmation.
  - Another user's expense answers 404 on preview and creation, and another user's expenses are never flagged.
- **Test Scenarios** The example; day 29, 30, and 31 through short months, leap year, year boundary; quantity bounds; paid original; each other method and income; account without card settings and archived account; repeated and concurrent submissions; two pages confirming one preview; failure part way; two users.
- **Post-deploy** Checksums of `entries` for existing rows unchanged; with the test user, repeat one card expense, then edit and delete one of the copies.
- **Rollback** Previous images. The created expenses are ordinary ones and stay valid.
- **Delivery record** 2026-12-29. Backend [PR #29](https://github.com/rafaeldoria/financial-manager-backend/pull/29) and frontend [PR #30](https://github.com/rafaeldoria/financial-manager-frontend/pull/30), open for the owner to merge, backend first.
  - Change: the preview and creation endpoints, and the "Repeat expense" dialog. No migration, so the migration gate (2.3) does not apply.
  - Validation, with CASHFLOW-006 included: backend `composer test` suite (385 tests, run in three parts on separate test databases), `composer lint`, and `composer analyse` passed; frontend lint, 535 tests, and build passed. Keyboard and layout check at 320, 375, and 1280 px in both themes against a local backend, before CASHFLOW-006 was merged in.
  - Review: `backend-reviewer` and `frontend-reviewer`: `APPROVED`, no `BLOCKING` findings.
  - Deploy: squash merged by the owner into `main` as `a061248` (backend) and, after the backend deploy job finished, `9158149` (frontend). CI passed on both, the Fly.io deploy job succeeded, and Vercel reported success. The Fly.io release was not recorded.
  - Production validation (reported 2026-12-30): the owner validated it manually in production. The post-deploy checks are not recorded as run.

### EXPENSES-001 — Expense list, page size, and filters

- **Status** Done
- **Scope** `GET /api/expenses` accepts `per_page` (10, 25, 50, 100), `search`, `account_id`, `category_id`, `status`, `purchase_from`, `purchase_to`, `expected_from`, `expected_to`. The list shows the purchase date and gains a filter form kept in the URL, "Clear filters", and a shared page size selector. `GET /api/income` and the income page do not change.
- **Acceptance Criteria**
  - With no parameters, the response matches today's (20 per page, newest ID first).
  - Filters combine with AND. Date ranges are inclusive; either end may be empty; an end before its start answers 422.
  - "Due date" is `expected_date`. Entries without a purchase date are excluded only while a purchase filter is active.
  - Search reuses the existing case- and accent-insensitive partial match.
  - Changing a filter or page size returns to page 1; page links keep them. Archived accounts are selectable.
  - Existing information and actions remain. A missing purchase date is not invented.
- **Test Scenarios** Each filter and combinations; range boundaries; `per_page` invalid values; 0, 1, and more than one page; `%` and `_` in search; another user's account and category IDs return nothing; old request; clear filters.
- **Post-deploy** Filter and paginate real history read-only, without saving anything.
- **Delivery record** 2026-12-28. Backend [PR #26](https://github.com/rafaeldoria/financial-manager-backend/pull/26) and frontend [PR #27](https://github.com/rafaeldoria/financial-manager-frontend/pull/27), merged by the owner.
  - Change: optional filters and `per_page` on `GET /api/expenses`; in the SPA, the filter form kept in the address, "Clear filters", a shared page size selector, and the purchase date in the list. No migration.
  - Validation: backend `composer test` (274 tests), `composer lint`, `composer analyse`, and CI passed; frontend lint, 455 tests, build, and CI passed. `backend-reviewer` and `frontend-reviewer`: `APPROVED`, no `BLOCKING` findings. Keyboard and layout check at 320, 375, and 1280 px in both themes against a local backend. No production data was accessed.
  - With CARD-001 merged locally on top: no conflicts; backend 317 tests, `composer lint`, `composer analyse`, and frontend lint, 464 tests, and build passed. CARD-002 had no published branch, so it was not checked then.
  - With CARD-002, once published: it conflicted only in the imports of `EntriesPage.jsx`, resolved in frontend [PR #28](https://github.com/rafaeldoria/financial-manager-frontend/pull/28). Merged with `main`, backend 341 tests, `composer lint`, `composer analyse`, and frontend lint, 492 tests, and build passed.
  - Deploy: squash merged into `main` as `407d147` (backend) and `d271310` (frontend). CI passed on both, the Fly.io deploy job succeeded, and Vercel reported the deployment completed. The frontend was merged before the backend deploy finished, and until it did the filters were ignored.
  - The owner confirmed in production that it works.

### CASHFLOW-006 — Purchase date filter, page size, and edit links

- **Status** Done (2026-12-30)
- **Scope** Add `purchase_from`/`purchase_to` to movements **and to both bulk payment requests** (preview and POST), and `per_page` to movements. Show the purchase date in rows. Each row links to the edit page of its income, expense, or transfer.
- **Acceptance Criteria**
  - The purchase filter narrows the selected month (D12). Income and transfers are excluded while it is active. Subtotals follow the list.
  - Summary, balances, and projection are identical with and without the filter.
  - **Bulk payment settles exactly the filtered set shown to the user**, including the purchase date filter. A changed set is rejected as today.
  - Without `per_page`, the API returns 20 items.
  - Rows are keyboard-operable links. Edit pages of archived accounts keep the existing reactivation message. Editing rules and confirmations do not change.
  - Month navigation and pagination keep the filters.
- **Test Scenarios** Filter alone and combined with every existing filter; boundaries; bulk payment with the filter (count, total, stale set, replay); old bulk request without the new fields; page sizes; links by kind; two users.
- **Post-deploy** Compare summary figures before and after the deploy for the same month. Run bulk payment only with the test user.
- **Delivery record** 2026-12-29. Backend [PR #28](https://github.com/rafaeldoria/financial-manager-backend/pull/28), commit `3a378a8`. Frontend [PR #29](https://github.com/rafaeldoria/financial-manager-frontend/pull/29), commit `860d8bd`.
  - Change: the purchase date range on movements and both bulk payment requests, `per_page` on movements, the purchase date and edit link in each row, and "Current month" now keeping the filters. Two defects that made the listed set differ from the bulk payment `POST` were fixed: a search of `0` (backend) and of `all` (frontend).
  - Fingerprint (2.2): the range is not part of the `submission_id` fingerprint, like category and search. The confirmed IDs, count, and total define the effect, so a retry is never refused because of a filter.
  - Validation: backend `composer test` (350 tests), `composer lint`, `composer analyse`, and CI passed; frontend lint, 510 tests, build, and CI passed. `backend-reviewer` and `frontend-reviewer`: `APPROVED`, no `BLOCKING` findings. Keyboard check at 320, 375, and 1280 px in both themes against an isolated local backend.
  - Compatibility: based on `main` with CARD-001, CARD-002, and EXPENSES-001 merged. No migration.
  - Deploy: squash merged into `main` as `765ce56` (backend) and `06dbe6a` (frontend). CI passed on both, the Fly.io deploy job succeeded, and Vercel reported success. The frontend was merged before the backend deploy job finished. The Fly.io release was not recorded.
  - Production validation (reported 2026-12-30): the owner validated it manually in production. The post-deploy checks are not recorded as run.

## 6. Risks to production data

| Risk | Mitigation |
| --- | --- |
| Untested restore path | The migration gate (2.3) tests a Neon restore before the next production migration. |
| 6-hour history window shorter than the time to notice a problem | No independent backup (D16): data lost or damaged and noticed after the window cannot be recovered. |
| Unauthorized action on real data or production | Section 2.0. |
| Bulk payment settles more than the screen shows | CASHFLOW-006 filters preview and POST; backend deploys first. |
| Existing card expenses become uneditable or silently lose the card flag | D7 acceptance criteria and compatibility tests in CARD-002. |
| Retry rejected or duplicated after a deploy | Fingerprint rule in 2.2. |
| Frontend goes live with red CI or before the API | Backend-first order and required CI checks. |
| Longer sessions on shared or compromised devices | D1, and session invalidation on password reset in SESSION-002. |
| Profile data is personal data | Own endpoint, never logged, isolation tests. |
| Single machine: short unavailability on deploy | SESSION-003 retries reads; writes report unknown outcome. |

## 7. Stage closure

Recorded on 2026-12-30. The 13 tasks of [section 4](#4-order-and-dependencies) are `Done`, merged, deployed, and, as reported by the owner, validated manually in production. They ship as [v1.1.0](docs/releases/v1.1.0.md).

Not recorded in this stage. Closing the tasks does not mark these as done:

- The one-time Neon restore test of [2.3, step 4](#23-migration-gate-tasks-with-a-migration). The migrations of PROFILE-001, CARD-001, and CARD-002 ran without it being recorded. It remains required before the next production migration.
- Production data checksum comparisons for the deployed migrations.
- The post-deploy checks of the tasks whose delivery records do not list them.
