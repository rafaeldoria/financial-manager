# Financial Manager Development Backlog

Tasks are grouped by MVP planning area. Use [AGENTS.md](AGENTS.md) for the execution workflow. [REQUIREMENTS.md](REQUIREMENTS.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) govern product behavior, module boundaries, and implementation practices.

## Frontend Foundation

This preparatory work provides shared UI building blocks for the React SPA.

### FRONTEND-001 — Establish frontend foundation

- **ID** `FRONTEND-001`
- **Title** Establish frontend foundation
- **Status** Done
- **Description** Set up the shared styling, layouts, and basic UI components defined by the [design system](DESIGN_SYSTEM.md).
- **Objective** Prepare reusable UI building blocks for registration and login.
- **Scope** Configure Tailwind CSS in Vite if needed. Define global styles and semantic tokens for Light Theme and Dark Theme. Implement the authenticated sidebar, header, and content layout, and the public layout. Build the shared theme toggle, buttons, labeled fields, and feedback components needed by registration and login. Use local examples or fixtures for validation. Registration, login, and API integration belong to the Identity tasks.
- **Acceptance Criteria**
  - The Vite build includes the global styles and tokens, and both layouts use them consistently.
  - The authenticated layout shows a sidebar, header, and main content area, with keyboard-operable navigation on narrow screens. The public layout fits a single-column authentication form on mobile and desktop.
  - The basic components demonstrate labeled inputs with associated errors, a submit action with a pending state, and accessible feedback for errors and success.
  - Both layouts offer a keyboard-accessible sun and moon toggle with an accessible state. A saved choice persists across reloads and takes effect before the first paint. In the absence of a saved choice, the interface follows the system color scheme.
  - Frontend lint, build, and applicable existing tests pass. Browser checks cover both layouts in both themes at mobile and desktop widths, keyboard navigation, visible focus, contrast, and form feedback.
- **Requirements** Supports the UI for FR-001 and FR-002.

## Identity

Registration and login with an unverified email address were a temporary authorized exception for `IDENTITY-001` and `IDENTITY-002`. `IDENTITY-003` to `IDENTITY-005` complete the essential Identity flows: logout, email verification, and password recovery, with Resend as the email provider through Laravel's native mail transport. A user with an unverified email address can still sign in, but only to verify the address. Every financial module requires a verified email under [FR-001](REQUIREMENTS.md#user-accounts-and-authentication) and the [authentication rules](REQUIREMENTS.md#business-rules), as reflected in [ARCHITECTURE.md](ARCHITECTURE.md#synchronous-and-asynchronous-communication) and [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md#6-api-authentication-and-security).

Profile management (FR-004), password changes (FR-005), and financial data isolation (FR-006) remain MVP requirements outside these tasks. MFA and other additional authentication mechanisms are outside this increment. Use only Laravel's native session, email verification, notification, mail, and password broker mechanisms. Queues and workers, and custom email, token, or authentication services, are out of scope.

Before implementing the affected task, resolve the applicable planning decisions for password policy and the API contract using the source documents above.

### IDENTITY-001 — Register a user

- **ID** `IDENTITY-001`
- **Title** Register a user
- **Status** Done
- **Description** Let visitors register in the React SPA with an email address and password.
- **Objective** Create an account that can be used for login without email verification in this increment.
- **Scope** Add the registration form and Laravel registration flow with server-side validation, database-enforced email uniqueness, and Laravel password hashing. Use the approved same-origin CSRF protection.
- **Acceptance Criteria**
  - A valid SPA submission creates one account with an unverified email address and shows a success state without requiring an email step.
  - The database stores a Laravel password hash.
  - Invalid input and duplicate email submissions are rejected, with feedback in the form. A duplicate submission leaves the existing account unchanged.
  - A two-user persistence test confirms that registering a second account leaves the first account unchanged.
  - A request without valid CSRF protection cannot create an account.
- **Requirements** FR-001 (account creation and email uniqueness).
- **Dependencies** `FRONTEND-001`.
- **Implementation decisions** Use Laravel's length rule and accept up to 72 bytes for bcrypt. The original 15-character minimum was reduced to 8 characters with `IDENTITY-002`. Document the HTTP contract in the [backend README](backend/README.md#registration) and validate it with Laravel feature tests and a browser check through the same-origin proxy.

### IDENTITY-002 — Log in with email and password

- **ID** `IDENTITY-002`
- **Title** Log in with email and password
- **Status** Done
- **Description** Let registered users sign in from the React SPA with their email address and password.
- **Objective** Establish a Laravel session for the correct user and use it on subsequent SPA requests.
- **Scope** Add the login form and Laravel credential validation using Sanctum's same-origin SPA session cookies and CSRF protection. Regenerate the session on successful login.
- **Acceptance Criteria**
  - Valid credentials from an account with an unverified email address create an authenticated session and the SPA shows a signed-in state. A subsequent authenticated request resolves to the same user.
  - An unknown email address or incorrect password produces the same generic error in the form and creates no authenticated session. Using one account's password with another account's email also fails in a two-user test.
  - Laravel's built-in rate limiter returns HTTP 429 once repeated failed login attempts exceed the configured limit. The blocked user remains unauthenticated and can sign in with valid credentials after the cooldown.
  - A request without valid CSRF protection cannot establish an authenticated session.
