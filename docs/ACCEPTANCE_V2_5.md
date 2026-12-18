# ISPL V2.5 demo acceptance guide

Reference: owner-supplied *Informacioni sistem programa lojalnosti Retail elektronike V2.5*, section 15.1, pages 24–25. The rows follow the PDF in order. This is a traceability guide for the in-memory demo. It is not a production certification.

## Reproduce

Run `python -m pip install -r requirements.txt` in the project's Python environment, then `python -m unittest discover -s tests`. Start the application with `python app.py` and use the existing demo sign-in. Welcome opens after sign-in. Reports opens Sales Summary. Choose Reports → Program Overview → Dashboard. The business calendar starts on 15 December 2026. Advance it there for deadlines and scheduled checks. Use Reset demo to start another scenario. Use sample data only.

- **LM-018** starts at Tier 2. In POS Checkout, simulate a scan, keep the Bluetooth speaker (DEMO-10K) and choose **Calculate with point discount**. Review the RSD 5,000 payable, record verbal acceptance and choose **Pay and issue receipt**. Return the unit from the order to see the original allocation corrected.
- **LM-018** can order the iPad Air with a tablet case. Choose Online Cart, the tablet, the suggested case and Express. Calculate, accept 1,500 points and pay. Confirm delivery for both units. Open Member Portal to write a review, then Reviews to moderate it.
- **LM-035** starts at Special Tier. Try the preview smartphone before public launch. **LM-040** has a temporary account. **LM-042** is linked to cashier TEAM-002. A legitimate purchase uses a different cashier.
- For incident handling, reserve a card order, mark the payment outcome unknown and advance the demo clock 31 minutes. Check Payment Incidents. Resolve with a confirmed payment or failure. Separately, POS without point spending supports automatic receipt recovery after one minute or a sustained outage until manual retry.
- In Budgets & Profitability run a simulation and approve it as Program Manager. In Audit Log compare the Analyst and Finance aggregate downloads. The member's own download is separate in Member Portal.

## Additional checks after the six-phase review

See [revision tests](tests/test_revision.py).

- Open Points Management for LM-042. Submit a +999 correction with evidence. The posted balance changes immediately and independent follow-up is pending. A +1,000 correction requires prior approval. Two +600 requests with the same evidence require review before the second posts. Negative corrections use the same absolute threshold and cannot exceed available points.
- Open two independent 500-point holds. Revoke the grant used by one. Only the uncovered hold should be released. A new estimate requires fresh consent. Confirmed orders and unknown payment outcomes stay protected.
- From Customer Profiles choose LM-035, then Member view → Reward offers. Select West Branch and pick up the mouse pad for 500 points with zero RSD due. Verify that main branch stock is unchanged. Online reward delivery requires regular merchandise.
- For Tier 1 without a welcome discount, a 4,000 RSD case plus a 2,000 RSD paid warranty qualifies for free standard delivery with the default policy. Expect 80 points and 4,000 RSD in level spending. Excluding the warranty in a newly approved rule adds 350 RSD shipping on a new quote. The earlier order keeps its policy.
- Simulate a failed promotional delivery. Withdraw consent and verify that retry is blocked. A successful retry updates the original message once. Verify the member view shows only sent messages and personal level history.
- Verify that the six menu entries open populated pages, the seven previous URLs redirect and the reports transaction filters carry through to All Transactions. Exercise desktop and mobile widths of 1,440 and 390 pixels.

## Scenario index

Test names omit the `test_` prefix. See [engine regression tests](tests/test_program.py) and [workflow tests](tests/test_acceptance.py). Some tests exercise several scenarios. Some scenarios require more than one test. The test suite combines direct calculations, simulated events, Flask forms and concurrent requests within one process.

