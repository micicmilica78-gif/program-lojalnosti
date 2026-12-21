"""Declarative mappings for schema 8. Installation and upgrades live in database/.

Views have a separate registry. Their keys describe result identity only and
do not add constraints to MariaDB. Use column projections for the UNION ALL
discounts view, where offer and claim IDs can overlap.
"""

from sqlalchemy import ForeignKeyConstraint, UniqueConstraint, text
from sqlalchemy.dialects.mysql import (
    BIGINT,
    CHAR,
    DATE,
    DATETIME,
    DECIMAL,
    INTEGER,
    SMALLINT,
    TEXT,
    TINYINT,
    VARCHAR,
)
from sqlalchemy.orm import DeclarativeBase, mapped_column, relationship


class Base(DeclarativeBase):
    """Persistent tables."""


class ViewBase(DeclarativeBase):
    """Read models for database views."""


class ActivityLog(Base):
    __tablename__ = "activity_log"
    __table_args__ = (
        UniqueConstraint("reference_code", name="reference_code"),
        ForeignKeyConstraint(
            ["rule_version"], ["program_rules.version_code"], name="activity_log_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["admin_id"], ["administrators.admin_id"], name="activity_log_ibfk_2"
        ),
    )

    record_no = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    reference_code = mapped_column(VARCHAR(100), nullable=False)
    occurred_at = mapped_column(DATETIME(), nullable=False)
    actor_label = mapped_column(VARCHAR(191))
    action_name = mapped_column(TEXT())
    subject_reference = mapped_column(TEXT())
    reason = mapped_column(TEXT())
    rule_version = mapped_column(VARCHAR(100))
    admin_id = mapped_column(BIGINT(unsigned=True))

    program_rule = relationship("ProgramRule", foreign_keys=[rule_version])
    admin = relationship("Administrator", foreign_keys=[admin_id])


class Administrator(Base):
    __tablename__ = "administrators"
    __table_args__ = (
        UniqueConstraint("admin_email", name="admin_email"),
        UniqueConstraint("username", name="uq_administrators_username"),
    )

    display_name = mapped_column(VARCHAR(150))
    profile_email = mapped_column(VARCHAR(150))
    profile_phone = mapped_column(VARCHAR(150))
    notify_sales = mapped_column(TINYINT(1))
    notify_inventory = mapped_column(TINYINT(1))
    notify_loyalty = mapped_column(TINYINT(1))
    notify_security = mapped_column(TINYINT(1))
    admin_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    admin_first_name = mapped_column(VARCHAR(100), nullable=False)
    admin_last_name = mapped_column(VARCHAR(100), nullable=False)
    admin_email = mapped_column(VARCHAR(254), nullable=False)
    username = mapped_column(VARCHAR(150))
    password_hash = mapped_column(VARCHAR(255))


class Alert(Base):
    __tablename__ = "alerts"

    alert_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    raised_on = mapped_column(DATE(), nullable=False)
    raised_by = mapped_column(VARCHAR(191))
    issue = mapped_column(TEXT())
    subject_reference = mapped_column(TEXT())
    resolved_at = mapped_column(DATETIME())
    resolved_by = mapped_column(VARCHAR(191))
    resolution = mapped_column(TEXT())


class BirthdayCheck(Base):
    __tablename__ = "birthday_checks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["member_code"], ["members.member_code"], name="birthday_checks_ibfk_1"
        ),
    )

    member_code = mapped_column(VARCHAR(191), primary_key=True)
    check_year = mapped_column(
        SMALLINT(unsigned=True), primary_key=True, autoincrement=False
    )

    member = relationship("Member", foreign_keys=[member_code])


class Brand(Base):
    __tablename__ = "brands"
    __table_args__ = (UniqueConstraint("brand_name", name="brand_name"),)

    brand_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    brand_name = mapped_column(VARCHAR(150), nullable=False)


class BudgetWarning(Base):
    __tablename__ = "budget_warnings"

    budget_name = mapped_column(VARCHAR(100), primary_key=True)
    threshold_percent = mapped_column(INTEGER(), primary_key=True, autoincrement=False)


class CalculationRule(Base):
    __tablename__ = "calculation_rules"
    __table_args__ = (
        ForeignKeyConstraint(
            ["membership_tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="calculation_rules_ref_1",
        ),
    )

    rule_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    membership_tier_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    points_per_unit = mapped_column(DECIMAL(12, 4), nullable=False)

    membership_tier = relationship("MembershipTier", foreign_keys=[membership_tier_id])


class Campaign(Base):
    __tablename__ = "campaigns"
    __table_args__ = (
        UniqueConstraint("archive_position", name="archive_position"),
        ForeignKeyConstraint(
            ["admin_id"], ["administrators.admin_id"], name="campaigns_ibfk_1"
        ),
        ForeignKeyConstraint(["sku"], ["products.sku"], name="campaigns_ibfk_2"),
        ForeignKeyConstraint(
            ["tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="campaigns_ibfk_3",
        ),
        ForeignKeyConstraint(
            ["category_id"], ["product_categories.category_id"], name="campaigns_ibfk_4"
        ),
        ForeignKeyConstraint(
            ["excluded_sku"], ["products.sku"], name="campaigns_ibfk_5"
        ),
    )

    campaign_code = mapped_column(VARCHAR(100), primary_key=True)
    revision = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    archive_position = mapped_column(INTEGER())
    name = mapped_column(TEXT())
    sku = mapped_column(VARCHAR(100))
    channel_scope = mapped_column(VARCHAR(100))
    payment_method = mapped_column(VARCHAR(100))
    description = mapped_column(TEXT())
    starts_on = mapped_column(DATE())
    ends_on = mapped_column(DATE())
    status = mapped_column(VARCHAR(100))
    author = mapped_column(VARCHAR(191))
    category_id = mapped_column(BIGINT(unsigned=True))
    excluded_sku = mapped_column(VARCHAR(100))
    tier_id = mapped_column(BIGINT(unsigned=True))
    rate_bps = mapped_column(INTEGER())
    minimum_amount = mapped_column(BIGINT())
    budget_rsd = mapped_column(BIGINT())
    priority = mapped_column(INTEGER())
    member_limit = mapped_column(INTEGER())
    held_rsd = mapped_column(BIGINT())
    spent_rsd = mapped_column(BIGINT())
    admin_id = mapped_column(BIGINT(unsigned=True))
    stackable = mapped_column(TINYINT(1))

    admin = relationship("Administrator", foreign_keys=[admin_id])
    product = relationship("Product", foreign_keys=[sku])
    tier = relationship("MembershipTier", foreign_keys=[tier_id])
    category = relationship("ProductCategory", foreign_keys=[category_id])
    excluded_product = relationship("Product", foreign_keys=[excluded_sku])


class CardScan(Base):
    __tablename__ = "card_scans"
    __table_args__ = (
        ForeignKeyConstraint(
            ["member_code"], ["members.member_code"], name="card_scans_ibfk_1"
        ),
    )

    scan_token = mapped_column(VARCHAR(191), primary_key=True)
    checkout_key = mapped_column(VARCHAR(191), nullable=False)
    cashier_label = mapped_column(VARCHAR(191), nullable=False)
    member_code = mapped_column(VARCHAR(191), nullable=False)

    member = relationship("Member", foreign_keys=[member_code])


class CheckoutQuote(Base):
    __tablename__ = "checkout_quotes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["admin_id"], ["administrators.admin_id"], name="checkout_quotes_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["member_code"], ["members.member_code"], name="checkout_quotes_ibfk_2"
        ),
        ForeignKeyConstraint(
            ["store_id"],
            ["sales_channels.sales_channel_id"],
            name="checkout_quotes_ibfk_3",
        ),
        ForeignKeyConstraint(
            ["tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="checkout_quotes_ibfk_4",
        ),
        ForeignKeyConstraint(
            ["rule_version"],
            ["program_rules.version_code"],
            name="checkout_quotes_ibfk_5",
        ),
        ForeignKeyConstraint(
            ["scan_token"], ["card_scans.scan_token"], name="checkout_quotes_ibfk_6"
        ),
        ForeignKeyConstraint(
            ["reward_sku"], ["rewards.sku"], name="checkout_quotes_ibfk_7"
        ),
        ForeignKeyConstraint(
            ["replaced_unit"],
            ["transaction_items.unit_ref"],
            name="checkout_quotes_ibfk_8",
        ),
    )

    quote_code = mapped_column(VARCHAR(100), primary_key=True)
    admin_id = mapped_column(BIGINT(unsigned=True))
    member_code = mapped_column(VARCHAR(191))
    location_type = mapped_column(VARCHAR(100))
    store_id = mapped_column(BIGINT(unsigned=True))
    payment_method = mapped_column(VARCHAR(100))
    delivery_method = mapped_column(VARCHAR(100))
    use_points = mapped_column(TINYINT(1))
    reward_sku = mapped_column(VARCHAR(100))
    requested_quantity = mapped_column(INTEGER())
    gift_rsd = mapped_column(BIGINT())
    requested_bank = mapped_column(TINYINT(1))
    regular_purchase = mapped_column(TINYINT(1))
    replaced_unit = mapped_column(VARCHAR(100))
    scan_token = mapped_column(VARCHAR(191))
    cashier_label = mapped_column(VARCHAR(191))
    active_member = mapped_column(TINYINT(1))
    delivery_fee = mapped_column(BIGINT())
    tier_id = mapped_column(BIGINT(unsigned=True))
    rule_version = mapped_column(VARCHAR(100))
    partner_bonus = mapped_column(TINYINT(1))

    admin = relationship("Administrator", foreign_keys=[admin_id])
    member = relationship("Member", foreign_keys=[member_code])
    store = relationship("SalesChannel", foreign_keys=[store_id])
    tier = relationship("MembershipTier", foreign_keys=[tier_id])
    program_rule = relationship("ProgramRule", foreign_keys=[rule_version])
    scan = relationship("CardScan", foreign_keys=[scan_token])
    reward = relationship("Reward", foreign_keys=[reward_sku])
    original_item = relationship("TransactionItem", foreign_keys=[replaced_unit])


class CommunicationConsent(Base):
    __tablename__ = "communication_consents"
    __table_args__ = (
        ForeignKeyConstraint(
            ["member_code"],
            ["members.member_code"],
            name="communication_consents_ibfk_1",
        ),
        ForeignKeyConstraint(
            ["rule_version"],
            ["program_rules.version_code"],
            name="communication_consents_ibfk_2",
        ),
    )

    decision_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    decided_at = mapped_column(DATETIME(), nullable=False)
    member_code = mapped_column(VARCHAR(191), nullable=False)
    topic = mapped_column(VARCHAR(100), nullable=False)
    channel = mapped_column(VARCHAR(100), nullable=False)
    decision = mapped_column(VARCHAR(100), nullable=False)
    origin = mapped_column(VARCHAR(100))
    rule_version = mapped_column(VARCHAR(100))

    member = relationship("Member", foreign_keys=[member_code])
    program_rule = relationship("ProgramRule", foreign_keys=[rule_version])


class DailyReconciliation(Base):
    __tablename__ = "daily_reconciliations"

    business_day = mapped_column(DATE(), primary_key=True)
    issue_count = mapped_column(INTEGER(), nullable=False)
    order_count = mapped_column(INTEGER(), nullable=False)
    change_count = mapped_column(INTEGER(), nullable=False)


class DiscountClaim(Base):
    __tablename__ = "discount_claims"
    __table_args__ = (
        UniqueConstraint("change_id", name="change_id"),
        ForeignKeyConstraint(
            ["direct_transaction_id"],
            ["transactions.transaction_id"],
            name="discount_claims_ibfk_1",
        ),
        ForeignKeyConstraint(
            ["offer_id"], ["discount_offers.discount_id"], name="discount_claims_ibfk_2"
        ),
        ForeignKeyConstraint(
            ["change_id"], ["point_changes.change_id"], name="discount_claims_ibfk_3"
        ),
    )

    redemption_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    offer_id = mapped_column(BIGINT(unsigned=True))
    direct_transaction_id = mapped_column(BIGINT(unsigned=True))
    change_id = mapped_column(BIGINT(unsigned=True))

    direct_transaction = relationship(
        "Transaction", foreign_keys=[direct_transaction_id]
    )
    offer = relationship("DiscountOffer", foreign_keys=[offer_id])
    change = relationship("PointChange", foreign_keys=[change_id])


class DiscountOffer(Base):
    __tablename__ = "discount_offers"
    __table_args__ = (
        ForeignKeyConstraint(
            ["membership_tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="discounts_ref_1",
        ),
    )

    discount_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    membership_tier_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    discount_name = mapped_column(VARCHAR(150), nullable=False)
    discount_percentage = mapped_column(DECIMAL(5, 2), nullable=False)
    points_required = mapped_column(BIGINT(unsigned=True), nullable=False)
    available_from = mapped_column(DATE(), nullable=False)
    available_to = mapped_column(DATE(), nullable=False)

    membership_tier = relationship("MembershipTier", foreign_keys=[membership_tier_id])


class FormSubmission(Base):
    __tablename__ = "form_submissions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["quote_code"],
            ["checkout_quotes.quote_code"],
            name="form_submissions_ibfk_1",
        ),
    )

    submission_code = mapped_column(VARCHAR(191), primary_key=True)
    request_hash = mapped_column(CHAR(64), nullable=False)
    redirect_url = mapped_column(TEXT())
    quote_code = mapped_column(VARCHAR(100))

    quote = relationship("CheckoutQuote", foreign_keys=[quote_code])


