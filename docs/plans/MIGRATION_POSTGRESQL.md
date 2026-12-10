# Migration plan: MySQL to PostgreSQL 17

Status: steps 1 to 6 are done. Step 7 is validated and waits for the owner's approval before the merge. See [Progress](#progress). This plan does not change [TASKS.md](../../TASKS.md).

## Purpose and approved decisions

Replace MySQL with PostgreSQL 17 as the only database for local development, tests, and CI. Behavior visible to users and the API contract stay the same.

| # | Decision |
| --- | --- |
| 1 | Image `postgres:17-alpine`, pinned. No floating tag. |
| 2 | The project is not in production. No data is migrated. Databases and volumes are recreated from scratch. |
| 3 | Email uniqueness and lookup are case-insensitive through `lower(email)` and a functional unique index. No extensions (`citext` is out). |
| 4 | Tests use a dedicated database and a dedicated non-superuser role in the same PostgreSQL instance as development. The superuser provisions them. The test role has no access to the development database, including access granted through `PUBLIC`. |
| 5 | CI uses the same kind of dedicated test role: no superuser, and no exception in the PHPUnit guard. |
| 6 | Scope includes Docker, migrations, raw SQL, tests, CI, and documentation. |
| 7 | Work is committed incrementally on migration branches. Nothing is merged before the final validation. |

This is an architecture change. The approval of this plan covers it. Record it in [ARCHITECTURE.md](../../ARCHITECTURE.md) in step 6.

## Ground rules

- **Delivery mode:** individual. Each step is implemented, validated, and reviewed before the next one starts.
- **Branches and commits:** each affected repository (`backend/`, `docker/`, and the root repository) gets one migration branch, for example `chore/postgresql-migration`. Each approved step is committed and pushed to that branch as one or more incremental commits, using [`commit-and-push`](../../.agents/skills/commit-and-push/SKILL.md). Include the step number in the commit message. Approving this plan authorizes those commits and pushes to the migration branches only.
- **No merge before the end:** do not merge any migration branch into `main`, and do not mark the work as delivered, until step 7 passes. Merge the three repositories together after the owner approves the final result. This replaces the single-commit rule of consolidated mode for this migration.
- **Draft pull request:** the Backend CI workflow only runs for pull requests and pushes to `main`. Open a draft pull request for the `backend/` migration branch when step 1 is pushed, so CI runs on every later push. CI stays red until step 5, and that is expected.
- **Repositories:** verify the Git root before editing. Each step lists the repositories it touches.
- **Review:** `backend-reviewer` reviews every step that changes `backend/`. Steps that change only `docker/` or root documents have no reviewer agent. Validate them with the listed checks. `frontend/` does not change, so `frontend-reviewer` is not needed. Pass the reviewer the step scope, the diff (`git -C backend diff <base>`), and the validation results, including checks that could not run.
- **Step done** means checks passed, review `APPROVED` where applicable, and the commit is pushed to the migration branch.
- **Suite state between steps:** PHPUnit cannot pass completely until step 4. Steps 1 to 3 use the targeted checks listed in each step. Do not weaken or skip tests to get green.
- **Simplicity:** use native Laravel features. Do not add packages, abstractions, or a database-driver compatibility layer. PostgreSQL is the only supported database.

## Step overview

| Step | Scope | Repositories |
| --- | --- | --- |
| 1 | Docker runtime, PostgreSQL service, and test database | `docker/`, `backend/` |
| 2 | Migrations and case-insensitive email | `backend/` |
| 3 | Raw SQL and case-insensitive search | `backend/` |
| 4 | Test suite adaptation | `backend/` |
| 5 | CI | `backend/` |
| 6 | Documentation | root, `backend/`, `docker/`, agent definitions |
| 7 | Full revalidation, manual test, and merge | all |

Order matters. Step 4 needs steps 2 and 3. Step 5 needs step 4. Step 7 needs all others.

## Step 1: Docker runtime, PostgreSQL service, and test database

Repositories: `docker/`, `backend/`. Docker and the test database ship together, because the test database cannot be checked without the service and the service is not useful for this project without it.

