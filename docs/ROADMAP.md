# V2.5 roadmap

## Completed demo work

1. Protect covered reservations, introduce independent approval and follow-up review, separate member history and simulate message delivery states.
2. Track stock by physical location and separate shipping eligibility from point and level calculations.
3. Group program functions by task, consolidate overlapping destinations and preserve old links.
4. Align shared program controls, table spacing, amounts, dates and responsive behavior with Item Library and Categories.
5. Refine the portal, registration, verification, checkout, reward catalog, promotions, release setup, incident review and budgets.
6. Archive unused templates and assets, verify routes and workflows, and align the project documentation.
7. Separate demo input records, workspace management, form handlers and shared page assets. Cover login isolation and asset dependencies with regression tests.

See [acceptance checks](ACCEPTANCE_V2_5.md) and the [implementation log](IMPLEMENTATION_PROGRESS.md) for reproducible evidence.

## Decisions to revisit

- Confirm the scope of paid services that count toward the delivery threshold. The demo includes paid extended warranty by default. The finance simulation supports both choices.
- Review the branch fixtures, product and reward costs, budgets and delivery assumptions against retailer data.
- Validate the simulated staff assignments, reviewer responsibilities and supervisor designation with the retailer before introducing real authorization.
- Revisit the 20 secondary destinations kept outside the primary menu when the scope of supporting retail features is decided.

## Separately authorized future work

Durable storage, identity, production role enforcement, live POS and online checkout, payment and fiscal integrations, messaging, scheduling, retention, backup and recovery, load testing and deployment remain outside this demo. Keep the current demo login and in-memory behavior until the owner starts that phase.