class LoyaltySchemaVersion(Base):
    __tablename__ = "loyalty_schema_version"

    version_no = mapped_column(INTEGER(), primary_key=True, autoincrement=False)


class MemberAccess(Base):
    __tablename__ = "member_access"
    __table_args__ = (
        ForeignKeyConstraint(
            ["member_code"], ["members.member_code"], name="member_access_ibfk_1"
        ),
    )

    access_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    occurred_at = mapped_column(DATETIME())
    viewer_name = mapped_column(VARCHAR(191))
    member_code = mapped_column(VARCHAR(191))
    page = mapped_column(VARCHAR(100))

    member = relationship("Member", foreign_keys=[member_code])


class Member(Base):
    __tablename__ = "members"
    __table_args__ = (
        UniqueConstraint("card_token", name="card_token"),
        UniqueConstraint("member_code", name="member_code"),
        UniqueConstraint("member_email", name="member_email"),
        ForeignKeyConstraint(
            ["merged_into"], ["members.member_code"], name="members_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["imported_tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="members_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["accepted_terms"], ["program_rules.version_code"], name="members_ibfk_3"
        ),
        ForeignKeyConstraint(
            ["admin_id"], ["administrators.admin_id"], name="members_ref_1"
        ),
        ForeignKeyConstraint(
            ["membership_tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="members_ref_2",
        ),
    )

    member_code = mapped_column(VARCHAR(191))
    registration_channel = mapped_column(VARCHAR(40))
    accepted_terms = mapped_column(VARCHAR(100))
    merged_into = mapped_column(VARCHAR(191))
    merge_sequence = mapped_column(INTEGER())
    recovery_code = mapped_column(VARCHAR(32))
    recovery_expires_at = mapped_column(DATETIME(fsp=6))
    closed_on = mapped_column(DATE())
    review_due = mapped_column(DATE())
    points_debt = mapped_column(BIGINT(unsigned=True), server_default=text("0"))
    imported_tier_id = mapped_column(BIGINT(unsigned=True))
    requires_review = mapped_column(TINYINT(1))
    verified = mapped_column(TINYINT(1))
    welcome_used = mapped_column(TINYINT(1))
    card_token = mapped_column(VARCHAR(191))
    token_expires_at = mapped_column(DATETIME(fsp=6))
    member_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    admin_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    membership_tier_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    member_first_name = mapped_column(VARCHAR(100), nullable=False)
    member_last_name = mapped_column(VARCHAR(100), nullable=False)
    date_of_birth = mapped_column(DATE())
    member_email = mapped_column(VARCHAR(254), nullable=False)
    member_phone = mapped_column(VARCHAR(40))
    member_address = mapped_column(VARCHAR(255))
    join_date = mapped_column(DATE(), nullable=False)
    member_status = mapped_column(VARCHAR(40), nullable=False)

    merged_member = relationship(
        "Member", foreign_keys=[merged_into], remote_side=[member_code]
    )
    imported_tier = relationship("MembershipTier", foreign_keys=[imported_tier_id])
    terms_rule = relationship("ProgramRule", foreign_keys=[accepted_terms])
    admin = relationship("Administrator", foreign_keys=[admin_id])
    membership_tier = relationship("MembershipTier", foreign_keys=[membership_tier_id])


class MembershipCard(Base):
    __tablename__ = "membership_cards"
    __table_args__ = (
        ForeignKeyConstraint(
            ["member_id"], ["members.member_id"], name="membership_cards_ref_1"
        ),
    )

    card_number = mapped_column(VARCHAR(64), primary_key=True)
    member_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    issue_date = mapped_column(DATE(), nullable=False)
    expiration_date = mapped_column(DATE())

    member = relationship("Member", foreign_keys=[member_id])


class MembershipHistory(Base):
    __tablename__ = "membership_history"
    __table_args__ = (
        ForeignKeyConstraint(
            ["member_id"], ["members.member_id"], name="membership_history_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["rule_version"],
            ["program_rules.version_code"],
            name="membership_history_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["previous_tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="membership_history_ibfk_3",
        ),
        ForeignKeyConstraint(
            ["new_tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="membership_history_ibfk_4",
        ),
    )

    member_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    sequence_no = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    changed_on = mapped_column(DATE(), nullable=False)
    previous_tier_id = mapped_column(BIGINT(unsigned=True))
    new_tier_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    reason = mapped_column(TEXT())
    rule_version = mapped_column(VARCHAR(100), nullable=False)

    member = relationship("Member", foreign_keys=[member_id])
    program_rule = relationship("ProgramRule", foreign_keys=[rule_version])
    previous_tier = relationship("MembershipTier", foreign_keys=[previous_tier_id])
    new_tier = relationship("MembershipTier", foreign_keys=[new_tier_id])


class MembershipTier(Base):
    __tablename__ = "membership_tiers"
    __table_args__ = (
        UniqueConstraint("tier_name", name="tier_name"),
        UniqueConstraint("minimum_spend", name="uq_threshold"),
    )

    membership_tier_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    tier_name = mapped_column(VARCHAR(100), nullable=False)
    minimum_spend = mapped_column(BIGINT(unsigned=True))
    birthday_bonus = mapped_column(BIGINT(), nullable=False, server_default=text("0"))


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        UniqueConstraint(
            "member_code",
            "message_type",
            "subject_reference",
            "channel",
            name="member_code",
        ),
        ForeignKeyConstraint(
            ["member_code"], ["members.member_code"], name="messages_ibfk_1"
        ),
    )

    message_code = mapped_column(VARCHAR(100), primary_key=True)
    created_at = mapped_column(DATETIME())
    member_code = mapped_column(VARCHAR(191), nullable=False)
    message_type = mapped_column(VARCHAR(100))
    subject_reference = mapped_column(VARCHAR(191))
    channel = mapped_column(VARCHAR(100))
    body = mapped_column(TEXT())
    delivery_status = mapped_column(VARCHAR(100))
    last_attempt = mapped_column(DATETIME())
    attempts = mapped_column(INTEGER())
    promotional = mapped_column(TINYINT(1))

    member = relationship("Member", foreign_keys=[member_code])


class OfferChannel(Base):
    __tablename__ = "offer_channels"
    __table_args__ = (
        ForeignKeyConstraint(
            ["offer_code", "revision"],
            ["price_offers.offer_code", "price_offers.revision"],
            name="offer_channels_ibfk_1",
            ondelete="CASCADE",
        ),
    )

    offer_code = mapped_column(VARCHAR(100), primary_key=True)
    revision = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    sequence_no = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    channel_type = mapped_column(VARCHAR(100), nullable=False)

    offer = relationship("PriceOffer", foreign_keys=[offer_code, revision])


class OfferTarget(Base):
    __tablename__ = "offer_targets"
    __table_args__ = (
        ForeignKeyConstraint(
            ["product_id"], ["products.product_id"], name="offer_targets_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["category_id"],
            ["product_categories.category_id"],
            name="offer_targets_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["offer_code", "revision"],
            ["price_offers.offer_code", "price_offers.revision"],
            name="offer_targets_ibfk_3",
            ondelete="CASCADE",
        ),
    )

    offer_code = mapped_column(VARCHAR(100), primary_key=True)
    revision = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    sequence_no = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    product_id = mapped_column(BIGINT(unsigned=True))
    category_id = mapped_column(BIGINT(unsigned=True))

    product = relationship("Product", foreign_keys=[product_id])
    category = relationship("ProductCategory", foreign_keys=[category_id])
    offer = relationship("PriceOffer", foreign_keys=[offer_code, revision])


class OpeningPurchase(Base):
    __tablename__ = "opening_purchases"
    __table_args__ = (
        UniqueConstraint("member_id", "sequence_no", name="member_id"),
        ForeignKeyConstraint(
            ["member_id"], ["members.member_id"], name="opening_purchases_ibfk_1"
        ),
    )

    member_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    receipt_reference = mapped_column(VARCHAR(191), primary_key=True)
    delivered_on = mapped_column(DATE(), nullable=False)
    eligible_rsd = mapped_column(BIGINT(unsigned=True), nullable=False)
    sequence_no = mapped_column(INTEGER(), nullable=False)

    member = relationship("Member", foreign_keys=[member_id])


class OrderNote(Base):
    __tablename__ = "order_notes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["transaction_id"],
            ["transactions.transaction_id"],
            name="order_notes_ibfk_1",
        ),
    )

    transaction_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    sequence_no = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    reason = mapped_column(TEXT(), nullable=False)

    transaction = relationship("Transaction", foreign_keys=[transaction_id])


