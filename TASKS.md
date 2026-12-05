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

Registration and login with an unverified email address are a temporary authorized exception for this Identity increment only (`IDENTITY-001` and `IDENTITY-002`). Email verification and email service integration are deferred for this increment. The MVP still requires verification for registration and authentication under [FR-001](REQUIREMENTS.md#user-accounts-and-authentication) and the [authentication rules](REQUIREMENTS.md#business-rules), as reflected in [ARCHITECTURE.md](ARCHITECTURE.md#synchronous-and-asynchronous-communication) and [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md#6-api-authentication-and-security).

Completing these tasks leaves the verification portion of FR-001 and the logout portion of FR-002 open. Password recovery (FR-003), profile management (FR-004), password changes (FR-005), and financial data isolation (FR-006) remain MVP requirements. MFA and other additional authentication mechanisms are outside this increment.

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

The [category requirements](REQUIREMENTS.md#categories) define the shared predefined catalog and custom category rules. The Transactions slices must meet the future integration criteria before enabling the corresponding flows. Define which additional financial references count as use before persisting them, including any qualifying recurring or installment references. Defer archival and reactivation to Transactions planning, when the effects on category selection, existing entries, and schedules can be evaluated.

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

## Cash Flow

## Dashboard