**Checklist: service**
- [x] `compose.yaml`: replace `db` with `postgres:17-alpine`. Use `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` from `DB_DATABASE`, `DB_USERNAME`, and `DB_PASSWORD`. The image makes `POSTGRES_USER` a superuser. Keep it as the development role, which is the simplest option, and state this in the Docker README in step 6.
- [x] Mount the volume at `/var/lib/postgresql/data`. Rename it from `mysql-data` to `postgres-data`. Because the image is pinned, drop the image tag from the volume name.
- [x] Healthcheck with `pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"`. Keep the interval, timeout, and retries.
- [x] `backend.Dockerfile`: install `libpq-dev` and replace `pdo_mysql` with `pdo_pgsql`. Change the generated `.env` defaults to `DB_CONNECTION=pgsql` and `DB_PORT=5432`.
- [x] `.env.example`: remove `MYSQL_ROOT_PASSWORD` and `MYSQL_VERSION`. Keep the `DB_TEST_*` variables.
- [x] `frontend.Dockerfile`: replace the "MySQL" texts in the generated status screen with a neutral "database".

**Checklist: test database**
- [x] Rewrite `provision-test-db.sh` for PostgreSQL with `psql`, run by the superuser inside the `db` container. It must be idempotent, so it works on new and existing volumes.
  - Validate `DB_TEST_DATABASE` and `DB_TEST_USERNAME`: lowercase letters, digits, and underscores, at most 63 characters. Reject `postgres`, `template0`, `template1`, and the development database and role.
  - Create the role if it is missing: `LOGIN`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOINHERIT`. Set or update its password.
  - Create the database owned by the test role if it is missing. PostgreSQL has no `CREATE DATABASE IF NOT EXISTS`, so check `pg_database` first (`\gexec` or a shell check).
  - **Isolate the development database:** `REVOKE ALL ON DATABASE <development> FROM PUBLIC`, then grant `CONNECT` only to the development role if it is not already the owner. By default `PUBLIC` can connect to every database, so this revoke is what keeps the test role out. Do the same for the `postgres` database.
  - **Isolate the test database:** `REVOKE ALL ON DATABASE <test> FROM PUBLIC`, so only its owner and the superuser can connect.
  - Revoke `CREATE` on the `public` schema from `PUBLIC` in both databases.
  - Fail with a clear message when the test role already exists as a superuser or with unexpected role attributes, as the MySQL script does with its grants.
  - Verify at the end with real checks: the test role connects to the test database over TCP and runs `SELECT 1`, and its connection to the development database is refused.
- [x] `start.sh`: keep the call that provisions the test database after `db` is healthy. Pass the same three `DB_TEST_*` variables.
- [x] `compose.yaml`: keep the `DB_TEST_*` variables passed to `backend`.
- [x] `backend/tests/bootstrap.php`: set `DB_CONNECTION` to `pgsql` and reject `postgres` instead of `root`. Keep every other guard: missing credentials, test database equal to the development one, test account equal to the development one, cached testing configuration.
- [x] `backend/.env.example`: `DB_CONNECTION=pgsql`, `DB_PORT=5432`.
- [x] `TestDatabaseTest`: assert `pgsql` and use `current_database()` and `current_user`. Rename the test so it no longer mentions MySQL, and remove the `explode`. Add an assertion that the role is not a superuser (`rolsuper` is false).

**Acceptance criteria**
- `docker compose config` resolves without errors or unset-variable warnings.
- After `docker compose down -v` and `./start.sh`, all three services are healthy and `GET /api/health` returns `{"status":"ok","database":"connected"}` from the host and through the frontend proxy.
- Running `./start.sh` a second time, and on a volume created before the script existed, finishes successfully and keeps both databases and their data.
- The test role is not a superuser. `has_database_privilege` is false for the development database and for `postgres`, and a real connection attempt to the development database fails.
- `PUBLIC` has no `CONNECT` on the development or test database, checked in `pg_database.datacl`.
- `TestDatabaseTest` passes in the Compose backend container.
- PHPUnit still refuses to start with the development database, the development account, the `postgres` account, or missing credentials. Check each case once by hand and record it in the review notes.
- `grep -ri mysql docker/` returns nothing, except the README text that step 6 updates.
- No credential other than the existing local development defaults is committed.
- `backend-reviewer` returns `APPROVED` for the `backend/` part of the diff.

## Step 2: Migrations and case-insensitive email

Repositories: `backend/`.

**Checklist**
- [x] `users`: replace `string('email')->collation(...)->unique()` with a plain `string('email', 254)` and a unique index on `lower(email)` (`CREATE UNIQUE INDEX ... ON users (lower(email))`). Name the index explicitly.
- [x] `password_reset_tokens`: remove the MySQL collation. PostgreSQL cannot make a primary key functional, so store the email lowercased and keep it as the primary key. Confirm how Laravel's password broker writes and reads this column before choosing, and document the choice in the migration.
- [x] Review every `unsigned*` column (`installment_count`, `sequence`, `revision`, `resource_id`). PostgreSQL ignores `unsigned`. Decide per column whether the rule needs a `CHECK (>= 0)` or whether validation already covers it. Do not add checks without a reason in the requirements.
- [x] Confirm that `enum` columns create `CHECK` constraints, `decimal(15,2)` keeps two-decimal precision, and the foreign keys with `nullOnDelete` keep their behavior.
- [x] Edit the existing migrations in place. The project has no production data and the databases are recreated, so no new "fix" migrations are needed.
- [x] Add a short comment in the email migration explaining why the index is functional.

**Acceptance criteria**
- `php artisan migrate:fresh` succeeds on an empty PostgreSQL database and the schema has the functional unique index on `lower(email)`.
- Inserting `A@x.com` and `a@x.com` violates the unique index.
- The `\d` output for each table matches the intended columns, indexes, and constraints. Add the checked list to the review notes.
- `backend-reviewer` returns `APPROVED`.

## Step 3: Raw SQL and case-insensitive search

Repositories: `backend/`.

**Checklist**
- [x] `EntryMovements.php:109`: replace `DATE_FORMAT(actual_date, '%Y-%m')` with `to_char(actual_date, 'YYYY-MM')`. Keep the returned format.
- [x] `EntryFacts.php:21` and `:36`: replace `MAX(actual_date IS NULL)` and `MAX(next_date IS NOT NULL)` with `bool_or(...)`. Check how the result is read, since the type changes from integer to boolean.
- [x] Description search in `Entries.php:83` and `EntryMovements.php:35`: use `ilike` so the search stays case-insensitive. Keep the escaping with `addcslashes`.
- [x] Email lookups: login (the Laravel user provider), registration, forgot password, and reset password must match case-insensitively. Normalize the email to lowercase at the boundary of each flow (request preparation or the existing action) so stored values are lowercase and queries stay simple. The rate limiter in `IdentityServiceProvider` already lowercases. Keep the response for mixed-case input the same as today.
- [x] Review every aggregate (`SUM`, `CASE`, `COALESCE`) in `EntryMovements`, `EntryFacts`, `AccountMovements`, and `AccountReports`. Confirm that results keep the exact two-decimal string format that the API returns today (PostgreSQL returns `numeric` as a string with its own scale).
- [x] Review `GROUP BY` and `ORDER BY` in the same files for PostgreSQL strictness. Fix only the queries that fail.
- [x] Ordering by text (`categories.name`) depends on the database collation. Check whether any requirement or test depends on the order of names with accents or mixed case. If so, choose the simplest fix and document it. If not, leave the default.
- [x] `lockForUpdate` usage stays as is. Do not change locking, ordering of locks, or transactions in this step.

**Acceptance criteria**
- Each changed query is executed against PostgreSQL by a feature test or a manual request, and returns the same values and format as before.
- Login, registration, forgot password, and reset password accept `User@Example.com` for an account created as `user@example.com`, and registration rejects a second account that differs only by case.
- Search by description returns the same rows for `cafe`, `CAFE`, and `Cafe`.
- No `DATE_FORMAT`, `IS NULL` inside `MAX`, or other MySQL-only function remains (`grep` over `backend/app`).
- `backend-reviewer` returns `APPROVED`.

## Step 4: Test suite adaptation

Repositories: `backend/`.

**Checklist**
- [x] `RunsConcurrentRequests`: change the PDO DSN to `pgsql:host=...;port=...;dbname=...`.
- [x] **Teardown must keep the global categories** (the rows with `user_id` null, seeded by the migrations). Do not use `TRUNCATE ... CASCADE` and do not truncate `users`: `categories.user_id` references `users`, so `CASCADE` would erase the global categories, and a plain `TRUNCATE users` is refused while that foreign key exists. The test role is not a superuser, so `session_replication_role` is not available either. Use this order instead, with no special privileges:
  1. `DELETE` the user-owned categories (`user_id` not null).
  2. `DELETE FROM` the remaining tables in foreign-key order, children first, skipping `migrations` and `categories`.
  Derive the table list from `Schema::getTableListing()` as today. If a fixed order is simpler and clearer than computing the dependency order, keep a short ordered list in the helper and add a test that fails when a new table is missing from it.
- [x] Check whether any test assumes ids restart from 1 after teardown. `DELETE` does not reset sequences, and tests must not depend on specific ids.
- [x] `ConcurrentWritesTest`: update the comments. Run it several times to check that locks and the gate PDO behave the same on PostgreSQL. Fix timing or deadlock assumptions only where they fail.
- [x] `QueryExceptionHandlingTest`: replace the MySQL error (`HY000`, `2006`) with a PostgreSQL SQLSTATE and message. Confirm what the handler logs as `driver_code` for PostgreSQL and assert that. The test must still prove that no query text or bindings reach the log.
- [x] `LoginTest`, `RegisterUserTest`, `AccountsTest`: replace `new QueryException('mysql', ...)` with `'pgsql'`. Rename `test_mysql_enforces_email_uniqueness` and make it cover the case-insensitive rule from step 2.
- [x] Add or adjust tests for the behaviors changed in step 3 that are not yet covered: mixed-case email on login, forgot, and reset, and case-insensitive description search.
- [x] Keep the two-user isolation tests untouched and passing.
- [x] Derive expected values from the requirements, not from the PostgreSQL output.

**Acceptance criteria**
- `composer test` passes completely in the Compose backend container, with the dedicated test database and the non-superuser test role.
- After the concurrency tests, the global categories are still present and no user-owned rows remain. Add an assertion for both in the teardown test.
- Concurrency tests pass in three consecutive runs.
- `composer lint` and `composer analyse` pass.
- No test or helper mentions MySQL (`grep -ri mysql backend/tests`).
- `backend-reviewer` returns `APPROVED`.

## Step 5: CI

Repositories: `backend/`.

**Checklist**
- [x] `ci.yml`: replace the `mysql` service with `postgres:17-alpine`. Set `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` to disposable **development-side** credentials (for example `financial_manager`). This user is the service superuser and is never the test user. Use disposable values, valid only inside the job.
- [x] Healthcheck: `pg_isready` with the same interval, timeout, and retries.
- [x] Map port `5432/tcp` and read it with `job.services.postgres.ports['5432']`.
- [x] Add a step before PHPUnit that creates the dedicated test role and database with `psql` as the service superuser. The Ubuntu runner already includes `psql`. Keep it to a few lines: a `NOSUPERUSER NOCREATEDB NOCREATEROLE` role with a password, a database owned by that role, and `REVOKE ALL ON DATABASE ... FROM PUBLIC` on the development and test databases, the same as step 1. The script from `docker/` is not available in the `backend/` repository, so this duplication is intentional and small. Add a comment in the workflow and in the Docker script pointing to each other.
- [x] `DB_DATABASE` and `DB_USERNAME` stay the development names, and `DB_TEST_*` use the dedicated role, so the PHPUnit guard passes **without any change or exception**. Do not edit the guard for CI.
- [x] Add a check step, or an assertion in `TestDatabaseTest` (already added in step 1), that fails the job if the test role is a superuser.
- [x] `setup-php`: replace `pdo_mysql` with `pdo_pgsql`.
- [x] Keep action pins and `permissions` as they are. The frontend CI does not change.

**Acceptance criteria**
- The Backend CI workflow passes on the draft pull request, with PHPUnit, Pint, and Larastan green.
- The PHPUnit guard in `bootstrap.php` is identical to the one from step 1.
- The test role in CI is not a superuser and cannot connect to the development database (verified by the `TestDatabaseTest` assertion or a step in the job).
- The workflow has no reference to MySQL.
- `backend-reviewer` returns `APPROVED`.

## Step 6: Documentation

Repositories: root, `backend/`, `docker/`.

**Checklist**
- [x] `ARCHITECTURE.md`: update the as-is table, the diagram, the communication and persistence sections, the persistence line (`Use Eloquent and PostgreSQL`), the test section, and the established-locally row. Record the decision with its rationale: PostgreSQL 17, functional unique index for email, dedicated test role without access to the development database.
- [x] `AGENTS.md`: target stack and the dedicated test database rule.
- [x] `DEVELOPMENT_RULES.md`: persistence rule and test expectations. Mention `lower(email)`, case-insensitive search (`ilike`), and the teardown rule that keeps global categories.
- [x] `README.md` (root): starter description, volume note, and test references.
- [x] `backend/README.md`: health check, stack, `.env` variables, PDO extension, test database, and bootstrap guard description.
- [x] `docker/README.md`: services, version pinning (no `MYSQL_VERSION`), volume, the development role being the superuser, the test database section and its anchor, the `psql` access command, and the stop and delete volume notes. Update links that pointed to the old anchor (`#mysql-test-database`).
- [x] `.claude/agents/backend-reviewer.md` and `.codex/agents/backend-reviewer.toml`: MySQL becomes PostgreSQL. Add the PostgreSQL points the reviewer should check (raw SQL portability, case-insensitive email and search, lock behavior, test role isolation).
- [x] `TASKS.md`: do not edit. List the historical MySQL mentions in the delivery notes, and leave the decision to the owner.
- [x] Check the links and anchors that changed.

