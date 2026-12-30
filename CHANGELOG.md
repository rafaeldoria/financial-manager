# Changelog

All notable changes to Financial Manager are listed here. Versions follow [Semantic Versioning](https://semver.org/). The same tag is applied to the root, backend, and frontend repositories.

## [1.1.0] - 2026-12-30

Improvement backlog 01. Task details and delivery records are in [tasks-01.md](tasks-01.md). [Release notes](docs/releases/v1.1.0.md).

### Added

- Optional profile data (full name, sex, birth date, city, state) on a new Account page. (PROFILE-001)
- Credit card settings on accounts, with Due Day and Best Purchase Day, and a suggested due date for card purchases. (CARD-001)
- Payment method on expenses: Pix, Debit Card, or Credit Card. (CARD-002)
- "Repeat expense" action that copies a credit card expense into the following months, up to 120 at a time. (CARD-003)
- Expense list filters, page size selector, and purchase date column. (EXPENSES-001)
- Cash Flow purchase date filter, page size selector, purchase date in rows, and edit links. (CASHFLOW-006)
- Show and hide control on password fields. (PASSWORD-001)
- Sortable category table. (CATEGORIES-004)

### Changed

- Sessions are stored in the database, survive machine stops and deploys, and expire after 7 days without activity. (SESSION-002)
- Rate limits count each real client address behind the production proxies. (SESSION-002)
- Failed reads are retried, and connection, server, and rate limit errors have distinct messages. (SESSION-003)
- Category selectors are in alphabetical order, with "Other expenses" last. (CATEGORIES-004)
- Bulk payment in Cash Flow follows the purchase date filter. (CASHFLOW-006)

### Fixed

- Requests during a machine cold start no longer fail with 502. (SESSION-001)
- A Cash Flow search for `0` or `all` no longer lists a different set from the one bulk payment settles. (CASHFLOW-006)

## [1.0.0] - 2026-12-14

Financial Manager MVP: user accounts with email verification and password recovery, financial accounts and transfers, income and expenses including recurring entries and installments, categories, dashboard, and cash flow with projected balance.

[1.1.0]: https://github.com/rafaeldoria/financial-manager/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/rafaeldoria/financial-manager/releases/tag/v1.0.0
