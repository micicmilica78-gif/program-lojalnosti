# Design System

## Purpose
Keep the application professional and consistent while allowing each page to use a layout suited to its business task.

## Current baseline
The existing screens use a restrained white and gray palette, compact typography, subtle borders, and page-specific tables, grids, filters, and modal forms. Item Library and Categories are the visual references. Shared header and button rules are in static/css/core/components.css. Shared Items typography, KPI-card hover, table spacing, and search/filter sizing are in static/css/core/items_standard.css; page-specific layouts remain in their own stylesheets under static/css/<module>/.

The current redesign (blue glass sidebar, glossy buttons, glass cards, search-window dialogs, themed dropdowns and charts) is kept in separate theme files: static/css/core/sidebar_theme.css, static/css/core/shared_theme.css, static/css/auth/*_theme.css and static/css/items/{item_library,categories}_theme.css. A theme file is always loaded directly after the stylesheet it overrides. See [Base styles and theme layers](ARCHITECTURE.md#base-styles-and-theme-layers).

The Items visual baseline currently uses 9px table headings, 11px table body text, 10px by 15px cell padding, 17px section headings, 39px search/filter controls, and KPI cards with a 116px minimum height and subtle 2px hover lift. Inventory summary metrics use the same independent KPI-card pattern. Existing page styles should be migrated gradually and visually checked; do not redesign the reference pages during token extraction.

## V2.5 views

Use the shared program macros for panels, search, summary cards and scrollable tables. Format numeric output with the Jinja `num` or `display` filter. Leave input values and identifiers machine-readable. Use square checkboxes for independent business choices. Point spending consent always starts unchecked. The demo badge links to the dashboard. Preserve the separate sign-in control design.

## Principles
- Use clear hierarchy, comfortable spacing, readable typography, and restrained color.
- Keep shadows and rounded corners subtle.
- Use Liquid Glass selectively for controls that benefit from a layered or floating treatment.
- Give each page a layout that reflects its purpose; do not force every page into the same KPI-card and table pattern.
- Keep responsive layouts usable at desktop, tablet, and phone widths.
- Provide visible keyboard focus, semantic labels, accessible dialogs, and reduced-motion support.

## Shared components
Promote a component to the shared system only when multiple pages need the same behavior or visual rule. Candidate areas include tokens, page layout, navigation, buttons, fields, tables, status badges, empty states, notifications, dropdowns, and modal dialogs. Preserve page-specific variants where their behavior differs.