**Acceptance criteria**
- `grep -ri -E 'mysql|mariadb'` over the root documents, READMEs, and agent definitions returns only the allowed exceptions: this plan, historical records in `TASKS.md`, and the ARCHITECTURE decision note that explains the change.
- Every changed link and anchor resolves.
- The documented commands match the real commands from steps 1 to 5.
- The review is a self-check by the author against the acceptance criteria, plus `backend-reviewer` for the changed reviewer definition and `backend/README.md`.

## Step 7: Full revalidation, manual test, and merge

Repositories: all. Fix each failure in the repository that owns it, rerun the affected validations, and ask the affected reviewer to review the fix.

**Checklist**
- [x] Update every migration branch with the current `main` and resolve conflicts, if any.
- [x] `docker compose down -v`, then `./start.sh` from a clean state. Confirm healthy services and `/api/health`.
- [x] `composer test`, `composer lint`, and `composer analyse` in the backend container. Run `composer test` three times.
- [x] Frontend checks (`lint`, tests, and build as defined in the frontend README) to confirm nothing changed there.
- [x] Manual browser run, with two different users to check isolation: register, log in with a differently cased email, forgot and reset password, accounts, categories, income and expense entries, transfers, recurring entries, installments, credit card entries and bulk payment, search by description, the monthly report, and the pending balance indicator.
- [ ] Compare the visible values with the behavior before the migration for the reports and balances.
- [x] Confirm the CI run on the final backend branch.
- [x] Search the whole workspace for leftovers (`mysql`, `mariadb`, `pdo_mysql`, `3306`).
- [x] Ask `backend-reviewer` for a final review of the full `backend/` diff against `main`.
- [x] Record the commits and the results of each step in the delivery notes.
- [ ] With the owner's approval of the final result, merge the `backend/`, `docker/`, and root branches together, then verify that `main` of each repository passes its checks.

