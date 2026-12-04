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

Future movement work completes current-balance integration under FR-008 and supplies the financial-link and open-commitment checks for FR-010. Entries owns income, expenses, recurrences, and installments (FR-012–FR-022). Transfers belong to Accounts (FR-011). Coordinate the future integrations through the owning modules' Public APIs with in-process dependency injection and acyclic dependencies, as defined in the [architecture](ARCHITECTURE.md#synchronous-and-asynchronous-communication). Those slices must enforce account ownership and lifecycle at write time. The projected balance (FR-054) depends on completed movements and eligible pending entries and schedules. Reporting consumes account data for consolidated balances, historical calculations, and account filters (FR-029, FR-035, FR-038). Projection and reporting implementation belong to future slices.

### ACCOUNTS-001 — Create and list financial accounts with current balances

- **ID** `ACCOUNTS-001`
- **Title** Create and list financial accounts with current balances
- **Status** Pending
- **Description** Let authenticated users register a financial account with a name and opening balance and see it in their account list.
- **Objective** Give users an authoritative current balance for each account from the first time they open the Accounts page.
- **Scope** Add Accounts persistence, a create form, and an authenticated list showing account names and current balances returned by Laravel. Reuse the existing layout, fields, buttons, and feedback. For an account with no movements, the current balance equals the opening balance. Extend this calculation in the future movement slices so only completed movements contribute, with received income and paid expenses using their actual receipt and payment dates.
- **Acceptance Criteria**
  - A valid submission saves the name and opening balance for the authenticated user. The account and its current balance appear in the list and are still available after reloading.
  - The API preserves the exact two-decimal amount, and the list labels it as the current balance and formats it in BRL. A zero balance is displayed explicitly.
  - The API rejects a missing name or invalid amount without creating an account. The form shows the validation errors, and the list communicates loading, empty, and failed states.
  - With two users, each list returns only its owner's accounts and balances. Supplying another user's identifier cannot create an account for that user. Unauthenticated and unverified users cannot list or create accounts.
  - When movement integration is available, tests verify that received income and paid expenses contribute by their actual dates, pending entries leave the current balance unchanged, and completed transfers contribute on both accounts with opposite signs.
- **Requirements** FR-006, FR-007, FR-008 (current balance before movement integration).
- **Dependencies** `FRONTEND-001`, `IDENTITY-002`, and verified-email access.

### ACCOUNTS-002 — Edit a financial account

- **ID** `ACCOUNTS-002`
- **Title** Edit a financial account
- **Status** Pending
- **Description** Let users edit the name of a financial account they own and change its opening balance while it has no financial movements.
- **Objective** Keep account information up to date through the Accounts page.
- **Scope** Add the Laravel update operation and a prefilled React edit form that reuses the account form components. Use the server's eligibility result to control opening balance editing in the SPA. Enforce eligibility in Laravel at the time of the update. Verify editing for accounts without movements in this slice and integrate the movement checks before the future movement slices can create records.
- **Acceptance Criteria**
  - An owner can save a valid name and see it in the account list and edit form after reloading. The opening and current balances remain unchanged by the rename.
  - For an account with no movements, the owner can save a valid opening balance. The new opening balance persists exactly in BRL and appears as the current balance after reloading.
  - Laravel rejects an invalid name or opening balance. The form shows the error and the saved values remain in effect.
  - Once movements are available, verify that a pending or completed income or expense entry, or a transfer in either direction, makes the opening balance read-only in the form. Direct requests to change it are rejected and leave balances intact, including when the recorded movements have zero net effect. A separate name update still succeeds.
  - With two users, each can edit their own account. Direct requests to load or update the other user's account for editing are rejected without disclosing or changing its data.
- **Requirements** FR-006, FR-008, FR-009.
- **Dependencies** `ACCOUNTS-001`. Verification with recorded movements depends on the future Entries and transfer slices.

### ACCOUNTS-003 — Delete an account without financial links

- **ID** `ACCOUNTS-003`
- **Title** Delete an account without financial links
- **Status** Pending
- **Description** Let users remove an account they own when it has no financial links.
- **Objective** Allow removal of unused accounts while preserving the integrity of financial records.
- **Scope** Add the delete action to the account list and enforce eligibility in Laravel at the time of deletion. Show the outcome in the SPA. Verify the no-movement flow in this slice. Before future slices can create financial links, integrate their link checks and verify the rejection cases, including both sides of a transfer.
- **Acceptance Criteria**
  - The owner can delete an account without financial links, including an account whose balance comes entirely from a nonzero opening balance. After success it disappears from the list and remains absent after reloading.
  - Once financial links are available, a direct deletion request for a linked account is rejected even when its current balance is zero. The account and its financial records remain intact, and the SPA explains why deletion is unavailable.
  - With two users, each can delete their own eligible account. A direct request using the other user's account ID is rejected and leaves that account intact.
- **Requirements** FR-006, FR-010 (deletion).
- **Dependencies** `ACCOUNTS-001`. Full verification of linked-account rejection depends on the future Entries and transfer slices.

### ACCOUNTS-004 — Archive and reactivate a financial account

- **ID** `ACCOUNTS-004`
- **Title** Archive and reactivate a financial account
- **Status** Pending
- **Description** Let users archive eligible linked accounts and reactivate them when needed.
- **Objective** Keep inactive accounts out of new movement workflows while preserving their financial history.
- **Scope** Add Laravel lifecycle operations and show the account status and available actions in the account list. Evaluate the authoritative current balance and open commitments when applying archival. Preserve the account and its movement references. Integrate lifecycle checks with the future movement slices and verify that historical consumers retain the applicable contributions.
- **Acceptance Criteria**
  - An owner can archive an account with financial links, a current balance of exactly zero, and no open commitments. The list shows its archived status after reloading.
  - Laravel rejects archival for a positive or negative balance or any open commitment, including pending income or expenses and outstanding recurring or installment commitments. The account stays active and the SPA shows the reason.
  - Archival preserves movement records and account references. Those movements still contribute to applicable historical balances and reports when reporting is available.
  - The integrated movement paths reject new entries, incoming and outgoing transfers, and corrections that affect an archived account. After reactivation the same account is available under the ordinary movement rules and retains its history.
  - With two users, each can archive and reactivate their own eligible account. Direct requests using the other user's account ID are rejected and leave its status unchanged.
- **Requirements** FR-006, FR-010 (archival and reactivation). Related acceptance scenarios include FR-011, FR-013, FR-018, and FR-029.
- **Dependencies** `ACCOUNTS-001` and the future movement slices that provide financial links, completed balances, and open commitments. Historical reporting verification depends on the future Reporting slices.

## Categories

## Transactions

## Cash Flow

## Dashboard
