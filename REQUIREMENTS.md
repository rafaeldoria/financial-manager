# Financial Manager Requirements

## Objective

Financial Manager helps users manage their personal finances. Users can track balances across their accounts, record income and expenses, and review their financial activity over time.

The functional baseline is the unversioned [Financial Manager — Functional Requirements](codex://threads/01a227cd-6fb7-7b50-bffb-7a3e02ae055a) supplied on 2026-11-29, sections 1–9.

## MVP scope

The approved V1 (MVP) includes FR-001 through FR-040 and a deterministic projected balance for a selected period (FR-054). Recurring income (FR-015), recurring expenses (FR-020), and installment purchases (FR-021) are part of V1.

The Brazilian real (BRL) is the sole currency in V1. Monetary values have two decimal places.

Develop V1 incrementally. Build the foundation and basic financial workflows first, then add the more complex capabilities, including recurring entries and installment purchases, within V1.

These requirements describe intended product behavior. The application is in production with real data. See [Architecture](ARCHITECTURE.md#production-topology).

### Approved extensions

The owner approved these extensions on 2026-12-28. They are part of the approved scope and refine the listed requirements; they add no new requirement IDs. Their behavior is defined under [Approved extension rules](#approved-extension-rules). [tasks-01.md](tasks-01.md) records the decisions (D1–D15) and the implementation status.

| Extension | Refines | Task |
| --- | --- | --- |
| [Optional profile data](#profile-data) | FR-004 | PROFILE-001 |
| [Account credit card settings](#account-credit-card-settings) and [due date rule](#card-due-date-rule) | FR-007, FR-009, FR-017 | CARD-001 |
| [Payment method on expenses](#payment-method-on-expenses) | FR-017, FR-018, FR-019 | CARD-002 |
| [Expense list filters and page sizes](#expense-list) | FR-019 | EXPENSES-001 |
| [Repeat a credit card expense](#repeat-a-credit-card-expense) | FR-017, FR-019 | CARD-003 |
| [Cash Flow purchase date filter, page size, and edit links](#cash-flow-list) | FR-035, FR-036 | CASHFLOW-006 |
| [Category ordering](#category-ordering) | FR-023–FR-028 | CATEGORIES-004 |

## Functional requirements and acceptance criteria

Each acceptance criterion describes an observable result. Where a criterion depends on an open business rule, use the approved rule once it is defined.

### User accounts and authentication

| ID | Requirement | Acceptance criterion |
| --- | --- | --- |
| FR-001 | Create a user account. | A user can register with a unique email address and password and complete email verification. Registration with an email address already assigned to another account is rejected. |
| FR-002 | Log in and log out. | A user can authenticate with their email address and password. Logging out ends the authenticated session. |
| FR-003 | Recover a forgotten password. | A password recovery link is sent to the user's verified email address. After completing the link-based recovery flow, the user can log in with the new password. |
| FR-004 | View and edit profile data. | A user can view and edit their profile, including their saved IANA time zone and the [optional profile data](#profile-data). The browser may suggest the initial time zone. Saved changes, including the time zone, are shown when the profile is reopened. |
| FR-005 | Change the password from the user's account. | After changing the password, the user can log in with the new password and the previous password is rejected. |
| FR-006 | Access only one's own financial data. | With data for two users, each can read and change their own data through permitted operations. Requests to read or change the other user's data are rejected, including requests that supply the other user's record IDs. Lists, views, and reports exclude the other user's data. |

### Financial accounts

| ID | Requirement | Acceptance criterion |
| --- | --- | --- |
| FR-007 | Create a financial account, such as a bank account, wallet, or cash account, with an opening balance. | A user can create an account with an opening balance and retrieve the saved account. |
| FR-008 | View the current balance of each account. | The displayed current balance reflects the opening balance and only completed movements. Received income and paid expenses are included using the actual receipt or payment date. |
| FR-009 | Edit a financial account's name. Allow changes to its opening balance only while it has no persisted financial links, whether active or historical. | A valid name change persists after reloading. While any financial link remains, an opening-balance change is rejected and the name can still be updated separately. Once all movements and other links have been removed, the opening balance can be edited again and the new value becomes the current balance. |
| FR-010 | Delete a financial account without financial links, archive an eligible account with financial links, and reactivate an archived account. | A linked recurring series or installment plan prevents deletion even before any occurrences have been generated. An account with financial links can be archived only with a zero balance and no open commitments. Its complete history and account references remain available, and its movements still contribute to applicable historical calculations. It accepts new movements after reactivation. See the [acceptance scenarios](#account-lifecycle-and-negative-balance-acceptance-scenarios). |
| FR-011 | Record, edit, or delete a transfer between accounts owned by the user. | A recorded transfer decreases the source and increases the destination by the same amount. Creation, editing, and deletion apply their effects on both accounts atomically. A failure leaves the transfer record and account balances as they were before the request. Confirm before deletion and apply the negative-balance warning and confirmation when applicable. Reject transfers involving another user's account. See the [correction scenarios](#movement-correction-acceptance-scenarios). |
| FR-054 | View a deterministic projected balance for a selected period, separately from the current balance. | Start with the actual opening balance calculated using only movements completed before the first day of the period. Apply completed movements within the inclusive date range and eligible pending income and expenses by their expected dates. Include recurring occurrences and installments through the selected end date, including earlier occurrences still pending. Each movement contributes at most once. A pending occurrence stays pending when its expected date arrives. After settlement, apply the actual-date rules. The UI labels only pending entries as overdue, due today, or future based on today's date in the user's time zone, independently of the selected period. The same records and period produce the same projected amount. See the [forecast scenarios](#scheduled-movement-forecast-acceptance-scenarios). |

#### Account lifecycle and negative balance acceptance scenarios

| Scenario | Expected result |
| --- | --- |
| Delete an account without financial links or attempt to delete one with financial links. | The first account can be deleted. The account with financial links is eligible for archival under the archive rules. |
| Delete an account linked to a recurring series or installment plan that has no generated occurrences. | Deletion is rejected. The account and the linked series or plan remain intact. |
| Archive an account with financial links, a zero balance, and no open commitments. | The account is archived. Its movements and account references remain accessible and contribute to applicable historical balances and reports. |
| Attempt to archive an account with a positive or negative balance, or with an open commitment. | Archival is rejected. Open commitments include pending income or expenses and outstanding recurring or installment commitments. |
| Record a new movement on an archived account, then reactivate the account. | The archived account rejects new entries and transfers in either direction. After reactivation, the account accepts new movements under the ordinary rules and retains its previous financial history. |
| Record a paid expense of 100 against a balance of 70. | The user sees a warning and confirms the operation. The expense is recorded and the balance becomes -30. |
| Transfer 120 from an account with a balance of 100 to one with a balance of 20. | The user sees a warning and confirms. One transfer is recorded and both balances update atomically to -20 and 140. The sum of the balances is 120. |
| Decline the warning for a proposed operation that would leave a negative balance. | The operation is canceled before recording any movement, updating any existing entry, or changing any account balance. |

### Income

| ID | Requirement | Acceptance criterion |
| --- | --- | --- |
| FR-012 | Record income with an amount, description, expected receipt date, category, and financial account. Record the actual receipt date when received. | The entry details show the saved information and the expected receipt date. After receipt, they show both the original expected date and the actual receipt date. |
| FR-013 | Edit or delete income entries, including received entries. | An edit replaces the entry's previous values. Confirm before deletion. The correction is reflected in the history, balances, projected balances, and indicators for affected periods. See the [correction scenarios](#movement-correction-acceptance-scenarios). |
| FR-014 | View income history. | A user can retrieve their recorded income entries. |
| FR-015 | Record weekly, monthly, or yearly recurring income. | Set up a series with a required start date and an optional end date. Eligible occurrences appear in the projection through the selected end date and stay pending until receipt is recorded. Series changes follow the [schedule rules](#schedule-setup-and-change-acceptance-scenarios). |
| FR-016 | Mark income as received or pending. | Each supported status can be saved and retrieved. On receipt, the entry retains its expected date alongside the actual receipt date. |

### Expenses

| ID | Requirement | Acceptance criterion |
| --- | --- | --- |
| FR-017 | Record an expense with an amount, description, expected payment date, category, and financial account. Record the actual payment date when paid. | The entry details show the saved information and the expected payment date. After payment, they show both the original expected date and the actual payment date. |
| FR-018 | Edit or delete expense entries, including paid entries. | An edit replaces the entry's previous values. Confirm before deletion. The correction is reflected in the history, balances, projected balances, and indicators for affected periods. See the [correction scenarios](#movement-correction-acceptance-scenarios). |
| FR-019 | View expense history. | A user can retrieve their recorded expense entries. |
| FR-020 | Record weekly, monthly, or yearly recurring expenses. | Set up a series with a required start date and an optional end date. Eligible occurrences appear in the projection through the selected end date and stay pending until payment is recorded. Series changes follow the [schedule rules](#schedule-setup-and-change-acceptance-scenarios). |
| FR-021 | Record purchases in monthly installments. | Enter the total purchase amount, the number of installments, and the first installment date. The installment amounts sum exactly to the purchase total. Eligible installments appear in the projection through the selected end date and stay pending until payment is recorded. Plan changes follow the [schedule rules](#schedule-setup-and-change-acceptance-scenarios). |
| FR-022 | Mark expenses as paid or pending. | Each supported status can be saved and retrieved. On payment, the entry retains its expected date alongside the actual payment date. Recording payment that results in a negative balance requires a warning and the user's confirmation. |

#### Credit-card purchases in V1

Record a single-payment credit-card purchase as one pending expense with an expense category, a payment account, and an expected payment date. For an installment purchase, each installment is the pending expense for its share of the total, with its own amount and expected payment date and the selected category and payment account. Settlement updates the original expense or installment with its actual payment date. Only settled expenses affect the current account balance. The purchase total and card statement payment create no separate movements.

V1 uses the expected and actual payment dates for the cash flow. Any expense or installment purchase can record a purchase date. It is optional for ordinary expenses and required for credit-card purchases. It is informational and does not change balances, projections, totals, or the expected and actual payment dates. Each installment carries the same purchase date and card flag as its purchase. Income and transfers have neither field. Existing expenses without a purchase date are not assigned a fictitious date. A credit-card flag identifies card purchases only and does not distinguish between different cards. Card management beyond the [account credit card settings](#account-credit-card-settings), credit limits, billing-cycle closing, and statement management are outside V1. Automatic due dates are limited to the suggestion defined by the [due date rule](#card-due-date-rule).

Cash Flow lets users show only credit-card purchases. Bulk payment settles pending card-purchase expenses of one account and one expected date, limited to the [purchase date filter](#cash-flow-list) when it is active, applying the existing negative-balance confirmation. The confirmed set of expenses and the total amount are settled exactly as displayed. A bulk payment that finds a different set or amount requires a new confirmation. Each bulk payment uses the existing `submission_id` idempotency mechanism, a single transaction, and row locks. Retries and concurrent submissions do not pay an expense twice.

#### Scheduled movement forecast acceptance scenarios

| Scenario | Expected result |
| --- | --- |
| A series and an installment plan have eligible occurrences before, on, and after the period end date. | All eligible occurrences through the end date contribute once. Occurrences dated after the selected period are outside the projection. |
| A recurring entry or installment from before the selected period remains pending. | The projection includes it once under the carry-forward rule, even if it is already recorded separately from the schedule. |
| The expected date arrives for a pending recurring entry or installment. | It stays pending until receipt or payment is recorded. Its pending amount contributes only under the projected-balance rules. |

#### Schedule setup and change acceptance scenarios

| Scenario | Expected result |
| --- | --- |
| Set up recurring income and expenses. | Weekly, monthly, and yearly frequencies are supported. A start date is required. An end date can be supplied or left empty. |
| Record a purchase of BRL 100.00 in three monthly installments. | The first installment uses the supplied date and the rest follow the monthly schedule. The first two installments are BRL 33.33 each and the last is BRL 33.34. |
| Start a monthly series or an installment plan on January 31. | The next due date is the last day of February, followed by March 31. |
| Start a yearly recurrence on February 29. | Its due date is February 28 in common years and February 29 in leap years. |
| Preview a series or plan edit that has overdue, due-today, future, and settled occurrences. | Before confirmation, the preview identifies the affected pending occurrences due today or later in the user's time zone. After confirmation only those occurrences change. Overdue and settled occurrences remain eligible for individual corrections under the existing rules. |
| Preview a change to a recurring series with no end date. | The preview shows the effective date and schedule criteria that identify the affected occurrences. |
| Cancel pending occurrences due today or later in a series or installment plan. | After confirmation, canceled occurrences cease to contribute to the forecast. Earlier pending and settled occurrences remain in the applicable calculations. Current balances continue to reflect completed movements. |
| Dismiss the confirmation for a series edit or cancellation. | No schedule or occurrence changes are applied. |

### Categories

| ID | Requirement | Acceptance criterion |
| --- | --- | --- |
| FR-023 | View the shared predefined categories. | Users see the same predefined catalog, including each category's type. |
| FR-024 | Create custom categories. | A saved custom category belongs exclusively to its creator and is available only to that user. |
| FR-025 | Rename owned custom categories. | A saved name appears when the category is retrieved. Users cannot edit predefined categories or another user's custom categories. |
| FR-026 | Delete owned custom categories without financial links after confirmation. | An owner can delete an unused custom category after confirming. Canceling leaves it intact. Users cannot delete predefined categories, another user's custom categories, or categories with financial links. |
| FR-027 | Distinguish income categories from expense categories. | Each category has an immutable type, `income` or `expense`, and is available for entries of the matching type. An attempt to change the type is rejected. |
| FR-028 | Associate a category with each entry. | Each saved income or expense entry references a matching predefined category or a matching custom category owned by the user. |

#### Initial predefined catalog

| Type | Categories |
| --- | --- |
| `income` | Salary, Self-employment, Investment income, Other income |
| `expense` | Housing, Food, Transport, Health, Education, Leisure, Other expenses |

### Financial dashboard

| ID | Requirement | Acceptance criterion |
| --- | --- | --- |
| FR-029 | View the consolidated account balance. | The displayed consolidated balance matches the combined balances of accounts included under the approved balance rules. A transfer between the user's own accounts has zero net effect across all their accounts. Historical calculations include the relevant contributions from accounts that have since been archived. |
| FR-030 | View the monthly total of received income. | The dashboard sums received income whose actual receipt date falls within the month. |
| FR-031 | View the monthly total of paid expenses. | The dashboard sums paid expenses whose actual payment date falls within the month. |
| FR-032 | View the monthly financial result as received income minus paid expenses. | The result equals the income total shown in FR-030 minus the expense total shown in FR-031 for the same month. The result can be positive, negative, or zero. See the [acceptance scenarios](#monthly-result-acceptance-scenarios). |
| FR-033 | View expenses grouped by category. | Category groups show the totals of the expenses included under the approved reporting rules. |
| FR-034 | View charts of income and expenses. | The dashboard displays both income and expense data in charts. |

The monthly financial result measures the net of receipts and payments for the month. The current balance (FR-008) reflects account opening balances and completed movements. The projected balance (FR-054) applies the approved period rules for completed and pending movements. A change in consolidated balance compares the consolidated balance (FR-029) at two points in time.

Dashboard presentation rules: The dashboard is the landing page after sign-in. Expense distribution by category (FR-033) covers the current calendar month. The income and expense comparison (FR-034) covers the six calendar months ending with the current month and shows months without eligible movements as zero. Percentages are rounded half-up to two decimal places without adjustment, so they may not total exactly 100%. When the period has no paid expenses, no percentages are shown. Only the Cash Flow page allows selecting another period.

#### Monthly result acceptance scenarios

| Scenario | Recorded data | Expected dashboard totals and result |
| --- | --- | --- |
| Positive result | Received income of 600 and paid expenses of 450. | Income 600, expenses 450, result 150. |
| Negative result | Received income of 200 and paid expenses of 350. | Income 200, expenses 350, result -150. |
| Zero result | Received income and paid expenses both total 250. In a separate case, the month has no eligible movements. | Income 250, expenses 250, result 0. For the empty month, both totals and the result are 0. |
| Cent precision | Received income of 0.10 and 0.20 and paid an expense of 0.10, all in BRL. | Income 0.30, expenses 0.10, result 0.20. |
| Actual dates and pending entries | Income of 100 and an expense of 40 were expected in May and settled in June. Income of 200 expected in June is received in July. Income of 80 and an expense of 50 expected in June are still pending. | For June, income 100, expenses 40, result 60. The receipt of 200 counts in July. |
| Internal transfers and opening balances | Received income of 600, paid expenses of 450, and a transfer of 300 between the user's accounts. An existing account has an opening balance of 100 and an account created during the month has an opening balance of 1,000. | Income 600, expenses 450, result 150. |
| Manual, recurring, and installment entries | Received manual income of 100 and recurring income of 200. Paid a manual expense of 40, a recurring expense of 30, and an installment of 50. Another recurring receipt and installment are pending. | Income 300, expenses 120, result 180. |

### Queries and reporting

| ID | Requirement | Acceptance criterion |
| --- | --- | --- |
| FR-035 | View all of one's own financial movements. | A user can browse all of their movements without applying filters. Each matching movement appears once per history result. The general history labels transfers and shows their amount, source account, and destination account. In individual account history, a transfer appears as an outflow for the source account and an inflow for the destination account. |
| FR-036 | Filter movements by period. | Match pending entries by their expected date, completed entries by their actual receipt or payment date, and transfers by the date the transfer occurred. The start and end dates are inclusive and cover the full calendar days in the user's time zone. Apply the projected balance rules independently. See the [acceptance scenarios](#history-period-filter-acceptance-scenarios). |
| FR-037 | Filter movements by category. | The category filter returns movements associated with the selected category. |
| FR-038 | Filter movements by financial account. | The account filter returns movements associated with the selected account, including transfers for which it is either the source or the destination. |
| FR-039 | Filter movements by type with All movements, Income, Expenses, and Transfers. | Selecting a specific type returns only that type. All movements removes the type restriction while applying the other active filters. Type combines with all available history filters, including account and period. Each matching transfer appears once in the general history. The account filter matches incoming and outgoing transfers. See the [acceptance scenarios](#movement-type-filter-acceptance-scenarios). |
| FR-040 | Search movements by description. | A search returns movements whose descriptions match under the approved matching rules. |

#### Movement correction acceptance scenarios

| Scenario | Expected result |
| --- | --- |
| Correct a paid expense from 100 on May 31 to 90 on June 3. | May loses the original expense and June includes one paid expense of 90. History and monthly indicators reflect the corrected date and amount. Balances and projections use the corrected amount and timing, including the revised opening balance for June. |
| Request deletion of received income. | Confirming removes the entry from history and its contributions from balances, projections, and monthly indicators. Declining leaves the entry in effect. |
| Edit or delete a recorded transfer. | A successful edit replaces both original account effects. A confirmed deletion removes both effects and the transfer from history. A failure during either operation retains the previous transfer and both previous account effects. |
| Correct an entry or transfer linked to an archived account. | The user reactivates the affected account before applying the correction. The same rule applies to every account affected by a transfer correction. |
| Delete a recorded recurring occurrence or installment and run the forecast again. | The deleted occurrence stays out of history and the forecast. Other eligible occurrences follow their existing rules. |

#### History period filter acceptance scenarios

| Scenario | Expected result |
| --- | --- |
| An expense expected on May 31 is still pending. | The expense appears once in the May history. The June history excludes it, and the June projected balance includes it under the carry-forward rule (FR-054). |
| The expense expected on May 31 is paid on June 3. | A May-only filter excludes the expense. It appears once with a June filter and once with a filter spanning both months. The details show May 31 as the expected date and June 3 as the actual date. |
| Income expected on May 28 is received on June 2. | The income appears once in the June history and is excluded from a May-only result. The details show both dates. |
| A transfer occurs on June 30 in the user's time zone. | The June history includes the transfer once with its amount, source, and destination. A July-only filter excludes it. |

#### Movement type filter acceptance scenarios

| Scenario | Expected result |
| --- | --- |
| All movements with an account and period selected | Income, expenses, and transfers appear when they match both the account and the period. Each matching transfer appears once. |
| Income or Expenses selected | Each option returns only its own type among movements that satisfy the other active filters. |
| Transfers with account A and a period selected | An in-period transfer from A to B and an in-period transfer from B to A each appear once. A transfer from A to B outside the period and an in-period transfer between B and C are excluded. |

## Approved extension rules

These rules apply the [approved extensions](#approved-extensions). Ownership (FR-006) applies to all of them. Requests sent by the previous SPA version behave as before.

### Profile data

- Full name, sex, birth date, city, and state are optional. Each can be saved, changed, and cleared, and an omitted field stays unchanged.
- Sex is `female`, `male`, or empty. State and city are free text (D10).
- Text is trimmed and limited to 255 characters. The birth date is a valid date from 1900-01-01 up to today in the business time zone (`America/Sao_Paulo`).
- Email, password, and verification state cannot be changed through profile editing. Profile values are never logged. Existing users start with empty fields.
- The "Account" menu page is the profile section, at `/account`, showing the email and the profile form (D15).
- The user-editable IANA time zone of FR-004 is not implemented and is outside [improvement backlog 01](tasks-01.md). The owner will reconcile it later.

### Account credit card settings

- An account can be marked as having a credit card, with a Due Day and a Best Purchase Day, each from 1 to 31.
- **When an account has a credit card, both days are mandatory** (D4). A creation or update that would leave the card on without both is rejected with field errors and changes nothing.
- Accounts without a card need neither day. Existing accounts start without a card, their balances and history do not change, and nothing forces their configuration. No account is switched on automatically (D7).
- Turning the card off keeps the stored days. Renaming an account or changing its opening balance keeps its card settings.
- Saving card settings changes no entry. Pix and Debit Card are available on every account.

### Card due date rule

The suggested due date is calculated as follows (D5). A day past the end of a month means the last day of that month.

1. Cycle month: the purchase month if the purchase date is before that month's best purchase day, otherwise the next month.
2. Due month: the cycle month if the configured due day is greater than or equal to the configured best purchase day, otherwise the month after it.
3. Due date: the due day in the due month.

The due date is always after the purchase date.

| Due day | Best purchase day | Purchase date | Due date |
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

### Payment method on expenses

- The payment methods are Pix, Debit Card, and Credit Card. The method is required in the new-expense form and optional in the API. Existing expenses without one show "Not informed" (D6). Income has no payment method.
- Existing data is not backfilled. The credit-card flag remains the single record of a credit-card expense.
- Pix and Debit Card expenses keep the ordinary rules, including a manual due date and an optional purchase date.
- Credit Card is offered for accounts with a card, and for an expense that already uses it. It requires a purchase date and, on an account with a card, suggests the due date. The user can override it, and the saved value is the one sent.
- The account card requirement is enforced only when a request sends the Credit Card method and creates or changes that combination of method and account. Existing card expenses stay editable, payable, and deletable, including on accounts without card settings (D7). An expense shown as "Not informed" can be saved without choosing a method.
- Installment plans and recurring series get no payment method selector and no automatic dates (D8).
- Editing replaces the due date only when the user changes the purchase date, account, or method in that form and has not typed the due date (D9). Changing account card settings, bulk payment, or a schedule edit never recalculates an existing due date.

### Repeat a credit card expense

Approved on 2026-12-29 (D17).

- A Credit Card expense, pending or paid, can be repeated from its details, from 1 to 120 times. The due dates and the additional total are shown before confirmation, and the confirmation creates exactly what was shown.
- Each new expense is pending, without a payment date, and keeps the description, amount, account, category, payment method, and purchase date. Its due date is in one of the following months, counted from the original due date, on the same day or the last day of a shorter month.
- The original does not change. The new expenses are independent: they form no recurring series or installment plan, and each is edited and deleted on its own.
- All are created or none, and a retry creates nothing more. A date that already has an identical card expense is flagged before confirmation.
- The account does not need card settings, because the method is not being chosen again (D7). An archived account accepts no new expense.

### Expense list

- The list shows the purchase date and filters by description search, account, category, status (`pending` or `paid`, D13), purchase date range, and due date range. The due date is the expected payment date.
- Filters combine with AND. Date ranges are inclusive, either end may be empty, and an end before its start is rejected. Entries without a purchase date are excluded only while a purchase date filter is active.
- Search uses the same case- and accent-insensitive partial match as FR-040. Archived accounts are selectable.
- The page sizes are 10, 25, 50, and 100. The SPA defaults to 25; the API returns 20 when `per_page` is absent (D11).
- Filters are kept in the URL and can be cleared. Changing a filter or page size returns to page 1, and page links keep them. The income list does not change.

### Cash Flow list

- The purchase date filter narrows the selected month (D12). Income and transfers are excluded while it is active, and subtotals follow the list. The summary, balances, and projection are the same with or without it.
- Bulk payment settles exactly the filtered set shown to the user, including the purchase date filter. A changed set requires a new confirmation.
- Cash Flow offers page size selection. Without a chosen size, the API returns 20 movements. Month navigation and pagination keep the filters.
- Rows show the purchase date and are keyboard-operable links to the edit page of the income, expense, or transfer. Editing rules and confirmations do not change.

### Category ordering

- The category table sorts by Name, Type, or Origin, ascending or descending, with name as the tie-breaker. The initial order does not change.
- Category selectors are alphabetical, ignoring case and accents. The predefined "Other expenses" is last in every selector that lists expense categories, including the mixed Cash Flow filter. A custom category with that name sorts normally, and "Other income" sorts alphabetically.
- Edit forms keep the saved category selected.

## Non-functional requirements

Open items are classified by when they should be resolved: **Planning** decisions are made during implementation planning; **Implementation** details are selected during development using established practices and the approved requirements.

| Area | Requirement or open definition |
| --- | --- |
| Data isolation | Ownership restrictions in FR-006 apply consistently to all product capabilities that access user financial data, including views, reports, and future AI interactions. Verify with data for two users. |
| Security and privacy | The first-party React SPA uses Laravel Sanctum session-cookie authentication and Laravel CSRF protection, with frontend and API served under the same origin. Users register and authenticate with a unique, verified email address and password. Password recovery uses a link sent to the verified email address. JWT, refresh tokens, and custom authentication mechanisms are outside V1. A session expires after 7 days without activity and is renewed by activity, with no absolute cap (D1). Per-client rate limiting uses the real client address behind the production proxies (D3). Password policy and data retention are **TBD (Planning)**. |
| API compatibility | The approved target gives the backend and frontend separate repositories and allows independent pipelines and deployments. Their API contract must remain consistent across repository versions. The contract format and validation workflow are **TBD (Planning)**. |
| Performance and operations | Production runs on the [production topology](ARCHITECTURE.md#production-topology). Existing data is preserved. Recovery relies exclusively on Neon's native recovery, without an independent backup (D16, [rules](tasks-01.md#24-recovery)). Performance targets, expected usage, availability, further backup and recovery expectations, and other supported deployment environments are **TBD (Planning)**. |

## Business rules

| Area | Established rule | Open definition |
| --- | --- | --- |
| Ownership and authentication | Users access only their own financial data. Transfers are between their own accounts. Users register and authenticate with a unique, verified email address and password. Password recovery links go to the verified email. Authenticate the first-party SPA using Laravel Sanctum sessions and cookies with CSRF protection; serve the UI and API under the same origin. Profile fields beyond the saved IANA time zone are the optional [profile data](#profile-data). | Password policy is **TBD (Planning)**. |
| Monetary amounts | Use BRL for all financial amounts in V1. Store and calculate amounts exactly to two decimal places using fixed-point values. | — |
| Balances and accounts | Each account has an opening balance and a current balance. Opening-balance editing depends on persisted financial links, including any remaining historical links (FR-009). Once all links are removed, editing is allowed again. Use the persisted records for this check, without a separate audit trail for deleted movements. Only completed movements affect the current balance. Income and expenses use their actual receipt and payment dates, respectively. The dashboard shows a consolidated balance. An account created during a period shows its opening balance separately; it is not income and does not change the period's starting balance. | Account type rules are **TBD (Implementation)**. |
| Negative balances | Allow a paid expense or a transfer that produces a negative balance after warning the user and obtaining confirmation. The same warning and confirmation apply to any correction that lowers an account balance below zero, including editing, deleting, or reverting a received income, and the confirmation names the exact resulting balance. The product records real financial activity, and the bank authorizes its own operations. Overdraft limit management is outside V1. | — |
| Account lifecycle | Delete only accounts without financial links. Financial links include pending and completed entries, incoming and outgoing transfers, and any linked recurring series or installment plan, including those without generated occurrences. Archive accounts with financial links only when their balance is zero and they have no open commitments. Preserve the full history and keep the account's contributions in applicable historical calculations. Block new movements while archived. Reactivation makes the account available for new movements. | — |
| Period boundaries | Use calendar dates in the user's saved IANA time zone. The browser may suggest the initial value, and the user can change it in profile settings. The start and end dates of the selected period are both inclusive. Every time on either boundary date is within the period. | — |
| Projected balance | Use the account's opening balance and only movements completed before the period's start date to calculate the actual balance at the start of the period. Apply the net effect of completed movements in the period and pending income and expenses selected by their expected dates, including entries from earlier periods that are still open. Include recurring occurrences and installments under the same rules. Count each movement at most once. Received and paid entries follow the actual-date rules for completed movements. Use only recorded financial data. Read requests do not write records; recurring occurrences are prepared by an explicit, idempotent write before the period is requested, and a failed preparation does not produce a partial projection. A projection request for a period whose recurring occurrences are not prepared is refused instead of answered. | — |
| Pending-entry labels | Compare the expected date with today's date in the user's saved IANA time zone. A date before today is overdue, a date equal to today is due today, and a date after today is future. These labels apply only to pending entries and are independent of the selected period. |
| Entries and statuses | Entries carry an amount, description, category, account, and expected receipt or payment date. Income can be received or pending. Expenses can be paid or pending. Record the actual date on receipt or payment and retain both dates for historical analysis and identification of late settlement. The same date rules apply to manual entries, recurring occurrences, and installments. New manual entries default to pending. On creation, the user can choose received for income or paid for an ordinary expense and must supply the corresponding actual date. Generated occurrences and new card purchase commitments start pending. | — |
| Movement corrections | Allow direct editing and confirmed deletion of completed movements. Use the corrected records in history, balances, projections, and indicators for every affected period. Respect the archived-account and negative-balance rules. Apply both account effects of a transfer correction atomically. | — |
| Recurrence and installments | Support weekly, monthly, and yearly recurrence with a required start date and optional end date. Set up monthly installments from the purchase total, installment count, and first date. The installment amounts sum exactly to the total. Include every eligible occurrence once through the selected projection end date, including earlier entries that are still pending. Record receipt or payment explicitly. Monthly recurrences and installments use the original day when it exists and the last day of the month otherwise. A yearly recurrence anchored on February 29 uses February 28 in common years and February 29 in leap years. Calculate the regular installment amount by dividing the total by the count and rounding down to cents. The final installment absorbs the difference so the sum equals the total exactly. | — |
| Schedule edits and cancellations | Preview affected occurrences before confirmation. Apply series and plan changes only to pending occurrences with expected dates on or after today in the user's time zone. Preserve overdue and settled occurrences and allow individual corrections under the existing rules. Update projections from the resulting schedule and movement records. | — |
| Categories | Predefined categories are shared and read-only for users. The creator owns a custom category and can edit only its name. Category type is immutable. Only the owner can delete an unused custom category, with confirmation. References from saved entries, recurring series, and installment plans count as use. | Category archival and reactivation are outside the Transactions scope. |
| Monthly dashboard totals and result | Count only received income and paid expenses in the local calendar month of their actual receipt or payment. Use the same rules for manual entries, recurring occurrences, and installments. Exclude internal transfers, pending entries, and account opening balances, including balances of accounts created during the month. Calculate the result by subtracting the displayed expense total from the displayed income total. | — |
| Dashboard and history | The history returns one entry per matching movement. Apply the period filter to the expected date for pending entries, the actual date for completed entries, and the date of the operation for transfers. The projected balance applies its own carry-forward rule. The account filter matches both transfer directions. The type filter combines with the other active filters. | Category grouping uses the current calendar month. Cash Flow excludes transfers from income and expense totals. Its category, type, description, credit-card, and purchase date filters change only the list and subtotals, while the account filter scopes balances and projections. Description search is a case- and accent-insensitive partial match. |
| AI-assisted writes | Conversational creation of income and expense entries requires user confirmation. | Confirmation flow, scope of document access, and interaction history policy are **TBD (Planning)** for the post-V1 scope. |

## Outside the MVP scope

Financial planning and AI (FR-042 through FR-053) are planned for after V1. Their release order and detailed acceptance criteria are **TBD (Planning)**. The deterministic, record-based projected balance is covered in V1 by FR-054.

CSV export, comparisons of planned and actual monthly totals, and support for multiple currencies are possible future enhancements. An immutable movement ledger or a dedicated audit trail for corrections is outside V1.

| ID | Area | Requirement |
| --- | --- | --- |
| FR-042 | Financial planning | Define a monthly budget by category. |
| FR-043 | Financial planning | Track how much of the budget has been used. |
| FR-044 | Financial planning | Create financial goals. |
| FR-045 | Financial planning | Track progress toward financial goals. |
| FR-046 | Financial planning | View future balance projections beyond the deterministic V1 calculation in FR-054. |
| FR-047 | AI | Query financial data in natural language. |
| FR-048 | AI | Ask how much was spent in a particular category. |
| FR-049 | AI | Request analyses of spending habits. |
| FR-050 | AI | Receive savings suggestions. |
| FR-051 | AI | Record income or expenses through conversation after user confirmation. |
| FR-052 | AI | Attach financial documents and ask questions about them. |
| FR-053 | AI | View the assistant interaction history. |