**Acceptance criteria**
- All automated checks pass and the manual run finds no regression.
- Checks that could not run are listed with the reason.
- The owner approves the final result before any merge.
- After the merge, the three repositories are on the migrated state at the same time, and the migration branches are no longer needed.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| The test role can reach the development database through `PUBLIC` privileges | Step 1 revokes `PUBLIC` access and verifies it with `has_database_privilege`, `datacl`, and a real refused connection. |
| Test teardown erases the global categories | Step 4 avoids `CASCADE` and `TRUNCATE users`, deletes in foreign-key order, and asserts the global categories after the tests. |
| CI uses a superuser and tempts an exception in the guard | Step 5 provisions a dedicated role in the job and leaves the guard unchanged. |
| Case-insensitive email regresses in a flow that was not changed | Step 3 normalizes at every email entry point. Step 4 tests mixed case in each flow. |
| `numeric` aggregates change the string format of amounts | Step 3 checks every aggregate, and tests derive expected values from the requirements. |
| Concurrency tests behave differently under PostgreSQL locks | Step 4 runs them repeatedly. Locking code is not changed unless a test proves a defect. |
| The three repositories end up on different states in `main` | Nothing merges before step 7, and the three branches merge together. |
| A MySQL-only function remains in a rarely used query | Step 3 greps the app code, and step 7 runs the manual flow over every module. |