class OrderRevision(Base):
    __tablename__ = "order_revisions"
    __table_args__ = (
        UniqueConstraint("transaction_id", "revision", name="transaction_id"),
        ForeignKeyConstraint(
            ["transaction_id"],
            ["transactions.transaction_id"],
            name="order_revisions_ibfk_1",
        ),
    )

    revision_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    transaction_id = mapped_column(BIGINT(unsigned=True))
    revision = mapped_column(INTEGER())
    revised_at = mapped_column(DATETIME())
    total_rsd = mapped_column(BIGINT())

    transaction = relationship("Transaction", foreign_keys=[transaction_id])


class PointAllocation(Base):
    __tablename__ = "point_allocations"
    __table_args__ = (
        UniqueConstraint("change_id", "sequence_no", name="change_id"),
        UniqueConstraint("covered_grant", "sequence_no", name="covered_grant"),
        UniqueConstraint(
            "transaction_item_id", "sequence_no", name="transaction_item_id"
        ),
        ForeignKeyConstraint(
            ["grant_code"], ["point_grants.grant_code"], name="point_allocations_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["covered_grant"],
            ["point_grants.grant_code"],
            name="point_allocations_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["change_id"], ["point_changes.change_id"], name="point_allocations_ibfk_3"
        ),
        ForeignKeyConstraint(
            ["transaction_item_id"],
            ["transaction_items.transaction_item_id"],
            name="point_allocations_ibfk_4",
        ),
    )

    allocation_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    grant_code = mapped_column(VARCHAR(191), nullable=False)
    change_id = mapped_column(BIGINT(unsigned=True))
    transaction_item_id = mapped_column(BIGINT(unsigned=True))
    covered_grant = mapped_column(VARCHAR(191))
    sequence_no = mapped_column(INTEGER(), nullable=False)
    quantity = mapped_column(BIGINT(unsigned=True), nullable=False)
    expired = mapped_column(TINYINT(1))
    protected = mapped_column(TINYINT(1))

    grant = relationship("PointGrant", foreign_keys=[grant_code])
    covered_point_grant = relationship("PointGrant", foreign_keys=[covered_grant])
    change = relationship("PointChange", foreign_keys=[change_id])
    transaction_item = relationship(
        "TransactionItem", foreign_keys=[transaction_item_id]
    )


