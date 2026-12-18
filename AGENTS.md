# Project Instructions

## Project context
This is an existing Flask application for a retail business management and loyalty platform. Continue from the current project; do not replace it with a new application.

Communicate with the owner in Serbian Latin. Keep code, identifiers, code comments, and user interface text in English.

## Technology and development phase
- Python, Flask, Jinja2, HTML, CSS, vanilla JavaScript, and JSON.
- The current phase is a functional application skeleton with simulated business behavior and demo data.
- Flask is used for routing, template rendering, passing demo data, and the demo login session.

## Hard restrictions
Do not add SQL, a database, ORM, migrations, repositories, persistent business-data storage, production REST APIs, or production authentication/authorization unless the owner explicitly starts that separate phase.
Do not use Local Storage or Session Storage for business data.
Do not add React, Vue, Angular, Tailwind, Bootstrap, or large dependencies without prior agreement.
Preserve the demo login until the owner decides otherwise.
CRUD changes may live in JavaScript memory and reset on reload. Make the simulated nature clear in product-facing work.
Do not generate many pages at once. Develop new pages one at a time after presenting their purpose, proposed layout, data, interactions, and relationship to existing pages.

## Architecture
- Preserve page-specific layouts. Shared components should create consistency without forcing every page into the same dashboard pattern.
- Extend the shared CSS and JavaScript under static/css/core and static/js/core only when behavior is genuinely reused.
- Keep page files in the module folders (static/css/<module>/, static/js/<module>/, templates/modules/<module>/). Put look-only redesign rules in the matching *_theme.css file instead of appending them to the base stylesheet. See docs/ARCHITECTURE.md, Folder layout.
- Keep Jinja templates and page-specific styles and scripts modular. Prefer incremental template inheritance and reusable components when it reduces real duplication.
- Treat app.py demo data as illustrative. Keep related IDs and references coherent; do not invent a final database model.

## Design and accessibility
Use the existing Item Library and Categories screens as visual references. Prefer restrained neutral colors, clear hierarchy, whitespace, subtle borders, readable tables, responsive layouts, visible keyboard focus, and accessible modal behavior. Use Liquid Glass selectively and only when it supports interaction.
Do not redesign the reference pages without agreement. Keep user interface labels in English.
Use semantic HTML, labels, keyboard support, and escaping for dynamic content. Validate inputs and avoid unsafe HTML insertion.

## Working rules
Before a significant architectural, visual, or business-logic change, inspect dependent routes, templates, styles, scripts, and demo data; summarize the proposed change and wait for the owner's confirmation.
For a small, directly requested change, implement it without asking again. Avoid unrelated edits and preserve existing IDs and JavaScript interfaces unless dependencies have been checked.
Never claim that a check was run unless it actually was. After implementation, report changed files, checks performed, limitations, and follow-up steps.
Do not perform destructive Git operations or publish externally without explicit authorization. Use clear local commit messages.
