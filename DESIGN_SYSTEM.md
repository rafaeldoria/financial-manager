# Financial Manager Design System

Use warm neutral surfaces in Light Theme and deep charcoal-teal surfaces in Dark Theme. Use teal as the primary accent in both. Give balances, dates, and primary actions a clear visual hierarchy. The visual reference is limited to the navigation and content hierarchy and responsive grouping of cards. Create Financial Manager's own components, styles, icons, and assets. [Mosaic Lite demo](https://mosaic.cruip.com/) · [Mosaic Lite project](https://github.com/cruip/tailwind-dashboard-template)

## Visual identity

| Role | Light Theme | Dark Theme | Use |
| --- | --- | --- | --- |
| Canvas | `#F6F5F0` | `#101A19` | Page background |
| Surface | `#FFFFFF` | `#182624` | Cards, forms, and navigation |
| Text / muted text | `#172B2A` / `#526461` | `#E7F2EE` / `#A9BDB7` | Main content / secondary labels and help |
| Border / control border | `#D9E2DD` / `#71847E` | `#334943` / `#768F87` | Decorative dividers / visible input boundaries |
| Accent / accent tint | `#00665F` / `#E3F3EF` | `#75D6C5` / `#203C36` | Links and focus / selected navigation background |
| Accent fill / hover | `#00665F` / `#172B2A` | `#117B71` / `#0A7268` | Filled primary actions |
| On accent | `#FFFFFF` | `#FFFFFF` | Text and icons on accent fill |
| Scrim | `#172B2A` | `#020807` | Translucent backdrop behind overlays |
| Success / warning / danger | `#17633D` / `#865300` / `#A02434` | `#76D6A1` / `#F3C477` / `#FF9FA9` | Feedback text and icons paired with explicit labels |

- Use a system sans-serif stack. Use `1rem` body text, `0.875rem` supporting text, `1.25rem` section headings, and `1.5rem` to `2rem` page headings. Use tabular numerals for comparable amounts.
- Use a 4 px spacing base, with 8, 12, 16, 24, and 32 px for common gaps and padding. Use 8 px corners for controls and 12 px for cards and dialogs. Use thin borders for separation and reserve shadows for overlays.
- Use one outline icon style at 16, 20, or 24 px. Pair navigation icons with visible labels. Provide accessible names for icon-only controls and hide decorative icons from assistive technology.

## Themes

- Support Light Theme and Dark Theme in every frontend feature and interface state. Use semantic Tailwind color utilities backed by shared tokens. Keep the same layout, typography, and spacing across themes.
- Put the shared sun and moon toggle in both layout headers. Use a stable accessible name, expose the active state, and support keyboard activation and visible focus.
- Apply an explicit choice from browser storage before first paint. Follow the system color scheme while the user has no saved choice. Set the matching native color scheme for browser-provided controls.
- Verify text, controls, focus, and status feedback against their actual backgrounds in both themes at desktop and mobile widths. For WCAG 2.2 AA, use at least 4.5:1 for normal text and 3:1 for large text and meaningful control boundaries and visual states. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

## Layouts

- **Authenticated.** Use a labeled sidebar for primary navigation and mark the current page visually and semantically. Keep the header compact with the mobile navigation trigger and account controls when available. Start the main content with the page title and place page-specific actions nearby. Use a single column on narrow screens and add columns where content fits.
- **Public.** Share a single-column layout for registration and login. Show the product name, a page title, the form, and a link to the other authentication page. Keep the form about `28rem` wide at most, with comfortable padding on narrow screens.

## Reusable components

| Component | Pattern |
| --- | --- |
| Button | Use a filled primary action, an outlined secondary action, and a labeled danger variant for destructive actions. Provide visible focus and clear disabled and pending states. Use links for navigation. |
| Input and form | Use native controls with persistent labels, appropriate types and autocomplete, and associated help and error text. Lay out fields vertically and place field errors next to their controls. Show form-level errors when they affect the whole submission. |
| Table | Use semantic headers and right-align numeric columns. Keep column relationships intact on small screens and confine horizontal overflow to the table region when needed. |
| Card | Group related content with a heading or clear label. Give summary values prominence and include the period or status when it changes their meaning. |
| Dialog | Use for required confirmation or a short focused interaction. Provide a title, explicit actions, keyboard dismissal, and focus management. |
| Alert | Place feedback close to the affected region. Pair a concise message with an icon or label and an action when recovery is available. |

### Interface states

- **Loading.** Keep the affected region stable, communicate progress, and prevent repeat submissions while a request is pending.
- **Empty.** Explain why the region has no results and offer a relevant next action when one exists.
- **Error.** Explain what the user can correct or retry. Preserve safe form input where appropriate.
- **Success.** Confirm the result near the action or through an accessible status message when the resulting view alone is ambiguous.

## Responsiveness and accessibility

- Build mobile first. Use a keyboard-operable drawer for primary navigation on narrow screens and a persistent sidebar where it fits. Keep page content within the viewport, including at 320 CSS px. Let actions wrap and preserve access to every control.
- Target WCAG 2.2 AA. Use semantic landmarks and headings, visible keyboard focus, sufficient contrast, and cues beyond color. Manage focus when drawers and dialogs open and restore it to the trigger on close. Announce meaningful status changes, support reduced motion, and verify the layout with keyboard navigation and zoom. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

## Financial presentation

- Format BRL using Brazilian number conventions and two decimal places, for example `R$ 1.234,56`. Preserve negative signs and distinguish a genuine zero from missing data. Use locale-aware formatting and preserve the exact amount received from the API.
- Display dates in day/month/year order, for example `03/12/2026`. Preserve calendar dates as supplied and use the user's saved IANA time zone when displaying timestamps as local dates or times.
- Label current and projected balances explicitly and show the selected period for period-based indicators. Use text and signs to convey meaning alongside any color. Display overdue, due today, and future labels only for pending entries. Use authoritative values and classifications from the API. [Financial business rules](REQUIREMENTS.md#business-rules)

## React organization

Keep global styles and semantic tokens in the shared stylesheet used by Tailwind CSS. Reuse the authenticated and public layouts and shared UI primitives across features. Keep forms, page composition, state, and API calls with their feature when they are specific to it. Start with the primitives registration and login need. Introduce other shared components when a feature needs them.