class PointChange(Base):
    __tablename__ = "point_changes"
    __table_args__ = (
        UniqueConstraint("grant_code", name="grant_code"),
        UniqueConstraint("event_ref", name="uq_points_ledger_event_ref"),
        ForeignKeyConstraint(
            ["grant_code"], ["point_grants.grant_code"], name="point_changes_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["request_code"],
            ["service_requests.request_code"],
            name="point_changes_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["item_ref"], ["transaction_items.unit_ref"], name="point_changes_ibfk_3"
        ),
        ForeignKeyConstraint(
            ["tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="point_changes_ibfk_4",
        ),
        ForeignKeyConstraint(
            ["rule_version"],
            ["program_rules.version_code"],
            name="point_changes_ibfk_5",
        ),
        ForeignKeyConstraint(
            ["direct_member_id"], ["members.member_id"], name="points_ledger_ref_1"
        ),
        ForeignKeyConstraint(
            ["transaction_id"],
            ["transactions.transaction_id"],
            name="points_ledger_ref_2",
        ),
        ForeignKeyConstraint(
            ["rule_id"], ["calculation_rules.rule_id"], name="points_ledger_ref_3"
        ),
    )

    actor_label = mapped_column(VARCHAR(191))
    processed_at = mapped_column(DATETIME())
    channel_label = mapped_column(VARCHAR(50))
    grant_code = mapped_column(VARCHAR(191))
    item_ref = mapped_column(VARCHAR(100))
    external_reference = mapped_column(TEXT())
    request_code = mapped_column(VARCHAR(100))
    reason = mapped_column(TEXT())
    tier_id = mapped_column(BIGINT(unsigned=True))
    rule_version = mapped_column(VARCHAR(100))
    reserved_points = mapped_column(BIGINT())
    change_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    direct_member_id = mapped_column(BIGINT(unsigned=True))
    transaction_id = mapped_column(BIGINT(unsigned=True))
    rule_id = mapped_column(BIGINT(unsigned=True))
    change_type = mapped_column(VARCHAR(40), nullable=False)
    points_amount = mapped_column(BIGINT(), nullable=False)
    change_date = mapped_column(DATETIME(), nullable=False)
    event_ref = mapped_column(VARCHAR(80))

    grant = relationship("PointGrant", foreign_keys=[grant_code])
    request = relationship("ServiceRequest", foreign_keys=[request_code])
    item = relationship("TransactionItem", foreign_keys=[item_ref])
    tier = relationship("MembershipTier", foreign_keys=[tier_id])
    program_rule = relationship("ProgramRule", foreign_keys=[rule_version])
    direct_member = relationship("Member", foreign_keys=[direct_member_id])
    transaction = relationship("Transaction", foreign_keys=[transaction_id])
    rule = relationship("CalculationRule", foreign_keys=[rule_id])


class PointGrant(Base):
    __tablename__ = "point_grants"
    __table_args__ = (
        UniqueConstraint("member_id", "sequence_no", name="member_id"),
        ForeignKeyConstraint(
            ["member_id"], ["members.member_id"], name="point_grants_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["unit_ref"], ["transaction_items.unit_ref"], name="point_grants_ibfk_2"
        ),
        ForeignKeyConstraint(
            ["order_ref"], ["transactions.order_ref"], name="point_grants_ibfk_3"
        ),
        ForeignKeyConstraint(
            ["request_code"],
            ["service_requests.request_code"],
            name="point_grants_ibfk_4",
        ),
    )

    grant_code = mapped_column(VARCHAR(191), primary_key=True)
    member_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    sequence_no = mapped_column(INTEGER(), nullable=False)
    source = mapped_column(VARCHAR(100), nullable=False)
    external_reference = mapped_column(TEXT())
    unit_ref = mapped_column(VARCHAR(100))
    order_ref = mapped_column(VARCHAR(80))
    request_code = mapped_column(VARCHAR(100))
    expires_on = mapped_column(DATE())
    issued_at = mapped_column(DATETIME(), nullable=False)
    issued_points = mapped_column(BIGINT(unsigned=True))
    available_points = mapped_column(BIGINT(unsigned=True))
    held_points = mapped_column(BIGINT(unsigned=True))
    expired_points = mapped_column(BIGINT(unsigned=True))
    uncovered_points = mapped_column(BIGINT(unsigned=True))
    revoked = mapped_column(TINYINT(1))

    member = relationship("Member", foreign_keys=[member_id])
    item = relationship("TransactionItem", foreign_keys=[unit_ref])
    order = relationship("Transaction", foreign_keys=[order_ref])
    request = relationship("ServiceRequest", foreign_keys=[request_code])


class PriceOffer(Base):
    __tablename__ = "price_offers"
    __table_args__ = (
        UniqueConstraint("archive_position", name="archive_position"),
        ForeignKeyConstraint(
            ["admin_id"], ["administrators.admin_id"], name="price_offers_ibfk_1"
        ),
    )

    display_order = mapped_column(INTEGER())
    offer_code = mapped_column(VARCHAR(100), primary_key=True)
    revision = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    archive_position = mapped_column(INTEGER())
    name = mapped_column(TEXT())
    status = mapped_column(VARCHAR(100))
    scope = mapped_column(VARCHAR(100))
    discount_type = mapped_column(VARCHAR(100))
    starts_on = mapped_column(DATE())
    ends_on = mapped_column(DATE())
    author = mapped_column(VARCHAR(191))
    admin_id = mapped_column(BIGINT(unsigned=True))
    discount_value = mapped_column(DECIMAL(24, 12))

    admin = relationship("Administrator", foreign_keys=[admin_id])


class ProductCategory(Base):
    __tablename__ = "product_categories"
    __table_args__ = (UniqueConstraint("category_name", name="category_name"),)

    category_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    category_name = mapped_column(VARCHAR(150), nullable=False)
    description = mapped_column(TEXT())
    icon = mapped_column(VARCHAR(30), nullable=False, server_default=text("'box'"))
    status = mapped_column(VARCHAR(30), nullable=False, server_default=text("'Active'"))


class ProductInventory(Base):
    __tablename__ = "product_inventory"
    __table_args__ = (
        UniqueConstraint("product_id", "sales_channel_id", name="product_id"),
        ForeignKeyConstraint(
            ["product_id"], ["products.product_id"], name="product_inventory_ref_1"
        ),
        ForeignKeyConstraint(
            ["sales_channel_id"],
            ["sales_channels.sales_channel_id"],
            name="product_inventory_ref_2",
        ),
    )

    inventory_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    product_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    sales_channel_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    quantity = mapped_column(
        INTEGER(unsigned=True), nullable=False, server_default=text("0")
    )

    product = relationship("Product", foreign_keys=[product_id])
    sales_channel = relationship("SalesChannel", foreign_keys=[sales_channel_id])


class ProductVariant(Base):
    __tablename__ = "product_variants"
    __table_args__ = (
        UniqueConstraint("sku", name="sku"),
        UniqueConstraint("product_id", "is_default", name="uq_default"),
        ForeignKeyConstraint(
            ["product_id"], ["products.product_id"], name="product_variants_ref_1"
        ),
    )

    variant_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    product_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    sku = mapped_column(VARCHAR(100), nullable=False)
    variant_name = mapped_column(VARCHAR(200), nullable=False)
    price = mapped_column(DECIMAL(15, 2), nullable=False)
    status = mapped_column(VARCHAR(30), nullable=False)
    is_default = mapped_column(TINYINT(unsigned=True))

    product = relationship("Product", foreign_keys=[product_id])


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("sku", name="sku"),
        ForeignKeyConstraint(
            ["category_id"], ["product_categories.category_id"], name="products_ref_1"
        ),
        ForeignKeyConstraint(["brand_id"], ["brands.brand_id"], name="products_ref_2"),
    )

    launch_date = mapped_column(DATE())
    launch_channel = mapped_column(VARCHAR(40))
    sale_percent = mapped_column(INTEGER())
    early_access_hours = mapped_column(INTEGER())
    early_access_limit = mapped_column(INTEGER())
    early_access_allowed = mapped_column(TINYINT(1))
    product_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    category_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    brand_id = mapped_column(BIGINT(unsigned=True))
    product_name = mapped_column(VARCHAR(200), nullable=False)
    sku = mapped_column(VARCHAR(100), nullable=False)
    price = mapped_column(DECIMAL(15, 2), nullable=False)
    status = mapped_column(VARCHAR(30), nullable=False)
    online_price = mapped_column(DECIMAL(15, 2))
    eligible = mapped_column(TINYINT(1), nullable=False, server_default=text("1"))

    category = relationship("ProductCategory", foreign_keys=[category_id])
    brand = relationship("Brand", foreign_keys=[brand_id])


class ProgramRule(Base):
    __tablename__ = "program_rules"
    __table_args__ = (UniqueConstraint("revision_no", name="revision_no"),)

    version_code = mapped_column(VARCHAR(100), primary_key=True)
    shipping_threshold = mapped_column(BIGINT(unsigned=True), nullable=False)
    spend_months = mapped_column(INTEGER(unsigned=True), nullable=False)
    include_warranty = mapped_column(TINYINT(1), nullable=False)
    point_value_rsd = mapped_column(INTEGER(unsigned=True), nullable=False)
    superseded_at = mapped_column(DATETIME())
    revision_no = mapped_column(INTEGER())


class ProgramSettings(Base):
    __tablename__ = "program_settings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["active_version"],
            ["program_rules.version_code"],
            name="program_settings_ibfk_1",
        ),
    )

    id = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    business_day = mapped_column(DATE())
    active_version = mapped_column(VARCHAR(100), nullable=False)
    program_budget = mapped_column(BIGINT())
    rewards_budget = mapped_column(BIGINT())
    spent_rsd = mapped_column(BIGINT())
    signing_secret = mapped_column(VARCHAR(255))
    business_name = mapped_column(VARCHAR(150))
    business_type = mapped_column(VARCHAR(150))
    country = mapped_column(VARCHAR(150))
    branch_city = mapped_column(VARCHAR(150))

    current_rule = relationship("ProgramRule", foreign_keys=[active_version])


class QuoteItem(Base):
    __tablename__ = "quote_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["campaign_code", "campaign_revision"],
            ["campaigns.campaign_code", "campaigns.revision"],
            name="quote_items_ibfk_1",
        ),
        ForeignKeyConstraint(
            ["offer_code", "offer_revision"],
            ["price_offers.offer_code", "price_offers.revision"],
            name="quote_items_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["quote_code"],
            ["checkout_quotes.quote_code"],
            name="quote_items_ibfk_3",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(["sku"], ["products.sku"], name="quote_items_ibfk_4"),
    )

    quote_code = mapped_column(VARCHAR(100), primary_key=True)
    line_no = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    sku = mapped_column(VARCHAR(100), nullable=False)
    item_name = mapped_column(VARCHAR(255))
    launch_date = mapped_column(DATE())
    promotion_label = mapped_column(VARCHAR(191))
    promotion_version = mapped_column(VARCHAR(100))
    campaign_code = mapped_column(VARCHAR(100))
    campaign_revision = mapped_column(INTEGER())
    offer_code = mapped_column(VARCHAR(100))
    offer_revision = mapped_column(INTEGER())
    discount_rsd = mapped_column(BIGINT())
    points_earned = mapped_column(BIGINT())
    student_points = mapped_column(BIGINT())
    gift_rsd = mapped_column(BIGINT())
    point_limit = mapped_column(BIGINT())
    points_used = mapped_column(BIGINT())
    list_price_rsd = mapped_column(BIGINT())
    earns_points = mapped_column(TINYINT(1))
    counts_for_shipping = mapped_column(TINYINT(1))
    reward_revision = mapped_column(INTEGER())
    reward_cost = mapped_column(BIGINT())
    packing_cost = mapped_column(BIGINT())
    delivery_cost = mapped_column(BIGINT())

    campaign = relationship("Campaign", foreign_keys=[campaign_code, campaign_revision])
    offer = relationship("PriceOffer", foreign_keys=[offer_code, offer_revision])
    quote = relationship("CheckoutQuote", foreign_keys=[quote_code])
    product = relationship("Product", foreign_keys=[sku])


class QuoteNote(Base):
    __tablename__ = "quote_notes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["quote_code"],
            ["checkout_quotes.quote_code"],
            name="quote_notes_ibfk_1",
            ondelete="CASCADE",
        ),
    )

    quote_code = mapped_column(VARCHAR(100), primary_key=True)
    sequence_no = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    reason = mapped_column(TEXT(), nullable=False)

    quote = relationship("CheckoutQuote", foreign_keys=[quote_code])