| # | Expected behavior | Automated checks |
|---|---|---|
| 1 | RSD 10,000 less 3,000 points gives 140 points and RSD 7,000 for tier progress | credit_and_gift |
| 2 | Tier thresholds at RSD 100,000 and 350,000, including adjacent values | tiers_and_rounding |
| 3 | Two RSD 1,049 units earn 21 and 20, each reversible separately | tiers_and_rounding, return_windows_and_retry |
| 4 | Concurrent tills cannot spend the same balance | competing_tills_same_points |
| 5 | Repeated fiscal or payment events do not post twice | return_windows_and_retry, unknown_outcome_and_capture, form_retry_conflict_and_invalid_cart |
| 6 | Reversal shortfall becomes debt covered by later grants | review_and_debt, reserved_debt_and_budget |
| 7 | A 500-point reward uses its full price and earns nothing | reward_only_pickup_and_expiry, reward_priority_and_split |
| 8 | Reward first, remaining credit distributed by unit caps | reward_priority_and_split |
| 9 | Stock or point holds prevent duplicate reservations and release on cancellation | reservation_and_stock, competing_sale_and_reward |
| 10 | Day 30 included, later point correction excluded, rolling spend updated | return_windows_and_retry, split_rate_and_old_return |
| 11 | Service messages independent of promotional opt-in | consent_and_service, consent_withdrawal_and_receipts |
| 12 | Fiscal posting outage and recovery are idempotent | receipt_outage_and_retry, receipt_reconnect_and_idempotent_checkout |
| 13 | Expired temporary registration and duplicate review award blocked | temporary_expiry_and_contact, review_and_debt |
| 14 | Same consent rule for 500 and 12,000 points, stale quote rejected | large_small_consent_and_changed_quote, pos |
| 15 | Compatible tablet case ships without a separate fee | tablet_and_case, browser walkthrough |
| 16 | Special Tier can reserve a launch product before general release | shipping_and_launch |
| 17 | Standard review can be removed, rewarded terms required | standard_review_and_removal |
| 18 | Rewarded approval once, direct deletion blocked | late_moderation_edit_and_correction, review_boundaries_and_return |
| 19 | Edits return to moderation and removal uses a corrective entry | late_moderation_edit_and_correction |
| 20 | Birthday cutoff RSD 4,999 vs 5,000, tier amounts, February and expiry | birthday_cutoff_and_february, birthday_once |
| 21 | Review grants 5, 75 or 100 and item returned during moderation | review_boundaries_and_return |
| 22 | Standard and express thresholds and tiers | shipping_and_launch |
| 23 | Confirmed and unresolved card payment have different debit timing | unknown_outcome_and_capture |
| 24 | Reward-only pickup reserves before final receipt | reward_only_pickup_and_expiry |
| 25 | Return outside 24 months and locked split delivery rate | split_rate_and_old_return |
| 26 | Budget exhaustion and debt preserve earned or confirmed rights | campaign_budget, reserved_debt_and_budget, unconfirmed_hold_rechecked_on_debt |
| 27 | A new account receives prior debt only after evidence and identity review | verified_debt_once |
| 28 | Separate deliveries of RSD 1,049 units still earn 41 points | split_rate_and_old_return |
| 29 | Gift-funded merchandise earns regular points, gift issuance excluded | credit_and_gift |
| 30 | RSD 6,000 to 4,000 partial cancellation updates shipping before dispatch | partial_cancellation, shipping_after_dispatch_and_downgrade |
| 31 | Tier loss does not remove confirmed express shipping | shipping_after_dispatch_and_downgrade |
| 32 | QR retry succeeds only for the original identification | qr_retry_and_staff, form_retry_conflict_and_invalid_cart |
| 33 | Unknown outcome escalates after 30 minutes with points blocked | unknown_outcome_and_capture |
| 34 | Free 0, reserved 300, debt 100 yields unused 300 and net 200 | reserved_debt_and_budget |
| 35 | Protected expiry survives completion and does not revive on release | expiry_during_hold, successful_use_after_expiry |
| 36 | One physical unit shared across sale and reward | competing_sale_and_reward |
| 37 | Full activation releases realized purchases only | temporary_activation |
| 38 | One early-access device, cancellation releases the allowance | shipping_and_launch |
| 39 | Staff self-credit blocked and flagged | qr_retry_and_staff |
| 40 | Spending notice and support case without automatic reversal | report_unauthorized_spending |
| 41 | Recorded cost, margin and budget assumptions precede approval | rule_change_simulation, rule_snapshot_on_delivery |

Additional coverage includes a linked replacement, return after an approved merge, account suspension and recovery, category exclusions, unequal-unit allocation, student renewal, role-scoped extracts and rendered GET routes. Navigation and visual checks complement the calculations. Browser checks open pages and exercise selected controls, not every input combination.

## Demo boundaries

- One Flask process, one temporary workspace per demo login, two simulated physical branches. Shared state resets on logout, reset, restart or eviction. Writes are serialized and applied to a private copy. The queue and clock run on requests and demo advances. They are not durable background jobs.
- The demo role selector exercises action checks and independent review. It does not authenticate a real customer, employee, partner or device. Choose a simulated account in Customer Profiles and open Member view. The static test SMS code, one-time QR, exported test data and alerts must only be used with sample records.
- Amounts use whole RSD and integer points for the supplied examples. Sample shipping charges, stock, costs, launch dates and budgets illustrate the rules. Campaigns and the catalog use a shared demo budget period. The unit cost of a reward is distinct from its point price. Actual contribution, ROI, finance reconciliations, partner settlement and delivery subsidy depend on external inputs.
- Reports and settings retain their page-specific layouts. The central aggregate export excludes directly identifying fields. Older standalone catalog editors may still have local, page-only changes. No live storefront, POS, bank, tax, email or SMS integration has been created.
- Production requires separate authorization for persistence, real identity and authorization, background processing, retention and deletion, audit protection, accounting integration, approved costs, fiscal treatment, backups, recovery, availability and load testing. The technical targets of section 13.2 have not been measured.