## Rollback

Before the merge, rollback means discarding the migration branches. After the merge, revert the merge commits in each repository. Since no data is migrated, going back to MySQL needs only a fresh volume.

## Progress

Migration branch: `chore/postgresql-migration` in `backend/`, `docker/`, and the root repository, created from `origin/main`. Backend draft pull request: rafaeldoria/financial-manager-backend#19.

### Step 1: done

- Commits: `backend` bf944a5, `docker` af604ff, root (this plan update).
- `docker compose config`: no errors or warnings. Fresh volume `app_local_postgres-data` and `./start.sh`: the three services start and `GET /api/health` returns `{"status":"ok","database":"connected"}` on port 8000 and through the Vite proxy on port 5173.
- `./start.sh` again, and on a simulated earlier volume (test role and database dropped, `CONNECT` and `TEMP` granted back to `PUBLIC`): succeeds and keeps the development data.
- `pg_database.datacl`: `app_local` and `postgres` are `{app_local=CTc/app_local}`, `app_local_test` is `{app_local_test=CTc/app_local_test}`, with no `PUBLIC` entry. The test role has `rolsuper`, `rolcreatedb`, `rolcreaterole`, and `rolinherit` false. `has_database_privilege` is false for `app_local` and `postgres`, and real connections to both fail with `permission denied ... CONNECT privilege`.
- The script rejects an existing superuser test role, the development database or role, `postgres`, and names with uppercase letters.
- `TestDatabaseTest` passes in the Compose backend container. PHPUnit guard checked by hand: it refuses the development database, the development account, the `postgres` account, missing credentials, and a cached testing configuration.
- `composer lint` and `composer analyse` pass. The full suite was not run: it is expected to fail until step 4.
- `grep -ri mysql docker/` finds only `docker/README.md`, which step 6 updates. `docker compose down -v` was not used: the new volume did not exist yet, so `docker compose down` gave the same clean start. The old MySQL volumes (`app_local_mysql-data*`) were left untouched.
- `backend-reviewer`: `APPROVED`, with one optional suggestion (case-insensitive comparison in the guard), not applied because the provisioning script already rejects uppercase names.