class Refund(Base):
    __tablename__ = "refunds"
    __table_args__ = (
        UniqueConstraint("return_ref", name="uq_refund_return_ref"),
        UniqueConstraint("unit_ref", name="uq_refunds_unit_ref"),
        ForeignKeyConstraint(
            ["unit_ref"], ["transaction_items.unit_ref"], name="refunds_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["direct_transaction_id"],
            ["transactions.transaction_id"],
            name="refunds_ibfk_2",
        ),
    )

    refund_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    direct_transaction_id = mapped_column(BIGINT(unsigned=True))
    refund_date = mapped_column(DATETIME(), nullable=False)
    refund_amount = mapped_column(DECIMAL(15, 2), nullable=False)
    unit_ref = mapped_column(VARCHAR(100))
    reason = mapped_column(TEXT())
    return_ref = mapped_column(VARCHAR(100))
    gift_amount = mapped_column(BIGINT())
    within_window = mapped_column(TINYINT(1))
    program_position = mapped_column(INTEGER(unsigned=True))

    item = relationship("TransactionItem", foreign_keys=[unit_ref])
    direct_transaction = relationship(
        "Transaction", foreign_keys=[direct_transaction_id]
    )


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        ForeignKeyConstraint(
            ["admin_id"], ["administrators.admin_id"], name="reports_ref_1"
        ),
    )

    report_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    admin_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    report_type = mapped_column(VARCHAR(100), nullable=False)
    period_from = mapped_column(DATE(), nullable=False)
    period_to = mapped_column(DATE(), nullable=False)
    report_created_date = mapped_column(
        DATETIME(), nullable=False, server_default=text("current_timestamp()")
    )

    admin = relationship("Administrator", foreign_keys=[admin_id])


class ReviewNote(Base):
    __tablename__ = "review_notes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["review_code"],
            ["reviews.review_code"],
            name="review_notes_ibfk_1",
            ondelete="CASCADE",
        ),
    )

    review_code = mapped_column(VARCHAR(100), primary_key=True)
    sequence_no = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    note = mapped_column(TEXT(), nullable=False)

    review = relationship("Review", foreign_keys=[review_code])


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        ForeignKeyConstraint(
            ["member_code"], ["members.member_code"], name="reviews_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["unit_ref"], ["transaction_items.unit_ref"], name="reviews_ibfk_2"
        ),
        ForeignKeyConstraint(
            ["rule_version"], ["program_rules.version_code"], name="reviews_ibfk_3"
        ),
    )

    review_code = mapped_column(VARCHAR(100), primary_key=True)
    member_code = mapped_column(VARCHAR(191), nullable=False)
    unit_ref = mapped_column(VARCHAR(100), nullable=False)
    body = mapped_column(TEXT())
    accepted_at = mapped_column(DATETIME())
    rule_version = mapped_column(VARCHAR(100))
    submitted_on = mapped_column(DATE())
    status = mapped_column(VARCHAR(100))
    rating = mapped_column(INTEGER())
    rewarded = mapped_column(TINYINT(1))
    awarded_on = mapped_column(DATE())
    edit_exception = mapped_column(TINYINT(1))
    reversed = mapped_column(TINYINT(1))

    member = relationship("Member", foreign_keys=[member_code])
    item = relationship("TransactionItem", foreign_keys=[unit_ref])
    program_rule = relationship("ProgramRule", foreign_keys=[rule_version])


class RevisionItem(Base):
    __tablename__ = "revision_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["revision_id"],
            ["order_revisions.revision_id"],
            name="revision_items_ibfk_1",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["unit_ref"], ["transaction_items.unit_ref"], name="revision_items_ibfk_2"
        ),
    )

    revision_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    unit_ref = mapped_column(VARCHAR(100), primary_key=True)
    state = mapped_column(VARCHAR(100))
    earned_points = mapped_column(BIGINT())
    used_points = mapped_column(BIGINT())

    revision = relationship("OrderRevision", foreign_keys=[revision_id])
    item = relationship("TransactionItem", foreign_keys=[unit_ref])


class RewardClaim(Base):
    __tablename__ = "reward_claims"
    __table_args__ = (
        UniqueConstraint("change_id", name="change_id"),
        ForeignKeyConstraint(
            ["reward_id"], ["rewards.reward_id"], name="reward_claims_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["direct_member_id"], ["members.member_id"], name="reward_claims_ibfk_2"
        ),
        ForeignKeyConstraint(
            ["direct_channel_id"],
            ["sales_channels.sales_channel_id"],
            name="reward_claims_ibfk_3",
        ),
        ForeignKeyConstraint(
            ["change_id"], ["point_changes.change_id"], name="reward_claims_ibfk_4"
        ),
    )

    redemption_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    reward_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    direct_redemption_date = mapped_column(DATETIME())
    direct_member_id = mapped_column(BIGINT(unsigned=True))
    direct_channel_id = mapped_column(BIGINT(unsigned=True))
    change_id = mapped_column(BIGINT(unsigned=True))

    reward = relationship("Reward", foreign_keys=[reward_id])
    direct_member = relationship("Member", foreign_keys=[direct_member_id])
    direct_channel = relationship("SalesChannel", foreign_keys=[direct_channel_id])
    change = relationship("PointChange", foreign_keys=[change_id])


