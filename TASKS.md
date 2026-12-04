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

## Categories

## Transactions

## Cash Flow

## Dashboard