### Step 2: done

- Commit: `backend` 053917e.
- `users.email`: plain `varchar(254)` with a unique index `users_email_lower_unique` on `lower(email)` and a plain `users_email_index` for lookups, since the application stores and looks up emails in lowercase (`EXPLAIN` uses it). Inserting `A@x.com` and then `a@x.com` violates `users_email_lower_unique`.
- `password_reset_tokens.email`: plain primary key. Laravel's `DatabaseTokenRepository` writes and reads it with `getEmailForPasswordReset()`, which is the stored lowercase email, never the request input.
- `unsigned*` columns: no `CHECK` added. `installment_count` (`smallint`) is validated as `between:1,120`, `sequence` is generated from 1 to that count, `revision` starts at 0 and is only incremented by the application, and `resource_id` stores generated ids.
- Foreign keys: InnoDB indexed every foreign key column implicitly and PostgreSQL does not. Explicit indexes were added for `accounts.user_id`, `categories.user_id`, and `account_id` and `category_id` on `entries`, `recurring_series`, and `installment_plans`, plus `transfers.source_account_id` and `destination_account_id`. Foreign keys already covered by a leading composite index or primary key were left alone.
- `\d` checked for every table: enums create `CHECK` constraints (`categories.type`, `entries.type`, `recurring_series.type` and `frequency`), amounts are `numeric(15,2)`, `installment_items.entry_id` and `recurring_occurrences.entry_id` are `ON DELETE SET NULL`, and the unique constraints are present.
- `php artisan migrate:fresh` runs all 10 migrations and seeds the 11 global categories. `composer lint` passes.
- `backend-reviewer`: `APPROVED`, after one follow-up review for the lookup index that its first suggestion led to.

### Step 3: done