class RewardHistory(Base):
    __tablename__ = "reward_history"
    __table_args__ = (
        UniqueConstraint("archive_position", name="archive_position"),
        ForeignKeyConstraint(["sku"], ["products.sku"], name="reward_history_ibfk_1"),
        ForeignKeyConstraint(
            ["tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="reward_history_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["matching_sku"], ["products.sku"], name="reward_history_ibfk_3"
        ),
        ForeignKeyConstraint(
            ["matching_category_id"],
            ["product_categories.category_id"],
            name="reward_history_ibfk_4",
        ),
    )

    sku = mapped_column(VARCHAR(100), primary_key=True)
    revision = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    archive_position = mapped_column(INTEGER(), nullable=False)
    reward_name = mapped_column(TEXT())
    points_required = mapped_column(BIGINT())
    tier_id = mapped_column(BIGINT(unsigned=True))
    member_limit = mapped_column(INTEGER())
    procurement_cost = mapped_column(BIGINT())
    packing_cost = mapped_column(BIGINT())
    joint_shipping_cost = mapped_column(BIGINT())
    pickup_cost = mapped_column(BIGINT())
    description = mapped_column(TEXT())
    matching_category_id = mapped_column(BIGINT(unsigned=True))
    matching_sku = mapped_column(VARCHAR(100))
    starts_on = mapped_column(DATE())
    ends_on = mapped_column(DATE())
    active = mapped_column(TINYINT(1))
    channel_scope = mapped_column(VARCHAR(100))

    product = relationship("Product", foreign_keys=[sku])
    tier = relationship("MembershipTier", foreign_keys=[tier_id])
    matching_product = relationship("Product", foreign_keys=[matching_sku])
    matching_category = relationship(
        "ProductCategory", foreign_keys=[matching_category_id]
    )


class Reward(Base):
    __tablename__ = "rewards"
    __table_args__ = (
        UniqueConstraint("sku", name="uq_rewards_sku"),
        ForeignKeyConstraint(["sku"], ["products.sku"], name="rewards_ibfk_1"),
        ForeignKeyConstraint(["matching_sku"], ["products.sku"], name="rewards_ibfk_2"),
        ForeignKeyConstraint(
            ["matching_category_id"],
            ["product_categories.category_id"],
            name="rewards_ibfk_3",
        ),
        ForeignKeyConstraint(
            ["membership_tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="rewards_ref_1",
        ),
    )

    channel_scope = mapped_column(VARCHAR(40))
    description = mapped_column(TEXT())
    matching_category_id = mapped_column(BIGINT(unsigned=True))
    matching_sku = mapped_column(VARCHAR(100))
    procurement_cost = mapped_column(BIGINT())
    member_limit = mapped_column(INTEGER())
    offer_version = mapped_column(INTEGER())
    packing_cost = mapped_column(BIGINT())
    pickup_cost = mapped_column(BIGINT())
    joint_shipping_cost = mapped_column(BIGINT())
    active = mapped_column(TINYINT(1))
    reward_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    membership_tier_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    reward_name = mapped_column(VARCHAR(150), nullable=False)
    points_required = mapped_column(BIGINT(unsigned=True), nullable=False)
    valid_from = mapped_column(DATE(), nullable=False)
    valid_to = mapped_column(DATE(), nullable=False)
    sku = mapped_column(VARCHAR(100))

    product = relationship("Product", foreign_keys=[sku])
    matching_product = relationship("Product", foreign_keys=[matching_sku])
    matching_category = relationship(
        "ProductCategory", foreign_keys=[matching_category_id]
    )
    membership_tier = relationship("MembershipTier", foreign_keys=[membership_tier_id])


class RuleProposal(Base):
    __tablename__ = "rule_proposals"
    __table_args__ = (
        ForeignKeyConstraint(
            ["admin_id"], ["administrators.admin_id"], name="rule_proposals_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="rule_proposals_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["rule_version"],
            ["program_rules.version_code"],
            name="rule_proposals_ibfk_3",
        ),
    )

    proposal_code = mapped_column(VARCHAR(100), primary_key=True)
    author = mapped_column(VARCHAR(191))
    admin_id = mapped_column(BIGINT(unsigned=True))
    rule_version = mapped_column(VARCHAR(100))
    assumptions = mapped_column(TEXT())
    status = mapped_column(VARCHAR(100))
    approver = mapped_column(VARCHAR(191))
    approved_at = mapped_column(DATETIME())
    decision = mapped_column(TEXT())
    rate_bps = mapped_column(INTEGER())
    tier_id = mapped_column(BIGINT(unsigned=True))
    spend_threshold = mapped_column(BIGINT(unsigned=True))
    birthday_points = mapped_column(BIGINT())
    extra_cost = mapped_column(BIGINT())
    shipping_threshold = mapped_column(BIGINT())
    include_warranty = mapped_column(TINYINT(1))
    remaining_budget = mapped_column(BIGINT())
    simulated_on = mapped_column(DATE())
    volume_rsd = mapped_column(BIGINT())
    redemption_percent = mapped_column(INTEGER())
    margin_rsd = mapped_column(BIGINT())

    admin = relationship("Administrator", foreign_keys=[admin_id])
    tier = relationship("MembershipTier", foreign_keys=[tier_id])
    program_rule = relationship("ProgramRule", foreign_keys=[rule_version])


class SalesChannel(Base):
    __tablename__ = "sales_channels"

    sales_channel_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    channel_name = mapped_column(VARCHAR(150), nullable=False)
    channel_type = mapped_column(VARCHAR(80), nullable=False)
    sales_channel_address = mapped_column(VARCHAR(255))


class ServiceRequest(Base):
    __tablename__ = "service_requests"
    __table_args__ = (
        ForeignKeyConstraint(
            ["member_code"], ["members.member_code"], name="service_requests_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["target_member"], ["members.member_code"], name="service_requests_ibfk_2"
        ),
        ForeignKeyConstraint(
            ["restored_to"], ["members.member_code"], name="service_requests_ibfk_3"
        ),
    )

    request_code = mapped_column(VARCHAR(100), primary_key=True)
    request_type = mapped_column(VARCHAR(100), nullable=False)
    member_code = mapped_column(VARCHAR(191), nullable=False)
    reason = mapped_column(TEXT())
    evidence = mapped_column(TEXT())
    actor = mapped_column(VARCHAR(191))
    submitted_by = mapped_column(VARCHAR(191))
    opened_at = mapped_column(DATETIME(), nullable=False)
    status = mapped_column(VARCHAR(100))
    target_member = mapped_column(VARCHAR(191))
    corrected_birth_date = mapped_column(DATE())
    other_target = mapped_column(TEXT())
    review_deadline = mapped_column(DATE())
    posted_at = mapped_column(DATETIME())
    decided_at = mapped_column(DATETIME())
    reviewer = mapped_column(VARCHAR(191))
    decision_reason = mapped_column(TEXT())
    points_delta = mapped_column(BIGINT())
    identity_verified = mapped_column(TINYINT(1))
    retained_debt = mapped_column(BIGINT())
    previous_welcome = mapped_column(TINYINT(1))
    restored_to = mapped_column(VARCHAR(191))

    member = relationship("Member", foreign_keys=[member_code])
    destination_member = relationship("Member", foreign_keys=[target_member])
    restored_member = relationship("Member", foreign_keys=[restored_to])


class Staff(Base):
    __tablename__ = "staff"
    __table_args__ = (
        UniqueConstraint("email", name="email"),
        UniqueConstraint("username", name="uq_staff_username"),
        ForeignKeyConstraint(["role_id"], ["staff_roles.role_id"], name="staff_ref_1"),
        ForeignKeyConstraint(
            ["sales_channel_id"],
            ["sales_channels.sales_channel_id"],
            name="staff_ref_2",
        ),
    )

    staff_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    role_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    sales_channel_id = mapped_column(BIGINT(unsigned=True))
    first_name = mapped_column(VARCHAR(100), nullable=False)
    last_name = mapped_column(VARCHAR(100), nullable=False)
    email = mapped_column(VARCHAR(254), nullable=False)
    status = mapped_column(VARCHAR(30), nullable=False)
    phone = mapped_column(VARCHAR(40), nullable=False, server_default=text("''"))
    username = mapped_column(VARCHAR(150))
    password_hash = mapped_column(VARCHAR(255))

    role = relationship("StaffRole", foreign_keys=[role_id])
    sales_channel = relationship("SalesChannel", foreign_keys=[sales_channel_id])


class StaffRole(Base):
    __tablename__ = "staff_roles"
    __table_args__ = (UniqueConstraint("role_name", name="role_name"),)

    role_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    role_name = mapped_column(VARCHAR(100), nullable=False)


class StaffShift(Base):
    __tablename__ = "staff_shifts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["staff_id"], ["staff.staff_id"], name="staff_shifts_ref_1"
        ),
    )

    shift_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    staff_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    starts_at = mapped_column(DATETIME(), nullable=False)
    ends_at = mapped_column(DATETIME(), nullable=False)

    staff = relationship("Staff", foreign_keys=[staff_id])


class StaffTask(Base):
    __tablename__ = "staff_tasks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["staff_id"], ["staff.staff_id"], name="fk_staff_tasks_staff"
        ),
    )

    task_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    staff_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    title = mapped_column(VARCHAR(150), nullable=False)
    description = mapped_column(TEXT(), nullable=False)
    status = mapped_column(VARCHAR(20), nullable=False, server_default=text("'Open'"))

    staff = relationship("Staff", foreign_keys=[staff_id])


class StockMovement(Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        ForeignKeyConstraint(
            ["store_id"],
            ["sales_channels.sales_channel_id"],
            name="stock_movements_ibfk_1",
        ),
        ForeignKeyConstraint(["sku"], ["products.sku"], name="stock_movements_ibfk_2"),
    )

    movement_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    sku = mapped_column(VARCHAR(100), nullable=False)
    store_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    reason = mapped_column(TEXT())
    note = mapped_column(TEXT())
    created_at = mapped_column(DATETIME())
    quantity_delta = mapped_column(INTEGER())

    store = relationship("SalesChannel", foreign_keys=[store_id])
    product = relationship("Product", foreign_keys=[sku])


class StudentVerification(Base):
    __tablename__ = "student_verifications"
    __table_args__ = (
        ForeignKeyConstraint(
            ["member_id"], ["members.member_id"], name="student_verifications_ibfk_1"
        ),
    )

    member_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    sequence_no = mapped_column(INTEGER(), primary_key=True, autoincrement=False)
    verified_at = mapped_column(DATETIME(), nullable=False)
    evidence = mapped_column(TEXT())
    verified_by = mapped_column(VARCHAR(191))

    member = relationship("Member", foreign_keys=[member_id])


class TierHistory(Base):
    __tablename__ = "tier_history"
    __table_args__ = (
        ForeignKeyConstraint(
            ["version_code"], ["program_rules.version_code"], name="tier_history_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="tier_history_ibfk_2",
        ),
    )

    version_code = mapped_column(VARCHAR(100), primary_key=True)
    tier_id = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=False
    )
    threshold_rsd = mapped_column(BIGINT(unsigned=True), nullable=False)
    rate_bps = mapped_column(INTEGER(), nullable=False)
    birthday_points = mapped_column(INTEGER(), nullable=False)

    version = relationship("ProgramRule", foreign_keys=[version_code])
    tier = relationship("MembershipTier", foreign_keys=[tier_id])