- **Requirements** FR-002 (login).
- **Dependencies** `IDENTITY-001`.
- **Implementation decisions** Use the existing bcrypt credential format and the same-origin Sanctum session. Limit login to five credential failures per minute per IP. Document the additive HTTP contract in the [backend README](backend/README.md#login) and validate it with MySQL feature tests and Playwright through the Compose proxy.

### IDENTITY-003 — Log out

- **ID** `IDENTITY-003`
- **Title** Log out
- **Status** Done
- **Description** Let signed-in users end their session from the authenticated layout.
- **Objective** Discard the session and its data so no previous session state remains usable, including in other tabs.
- **Scope** Add a logout endpoint using Laravel's session guard with Sanctum's same-origin session and CSRF protection. Add a sign-out action to the authenticated layout. Reuse the existing HTTP client, cross-tab session notification, and login page.
- **Acceptance Criteria**
  - Logging out invalidates the server session, regenerates the CSRF token, and the former session cookie no longer resolves a user on `GET /api/user` or financial endpoints.
  - A logout request without valid CSRF protection does not end the session. A two-user test confirms that logging out one user leaves the other user's session active.
  - The SPA shows a pending state, redirects to the login page on success, and shows an error with a retry when the request fails.
  - Other open tabs stop showing the previous user's data and ask the user to sign in again. Back navigation does not restore the signed-out pages' data.
- **Requirements** FR-002 (log out).
- **Dependencies** `IDENTITY-002`.
- **Implementation decisions** Answer `204` even when no session exists, so a repeated logout is harmless. Document the contract in the [backend README](backend/README.md#logout).

### IDENTITY-004 — Verify and resend the email address

- **ID** `IDENTITY-004`
- **Title** Verify and resend the email address
- **Status** Done
- **Description** Require every user to verify their email address with a link sent by email.
- **Objective** Restrict financial modules to verified users and let unverified users complete or repeat verification.
- **Scope** Use Laravel's native `MustVerifyEmail`, verification notification, and signed, expiring URLs. Send the notification after registration and add an authenticated resend endpoint with rate limiting. Add the SPA verification notice page, which also receives the outcome of the link. Integrate Resend through Laravel's native mail transport for this and the recovery flow, with `MAIL_MAILER=log` available for development. Document the configuration in the [backend README](backend/README.md#email). Keep the existing `verified` middleware on financial routes.
- **Acceptance Criteria**
  - Registering sends one verification notification to the new address. A failure to send does not undo the registration and is logged without the address or link.
  - The signed link verifies the matching user, with or without an existing session. A tampered, expired, mismatched, or unknown link changes nothing, and the SPA explains that the link is invalid or expired. An already verified user opening the link again sees a success state.
  - A signed-in unverified user sees the notice page, can resend the email, and is told how long to wait when rate limited. A failure to send is reported with a retry option. A verified user is not sent another email.
  - Unverified users receive `403` from every financial endpoint and the SPA directs them to the notice page. Verified users keep their access.
  - Links use the configured `APP_URL` and work locally and in production. Automated tests use `Notification::fake()` and never contact Resend.
- **Requirements** FR-001 (email verification), FR-002 (access of verified users).
- **Dependencies** `IDENTITY-001`, `IDENTITY-002`.
- **Implementation decisions** Registration keeps the visitor signed out. Verification links are relative signed URLs under `/api/email/verify/{id}/{hash}` joined to `APP_URL`, so the proxy host does not affect the signature. Links expire after 60 minutes. Resend is limited to six requests per minute per user.

### IDENTITY-005 — Recover and reset the password

- **ID** `IDENTITY-005`
- **Title** Recover and reset the password
- **Status** Done
- **Description** Let users who forgot their password request a link by email and choose a new password.
- **Objective** Restore access to an account through its verified email address without revealing which addresses are registered.
- **Scope** Use Laravel's native password broker, reset notification, and token store. Add the Forgot password option to the login page, the request form, and the reset form with the existing password policy. Reuse the mail configuration from `IDENTITY-004`.
- **Acceptance Criteria**
  - The request answers the same generic result for unknown, unverified, throttled, and verified addresses. Only a verified address receives a notification, and a failure to send is logged without changing the answer.
  - The reset link opens the SPA form. A valid token sets the new password, which then works for login while the previous password is rejected. The token cannot be used a second time and expires after 60 minutes.
  - A wrong, expired, or reused token and an unknown address produce the same error. A weak password is rejected with the password policy messages. A reset for one user leaves another user's password unchanged.
  - The request and reset endpoints are rate limited by IP and answer `429` with `Retry-After`.
  - The forms show loading, success, error, and validation states in both themes. Automated tests use `Notification::fake()` and never contact Resend.
- **Requirements** FR-003.
- **Dependencies** `IDENTITY-004`.
- **Implementation decisions** The link points to `APP_URL/reset-password/{token}?email=…`. The broker's own per-user throttle of 60 seconds counts as a generic success. Document the contract in the [backend README](backend/README.md#password-recovery).

## Accounts

This increment covers the account list, creation, editing, and lifecycle. Use the authenticated React layout, existing form controls and feedback, and the [design system](DESIGN_SYSTEM.md). Use native Laravel routing, validation, authorization, and Eloquent, with Sanctum session authentication and CSRF protection for writes. Keep exact two-decimal BRL values authoritative in Laravel and format balances in the SPA using Brazilian conventions.

Before implementation, resolve the applicable API contract planning decisions. Accounts requires the Identity session and the approved verified-email access rules. The temporary Identity exception does not extend to Accounts. Verify each slice with two-user API feature tests against the dedicated MySQL test database, including direct requests using another user's IDs where applicable. Check the affected SPA interactions with a keyboard at mobile and desktop widths in both themes.

The acceptance criteria under each task cover the capabilities available in this Accounts increment. Future integration criteria belong to the tasks that introduce the relevant records or queries. Those tasks must meet their criteria before enabling the corresponding flows. Use real Accounts data for current checks and add cross-module calls when the corresponding capability exists. Keep eligibility decisions in Accounts and source records in their owning modules. Confirm the direction of the dependency during planning of the first cross-module movement flow, following the [architecture](ARCHITECTURE.md#synchronous-and-asynchronous-communication) for in-process Public APIs, dependency injection, and acyclic dependencies.

The future Transactions backlog covers movement workflows. Entries owns income, expenses, recurrences, and installments (FR-012–FR-022). Accounts owns transfers (FR-011), balances, and account lifecycle. Reporting owns consolidated balances, history, and account filters (FR-029, FR-035, FR-038). The projected balance (FR-054) remains future Accounts work and depends on completed movements and eligible pending entries and schedules.

### ACCOUNTS-001 — Create and list financial accounts with current balances

- **ID** `ACCOUNTS-001`
- **Title** Create and list financial accounts with current balances
- **Status** Done
- **Description** Let authenticated users register a financial account with a name and opening balance and see it in their account list.
- **Objective** Give users an authoritative current balance for each account from the first time they open the Accounts page.
- **Scope** Add Accounts persistence, a create form, and an authenticated list showing account names and current balances returned by Laravel. Reuse the existing layout, fields, buttons, and feedback. For an account with no movements, the current balance equals the opening balance.
- **Acceptance Criteria**
  - A valid submission saves the name and opening balance for the authenticated user. The account and its current balance appear in the list and are still available after reloading.
  - The API preserves the exact two-decimal amount, and the list labels it as the current balance and formats it in BRL. A zero balance is displayed explicitly.
  - The API rejects a missing name or invalid amount without creating an account. The form shows the validation errors, and the list communicates loading, empty, and failed states.
  - With two users, each list returns only its owner's accounts and balances. Supplying another user's identifier cannot create an account for that user. Unauthenticated and unverified users cannot list or create accounts.
- **Future integration criteria**
  - The Entries tasks that introduce movement records verify that received income and paid expenses contribute to the Accounts current balance by their actual dates and that pending entries leave it unchanged.
  - The Accounts transfer tasks verify that completed transfers contribute on both accounts with opposite signs and that both effects are applied atomically.
- **Requirements** FR-006, FR-007, FR-008 (current balance before movement integration).
- **Dependencies** `FRONTEND-001` and `IDENTITY-002`. The email verification flow is deferred with approval for this task. Accounts still requires a verified email. Use verified test users for integration checks.
- **Implementation decisions** Document the additive JSON contract in the [backend README](backend/README.md#financial-accounts). Use Laravel feature tests and Playwright through the Compose proxy to validate the API and SPA.
- **Delivery** [Backend PR #4](https://github.com/rafaeldoria/financial-manager-backend/pull/4) and [Frontend PR #5](https://github.com/rafaeldoria/financial-manager-frontend/pull/5).

### ACCOUNTS-002 — Edit a financial account

- **ID** `ACCOUNTS-002`
- **Title** Edit a financial account
- **Status** Done
- **Description** Let users edit the name of a financial account they own and change its opening balance while it has no persisted financial links.
- **Objective** Keep account information up to date through the Accounts page.
- **Scope** Add the Laravel update operation and a prefilled React edit form that reuses the account form components. Support name and opening-balance editing for the accounts available in this increment.
- **Acceptance Criteria**
  - An owner can save a valid name and see it in the account list and edit form after reloading. The opening and current balances remain unchanged by the rename.
  - For an account without financial links, the owner can save a valid opening balance. The new opening balance persists exactly in BRL and appears as the current balance after reloading.
  - Laravel rejects an invalid name or opening balance. The form shows the error and the saved values remain in effect.
  - With two users, each can edit their own account. Direct requests to load or update the other user's account for editing are rejected without disclosing or changing its data.
- **Future integration criteria**
  - The Entries and Accounts transfer tasks integrate and test the links they introduce. Laravel checks persisted active and historical links when saving a change to the opening balance. Pending and completed entries, either side of a transfer, and linked series and plans block the change even when the net movement effect is zero. The SPA shows a read-only opening balance when the server reports a link. A separate name update still succeeds.
  - The movement correction and schedule tasks verify that editing stays blocked while any historical movement or other financial link persists. Editing becomes available again after all links are effectively removed. Eligibility uses the remaining persisted records without a separate audit trail for deleted movements.
- **Requirements** FR-006, FR-008, FR-009.
- **Dependencies** `ACCOUNTS-001`.
- **Implementation decisions** Extend the existing [Accounts HTTP contract](backend/README.md#financial-accounts) with owner-scoped detail and partial updates. Validate the changes with MySQL feature tests and Playwright through the Compose proxy.
- **Delivery** [Backend PR #5](https://github.com/rafaeldoria/financial-manager-backend/pull/5) and [Frontend PR #6](https://github.com/rafaeldoria/financial-manager-frontend/pull/6).

### ACCOUNTS-003 — Delete an account without financial links

- **ID** `ACCOUNTS-003`
- **Title** Delete an account without financial links
- **Status** Done
- **Description** Let users remove an account they own when it has no financial links.
- **Objective** Allow removal of unused accounts while preserving the integrity of financial records.
- **Scope** Add the delete action for accounts without financial links and show the outcome in the SPA.
- **Acceptance Criteria**
  - The owner can delete an account without financial links, including an account whose balance comes entirely from a nonzero opening balance. After success it disappears from the list and remains absent after reloading.
  - With two users, each can delete their own eligible account. A direct request using the other user's account ID is rejected and leaves that account intact.
- **Future integration criteria**
  - The Entries and Accounts transfer tasks enforce and test deletion eligibility in Laravel at the time of the request for the links they introduce. Linked entries and transfers in either direction prevent deletion, even when the current balance is zero. The account and its records remain intact, and the SPA explains why deletion is unavailable.
  - The Entries recurrence and installment tasks verify that each linked series or plan prevents deletion even when it has no generated occurrences.
- **Requirements** FR-006, FR-010 (deletion).
- **Dependencies** `ACCOUNTS-001`.
- **Delivery** [Backend PR #6](https://github.com/rafaeldoria/financial-manager-backend/pull/6) and [Frontend PR #7](https://github.com/rafaeldoria/financial-manager-frontend/pull/7).

### ACCOUNTS-004 — Archive and reactivate a financial account

- **ID** `ACCOUNTS-004`
- **Title** Archive and reactivate a financial account
- **Status** Done
- **Description** Let users archive eligible linked accounts and reactivate them when needed.
- **Objective** Keep inactive accounts out of new movement workflows while preserving their financial history.
- **Scope** Show the active status of accounts in the list. Add the lifecycle operations with the future movement integrations that provide eligible linked accounts.
- **Acceptance Criteria**
  - The list shows the user's accounts as active. Archive and reactivate actions are unavailable, including for an unlinked account with a zero balance.
  - With two users, each list shows only its owner's account statuses.
- **Future integration criteria**
  - The Entries and Accounts transfer tasks activate and verify the lifecycle for the account links they introduce. The owner can archive a linked account only with an authoritative current balance of exactly zero and no open commitments. Laravel rejects positive and negative balances and any open commitment, including pending income or expenses and outstanding recurring or installment commitments. The SPA shows the resulting status after reloading and explains a rejected action.
  - Laravel rejects direct attempts to archive an unlinked account or reactivate an active account. With two users, direct requests to archive or reactivate the other user's account are rejected without disclosing or changing its status.
  - The movement tasks verify that archival preserves records and account references and blocks new entries, transfers in either direction, and corrections affecting an archived account. Reactivation restores the ordinary movement rules and retains the same account and history.
  - The Reporting tasks verify that movements from archived accounts still contribute to applicable historical balances and reports.
- **Requirements** FR-006, FR-010 (archival and reactivation). Related acceptance scenarios include FR-011, FR-013, FR-018, and FR-029.
- **Dependencies** `ACCOUNTS-001`.

## Categories

Categories is a backlog area within Laravel's `Entries` module. Each slice includes the Laravel API and React SPA. Use the authenticated layout, shared controls and feedback, and the [design system](DESIGN_SYSTEM.md). Use same-origin Sanctum sessions and CSRF protection for writes. Derive custom category ownership from the session and enforce visibility and write rules in Laravel. [Module responsibilities](ARCHITECTURE.md#application-modules-and-responsibilities)

Keep verified-email access mandatory for Categories. Delivery of the verification flow is deferred with approval for this increment. Use verified test users for integration checks. Verify each slice with two-user API feature tests against the dedicated MySQL test database, including direct requests using the other user's category IDs where applicable. Check affected SPA interactions by keyboard at mobile and desktop widths in both themes. [Development and test rules](DEVELOPMENT_RULES.md#tests)

The [category requirements](REQUIREMENTS.md#categories) define the shared predefined catalog and custom category rules. The Transactions slices must meet the future integration criteria before enabling the corresponding flows. The Transactions slices protect category links from saved entries, recurring series, and installment plans. Category archival and reactivation remain outside the Transactions scope.

### CATEGORIES-001 — List predefined categories and create custom categories

- **ID** `CATEGORIES-001`
- **Title** List predefined categories and create custom categories
- **Status** Done
- **Description** Let users browse the shared predefined catalog and create their own income and expense categories.
- **Objective** Give each user a list that combines the predefined set with their own categories and makes the type and origin clear.
- **Scope** Add category persistence, initialize the shared [predefined set](REQUIREMENTS.md#initial-predefined-catalog), and provide authenticated Laravel list and create operations. Add a Categories page and create form in React. Require a name and either `income` or `expense` when creating a custom category. The saved type is immutable.
- **Acceptance Criteria**
  - Two verified users with no custom categories see the same predefined category IDs, names, and types. The list matches the complete initial catalog, and the SPA conveys type and origin in text.
  - A valid submission for each type saves a custom category for the signed-in user. Its name, type, and custom origin appear in the list and persist after reloading.
  - Laravel rejects a missing or invalid name and a missing or unsupported type without creating a category. The form associates errors with the relevant fields, and the list handles loading, empty, and error states.
  - With custom categories for two users, each list includes the predefined set and only that user's custom categories. A supplied owner ID cannot create a category for another user. Unauthenticated and unverified users cannot list or create categories.
- **Future integration criteria**
  - Entry forms offer predefined categories and the user's own custom categories of the matching type. On each income or expense write, Laravel requires the resulting record to reference a valid category of that type. Tests cover successful assignment from both sources and rejection of missing, unknown, wrong-type, and other-user custom category IDs without creating or changing an entry.
- **Requirements** FR-006, FR-023, FR-024, FR-027 (type display and future matching), FR-028 (future assignment).
- **Dependencies** `FRONTEND-001` and `IDENTITY-002`. Assignment verification belongs to the future Transactions slices that save entries.
- **Implementation decisions** Document the additive JSON contract in the [backend README](backend/README.md#categories). Validate it with MySQL feature tests and Playwright through the Compose proxy.
- **Delivery** [Backend PR #8](https://github.com/rafaeldoria/financial-manager-backend/pull/8) and [Frontend PR #9](https://github.com/rafaeldoria/financial-manager-frontend/pull/9).

### CATEGORIES-002 — Rename custom categories


- **ID** `CATEGORIES-002`
- **Title** Rename custom categories
- **Status** Done
- **Description** Let users rename their own custom categories.
- **Objective** Keep category names useful while preserving category identity, ownership, and type.
- **Scope** Add a Laravel rename operation and a prefilled React form that reuses the creation controls. Offer editing only for the signed-in user's custom categories. The name is the only editable field.
- **Acceptance Criteria**
  - An owner can save a valid name and see it in the list and edit form after reloading. The category ID, owner, and type stay the same.
  - The SPA offers only the name for editing. Laravel rejects a missing or invalid name or an attempted type change. A rejected request leaves the category unchanged, and the form displays relevant validation feedback.
  - The SPA offers no edit action for predefined categories. Laravel rejects direct rename requests for predefined categories and preserves the shared catalog.
  - With two users, each can rename their own custom category. Direct requests to load the other user's category for editing or to rename it are rejected without disclosing or changing its data. A supplied owner ID cannot transfer ownership.
- **Requirements** FR-006, FR-025, FR-027.
- **Dependencies** `CATEGORIES-001`.
- **Delivery** [Backend PR #8](https://github.com/rafaeldoria/financial-manager-backend/pull/8) and [Frontend PR #9](https://github.com/rafaeldoria/financial-manager-frontend/pull/9).

### CATEGORIES-003 — Delete unused custom categories

- **ID** `CATEGORIES-003`
- **Title** Delete unused custom categories
- **Status** Done
- **Description** Let users confirm deletion of their own custom categories without financial links.
- **Objective** Remove unused custom categories while preserving financial records and their references.
- **Scope** Add a delete action and accessible confirmation dialog to the Categories page. Require confirmation and enforce ownership and deletion eligibility in Laravel at deletion time. Verify deletion before financial links exist. The future Transactions slices protect the links they introduce.
- **Acceptance Criteria**
  - The confirmation dialog identifies the category and offers cancel and delete actions. Canceling sends no delete request and leaves the category in the list. A request without confirmation leaves the category intact.
  - After confirming, an owner can delete an unused custom category. It disappears from the list and remains absent after reloading.
  - The SPA offers no delete action for predefined categories. Laravel rejects direct deletion requests for predefined categories and preserves the shared catalog.
  - With two users, each can delete their own unused custom category. A confirmed direct request using the other user's category ID is rejected and leaves that category intact.
- **Future integration criteria**
  - A confirmed direct deletion request is rejected for a category linked to a saved income or expense or to another reference that counts as use. The category and linked records remain intact, and the SPA explains that the category is in use. Concurrent assignment and deletion cannot leave a dangling reference. Verify these cases when each qualifying reference is introduced.
- **Requirements** FR-006, FR-026, FR-028 (preservation of entry associations).
- **Dependencies** `CATEGORIES-001`. Verification of linked-category rejection belongs to the future Transactions slices that introduce qualifying references.
- **Delivery** [Backend PR #8](https://github.com/rafaeldoria/financial-manager-backend/pull/8) and [Frontend PR #9](https://github.com/rafaeldoria/financial-manager-frontend/pull/9).

## Transactions

Transactions is a backlog area. Laravel `Entries` owns income, expenses, categories, recurrences, and installments. `Accounts` owns accounts, their current balances and lifecycle, and transfers. Each task is a vertical slice with Laravel API and React SPA changes. Cross-module calls use the owning module's Public API and in-process dependency injection. Keep the dependency graph acyclic and coordinate consistency-critical checks and writes in one MySQL transaction with appropriate concurrency protection. [Module responsibilities](ARCHITECTURE.md#application-modules-and-responsibilities) · [Communication rules](ARCHITECTURE.md#synchronous-and-asynchronous-communication)

All slices require verified-email access, the saved IANA time zone from FR-004, and the applicable API contract planning decisions. Use native Laravel validation, authorization, Eloquent, Sanctum sessions, and CSRF protection. Keep authoritative amounts exact to two BRL decimal places. Reuse the authenticated React layout, forms, lists, feedback, and confirmation patterns. Paginate interactive histories and prevent repeated submissions while a request is pending. Verify each slice with two verified users on the dedicated MySQL test database, covering scoped reads, direct writes with foreign IDs, and rejected operations without side effects. Verify affected SPA flows by keyboard at mobile and desktop widths in both themes. [Development rules](DEVELOPMENT_RULES.md#tests) · [Design system](DESIGN_SYSTEM.md)

Each movement slice integrates the financial links it introduces with account deletion and opening-balance eligibility. Any remaining persisted link, including a historical link, blocks deletion and opening-balance changes even at a zero balance. The SPA shows the opening balance as read-only, and a separate name update still succeeds. Removing all links restores editing. The new opening balance then becomes the current balance. Eligibility uses the remaining persisted records.

Archive only linked accounts with an exact zero balance and no open commitments. Reject reactivation of an active account. Preserve history and reject writes affecting archived accounts until reactivation. Verify these rules for each new reference. Saved entries, recurring series, and installment plans count as category use.

Cash Flow, the projected balance display and calculation, and Dashboard remain future slices. Provide the movement and schedule data they will need, including one contribution per eligible occurrence and the date and state needed to apply FR-054.

### TRANSACTIONS-001 — Record and manage income

- **ID** `TRANSACTIONS-001`
- **Title** Record and manage income

- **Status** Done
- **Description** Let users create, browse, edit, and delete their pending and received income.
- **Objective** Bring the first completed movement into the authoritative current balance while preserving account and category integrity.
- **Scope** Add the income form, detail, paginated history, and settlement and correction actions. Integrate account balances and lifecycle and the category assignment and deletion checks before income can create financial links.
- **Acceptance Criteria**
  - Manual income defaults to pending. The create form can record it as received with an actual receipt date. An income entry saves its amount, description, expected receipt date, visible income category, and owned active account. Receipt requires an actual date and preserves the expected date. Returning to pending removes its completed contribution. Pending rows show overdue, due today, or future in the user's saved time zone.
  - The account list shows the balance returned by Laravel after creation, receipt, correction, or confirmed deletion. Pending income leaves it unchanged. Received income contributes once by its actual date. Changing an entry's amount, date, or account replaces its prior effect. Dismissing deletion leaves the record and balance unchanged.
  - Forms offer only eligible accounts and matching categories from the predefined catalog or the user's own custom categories. Laravel rejects missing, unknown, wrong-type, or foreign references. Pending and received income protect linked accounts and categories from deletion and block opening-balance changes. Renaming a custom category preserves its linked entries and immutable type.
  - An owner can archive and reactivate an eligible account in the Accounts SPA. The API rejects archival for a nonzero balance or pending income and rejects lifecycle operations for another user’s account. An eligible archived account retains its income history and rejects new income and corrections, including a move to or from that account, until reactivation. Concurrent assignment and lifecycle or category changes preserve valid references and balances.
- **Requirements** FR-004 (saved time zone), FR-006, FR-008–FR-010, FR-012–FR-014, FR-016, FR-025–FR-028, FR-054 (pending labels).
- **Dependencies** `ACCOUNTS-001`–`ACCOUNTS-004`, `CATEGORIES-001`–`CATEGORIES-003`, and the common prerequisites above. The movement-dependent criteria in Accounts and Categories are completed here for income.
- **Implementation decisions** Accounts reads the balance and link facts through the Entries Public API. A Laravel HTTP action coordinates entry writes through both Public APIs in one transaction, acquiring account locks through Accounts.

### TRANSACTIONS-002 — Record and manage expenses

- **ID** `TRANSACTIONS-002`
- **Title** Record and manage expenses
- **Status** Done
- **Description** Let users create, browse, edit, and delete pending and paid expenses, including single-payment card purchases.
- **Objective** Track payment commitments and update current balances when payment is recorded.
- **Scope** Reuse the income workflow patterns for expense forms, details, and history. Apply expense category and account eligibility rules. Add the payment confirmation flow and support card purchases through the ordinary pending expense form.
- **Acceptance Criteria**
  - Manual expenses default to pending. The create form can record an ordinary expense as paid with an actual payment date. A pending expense appears in its owner's history with its account, expense category, and expected date. It leaves the current balance unchanged. Payment records an actual date on the same entry and preserves the expected date. Editing the amount, account, date, or status replaces its previous effect. Confirmed deletion removes the entry and its effect.
  - Recording or correcting a payment that would leave a negative balance asks for confirmation. Laravel rechecks account state and the resulting balance at write time. Declining or rejecting the request leaves the entry and account balances intact.
  - A single-payment card purchase creates one pending expense. Repeating the same submission after a retry creates no duplicate. Settlement updates that expense and applies its amount once. Separate purchases with identical details remain possible.
  - Expense requests enforce account ownership and lifecycle, category visibility and type, and linked-account and category deletion protection. Pending and paid expenses block opening-balance changes. Pending expenses block archival. After reactivation, the account accepts eligible expenses again.
- **Requirements** FR-006, FR-008–FR-010, FR-017–FR-019, FR-022, FR-025–FR-028, FR-054 (pending labels). [Credit-card purchases in V1](REQUIREMENTS.md#credit-card-purchases-in-v1)
- **Dependencies** `TRANSACTIONS-001`.

### TRANSACTIONS-003 — Transfer money between accounts

- **ID** `TRANSACTIONS-003`
- **Title** Transfer money between accounts
- **Status** Done
- **Description** Let users record, browse, edit, and delete transfers between their accounts.
- **Objective** Move funds between accounts while preserving the combined balance and a single transfer record.
- **Scope** Add the Accounts transfer API and React form, list, and correction actions for the amount, operation date, source, and destination. A transfer has two distinct accounts and requires no category.
- **Acceptance Criteria**
  - One transfer appears in its owner's list with amount, date, source, and destination. The current balances show equal and opposite effects. An edit replaces both prior effects, including when either account changes. Confirmed deletion removes both effects and the transfer.
  - For each create, edit, or delete, a failure rolls back all changes. Concurrent operations preserve both effects without lost updates. When the resulting balance requires a warning, Laravel requires confirmation and rechecks the operation at write time.
  - Laravel rejects the same account on both sides and rejects foreign or archived accounts. Corrections check all accounts affected by the original and replacement transfer. Transfer links protect both accounts from deletion and block opening-balance changes. Archival preserves history, and reactivation allows eligible transfers again.
- **Requirements** FR-006, FR-008–FR-011, FR-035 (single transfer presentation), FR-036 (operation date).
- **Dependencies** `TRANSACTIONS-001` for the current-balance and account lifecycle integration.

### TRANSACTIONS-004 — Manage recurring income and expenses

- **ID** `TRANSACTIONS-004`
- **Title** Manage recurring income and expenses
- **Status** Done
- **Description** Let users set up and change weekly, monthly, or yearly series and manage individual occurrences.
- **Objective** Track repeated receipts and payments using the ordinary entry rules.
- **Scope** Add series setup, listing, change and cancellation previews, and access to individual occurrences. Resolve occurrences through a requested end date, including earlier eligible pending occurrences, without unbounded future generation. Reuse settlement and correction from manual entries.
- **Acceptance Criteria**
  - A series requires a start date, a supported frequency, an active account, and a matching visible category. Its end date is optional. A bounded request returns each eligible occurrence once, including earlier still-pending items. Repeat or concurrent requests produce no duplicates. A due occurrence remains pending until explicitly settled.
  - A monthly series anchored on January 31 uses the last day of February and returns to March 31. An annual series anchored on February 29 uses February 28 in common years and February 29 in leap years.
  - A preview identifies affected pending occurrences due today or later in the user's time zone. For an open-ended series, it shows the effective date and schedule criteria. Confirmation rechecks eligibility and applies the change atomically. Dismissing leaves everything intact. Overdue and settled occurrences remain available for individual correction, and individually deleted occurrences stay deleted.
  - Outstanding recurrence commitments block archival even before their occurrences are persisted. Persisted series and occurrence references protect the linked account and category from deletion and block opening-balance changes, including for a series with no generated occurrences. Settlement uses the actual date and amount once.
- **Requirements** FR-006, FR-008–FR-010, FR-012–FR-018, FR-020, FR-022, FR-025–FR-028, FR-054 (occurrence eligibility).
- **Dependencies** `TRANSACTIONS-001` and `TRANSACTIONS-002`.

### TRANSACTIONS-005 — Manage installment expenses

- **ID** `TRANSACTIONS-005`
- **Title** Manage installment expenses
- **Status** Done
- **Description** Let users schedule a purchase as monthly pending expenses and manage the resulting plan and installments.
- **Objective** Track each payment separately and charge the account only when an installment is paid.
- **Scope** Add plan setup and listing, atomic creation of the finite installment set, and plan edit and cancellation previews. Accept the total, installment count, first expected payment date, payment account, and expense category. Reuse expense settlement and individual correction.
- **Acceptance Criteria**
  - A BRL 100.00 purchase in three installments creates exactly three expenses with the selected account and category. Their amounts are BRL 33.33, BRL 33.33, and BRL 33.34. The final installment absorbs the difference so the amounts total BRL 100.00. For a first due date of January 31, the next dates are the last day of February and March 31.
  - A failed creation leaves no partial plan. Retrying the same submission creates no duplicate plan or expenses. A bounded query returns each eligible installment through its end date once, including earlier installments still pending. Each stays pending until explicitly paid. Settlement updates that installment using its actual date. The plan total and card statement payment create no separate movements.
  - Preview and confirmation restrict plan changes to pending installments due today or later in the user's time zone. Declining preserves the plan. Overdue and paid installments remain available for individual correction, and individually deleted installments stay deleted.
  - Only paid installments affect the current balance. Outstanding installments block archival, and persisted plan and installment references protect linked accounts and categories from deletion and block opening-balance changes, including for a plan with no remaining installments.
- **Requirements** FR-006, FR-008–FR-010, FR-017–FR-019, FR-021–FR-022, FR-025–FR-028, FR-054 (installment eligibility). [Credit-card purchases in V1](REQUIREMENTS.md#credit-card-purchases-in-v1)
- **Dependencies** `TRANSACTIONS-002` for expense operations and `TRANSACTIONS-004` for the schedule change workflow.

## Cash Flow

Cash Flow is a backlog area owned by the `Reporting` module, which reads movements and balances only through the Public APIs of `Entries` and `Accounts`. It provides the monthly movement view, period balances, the FR-054 projection, and the query filters. Each task is a vertical slice with Laravel API and React SPA changes. Reporting calculations use the existing movement and balance rules without duplicating them, and transfers appear once in general views while contributing zero net effect to consolidated figures (FR-029, FR-035, FR-038).

All slices require verified-email access, the saved IANA time zone, which is `America/Sao_Paulo` for the period and today's date, and exact two-decimal BRL amounts. Verify each slice with two verified users on the dedicated MySQL test database, covering scoped reads, foreign account and category IDs in filters, and archived-account history. Verify affected SPA flows by keyboard at mobile and desktop widths in both themes. [Development rules](DEVELOPMENT_RULES.md#tests) · [Design system](DESIGN_SYSTEM.md) · [Communication rules](ARCHITECTURE.md#synchronous-and-asynchronous-communication)

Cash Flow must not introduce Dashboard charts, category grouping, or AI features. The approved Cash Flow decisions are recorded under [Cash Flow decisions](#cash-flow-decisions). Cash Flow screens and projected balances are released only after `CASHFLOW-004`, so no partial schedule data is presented as complete.

### CASHFLOW-001 — Browse monthly movements

- **ID** `CASHFLOW-001`
- **Title** Browse monthly movements
- **Status** Done
- **Description** Let users view all movements of a selected calendar month and move between months.
- **Objective** Provide the authoritative movement list that the other Cash Flow slices extend.
- **Scope** Create the `Reporting` module and its Public API query for movements in an inclusive month period, returning one item per movement. Add the Cash Flow page with previous, next, and current-month navigation, a paginated list, and status labels. Pending entries use their expected date; completed entries use their actual date; transfers use their operation date.
- **Acceptance Criteria**
  - The default period is the current month in the user's time zone. Navigation sets the first and last calendar days of the month, and times on both boundary dates are included. A transfer on June 30 appears in June and not in July.
  - A pending expense expected on May 31 appears once in May and not in June. After payment on June 3, it appears in June and not in May, and its details show both dates.
  - Income, expenses, and transfers appear once each. A transfer shows its amount, source account, and destination account, and never appears as two rows.
  - Pending rows show overdue, due today, or future from the API, based on today in the user's time zone and independent of the selected month. Completed rows show no pending label.
  - Archived accounts keep their historical movements in the list, labeled as archived. Foreign movements never appear.
  - Pagination uses a stable order and does not change totals or item identity across pages.
- **Requirements** FR-035, FR-036, FR-054 (pending labels), [History period filter scenarios](REQUIREMENTS.md#history-period-filter-acceptance-scenarios).
- **Dependencies** `TRANSACTIONS-001`–`TRANSACTIONS-005` and `ACCOUNTS-004` for archived-account history.

### CASHFLOW-002 — Show monthly balances and totals

- **ID** `CASHFLOW-002`
- **Title** Show monthly balances and totals
- **Status** Done
- **Description** Show the starting balance, planned and completed income and expenses, the current balance, and the overdue total for the selected month.
- **Objective** Give users a reconciled monthly position based on the approved balance rules.
- **Scope** Add the Reporting summary query for the selected month. It derives the period opening balance from opening balances and completed movements before the first day of the month, and uses Accounts and Entries Public APIs for balances and movements. Add the summary cards and their period labels to the Cash Flow page.
- **Acceptance Criteria**
  - The opening balance equals the account opening balances plus completed movements dated before the period start, including historical contributions from archived accounts.
  - Completed income and expenses use actual dates within the month. Pending income and expenses use expected dates within the month. Overdue pending entries are summed separately and are not restricted to the selected month.
  - Transfers are excluded from income and expense totals. They change individual account balances but net to zero in consolidated figures.
  - The current balance reflects only completed movements. The consolidated current balance equals the sum of account balances, and archived accounts contribute their historical balance effect.
  - Cents-precision examples from the monthly result scenarios produce the expected totals, including an income of 0.10 and 0.20 and an expense of 0.10 with a result of 0.20 (completed only).
  - An account created during the month shows its opening balance on a separate line. It is not counted as income and does not change the period's starting balance.
  - Summary totals match the unfiltered list totals for the same month, and a second user's data changes no value.
- **Requirements** FR-008, FR-029 (transfer neutrality and archived contributions), FR-054 (opening balance), [Business rules](REQUIREMENTS.md#business-rules).
- **Dependencies** `CASHFLOW-001`, `ACCOUNTS-004`, `TRANSACTIONS-001`–`TRANSACTIONS-003`.

### CASHFLOW-003 — Show projected balance from recorded movements

- **ID** `CASHFLOW-003`
- **Title** Show projected balance from recorded movements
- **Status** Done
- **Description** Show the projected balance at the end of the selected month, beside the current balance, from manual entries and transfers.
- **Objective** Apply the deterministic FR-054 rules to recorded data, including carry-forward of open pending entries.
- **Scope** Add the Reporting projection for the selected period. It starts from the CASHFLOW-002 opening balance, applies completed movements in the period, and adds pending income and expenses whose expected dates are on or before the period end, including earlier open entries. Each movement contributes at most once. Show the current and projected balances with explicit labels and the period name. The projected balance is verified through the Reporting API in this slice and displayed only after `CASHFLOW-004` supplies schedule occurrences.
- **Acceptance Criteria**
  - A pending expense expected on May 31 and still open affects the June projection and does not appear in the June history. Once paid, its actual-date effect applies.
  - A pending income expected after the period end does not affect the projection. A pending entry expected on the period end is included.
  - Completed transfers within the period change each account but not the consolidated projection. Pending entries do not change the current balance.
  - Repeated requests with the same records and period return the same amount. The projection uses exact two-decimal arithmetic.
  - Labels overdue, due today, and future are computed by the API and are independent of the selected period.
  - Two-user isolation tests confirm that another user's pending entries never enter a projection.
- **Requirements** FR-054, FR-036 (carry-forward), FR-029, [Projected balance](REQUIREMENTS.md#business-rules), [History period filter scenarios](REQUIREMENTS.md#history-period-filter-acceptance-scenarios).
- **Dependencies** `CASHFLOW-002`. Schedule occurrences are added in `CASHFLOW-004`, which must complete before the projected balance is displayed.

### CASHFLOW-004 — Include recurrences and installments in projections

- **ID** `CASHFLOW-004`
- **Title** Include recurrences and installments in projections
- **Status** Done
- **Description** Add eligible recurring occurrences and installments to the monthly projection and to the movement list.
- **Objective** Make the projection and the movement list reflect the same scheduled commitments and receipts.
- **Scope** Add an Entries Public API operation that prepares each user's recurring series through a requested end date by reusing the existing idempotent `Recurrences::resolve()` generation. The SPA calls it with an explicit POST before requesting a period. Cash Flow GET endpoints only read persisted rows, which are deduplicated by the key `(series_id, scheduled_date)`. Installment rows already exist from their creation in `TRANSACTIONS-005`. Reporting uses these rows in CASHFLOW-001 and CASHFLOW-003. If preparation fails, the page shows an error instead of a partial projection.
- **Acceptance Criteria**
  - An occurrence dated after the period end is excluded. Earlier pending occurrences are included once in the projection.
  - A settled occurrence counts only through its actual date. A deleted occurrence stays out of the list and the projection.
  - A BRL 100.00 purchase in three installments contributes BRL 33.33, BRL 33.33, and BRL 33.34 on its expected dates. A monthly series anchored on January 31 uses the last day of February and then March 31.
  - Repeated requests and concurrent requests produce no duplicate rows or projection amounts. Cash Flow GET requests perform no writes.
  - A series with no end date is bounded only by the requested period end. The query uses the owner's scope, and a second user's series and plans never contribute.
- **Requirements** FR-015, FR-020, FR-021, FR-036, FR-054 (scheduled occurrences), [Scheduled movement forecast scenarios](REQUIREMENTS.md#scheduled-movement-forecast-acceptance-scenarios), [Recurrence and installments](REQUIREMENTS.md#business-rules).
- **Dependencies** `CASHFLOW-003`, `TRANSACTIONS-004`, `TRANSACTIONS-005`.

### CASHFLOW-005 — Filter and search movements

- **ID** `CASHFLOW-005`
- **Title** Filter and search movements
- **Status** Done
- **Description** Let users narrow the Cash Flow list and summary by account, category, movement type, and description.
- **Objective** Make the approved filters combine correctly with the period, the list, and the summary.
- **Scope** Add account, category, and type filters (All movements, Income, Expenses, Transfers) and a description search to the Reporting query and the Cash Flow page. Filters combine with the selected month. Category, type, and description filters change only the list and its subtotals. The account filter also scopes balances and projections to that account. Pagination resets when a filter changes.
- **Acceptance Criteria**
  - The account filter returns movements for that account. A transfer appears as an outflow for its source and as an inflow for its destination.
  - The category filter returns only movements with the selected category. Transfers have no category and do not match it.
  - The type filter returns only the selected type. All movements applies the other filters without a type restriction. Each matching transfer appears once in the general view.
  - The search returns movements whose descriptions contain the text, ignoring case and accents. `%` and `_` in the search text match literally. Foreign accounts and categories are rejected.
  - Category, type, and description filters leave balances and projections unchanged. With an account filter, balances and projections equal the values of that account for the selected period.
- **Requirements** FR-035, FR-036, FR-037, FR-038, FR-039, FR-040, [Movement type filter scenarios](REQUIREMENTS.md#movement-type-filter-acceptance-scenarios).
- **Dependencies** `CASHFLOW-001` and `CASHFLOW-002`. The account filter extends the balance and projection scope of `CASHFLOW-002` and `CASHFLOW-003`.

### Cash Flow decisions

- **Transfers** Transfers are not part of income or expense totals and have zero net effect in consolidated figures. They appear in the list and change individual account balances.
- **Filters** Category, type, and description filters change only the list and its subtotals. The account filter scopes balances, totals, and projections to that account.
- **Accounts created during the period** Their opening balance is shown on a separate line. It is not income and does not change the period's starting balance.
- **Schedule preparation** Reuse `Recurrences::resolve()` through an explicit, idempotent POST before a period is requested. Cash Flow GET requests only read persisted rows. Installment rows already exist from their creation.
- **Description search** Partial match, ignoring case and accents.

## Credit Card

Credit Card is a functional backlog section, not an architectural module. It extends the Transactions and Cash Flow slices with credit-card purchase identification, a card-only Cash Flow filter, and bulk payment of pending expenses. It introduces no card entity, card management, credit limits, billing-cycle closing, statement management, or automatic due-date calculation. Each task is a vertical slice with Laravel API and React SPA changes that reuse the existing `Entries`, `Accounts`, `Reporting`, and Cash Flow components, services, hooks, and financial rules.

All slices require verified-email access, the saved IANA time zone (`America/Sao_Paulo` for the application's current period and today's date), exact two-decimal BRL amounts, and the Laravel-owned negative-balance rule. Verify each slice with two verified users on the dedicated MySQL test database, covering scoped reads, foreign account and category IDs, and rejected operations without side effects. Verify affected SPA flows by keyboard at mobile and desktop widths in both themes. [Development rules](DEVELOPMENT_RULES.md#tests) · [Design system](DESIGN_SYSTEM.md) · [Credit-card purchases in V1](REQUIREMENTS.md#credit-card-purchases-in-v1)

**Known limitation.** The `is_credit_card` flag does not identify which card made a purchase. The feature cannot distinguish between different cards, and every card purchase is grouped under the single flag. Card identity, limits, and statements remain outside this section.

**Requirements.** [Credit-card purchases in V1](REQUIREMENTS.md#credit-card-purchases-in-v1) was updated to approve `purchase_date` on any expense or installment purchase, optional for ordinary expenses and required for credit-card purchases. The expected and actual payment dates still determine Cash Flow. Existing expenses are not backfilled with fictitious purchase dates.

### CREDITCARD-001 — Credit card purchase identification

- **ID** `CREDITCARD-001`
- **Title** Credit card purchase identification
- **Status** Done
- **Description** Let users mark expenses and installment purchases as credit-card purchases and record the original purchase date.
- **Objective** Preserve card purchase context on expenses without changing how balances or projections are calculated.
- **Scope** Add the `is_credit_card` boolean, default `false`, and the optional `purchase_date` date to expenses in `Entries`; `purchase_date` is required when `is_credit_card` is true. Expose both fields in the expense create and edit forms and in the installment plan creation form. Copy the card flag and purchase date to every installment created from one purchase. Reuse the existing expense validation, ownership, and category rules.
- **Acceptance Criteria**
  - A new or existing expense defaults to `is_credit_card = false`. The create and edit forms save the flag and purchase date, which an ordinary expense may also carry, and reloading shows the saved values. A credit-card purchase requires a purchase date; Laravel rejects it when missing. Existing expenses keep an empty purchase date and are not backfilled.
  - Installment creation stores the same purchase date and card flag on every installment. Each installment keeps its own amount and expected payment date, and the plan total is unchanged.
  - `purchase_date` is informational. Changing it does not alter balances, projections, totals, or the expected and actual payment dates used by Cash Flow and the Dashboard.
  - Income and transfers do not accept the card flag or purchase date.
  - Failed creation or edit leaves no partial plan, installment, or changed expense. Repeating the same submission creates no duplicate.
  - Two-user isolation tests confirm that a foreign expense or plan cannot be read or edited through these fields.
- **Requirements** FR-006, FR-017, FR-018, FR-021, FR-022, [Credit-card purchases in V1](REQUIREMENTS.md#credit-card-purchases-in-v1) (updated for `purchase_date`, see prerequisite above).
- **Dependencies** `TRANSACTIONS-002` and `TRANSACTIONS-005`.
- **Implementation decisions** Store the card flag and purchase date on the expense record. Installment plans propagate them to each generated installment. Do not add a card entity or card identifier.

### CREDITCARD-002 — Cash Flow credit card filter

- **ID** `CREDITCARD-002`
- **Title** Cash Flow credit card filter
- **Status** Done
- **Description** Let users show only credit-card expense purchases in the Cash Flow movement list.
- **Objective** Let users review card purchases within the existing Cash Flow filters without changing the balance or projection.
- **Scope** Add a "Credit card only" switch to the Cash Flow filters, off by default. Pass the flag to the `Reporting` movement query and the Cash Flow page. Mark credit-card purchases visibly in the movement list. The filter changes only the movement list and its subtotals.
- **Acceptance Criteria**
  - With the switch off, the list is unchanged. With it on, the list contains only expenses with `is_credit_card = true`, and transfers and income never appear.
  - The switch combines with the period, account, category, type, and description filters. Pagination resets when it changes.
  - Each credit-card purchase shows a visible text label in the list, not color alone.
  - Subtotals reflect only the filtered list. The summary cards for current balance and projected balance do not change when the switch toggles.
  - The switch and label work with the keyboard at mobile and desktop widths in both themes.
  - Two-user isolation tests confirm that another user's credit-card purchases never appear in the filtered list.
- **Requirements** FR-035, FR-036, FR-037, FR-038, FR-039, FR-040, [Cash Flow decisions](#cash-flow-decisions).
- **Dependencies** `CREDITCARD-001`, `CASHFLOW-005`.
- **Implementation decisions** Extend the existing `Reporting` movement query with a filter. Do not change the balance or projection queries of `CASHFLOW-002` and `CASHFLOW-003`.

### CREDITCARD-003 — Bulk expense payment

- **ID** `CREDITCARD-003`
- **Title** Bulk expense payment
- **Status** Done
- **Description** Let users mark all eligible pending card-purchase expenses of one account and due date as paid in one confirmed action.
- **Objective** Settle a batch of pending card purchases atomically, reusing the existing expense payment rules.
- **Scope** Add a "Mark all as paid" button in the top-right corner of the Cash Flow Movements section. It is enabled when a specific account is selected, the credit card filter is on, and eligible pending expenses exist. If the eligible expenses have different due dates, the user selects the target due date. Add a Laravel operation that settles the eligible expenses in one transaction, and reuse the existing negative-balance confirmation.
- **Acceptance Criteria**
  - The button appears only when a specific account, the credit card filter, and at least one eligible pending expense are present. Otherwise it is hidden.
  - The preview includes every eligible record matching the active filters, not only the current page, and the confirmation reflects that full set. Each record must be an owned, pending, non-archived expense with `is_credit_card = true` and the selected account.
  - When eligible expenses have different expected dates, the user selects one date. The operation settles only expenses with that date.
  - The confirmation request sends the confirmed expense IDs, count, total, effective date, and `submission_id`. Laravel settles exactly those expenses. If the eligible set or any amount differs from the confirmed set at write time, Laravel rejects the request without side effects, and the user must confirm again.
  - The confirmation shows account, expected date, number of expenses, total amount in BRL, and the effective payment date, which defaults to today in the user's time zone. Confirmation uses the existing negative-balance warning and confirmation rule, which names the exact resulting balance.
  - The request is atomic. Any failure or declined confirmation leaves every expense and balance unchanged. Laravel rechecks eligibility, account state, and the resulting balance at write time, using row locks on the expenses and the account.
  - Repeating the same `submission_id`, or a concurrent submission, does not pay an expense twice or change balances twice. Already-paid expenses are rejected without side effects, and a retry returns the original result as defined by the existing `submission_id` rules.
  - The operation updates the existing expenses to paid with the actual payment date and creates no new expense, transfer, or installment record. The expected dates are preserved.
  - Balances, totals, and projections in Cash Flow and Dashboard update after success. Two-user isolation tests confirm that another user's expenses are never affected.
  - The confirmation dialog and its controls work with the keyboard at mobile and desktop widths in both themes.
- **Requirements** FR-008, FR-017, FR-022, FR-054, FR-006, [Negative balances](REQUIREMENTS.md#business-rules), [Credit-card purchases in V1](REQUIREMENTS.md#credit-card-purchases-in-v1).
- **Dependencies** `CREDITCARD-002`, `TRANSACTIONS-002`, `CASHFLOW-005`.
- **Implementation decisions** Apply the payment through the `Entries` Public API from a Laravel HTTP action, following the single-transaction coordination pattern used by the expense workflow. Reuse the `submission_id` mechanism from [Development rules](DEVELOPMENT_RULES.md) for the bulk payment request. Lock the selected expenses and the account, then recheck state inside the transaction. The SPA prevents repeated submission while the request is pending.

## Dashboard

The Dashboard is the authenticated landing page after sign-in. It is owned by the `Reporting` module and reuses the Cash Flow Public API and calculations (FR-029–FR-034, FR-054). Reporting reads movements and balances only through the Public APIs of `Entries` and `Accounts`. It must not duplicate the Cash Flow balance, opening-balance, projection, or eligibility rules. Shared aggregation logic is extracted from the Cash Flow query into a Reporting service when a second slice needs it. Each task is a vertical slice with Laravel API and React SPA changes.

All slices require verified-email access, the application time zone (`America/Sao_Paulo` for the current month and today's date; per-user time zones are outside V1), and exact two-decimal BRL amounts. Verify each slice with two verified users on the dedicated MySQL test database, covering scoped reads, foreign account and category IDs, and archived-account history. Verify affected SPA flows by keyboard at mobile and desktop widths in both themes. [Development rules](DEVELOPMENT_RULES.md#tests) · [Design system](DESIGN_SYSTEM.md) · [Communication rules](ARCHITECTURE.md#synchronous-and-asynchronous-communication)

Charts are implemented with native SVG and CSS using semantic tokens from the shared stylesheet, without adding a chart library. Every chart has a text equivalent, such as a table or labeled values, and the signs and labels carry meaning beyond color. The approved Dashboard decisions are recorded under [Dashboard decisions](#dashboard-decisions).

### DASHBOARD-001 — Show balances and the monthly result

- **ID** `DASHBOARD-001`
- **Title** Show balances and the monthly result
- **Status** Done
- **Description** Show the consolidated current balance, the projected balance for the current month, received income, paid expenses, and the monthly result on the landing page.
- **Objective** Give users an authoritative financial position on sign-in, using the same figures as Cash Flow.
- **Scope** Add a Reporting dashboard summary query for the current month that delegates to the Cash Flow summary and projection logic. Add the `/dashboard` page, make it the post-sign-in destination, and add it to the sidebar navigation. Show summary cards for the consolidated current balance (FR-029), the projected balance labeled with the period (FR-054), received income (FR-030), paid expenses (FR-031), and the monthly result (FR-032). Show a loading state and an error state with retry. Each card shows its period label.
- **Acceptance Criteria**
  - The consolidated current balance equals the CASHFLOW-002 value for the same month and the sum of account balances, including archived-account history.
  - The projected balance equals the CASHFLOW-003 and CASHFLOW-004 value for the current month, including pending occurrences and installments through the month end.
  - Income, expenses, and the result match the Monthly result acceptance scenarios, including transfers and opening balances excluded and pending entries excluded.
  - The result equals the displayed income total minus the displayed expense total, with a negative sign when applicable.
  - Dates and month boundaries use the application time zone, `America/Sao_Paulo`, like Cash Flow.
  - After sign-in, the user lands on `/dashboard`. Unverified or signed-out users are redirected as they are today.
  - A failed summary request shows an error with retry and no partial figures. Cards show BRL values in Brazilian format and labels in text, in both themes, at 320 CSS px and desktop widths.
  - Two-user isolation tests confirm that another user's accounts, entries, and schedules never change any value.
- **Requirements** FR-029, FR-030, FR-031, FR-032, FR-054, [Monthly result acceptance scenarios](REQUIREMENTS.md#monthly-result-acceptance-scenarios), [Financial dashboard](REQUIREMENTS.md#financial-dashboard).
- **Dependencies** `CASHFLOW-002`, `CASHFLOW-003`, `CASHFLOW-004`, `IDENTITY-002`.

### DASHBOARD-002 — Compare income and expenses across periods

- **ID** `DASHBOARD-002`
- **Title** Compare income and expenses across periods
- **Status** Done
- **Description** Show a bar chart and table comparing received income and paid expenses for the recent months, with the monthly result for each month.
- **Objective** Show how income, expenses, and the result change over time with the same eligibility rules as the monthly totals.
- **Scope** Add a Reporting query that returns, for each month in a fixed window ending with the current month, the received income, paid expenses, and result. It groups by actual date and uses the same eligibility rules as DASHBOARD-001. Add a responsive SVG bar chart of income and expenses per month, with the same data in an accessible table, and a period label for the window. Cover the six calendar months ending with the current month.
- **Acceptance Criteria**
  - Each month's income, expenses, and result equal the values that DASHBOARD-001 returns for that month when it is selected.
  - The series includes months with no eligible movements as zero, and the window boundaries are inclusive of full calendar months in the application time zone.
  - Transfers, pending entries, and opening balances, including balances of accounts created during a month, are excluded from every month.
  - Negative results appear below the zero line and are labeled with a sign and text, not color alone.
  - The chart and table expose the same values, the chart has a text alternative, and keyboard users reach the table without a pointer.
  - The query runs in one grouped read per request, with no writes, and returns the same values for repeated requests.
  - Two-user isolation tests confirm that another user's movements never change any month.
- **Requirements** FR-030, FR-031, FR-032, FR-034, [Monthly dashboard totals and result](REQUIREMENTS.md#business-rules), [Financial dashboard](REQUIREMENTS.md#financial-dashboard).
- **Dependencies** `DASHBOARD-001`, `TRANSACTIONS-001`–`TRANSACTIONS-002`, `CASHFLOW-002`.

### DASHBOARD-003 — Show expenses by category

- **ID** `DASHBOARD-003`
- **Title** Show expenses by category
- **Status** Done
- **Description** Show the distribution of paid expenses by category for the selected period, with totals and shares.
- **Objective** Show where money was spent using the approved reporting rules and categories owned by the user.
- **Scope** Add a Reporting query that groups paid expenses by category for the period, including predefined and owned custom categories. It uses actual payment dates, excludes income, transfers, pending entries, and opening balances, and returns each category total and share of the period total. Add a responsive category breakdown on the landing page, with a horizontal bar or segment view and a table, and a clear empty state.
- **Acceptance Criteria**
  - The category totals sum exactly to the DASHBOARD-001 expense total for the same period, with the same cent-precision rules.
  - Each category appears once. Shares are derived from that total, rounded half-up to two decimals without adjustment, so they may not sum to exactly 100%. When the period has no paid expenses, no shares are shown and the empty state appears.
  - Income, transfers, pending entries, and opening balances never appear in any category total.
  - An empty period shows an empty state with no categories and a zero total.
  - Custom categories appear only for their owner. Another user's categories and entries never appear, and a foreign category ID is rejected in any filter.
  - The layout works at 320 CSS px and desktop widths in both themes, and the breakdown exposes category names, amounts, and shares in text.
- **Requirements** FR-033, FR-031, [Monthly dashboard totals and result](REQUIREMENTS.md#business-rules).
- **Dependencies** `DASHBOARD-001`, `CATEGORIES-001`, `TRANSACTIONS-002`.

### Dashboard decisions

- **Landing page** The Dashboard is the post-sign-in destination at `/dashboard`. Recorded in REQUIREMENTS.md under the financial dashboard section.
- **Current period** Cards and category grouping cover the current calendar month in the application time zone (`America/Sao_Paulo`). Only the Cash Flow page allows selecting another period.
- **Projection on the dashboard** The dashboard reuses the Cash Flow projection for the current month. It does not add a new projection rule.
- **Charts** Use native SVG and CSS with the shared tokens, and no chart library. Charts must have text equivalents.
- **Comparison window** The six calendar months ending with the current month, including the current month. Months without eligible movements show zero.
- **Category shares** Rounded half-up to two decimals without adjustment, so they may not sum to exactly 100%. With no paid expenses in the period, no shares are shown.