- Commit: `backend` bff58c8.
- `completedByMonth` uses `to_char(actual_date, 'YYYY-MM')`. `EntryFacts` uses `bool_or(...)`, read with `(bool)`.
- **Description search, deviation from the checklist text:** `ilike` alone is not enough. The approved requirement (REQUIREMENTS.md, Dashboard and history, and CASHFLOW-005) is a case- and accent-insensitive partial match, and the existing `CashFlowTest` expects `cafe` to find `Café` (MySQL's `ai_ci` collation did that). The new `Entry::descriptionContains` scope compares `lower(translate(description, accents, plain))` with the same expression on the escaped pattern. No extension is needed, and the result does not depend on the database locale, because both cases of the accents are mapped. It covers common Latin accents (á à â ã ä å é è ê ë í ì î ï ó ò ô õ ö ú ù û ü ç ñ ý). Known limit: a leading-wildcard search cannot use an index. It was already like that with `LIKE`, and the query stays scoped by owner and period.
- Emails are lowercased after validation in login, forgot password, and reset password, and stored in lowercase by `RegisterUser`. The registration insert runs in `DB::transaction`: on PostgreSQL a unique violation aborts the enclosing transaction (`25P02`), and the savepoint keeps the existing 422 answer for a duplicate.
- Aggregates: every `SUM`, `CASE`, and `COALESCE` result reaches the API through `BigDecimal::toScale(2)` or through `Account::balanceWith`, which adds the two-decimal opening balance. An empty `CASE` sum returning `0` instead of `0.00` therefore does not change the format. No `GROUP BY` or `ORDER BY` needed changes. Category names are only a tie-breaker after the amount, and no requirement or test depends on their collation, so the default stays.
- Tests added now to verify this step (planned for step 4): mixed-case email for login, forgot and reset, and registration storage; search with `cafe`, `CAFE`, `Cafe`, and `CAFÉ` in Cash Flow and in the bulk payment preview. Each fails when its rule is removed.
- PHPUnit without the concurrency group passes, except the three `QueryException` tests that step 4 adapts. `composer lint` and `composer analyse` pass. `grep` finds no MySQL-only function in `backend/app`.
- `backend-reviewer`: `APPROVED`. Its warning about locale-dependent `lower()` was fixed by mapping uppercase accents, and the change was re-reviewed. Its uniqueness warning is covered by the `lower(email)` unique index from step 2.

### Step 4: done

- Commit: `backend` 5a1aeba.
- `RunsConcurrentRequests`: `pgsql:` DSN for the gate. The cleanup deletes committed rows with `DELETE` over a fixed list, `COMMITTED_TABLES`, with children before the tables they reference. In `categories` it deletes only user-owned rows. **Deviation from the checklist order:** user-owned categories cannot be deleted first, because `entries`, `installment_plans`, and `recurring_series` reference them. `categories` is therefore deleted after those tables.
- New `CommittedRowsCleanupTest`: it fails when a table is missing from `COMMITTED_TABLES`. It also fills every listed table through the API, runs the cleanup, and asserts that only the global categories remain, unchanged. Adding `TRUNCATE users ... CASCADE` to the cleanup makes it fail.
- `QueryExceptionHandlingTest`: pdo_pgsql always reports driver code `7` (`PGRES_FATAL_ERROR`) with the SQLSTATE first, as checked in the container. The test uses `['08006', 7, ...]`, asserts `['sqlstate' => '08006', 'driver_code' => 7]`, and still proves that the bound email never reaches the log.
- `LoginTest`, `RegisterUserTest`, and `AccountsTest` match PostgreSQL SQL and use `QueryException('pgsql', ...)`. `test_mysql_enforces_email_uniqueness` became `test_the_database_enforces_case_insensitive_email_uniqueness`, which inserts `First@Example.TEST` through the model after `first@example.test`.
- No test depends on ids restarting. The literal ids only exercise 401, 403, and invalid-link paths. `ConcurrentWritesTest` needed no timing or lock changes.
- `composer test`: OK (205 tests, 3190 assertions) in three consecutive runs, including the concurrency tests. `composer lint` and `composer analyse` pass. `grep -ri mysql backend/tests` finds nothing.
- `backend-reviewer`: `APPROVED`. Its warning: the list order is checked only by the cleanup failing on a foreign-key error, which is acceptable.

### Step 5: done

- Commits: `backend` 8ea1b8c, `docker` e490967 (comment in `provision-test-db.sh` pointing to the workflow).
- `ci.yml`: the `postgres:17-alpine` service runs with a disposable development-side superuser (`financial_manager`), `pg_isready` with the same interval, timeout, and retries, and port `5432` from `job.services.postgres.ports['5432']`. The `pdo_pgsql` extension replaces `pdo_mysql`. A `Provision the test database` step creates the `NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT` test role and its database, revokes `PUBLIC` access on the development, `postgres`, and test databases, and fails the job if the test role can connect to the development database.
- `tests/bootstrap.php` is identical to the step 1 version. `TestDatabaseTest` asserts that `rolsuper` is false.
- The provisioning block was first run against a disposable local `postgres:17-alpine` container. On GitHub, Backend CI run 48559437456 on the draft pull request passed: provisioning, PHPUnit (205 tests, 3190 assertions), Pint, and Larastan. Its log shows the test role refused on `financial_manager`. The workflow has no MySQL reference.
- `backend-reviewer`: `APPROVED`. Optional suggestion not applied: match "permission denied" in the negative connection check. The CI log shows that exact refusal.

### Step 6: done

- Commits: `backend` 33dd1c2 (`README.md`), `docker` a1d92dd (`README.md`), and root (this commit: `ARCHITECTURE.md`, `AGENTS.md`, `DEVELOPMENT_RULES.md`, `README.md`, and both `backend-reviewer` definitions).
- `ARCHITECTURE.md` records the decision with its rationale in the decisions table, which keeps the only allowed MySQL mention. The `docker/README.md` commit holds only the migration changes. The owner's earlier uncommitted edits to that file (the dashboard and sign-in text, and the `frontend/.env` row) are still uncommitted and untouched.
- `grep -ri -E 'mysql|mariadb'` over the root documents, the READMEs, and the agent definitions returns only the decision note. Every relative link and anchor in the changed files resolves, including `../docker/README.md#postgresql-test-database`. The documented `psql` commands were run: the development shell connects, the test role sees `app_local_test | app_local_test | f`, and `\c app_local` fails with `permission denied`.
- `TASKS.md` was not edited. Historical MySQL mentions for the owner to decide on: line 235 (Categories implementation decisions: "Validate it with MySQL feature tests"), plus related wording in lines 66, 125, 170, 214, 277, 279, 372, 477, and 548 (from `grep -n -i mysql TASKS.md`).
- `backend-reviewer`: `APPROVED` for the reviewer definitions and `backend/README.md`, with no findings.

### Step 7: validated, waiting for the owner's approval

- Branches: no repository's `main` moved since the migration branches were created. `frontend/` has no migration branch and is identical to `origin/main`.
- Startup: `./start.sh` on the existing PostgreSQL volume, then `php artisan migrate:fresh` on the development database. Health returns `{"status":"ok","database":"connected"}` on port 8000 and through the Vite proxy. `docker compose down -v` was refused by the local permission settings during this run and was not worked around. The fresh-volume start was validated in step 1, and again after the `start.sh` change below.
- Backend: `composer test` OK (205 tests, 3190 assertions) in three consecutive runs. `composer lint` and `composer analyse` pass. Backend CI passes on `33dd1c2` (run 48561704282).
- Frontend: `npm run lint` (0 warnings), `npm test` (22 files, 303 tests), and `npm run build` pass.
- Manual run: an HTTP run through the Vite proxy with the same cookies and headers as the SPA (CSRF and `X-Session-Context`). No browser tool was available, so no real browser was used. Two users and the log mailer (the local `backend/.env` was switched to `MAIL_MAILER=log` for the run and then restored to `resend`).
  - Identity: registering `Alice@Example.TEST` stores `alice@example.test`. Verification works, and login with `ALICE@example.test` succeeds. A duplicate registration differing only by case returns 422. Forgot password with `ALICE@EXAMPLE.TEST` sends a link for `alice@example.test`. Reset with `Alice@example.TEST` returns 204, the old password fails, and the new password works.
  - Money: accounts, a custom category, received income, a paid expense, a pending expense, a transfer, a recurrence with prepare, installments, and a credit card expense with bulk payment preview and payment. Search for `cafe`, `CAFE`, `Cafe`, and `CAFÉ` finds exactly `Café da manhã`.
  - Values match a hand computation from the rules: Wallet 1370.00, Bank 220.00, current balance 1590.00, completed income 500.00 and expense 110.00, pending expense 550.00, projected balance 1040.00, result 390.00, and category share 110.00 at 100.00%.
  - Isolation: Bob sees no accounts or movements, gets 404 on Alice's account (`GET` and `PATCH`), and gets 422 when posting an expense on it.
  - No comparison against a running MySQL baseline was made. The values were checked against the rules instead.
- Leftovers (`mysql`, `mariadb`, `pdo_mysql`, `3306`): only the ARCHITECTURE decision note, this plan, the `TASKS.md` history, a third-party package description in `backend/composer.lock`, and an unused `MYSQL_ROOT_PASSWORD` in the developer's untracked `docker/.env`.
- Final `backend-reviewer` on `origin/main...chore/postgresql-migration`: `APPROVED`. Follow-ups that need no fix before the merge:
  - The lowercase email storage is an application convention, and a `CHECK (email = lower(email))` could enforce it.
  - Accent folding covers common Latin accents only, and the search is a per-user scan.
  - Email normalization could live in a single place.
- Observed outside the migration: the local `MAIL_MAILER=resend` failed with `TransportException` when sending the verification email.
- `start.sh` applies migrations (docker `6777a62`): a fresh PostgreSQL volume had no tables, so register and forgot password failed with `42P01`. The script now runs `php artisan migrate --force` after the services are healthy and stops if a migration fails. Validated in a temporary Compose project with its own volume: an empty database runs all 10 migrations, a second run reports `Nothing to migrate.`, a failing probe migration (removed afterwards) makes the script exit with status 1, and the existing development volume keeps its data.
- Owner's manual browser run, including email delivery: passed.
- `docker/README.md`: the owner's pending edits on the entry page and `frontend/.env` were checked against the frontend and committed (docker `80f6d7d`).
- Final validation after these changes: `./start.sh` exits 0, health returns `{"status":"ok","database":"connected"}` on ports 8000 and 5173, `composer test` OK (205 tests, 3190 assertions), `composer lint` and `composer analyse` pass, and the frontend lint, 303 tests, and build pass.
- Cleanup: `MYSQL_ROOT_PASSWORD` removed from the developer's `docker/.env`. The unused MySQL volumes `app_local_mysql-data`, `app_local_mysql-data-latest`, and `financial-manager_mysql-data` were removed. `fm_categories_mysql-data-latest` was kept because the stopped container `fm_categories-db-1` still uses it.
- `TASKS.md` stays as a historical record. The reviewer's optional follow-ups are not implemented.
- Not done: a comparison against a running MySQL baseline. The values were checked against the rules instead.
- Remaining: the owner's approval, then merging the `backend/`, `docker/`, and root branches together and checking `main` in each repository.