class TransactionItem(Base):
    __tablename__ = "transaction_items"
    __table_args__ = (
        UniqueConstraint("unit_ref", name="uq_transaction_items_unit_ref"),
        ForeignKeyConstraint(
            ["campaign_code", "campaign_revision"],
            ["campaigns.campaign_code", "campaigns.revision"],
            name="transaction_items_ibfk_1",
        ),
        ForeignKeyConstraint(
            ["offer_code", "offer_revision"],
            ["price_offers.offer_code", "price_offers.revision"],
            name="transaction_items_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["transaction_id"],
            ["transactions.transaction_id"],
            name="transaction_items_ref_1",
        ),
        ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.variant_id"],
            name="transaction_items_ref_3",
        ),
    )

    item_name = mapped_column(VARCHAR(255))
    launch_date = mapped_column(DATE())
    promotion_label = mapped_column(VARCHAR(191))
    promotion_version = mapped_column(VARCHAR(100))
    campaign_code = mapped_column(VARCHAR(100))
    campaign_revision = mapped_column(INTEGER())
    offer_code = mapped_column(VARCHAR(100))
    offer_revision = mapped_column(INTEGER())
    discount_rsd = mapped_column(BIGINT())
    points_earned = mapped_column(BIGINT())
    student_points = mapped_column(BIGINT())
    gift_rsd = mapped_column(BIGINT())
    point_limit = mapped_column(BIGINT())
    points_used = mapped_column(BIGINT())
    list_price_rsd = mapped_column(BIGINT())
    earns_points = mapped_column(TINYINT(1))
    counts_for_shipping = mapped_column(TINYINT(1))
    reward_revision = mapped_column(INTEGER())
    reward_cost = mapped_column(BIGINT())
    packing_cost = mapped_column(BIGINT())
    delivery_cost = mapped_column(BIGINT())
    legacy_unit_price = mapped_column(DECIMAL(15, 2))
    legacy_basis = mapped_column(BIGINT(unsigned=True))
    receipt_no = mapped_column(VARCHAR(191))
    shipped_at = mapped_column(DATETIME())
    points_activated = mapped_column(TINYINT(1))
    points_debited = mapped_column(TINYINT(1))
    sync_pending = mapped_column(TINYINT(1))
    reconnect = mapped_column(TINYINT(1))
    replacement_requested = mapped_column(TINYINT(1))
    recheck_position = mapped_column(INTEGER())
    sync_started_at = mapped_column(DATETIME(fsp=6))
    sync_checks = mapped_column(INTEGER())
    sync_escalated = mapped_column(TINYINT(1))
    synced_at = mapped_column(DATETIME())
    transaction_item_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    transaction_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    variant_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    quantity = mapped_column(INTEGER(unsigned=True), nullable=False)
    unit_ref = mapped_column(VARCHAR(100))
    unit_state = mapped_column(VARCHAR(30))
    delivered_at = mapped_column(DATETIME())

    campaign = relationship("Campaign", foreign_keys=[campaign_code, campaign_revision])
    offer = relationship("PriceOffer", foreign_keys=[offer_code, offer_revision])
    transaction = relationship("Transaction", foreign_keys=[transaction_id])
    variant = relationship("ProductVariant", foreign_keys=[variant_id])


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        UniqueConstraint("event_ref", name="uq_transactions_event_ref"),
        UniqueConstraint("order_ref", name="uq_transactions_order_ref"),
        ForeignKeyConstraint(
            ["replaced_unit"], ["transaction_items.unit_ref"], name="fk_replaced_unit"
        ),
        ForeignKeyConstraint(
            ["fulfillment_store"],
            ["sales_channels.sales_channel_id"],
            name="transactions_ibfk_1",
        ),
        ForeignKeyConstraint(
            ["sale_tier_id"],
            ["membership_tiers.membership_tier_id"],
            name="transactions_ibfk_2",
        ),
        ForeignKeyConstraint(
            ["rule_version"], ["program_rules.version_code"], name="transactions_ibfk_3"
        ),
        ForeignKeyConstraint(
            ["requested_reward"], ["rewards.sku"], name="transactions_ibfk_4"
        ),
        ForeignKeyConstraint(
            ["recheck_reward"], ["rewards.sku"], name="transactions_ibfk_5"
        ),
        ForeignKeyConstraint(
            ["member_id"], ["members.member_id"], name="transactions_ref_1"
        ),
        ForeignKeyConstraint(
            ["sales_channel_id"],
            ["sales_channels.sales_channel_id"],
            name="transactions_ref_2",
        ),
    )

    fulfillment_store = mapped_column(BIGINT(unsigned=True))
    sale_tier_id = mapped_column(BIGINT(unsigned=True))
    rule_version = mapped_column(VARCHAR(100))
    cashier_label = mapped_column(VARCHAR(191))
    consent_text = mapped_column(TEXT())
    delivery_method = mapped_column(VARCHAR(40))
    payment_method = mapped_column(VARCHAR(40))
    paid_at = mapped_column(DATETIME())
    payment_status = mapped_column(VARCHAR(40))
    replaced_unit = mapped_column(VARCHAR(100))
    reservation_status = mapped_column(VARCHAR(40))
    captured_rsd = mapped_column(BIGINT())
    delivery_fee = mapped_column(BIGINT())
    revision = mapped_column(INTEGER())
    rounding_points = mapped_column(INTEGER())
    active_member = mapped_column(TINYINT(1))
    partner_bonus = mapped_column(TINYINT(1))
    use_points = mapped_column(TINYINT(1))
    created_at_utc = mapped_column(DATETIME(fsp=6))
    reserve_until = mapped_column(DATETIME(fsp=6))
    adjusted = mapped_column(TINYINT(1))
    verification_checks = mapped_column(INTEGER())
    escalated = mapped_column(TINYINT(1))
    late = mapped_column(TINYINT(1))
    payment_unknown_at = mapped_column(DATETIME(fsp=6))
    requested_reward = mapped_column(VARCHAR(100))
    requested_quantity = mapped_column(INTEGER())
    requested_gift = mapped_column(BIGINT())
    regular_purchase = mapped_column(TINYINT(1))
    requested_bank = mapped_column(TINYINT(1))
    additional_reward = mapped_column(TINYINT(1))
    recheck_gift = mapped_column(BIGINT())
    recheck_reward = mapped_column(VARCHAR(100))
    recheck_quantity = mapped_column(INTEGER())
    transaction_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    member_id = mapped_column(BIGINT(unsigned=True))
    sales_channel_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    transaction_date = mapped_column(DATETIME(), nullable=False)
    amount = mapped_column(DECIMAL(15, 2), nullable=False)
    transaction_status = mapped_column(VARCHAR(40), nullable=False)
    order_ref = mapped_column(VARCHAR(80))
    event_ref = mapped_column(VARCHAR(100))

    original_item = relationship("TransactionItem", foreign_keys=[replaced_unit])
    fulfillment_channel = relationship("SalesChannel", foreign_keys=[fulfillment_store])
    sale_tier = relationship("MembershipTier", foreign_keys=[sale_tier_id])
    program_rule = relationship("ProgramRule", foreign_keys=[rule_version])
    requested_offer = relationship("Reward", foreign_keys=[requested_reward])
    recheck_offer = relationship("Reward", foreign_keys=[recheck_reward])
    member = relationship("Member", foreign_keys=[member_id])
    sales_channel = relationship("SalesChannel", foreign_keys=[sales_channel_id])


class UserAccount(Base):
    __tablename__ = "user_accounts"
    __table_args__ = (
        UniqueConstraint("member_id", name="uq_user_accounts_member"),
        UniqueConstraint("username", name="username"),
        ForeignKeyConstraint(
            ["member_id"], ["members.member_id"], name="user_accounts_ref_1"
        ),
        ForeignKeyConstraint(
            ["admin_id"], ["administrators.admin_id"], name="user_accounts_ref_2"
        ),
    )

    account_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    member_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    admin_id = mapped_column(BIGINT(unsigned=True), nullable=False)
    username = mapped_column(VARCHAR(150), nullable=False)
    password_hash = mapped_column(VARCHAR(255), nullable=False)
    created_date = mapped_column(
        DATETIME(), nullable=False, server_default=text("current_timestamp()")
    )
    last_login_date = mapped_column(DATETIME())

    member = relationship("Member", foreign_keys=[member_id])
    admin = relationship("Administrator", foreign_keys=[admin_id])


class WorkflowEvent(Base):
    __tablename__ = "workflow_events"
    __table_args__ = (
        UniqueConstraint("external_reference", name="external_reference"),
        UniqueConstraint("proposal_code", name="proposal_code"),
        UniqueConstraint("review_code", name="review_code"),
        UniqueConstraint("transaction_id", name="transaction_id"),
        ForeignKeyConstraint(
            ["admin_id"], ["administrators.admin_id"], name="workflow_events_ibfk_1"
        ),
        ForeignKeyConstraint(
            ["member_id"], ["members.member_id"], name="workflow_events_ibfk_2"
        ),
        ForeignKeyConstraint(
            ["reviewed_by"], ["administrators.admin_id"], name="workflow_events_ibfk_3"
        ),
        ForeignKeyConstraint(
            ["transaction_id"],
            ["transactions.transaction_id"],
            name="workflow_events_ibfk_4",
        ),
        ForeignKeyConstraint(
            ["review_code"], ["reviews.review_code"], name="workflow_events_ibfk_5"
        ),
        ForeignKeyConstraint(
            ["proposal_code"],
            ["rule_proposals.proposal_code"],
            name="workflow_events_ibfk_6",
        ),
    )

    event_id = mapped_column(BIGINT(unsigned=True), primary_key=True)
    event_type = mapped_column(VARCHAR(100), nullable=False)
    external_reference = mapped_column(VARCHAR(100))
    occurred_at = mapped_column(DATETIME(), nullable=False)
    admin_id = mapped_column(BIGINT(unsigned=True))
    member_id = mapped_column(BIGINT(unsigned=True))
    transaction_id = mapped_column(BIGINT(unsigned=True))
    proposal_code = mapped_column(VARCHAR(100))
    review_code = mapped_column(VARCHAR(100))
    status = mapped_column(VARCHAR(100))
    reason = mapped_column(TEXT())
    reviewed_by = mapped_column(BIGINT(unsigned=True))
    reviewed_at = mapped_column(DATETIME())
    decision_reason = mapped_column(TEXT())
    requested_points = mapped_column(BIGINT())
    sample_count = mapped_column(INTEGER())
    estimated_points = mapped_column(BIGINT())

    admin = relationship("Administrator", foreign_keys=[admin_id])
    member = relationship("Member", foreign_keys=[member_id])
    reviewer = relationship("Administrator", foreign_keys=[reviewed_by])
    transaction = relationship("Transaction", foreign_keys=[transaction_id])
    review = relationship("Review", foreign_keys=[review_code])
    proposal = relationship("RuleProposal", foreign_keys=[proposal_code])


class Discount(ViewBase):
    __tablename__ = "discounts"

    discount_id = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        server_default=text("'0'"),
    )
    membership_tier_id = mapped_column(BIGINT(unsigned=True))
    discount_name = mapped_column(VARCHAR(150), primary_key=True)
    discount_percentage = mapped_column(DECIMAL(5, 2), server_default=text("'0.00'"))
    points_required = mapped_column(DECIMAL(20, 0), server_default=text("'0'"))
    available_from = mapped_column(DATE())
    available_to = mapped_column(DATE())


class EventDetails(ViewBase):
    __tablename__ = "event_details"

    event_id = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        server_default=text("'0'"),
    )
    event_type = mapped_column(VARCHAR(100))
    external_reference = mapped_column(VARCHAR(100))
    occurred_at = mapped_column(DATETIME())
    admin_id = mapped_column(BIGINT(unsigned=True))
    member_id = mapped_column(BIGINT(unsigned=True))
    transaction_id = mapped_column(BIGINT(unsigned=True))
    proposal_code = mapped_column(VARCHAR(100))
    review_code = mapped_column(VARCHAR(100))
    status = mapped_column(VARCHAR(100))
    reason = mapped_column(TEXT())
    reviewed_by = mapped_column(BIGINT(unsigned=True))
    reviewed_at = mapped_column(DATETIME())
    decision_reason = mapped_column(TEXT())
    requested_points = mapped_column(BIGINT())
    sample_count = mapped_column(INTEGER())
    estimated_points = mapped_column(BIGINT())
    source_ref = mapped_column(VARCHAR(100))
    related_transaction = mapped_column(BIGINT(unsigned=True))
    related_member = mapped_column(BIGINT(unsigned=True))
    transaction_item_id = mapped_column(
        BIGINT(unsigned=True), server_default=text("'0'")
    )
    membership_tier_id = mapped_column(BIGINT(unsigned=True))
    proposed_rate = mapped_column(DECIMAL(14, 4))
    proposed_threshold = mapped_column(BIGINT(unsigned=True))
    proposed_birthday = mapped_column(BIGINT())
    estimated_cost = mapped_column(BIGINT())


class ItemAmounts(ViewBase):
    __tablename__ = "item_amounts"

    item_name = mapped_column(VARCHAR(255))
    launch_date = mapped_column(DATE())
    promotion_label = mapped_column(VARCHAR(191))
    promotion_version = mapped_column(VARCHAR(100))
    campaign_code = mapped_column(VARCHAR(100))
    campaign_revision = mapped_column(INTEGER())
    offer_code = mapped_column(VARCHAR(100))
    offer_revision = mapped_column(INTEGER())
    discount_rsd = mapped_column(BIGINT())
    points_earned = mapped_column(BIGINT())
    student_points = mapped_column(BIGINT())
    gift_rsd = mapped_column(BIGINT())
    point_limit = mapped_column(BIGINT())
    points_used = mapped_column(BIGINT())
    list_price_rsd = mapped_column(BIGINT())
    earns_points = mapped_column(TINYINT(1))
    counts_for_shipping = mapped_column(TINYINT(1))
    reward_revision = mapped_column(INTEGER())
    reward_cost = mapped_column(BIGINT())
    packing_cost = mapped_column(BIGINT())
    delivery_cost = mapped_column(BIGINT())
    legacy_unit_price = mapped_column(DECIMAL(15, 2))
    legacy_basis = mapped_column(BIGINT(unsigned=True))
    receipt_no = mapped_column(VARCHAR(191))
    shipped_at = mapped_column(DATETIME())
    points_activated = mapped_column(TINYINT(1))
    points_debited = mapped_column(TINYINT(1))
    sync_pending = mapped_column(TINYINT(1))
    reconnect = mapped_column(TINYINT(1))
    replacement_requested = mapped_column(TINYINT(1))
    recheck_position = mapped_column(INTEGER())
    sync_started_at = mapped_column(DATETIME(fsp=6))
    sync_checks = mapped_column(INTEGER())
    sync_escalated = mapped_column(TINYINT(1))
    synced_at = mapped_column(DATETIME())
    transaction_item_id = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        server_default=text("'0'"),
    )
    transaction_id = mapped_column(BIGINT(unsigned=True))
    variant_id = mapped_column(BIGINT(unsigned=True))
    quantity = mapped_column(INTEGER(unsigned=True))
    unit_ref = mapped_column(VARCHAR(100))
    unit_state = mapped_column(VARCHAR(30))
    delivered_at = mapped_column(DATETIME())
    unit_price = mapped_column(DECIMAL(24, 2))
    eligible = mapped_column(DECIMAL(21, 0))


class PointBalance(ViewBase):
    __tablename__ = "point_balances"

    change_id = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        server_default=text("'0'"),
    )
    rule_id = mapped_column(BIGINT(unsigned=True))
    change_type = mapped_column(VARCHAR(40))
    points_amount = mapped_column(BIGINT())
    change_date = mapped_column(DATETIME())
    event_ref = mapped_column(VARCHAR(80))
    actor_label = mapped_column(VARCHAR(191))
    processed_at = mapped_column(DATETIME())
    channel_label = mapped_column(VARCHAR(50))
    grant_code = mapped_column(VARCHAR(191))
    item_ref = mapped_column(VARCHAR(100))
    external_reference = mapped_column(TEXT())
    request_code = mapped_column(VARCHAR(100))
    reason = mapped_column(TEXT())
    tier_id = mapped_column(BIGINT(unsigned=True))
    rule_version = mapped_column(VARCHAR(100))
    reserved_points = mapped_column(BIGINT())
    direct_member_id = mapped_column(BIGINT(unsigned=True))
    member_id = mapped_column(BIGINT(unsigned=True))
    transaction_id = mapped_column(BIGINT(unsigned=True))
    balance_after = mapped_column(DECIMAL(41, 0))
    credit_rsd = mapped_column(BIGINT())


class PointsLedger(ViewBase):
    __tablename__ = "points_ledger"

    change_id = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        server_default=text("'0'"),
    )
    rule_id = mapped_column(BIGINT(unsigned=True))
    change_type = mapped_column(VARCHAR(40))
    points_amount = mapped_column(BIGINT())
    change_date = mapped_column(DATETIME())
    event_ref = mapped_column(VARCHAR(80))
    actor_label = mapped_column(VARCHAR(191))
    processed_at = mapped_column(DATETIME())
    channel_label = mapped_column(VARCHAR(50))
    grant_code = mapped_column(VARCHAR(191))
    item_ref = mapped_column(VARCHAR(100))
    external_reference = mapped_column(TEXT())
    request_code = mapped_column(VARCHAR(100))
    reason = mapped_column(TEXT())
    tier_id = mapped_column(BIGINT(unsigned=True))
    rule_version = mapped_column(VARCHAR(100))
    reserved_points = mapped_column(BIGINT())
    direct_member_id = mapped_column(BIGINT(unsigned=True))
    member_id = mapped_column(BIGINT(unsigned=True))
    transaction_id = mapped_column(BIGINT(unsigned=True))


class RedeemedDiscount(ViewBase):
    __tablename__ = "redeemed_discounts"

    redemption_id = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        server_default=text("'0'"),
    )
    discount_id = mapped_column(BIGINT(unsigned=True), server_default=text("'0'"))
    change_id = mapped_column(BIGINT(unsigned=True))
    transaction_id = mapped_column(BIGINT(unsigned=True))


class RedeemedReward(ViewBase):
    __tablename__ = "redeemed_rewards"

    redemption_id = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        server_default=text("'0'"),
    )
    reward_id = mapped_column(BIGINT(unsigned=True))
    redemption_date = mapped_column(DATETIME())
    change_id = mapped_column(BIGINT(unsigned=True))
    transaction_id = mapped_column(BIGINT(unsigned=True))
    member_id = mapped_column(BIGINT(unsigned=True))
    sales_channel_id = mapped_column(BIGINT(unsigned=True))


class RefundDetails(ViewBase):
    __tablename__ = "refund_details"

    refund_id = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        server_default=text("'0'"),
    )
    direct_transaction_id = mapped_column(BIGINT(unsigned=True))
    refund_date = mapped_column(DATETIME())
    refund_amount = mapped_column(DECIMAL(15, 2))
    unit_ref = mapped_column(VARCHAR(100))
    reason = mapped_column(TEXT())
    return_ref = mapped_column(VARCHAR(100))
    gift_amount = mapped_column(BIGINT())
    within_window = mapped_column(TINYINT(1))
    program_position = mapped_column(INTEGER(unsigned=True))
    transaction_id = mapped_column(BIGINT(unsigned=True))


class TierDetails(ViewBase):
    __tablename__ = "tier_details"

    membership_tier_id = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        server_default=text("'0'"),
    )
    tier_name = mapped_column(VARCHAR(100))
    minimum_spend = mapped_column(BIGINT(unsigned=True))
    birthday_bonus = mapped_column(BIGINT(), server_default=text("'0'"))
    condition = mapped_column(VARCHAR(69))


TABLE_MODELS = {
    mapper.local_table.name: mapper.class_ for mapper in Base.registry.mappers
}
VIEW_MODELS = {
    mapper.local_table.name: mapper.class_ for mapper in ViewBase.registry.mappers
}
MODELS = {**TABLE_MODELS, **VIEW_MODELS}
