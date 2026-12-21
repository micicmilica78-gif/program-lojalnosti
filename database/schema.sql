CREATE DATABASE IF NOT EXISTS loyalty_v25_r6 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE loyalty_v25_r6;

-- Accounts, catalog and program versions

CREATE TABLE IF NOT EXISTS `loyalty_schema_version` (
  `version_no` int(11) NOT NULL,
  PRIMARY KEY (`version_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `administrators` (
  display_name VARCHAR(150), profile_email VARCHAR(150), profile_phone VARCHAR(150),
  notify_sales BOOLEAN, notify_inventory BOOLEAN, notify_loyalty BOOLEAN, notify_security BOOLEAN,
  `admin_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `admin_first_name` varchar(100) NOT NULL,
  `admin_last_name` varchar(100) NOT NULL,
  `admin_email` varchar(254) NOT NULL,
  `username` varchar(150) DEFAULT NULL,
  `password_hash` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`admin_id`),
  UNIQUE KEY `admin_email` (`admin_email`),
  UNIQUE KEY `uq_administrators_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `brands` (
  `brand_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `brand_name` varchar(150) NOT NULL,
  PRIMARY KEY (`brand_id`),
  UNIQUE KEY `brand_name` (`brand_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `product_categories` (
  `category_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `category_name` varchar(150) NOT NULL,
  `description` text DEFAULT NULL,
  `icon` varchar(30) NOT NULL DEFAULT 'box',
  `status` varchar(30) NOT NULL DEFAULT 'Active',
  PRIMARY KEY (`category_id`),
  UNIQUE KEY `category_name` (`category_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `sales_channels` (
  `sales_channel_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `channel_name` varchar(150) NOT NULL,
  `channel_type` varchar(80) NOT NULL,
  `sales_channel_address` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`sales_channel_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `membership_tiers` (
  `membership_tier_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `tier_name` varchar(100) NOT NULL,
  UNIQUE KEY uq_threshold (minimum_spend),
  `minimum_spend` BIGINT UNSIGNED DEFAULT NULL,
  `birthday_bonus` BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (`membership_tier_id`),
  UNIQUE KEY `tier_name` (`tier_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `staff_roles` (
  `role_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `role_name` varchar(100) NOT NULL,
  PRIMARY KEY (`role_id`),
  UNIQUE KEY `role_name` (`role_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `staff` (
  `staff_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `role_id` BIGINT UNSIGNED NOT NULL,
  `sales_channel_id` BIGINT UNSIGNED DEFAULT NULL,
  `first_name` varchar(100) NOT NULL,
  `last_name` varchar(100) NOT NULL,
  `email` varchar(254) NOT NULL,
  `status` varchar(30) NOT NULL,
  `phone` varchar(40) NOT NULL DEFAULT '',
  `username` varchar(150) DEFAULT NULL,
  `password_hash` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`staff_id`),
  UNIQUE KEY `email` (`email`),
  UNIQUE KEY `uq_staff_username` (`username`),
  KEY `role_id` (`role_id`),
  KEY `sales_channel_id` (`sales_channel_id`),
  CONSTRAINT `staff_ref_1` FOREIGN KEY (`role_id`) REFERENCES `staff_roles` (`role_id`),
  CONSTRAINT `staff_ref_2` FOREIGN KEY (`sales_channel_id`) REFERENCES `sales_channels` (`sales_channel_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `staff_shifts` (
  `shift_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `staff_id` BIGINT UNSIGNED NOT NULL,
  `starts_at` datetime NOT NULL,
  `ends_at` datetime NOT NULL,
  PRIMARY KEY (`shift_id`),
  KEY `staff_id` (`staff_id`),
  CONSTRAINT `staff_shifts_ref_1` FOREIGN KEY (`staff_id`) REFERENCES `staff` (`staff_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`ends_at` > `starts_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `staff_tasks` (
  `task_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `staff_id` BIGINT UNSIGNED NOT NULL,
  `title` varchar(150) NOT NULL,
  `description` text NOT NULL,
  `status` varchar(20) NOT NULL DEFAULT 'Open',
  PRIMARY KEY (`task_id`),
  KEY `staff_id` (`staff_id`),
  CONSTRAINT `fk_staff_tasks_staff` FOREIGN KEY (`staff_id`) REFERENCES `staff` (`staff_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE IF NOT EXISTS `reports` (
  `report_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `admin_id` BIGINT UNSIGNED NOT NULL,
  `report_type` varchar(100) NOT NULL,
  `period_from` date NOT NULL,
  `period_to` date NOT NULL,
  `report_created_date` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`report_id`),
  KEY `admin_id` (`admin_id`),
  CONSTRAINT `reports_ref_1` FOREIGN KEY (`admin_id`) REFERENCES `administrators` (`admin_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`period_to` >= `period_from`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `calculation_rules` (
  `rule_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `membership_tier_id` BIGINT UNSIGNED NOT NULL,
  `points_per_unit` decimal(12,4) NOT NULL,
  PRIMARY KEY (`rule_id`),
  KEY `membership_tier_id` (`membership_tier_id`),
  CONSTRAINT `calculation_rules_ref_1` FOREIGN KEY (`membership_tier_id`) REFERENCES `membership_tiers` (`membership_tier_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`points_per_unit` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS discount_offers (
  `discount_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `membership_tier_id` BIGINT UNSIGNED NOT NULL,
  `discount_name` varchar(150) NOT NULL,
  `discount_percentage` decimal(5,2) NOT NULL,
  `points_required` BIGINT UNSIGNED NOT NULL,
  `available_from` date NOT NULL,
  `available_to` date NOT NULL,
  PRIMARY KEY (`discount_id`),
  KEY `membership_tier_id` (`membership_tier_id`),
  CONSTRAINT `discounts_ref_1` FOREIGN KEY (`membership_tier_id`) REFERENCES `membership_tiers` (`membership_tier_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`discount_percentage` between 0 and 100),
  CONSTRAINT `CONSTRAINT_2` CHECK (`available_to` >= `available_from`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS program_rules (
  version_code VARCHAR(100) PRIMARY KEY, shipping_threshold BIGINT UNSIGNED NOT NULL,
  spend_months INT UNSIGNED NOT NULL, include_warranty BOOLEAN NOT NULL,
  point_value_rsd INT UNSIGNED NOT NULL CHECK(point_value_rsd=1), superseded_at DATETIME, revision_no INT UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS tier_history (
  version_code VARCHAR(100), tier_id BIGINT UNSIGNED, threshold_rsd BIGINT UNSIGNED NOT NULL,
  rate_bps INT NOT NULL, birthday_points INT NOT NULL,
  PRIMARY KEY(version_code,tier_id), FOREIGN KEY(version_code) REFERENCES program_rules(version_code),
  FOREIGN KEY(tier_id) REFERENCES membership_tiers(membership_tier_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS program_settings (
  id INT PRIMARY KEY CHECK(id=1), business_day DATE, active_version VARCHAR(100) NOT NULL,
  program_budget BIGINT, rewards_budget BIGINT, spent_rsd BIGINT, signing_secret VARCHAR(255),
  business_name VARCHAR(150), business_type VARCHAR(150), country VARCHAR(150), branch_city VARCHAR(150),
  FOREIGN KEY(active_version) REFERENCES program_rules(version_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `products` (
  launch_date DATE, launch_channel VARCHAR(40), sale_percent INT, early_access_hours INT,
  early_access_limit INT, early_access_allowed BOOLEAN,
  `product_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `category_id` BIGINT UNSIGNED NOT NULL,
  `brand_id` BIGINT UNSIGNED DEFAULT NULL,
  `product_name` varchar(200) NOT NULL,
  `sku` varchar(100) NOT NULL,
  `price` decimal(15,2) NOT NULL,
  `status` varchar(30) NOT NULL,
  `online_price` decimal(15,2) DEFAULT NULL,
  `eligible` BOOLEAN NOT NULL DEFAULT 1,
  PRIMARY KEY (`product_id`),
  UNIQUE KEY `sku` (`sku`),
  KEY `category_id` (`category_id`),
  KEY `brand_id` (`brand_id`),
  CONSTRAINT `products_ref_1` FOREIGN KEY (`category_id`) REFERENCES `product_categories` (`category_id`),
  CONSTRAINT `products_ref_2` FOREIGN KEY (`brand_id`) REFERENCES `brands` (`brand_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`price` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `product_variants` (
  `variant_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `product_id` BIGINT UNSIGNED NOT NULL,
  `sku` varchar(100) NOT NULL,
  `variant_name` varchar(200) NOT NULL,
  `price` decimal(15,2) NOT NULL,
  `status` varchar(30) NOT NULL,
  PRIMARY KEY (`variant_id`),
  UNIQUE KEY `sku` (`sku`),
  is_default tinyint UNSIGNED NULL,
  CHECK (is_default IS NULL OR is_default=1),
  UNIQUE KEY uq_default (product_id,is_default),
  KEY `product_id` (`product_id`),
  CONSTRAINT `product_variants_ref_1` FOREIGN KEY (`product_id`) REFERENCES `products` (`product_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`price` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `product_inventory` (
  `inventory_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `product_id` BIGINT UNSIGNED NOT NULL,
  `sales_channel_id` BIGINT UNSIGNED NOT NULL,
  `quantity` INT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (`inventory_id`),
  UNIQUE KEY `product_id` (`product_id`,`sales_channel_id`),
  KEY `sales_channel_id` (`sales_channel_id`),
  CONSTRAINT `product_inventory_ref_1` FOREIGN KEY (`product_id`) REFERENCES `products` (`product_id`),
  CONSTRAINT `product_inventory_ref_2` FOREIGN KEY (`sales_channel_id`) REFERENCES `sales_channels` (`sales_channel_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `rewards` (
  channel_scope VARCHAR(40), description TEXT, matching_category_id BIGINT UNSIGNED,
  matching_sku VARCHAR(100), procurement_cost BIGINT, member_limit INT, offer_version INT,
  packing_cost BIGINT, pickup_cost BIGINT, joint_shipping_cost BIGINT, active BOOLEAN,
  FOREIGN KEY(sku) REFERENCES products(sku), FOREIGN KEY(matching_sku) REFERENCES products(sku),
  FOREIGN KEY(matching_category_id) REFERENCES product_categories(category_id),
  `reward_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `membership_tier_id` BIGINT UNSIGNED NOT NULL,
  `reward_name` varchar(150) NOT NULL,
  `points_required` BIGINT UNSIGNED NOT NULL,
  `valid_from` date NOT NULL,
  `valid_to` date NOT NULL,
  `sku` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`reward_id`),
  UNIQUE KEY `uq_rewards_sku` (`sku`),
  KEY `membership_tier_id` (`membership_tier_id`),
  CONSTRAINT `rewards_ref_1` FOREIGN KEY (`membership_tier_id`) REFERENCES `membership_tiers` (`membership_tier_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`valid_to` >= `valid_from`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Membership and service

CREATE TABLE IF NOT EXISTS `members` (
  member_code VARCHAR(191) UNIQUE, registration_channel VARCHAR(40),
  accepted_terms VARCHAR(100), merged_into VARCHAR(191), merge_sequence INT,
  recovery_code VARCHAR(32), recovery_expires_at DATETIME(6), closed_on DATE, review_due DATE,
  points_debt BIGINT UNSIGNED DEFAULT 0, imported_tier_id BIGINT UNSIGNED, requires_review BOOLEAN, verified BOOLEAN,
  welcome_used BOOLEAN, card_token VARCHAR(191) UNIQUE, token_expires_at DATETIME(6),
  FOREIGN KEY (merged_into) REFERENCES members(member_code),
  FOREIGN KEY (imported_tier_id) REFERENCES membership_tiers(membership_tier_id),
  FOREIGN KEY(accepted_terms) REFERENCES program_rules(version_code),
  `member_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `admin_id` BIGINT UNSIGNED NOT NULL,
  `membership_tier_id` BIGINT UNSIGNED NOT NULL,
  `member_first_name` varchar(100) NOT NULL,
  `member_last_name` varchar(100) NOT NULL,
  `date_of_birth` date DEFAULT NULL,
  `member_email` varchar(254) NOT NULL,
  `member_phone` varchar(40) DEFAULT NULL,
  `member_address` varchar(255) DEFAULT NULL,
  `join_date` date NOT NULL,
  `member_status` varchar(40) NOT NULL,
  PRIMARY KEY (`member_id`),
  UNIQUE KEY `member_email` (`member_email`),
  KEY `admin_id` (`admin_id`),
  KEY `membership_tier_id` (`membership_tier_id`),
  CONSTRAINT `members_ref_1` FOREIGN KEY (`admin_id`) REFERENCES `administrators` (`admin_id`),
  CONSTRAINT `members_ref_2` FOREIGN KEY (`membership_tier_id`) REFERENCES `membership_tiers` (`membership_tier_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `membership_cards` (
  `card_number` varchar(64) NOT NULL,
  `member_id` BIGINT UNSIGNED NOT NULL,
  `issue_date` date NOT NULL,
  `expiration_date` date DEFAULT NULL,
  PRIMARY KEY (`card_number`),
  KEY `member_id` (`member_id`),
  CONSTRAINT `membership_cards_ref_1` FOREIGN KEY (`member_id`) REFERENCES `members` (`member_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`expiration_date` is null or `expiration_date` >= `issue_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `user_accounts` (
  `account_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `member_id` BIGINT UNSIGNED NOT NULL,
  `admin_id` BIGINT UNSIGNED NOT NULL,
  `username` varchar(150) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_date` datetime NOT NULL DEFAULT current_timestamp(),
  `last_login_date` datetime DEFAULT NULL,
  PRIMARY KEY (`account_id`),
  UNIQUE KEY `username` (`username`),
  UNIQUE KEY `uq_user_accounts_member` (`member_id`),
  KEY `admin_id` (`admin_id`),
  CONSTRAINT `user_accounts_ref_1` FOREIGN KEY (`member_id`) REFERENCES `members` (`member_id`),
  CONSTRAINT `user_accounts_ref_2` FOREIGN KEY (`admin_id`) REFERENCES `administrators` (`admin_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS membership_history (
  member_id BIGINT UNSIGNED, sequence_no INT, changed_on DATE NOT NULL,
  previous_tier_id BIGINT UNSIGNED, new_tier_id BIGINT UNSIGNED NOT NULL, reason TEXT, rule_version VARCHAR(100) NOT NULL,
  PRIMARY KEY(member_id,sequence_no), FOREIGN KEY(member_id) REFERENCES members(member_id), FOREIGN KEY(rule_version) REFERENCES program_rules(version_code),
  FOREIGN KEY(previous_tier_id) REFERENCES membership_tiers(membership_tier_id),
  FOREIGN KEY(new_tier_id) REFERENCES membership_tiers(membership_tier_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS opening_purchases (
  member_id BIGINT UNSIGNED, receipt_reference VARCHAR(191), delivered_on DATE NOT NULL, eligible_rsd BIGINT UNSIGNED NOT NULL,
  sequence_no INT NOT NULL, PRIMARY KEY(member_id,receipt_reference), UNIQUE(member_id,sequence_no), FOREIGN KEY(member_id) REFERENCES members(member_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS student_verifications (
  member_id BIGINT UNSIGNED, sequence_no INT, verified_at DATETIME NOT NULL, evidence TEXT, verified_by VARCHAR(191),
  PRIMARY KEY(member_id,sequence_no), FOREIGN KEY(member_id) REFERENCES members(member_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS birthday_checks (
  member_code VARCHAR(191), check_year SMALLINT UNSIGNED,
  PRIMARY KEY(member_code,check_year), FOREIGN KEY(member_code) REFERENCES members(member_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS communication_consents (
  decision_id BIGINT UNSIGNED PRIMARY KEY, decided_at DATETIME NOT NULL,
  member_code VARCHAR(191) NOT NULL, topic VARCHAR(100) NOT NULL, channel VARCHAR(100) NOT NULL, decision VARCHAR(100) NOT NULL, origin VARCHAR(100), rule_version VARCHAR(100),
  FOREIGN KEY(member_code) REFERENCES members(member_code), FOREIGN KEY(rule_version) REFERENCES program_rules(version_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS service_requests (
  request_code VARCHAR(100) PRIMARY KEY, request_type VARCHAR(100) NOT NULL, member_code VARCHAR(191) NOT NULL,
  reason TEXT, evidence TEXT, actor VARCHAR(191), submitted_by VARCHAR(191), opened_at DATETIME NOT NULL, status VARCHAR(100),
  target_member VARCHAR(191), corrected_birth_date DATE, other_target TEXT, review_deadline DATE, posted_at DATETIME,
  decided_at DATETIME, reviewer VARCHAR(191), decision_reason TEXT, points_delta BIGINT, identity_verified BOOLEAN,
  retained_debt BIGINT, previous_welcome BOOLEAN, restored_to VARCHAR(191), FOREIGN KEY(member_code) REFERENCES members(member_code),
  FOREIGN KEY(target_member) REFERENCES members(member_code), FOREIGN KEY(restored_to) REFERENCES members(member_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Offers and rules

CREATE TABLE IF NOT EXISTS rule_proposals (
  proposal_code VARCHAR(100) PRIMARY KEY, author VARCHAR(191), admin_id BIGINT UNSIGNED, rule_version VARCHAR(100), assumptions TEXT,
  status VARCHAR(100), approver VARCHAR(191), approved_at DATETIME, decision TEXT, rate_bps INT, tier_id BIGINT UNSIGNED,
  spend_threshold BIGINT UNSIGNED, birthday_points BIGINT, extra_cost BIGINT, shipping_threshold BIGINT,
  include_warranty BOOLEAN, remaining_budget BIGINT, simulated_on DATE, volume_rsd BIGINT,
  redemption_percent INT, margin_rsd BIGINT, FOREIGN KEY(admin_id) REFERENCES administrators(admin_id), FOREIGN KEY(tier_id) REFERENCES membership_tiers(membership_tier_id), FOREIGN KEY(rule_version) REFERENCES program_rules(version_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS campaigns (
  campaign_code VARCHAR(100), revision INT, archive_position INT UNIQUE, name TEXT, sku VARCHAR(100), channel_scope VARCHAR(100),
  payment_method VARCHAR(100), description TEXT, starts_on DATE, ends_on DATE, status VARCHAR(100), author VARCHAR(191),
  category_id BIGINT UNSIGNED, excluded_sku VARCHAR(100), tier_id BIGINT UNSIGNED, rate_bps INT, minimum_amount BIGINT,
  budget_rsd BIGINT, priority INT, member_limit INT, held_rsd BIGINT, spent_rsd BIGINT, admin_id BIGINT UNSIGNED, stackable BOOLEAN,
  PRIMARY KEY(campaign_code,revision), FOREIGN KEY(admin_id) REFERENCES administrators(admin_id), FOREIGN KEY(sku) REFERENCES products(sku), FOREIGN KEY(tier_id) REFERENCES membership_tiers(membership_tier_id),
  FOREIGN KEY(category_id) REFERENCES product_categories(category_id), FOREIGN KEY(excluded_sku) REFERENCES products(sku)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS price_offers (
  display_order INT,
  offer_code VARCHAR(100), revision INT, archive_position INT UNIQUE, name TEXT, status VARCHAR(100), scope VARCHAR(100),
  discount_type VARCHAR(100), starts_on DATE, ends_on DATE, author VARCHAR(191), admin_id BIGINT UNSIGNED, discount_value DECIMAL(24,12),
  PRIMARY KEY(offer_code,revision), FOREIGN KEY(admin_id) REFERENCES administrators(admin_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS offer_targets (
  offer_code VARCHAR(100), revision INT, sequence_no INT, product_id BIGINT UNSIGNED, category_id BIGINT UNSIGNED, CHECK ((category_id IS NULL) <> (product_id IS NULL)), FOREIGN KEY(product_id) REFERENCES products(product_id), FOREIGN KEY(category_id) REFERENCES product_categories(category_id),
  PRIMARY KEY(offer_code,revision,sequence_no),
  FOREIGN KEY(offer_code,revision) REFERENCES price_offers(offer_code,revision) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS offer_channels (
  offer_code VARCHAR(100), revision INT, sequence_no INT, channel_type VARCHAR(100) NOT NULL,
  PRIMARY KEY(offer_code,revision,sequence_no),
  FOREIGN KEY(offer_code,revision) REFERENCES price_offers(offer_code,revision) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS reward_history (
  sku VARCHAR(100), revision INT, archive_position INT NOT NULL UNIQUE, reward_name TEXT, points_required BIGINT,
  tier_id BIGINT UNSIGNED, member_limit INT, procurement_cost BIGINT, packing_cost BIGINT, joint_shipping_cost BIGINT, pickup_cost BIGINT,
  description TEXT, matching_category_id BIGINT UNSIGNED, matching_sku VARCHAR(100), starts_on DATE, ends_on DATE, active BOOLEAN,
  channel_scope VARCHAR(100), PRIMARY KEY(sku,revision), FOREIGN KEY(sku) REFERENCES products(sku), FOREIGN KEY(tier_id) REFERENCES membership_tiers(membership_tier_id), FOREIGN KEY(matching_sku) REFERENCES products(sku),
  FOREIGN KEY(matching_category_id) REFERENCES product_categories(category_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Sales, item lifecycle and immutable quote inputs

CREATE TABLE IF NOT EXISTS `transactions` (
  fulfillment_store BIGINT UNSIGNED, sale_tier_id BIGINT UNSIGNED, rule_version VARCHAR(100),
  cashier_label VARCHAR(191), consent_text TEXT, delivery_method VARCHAR(40), payment_method VARCHAR(40),
  paid_at DATETIME, payment_status VARCHAR(40), replaced_unit VARCHAR(100), reservation_status VARCHAR(40),
  captured_rsd BIGINT, delivery_fee BIGINT, revision INT, rounding_points INT, active_member BOOLEAN,
  partner_bonus BOOLEAN, use_points BOOLEAN, created_at_utc DATETIME(6), reserve_until DATETIME(6),
  adjusted BOOLEAN, verification_checks INT, escalated BOOLEAN, late BOOLEAN, payment_unknown_at DATETIME(6),
  requested_reward VARCHAR(100), requested_quantity INT, requested_gift BIGINT, regular_purchase BOOLEAN,
  requested_bank BOOLEAN, additional_reward BOOLEAN, recheck_gift BIGINT, recheck_reward VARCHAR(100), recheck_quantity INT,
  FOREIGN KEY(fulfillment_store) REFERENCES sales_channels(sales_channel_id),
  FOREIGN KEY(sale_tier_id) REFERENCES membership_tiers(membership_tier_id),
  FOREIGN KEY(rule_version) REFERENCES program_rules(version_code),
  FOREIGN KEY(requested_reward) REFERENCES rewards(sku), FOREIGN KEY(recheck_reward) REFERENCES rewards(sku),
  `transaction_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `member_id` BIGINT UNSIGNED DEFAULT NULL,
  `sales_channel_id` BIGINT UNSIGNED NOT NULL,
  `transaction_date` datetime NOT NULL,
  `amount` decimal(15,2) NOT NULL,
  `transaction_status` varchar(40) NOT NULL,
  `order_ref` varchar(80) DEFAULT NULL,
  `event_ref` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`transaction_id`),
  UNIQUE KEY `uq_transactions_order_ref` (`order_ref`),
  UNIQUE KEY `uq_transactions_event_ref` (`event_ref`),
  KEY `sales_channel_id` (`sales_channel_id`),
  KEY `member_id` (`member_id`,`transaction_date`),
  CONSTRAINT `transactions_ref_1` FOREIGN KEY (`member_id`) REFERENCES `members` (`member_id`),
  CONSTRAINT `transactions_ref_2` FOREIGN KEY (`sales_channel_id`) REFERENCES `sales_channels` (`sales_channel_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`amount` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `transaction_items` (
  item_name VARCHAR(255), launch_date DATE, promotion_label VARCHAR(191), promotion_version VARCHAR(100),
  campaign_code VARCHAR(100), campaign_revision INT, offer_code VARCHAR(100), offer_revision INT,
  discount_rsd BIGINT, points_earned BIGINT, student_points BIGINT, gift_rsd BIGINT,
  point_limit BIGINT, points_used BIGINT, list_price_rsd BIGINT, earns_points BOOLEAN,
  counts_for_shipping BOOLEAN, reward_revision INT, reward_cost BIGINT, packing_cost BIGINT, delivery_cost BIGINT,
  CHECK ((campaign_code IS NULL) = (campaign_revision IS NULL)),
  CHECK ((offer_code IS NULL) = (offer_revision IS NULL)),
  CHECK ((campaign_code IS NOT NULL)+(offer_code IS NOT NULL)+(promotion_label IS NOT NULL)<=1),
  FOREIGN KEY(campaign_code,campaign_revision) REFERENCES campaigns(campaign_code,revision),
  FOREIGN KEY(offer_code,offer_revision) REFERENCES price_offers(offer_code,revision),
  legacy_unit_price DECIMAL(15,2), legacy_basis BIGINT UNSIGNED,
  receipt_no VARCHAR(191), shipped_at DATETIME, points_activated BOOLEAN, points_debited BOOLEAN,
  sync_pending BOOLEAN, reconnect BOOLEAN, replacement_requested BOOLEAN, recheck_position INT,
  sync_started_at DATETIME(6), sync_checks INT, sync_escalated BOOLEAN, synced_at DATETIME,
  CHECK (legacy_unit_price IS NULL OR legacy_unit_price >= 0),
  CHECK (list_price_rsd IS NULL OR list_price_rsd >= 0),
  `transaction_item_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `transaction_id` BIGINT UNSIGNED NOT NULL,
  `variant_id` BIGINT UNSIGNED NOT NULL,
  `quantity` INT UNSIGNED NOT NULL,
  `unit_ref` varchar(100) DEFAULT NULL,
  `unit_state` varchar(30) DEFAULT NULL,
  `delivered_at` datetime DEFAULT NULL,
  PRIMARY KEY (`transaction_item_id`),
  UNIQUE KEY `uq_transaction_items_unit_ref` (`unit_ref`),
  KEY `transaction_id` (`transaction_id`),
  KEY `ix_item_ref_transaction` (`unit_ref`,`transaction_id`),
  CONSTRAINT `transaction_items_ref_1` FOREIGN KEY (`transaction_id`) REFERENCES `transactions` (`transaction_id`),
  CONSTRAINT `transaction_items_ref_3` FOREIGN KEY (`variant_id`) REFERENCES `product_variants` (`variant_id`),
  CONSTRAINT `CONSTRAINT_1` CHECK (`quantity` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

ALTER TABLE transactions ADD FOREIGN KEY IF NOT EXISTS fk_replaced_unit (replaced_unit) REFERENCES transaction_items(unit_ref);

CREATE TABLE IF NOT EXISTS `refunds` (
  `refund_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `direct_transaction_id` BIGINT UNSIGNED,
  `refund_date` datetime NOT NULL,
  `refund_amount` decimal(15,2) NOT NULL,
  `unit_ref` varchar(100) DEFAULT NULL,
  `reason` text DEFAULT NULL,
  `return_ref` varchar(100) DEFAULT NULL,
  `gift_amount` BIGINT DEFAULT NULL,
  `within_window` BOOLEAN DEFAULT NULL,
  `program_position` INT UNSIGNED DEFAULT NULL,
  PRIMARY KEY (`refund_id`),
  UNIQUE KEY `uq_refunds_unit_ref` (`unit_ref`),
  UNIQUE KEY `uq_refund_return_ref` (`return_ref`),
  CHECK ((direct_transaction_id IS NULL) <> (unit_ref IS NULL)),
  FOREIGN KEY (unit_ref) REFERENCES transaction_items(unit_ref),
  FOREIGN KEY (direct_transaction_id) REFERENCES transactions(transaction_id),
  CHECK (refund_amount >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS order_notes (
  transaction_id BIGINT UNSIGNED, sequence_no INT, reason TEXT NOT NULL,
  PRIMARY KEY(transaction_id,sequence_no), FOREIGN KEY(transaction_id) REFERENCES transactions(transaction_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS order_revisions (
  revision_id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT, transaction_id BIGINT UNSIGNED, revision INT, revised_at DATETIME, total_rsd BIGINT,
  UNIQUE(transaction_id,revision), FOREIGN KEY(transaction_id) REFERENCES transactions(transaction_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS revision_items (
  revision_id BIGINT UNSIGNED, unit_ref VARCHAR(100), state VARCHAR(100), earned_points BIGINT, used_points BIGINT,
  PRIMARY KEY(revision_id,unit_ref), FOREIGN KEY(revision_id) REFERENCES order_revisions(revision_id) ON DELETE CASCADE,
  FOREIGN KEY(unit_ref) REFERENCES transaction_items(unit_ref)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS card_scans (
  scan_token VARCHAR(191) PRIMARY KEY, checkout_key VARCHAR(191) NOT NULL, cashier_label VARCHAR(191) NOT NULL,
  member_code VARCHAR(191) NOT NULL, FOREIGN KEY(member_code) REFERENCES members(member_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS checkout_quotes (
  quote_code VARCHAR(100) PRIMARY KEY, admin_id BIGINT UNSIGNED, member_code VARCHAR(191), location_type VARCHAR(100), store_id BIGINT UNSIGNED,
  payment_method VARCHAR(100), delivery_method VARCHAR(100), use_points BOOLEAN, reward_sku VARCHAR(100), requested_quantity INT,
  gift_rsd BIGINT, requested_bank BOOLEAN, regular_purchase BOOLEAN, replaced_unit VARCHAR(100), scan_token VARCHAR(191),
  cashier_label VARCHAR(191), active_member BOOLEAN, delivery_fee BIGINT, tier_id BIGINT UNSIGNED, rule_version VARCHAR(100), partner_bonus BOOLEAN,
  FOREIGN KEY(admin_id) REFERENCES administrators(admin_id), FOREIGN KEY(member_code) REFERENCES members(member_code), FOREIGN KEY(store_id) REFERENCES sales_channels(sales_channel_id), FOREIGN KEY(tier_id) REFERENCES membership_tiers(membership_tier_id), FOREIGN KEY(rule_version) REFERENCES program_rules(version_code), FOREIGN KEY(scan_token) REFERENCES card_scans(scan_token),
  FOREIGN KEY(reward_sku) REFERENCES rewards(sku), FOREIGN KEY(replaced_unit) REFERENCES transaction_items(unit_ref),
  -- A scanned card already identifies the member through card_scans (3NF).
  CONSTRAINT chk_quote_member CHECK (scan_token IS NULL OR member_code IS NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS quote_items (
  quote_code VARCHAR(100), line_no INT, sku VARCHAR(100) NOT NULL, item_name VARCHAR(255), launch_date DATE, promotion_label VARCHAR(191), promotion_version VARCHAR(100),
    campaign_code VARCHAR(100), campaign_revision INT, offer_code VARCHAR(100), offer_revision INT,
    discount_rsd BIGINT, points_earned BIGINT, student_points BIGINT, gift_rsd BIGINT,
    point_limit BIGINT, points_used BIGINT, list_price_rsd BIGINT, earns_points BOOLEAN,
    counts_for_shipping BOOLEAN, reward_revision INT, reward_cost BIGINT, packing_cost BIGINT, delivery_cost BIGINT,
    CHECK ((campaign_code IS NULL) = (campaign_revision IS NULL)),
  CHECK ((offer_code IS NULL) = (offer_revision IS NULL)),
  CHECK ((campaign_code IS NOT NULL)+(offer_code IS NOT NULL)+(promotion_label IS NOT NULL)<=1),
  FOREIGN KEY(campaign_code,campaign_revision) REFERENCES campaigns(campaign_code,revision),
    FOREIGN KEY(offer_code,offer_revision) REFERENCES price_offers(offer_code,revision),
  PRIMARY KEY(quote_code,line_no), FOREIGN KEY(quote_code) REFERENCES checkout_quotes(quote_code) ON DELETE CASCADE, FOREIGN KEY(sku) REFERENCES products(sku)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS quote_notes (
  quote_code VARCHAR(100), sequence_no INT, reason TEXT NOT NULL, PRIMARY KEY(quote_code,sequence_no), FOREIGN KEY(quote_code) REFERENCES checkout_quotes(quote_code) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Reviews, grants and ledger

CREATE TABLE IF NOT EXISTS reviews (
  review_code VARCHAR(100) PRIMARY KEY, member_code VARCHAR(191) NOT NULL, unit_ref VARCHAR(100) NOT NULL,
  body TEXT, accepted_at DATETIME, rule_version VARCHAR(100), submitted_on DATE, status VARCHAR(100), rating INT CHECK(rating BETWEEN 1 AND 5),
  rewarded BOOLEAN, awarded_on DATE, edit_exception BOOLEAN, reversed BOOLEAN, FOREIGN KEY(member_code) REFERENCES members(member_code), FOREIGN KEY(unit_ref) REFERENCES transaction_items(unit_ref), FOREIGN KEY(rule_version) REFERENCES program_rules(version_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS review_notes (
  review_code VARCHAR(100), sequence_no INT, note TEXT NOT NULL,
  PRIMARY KEY(review_code,sequence_no), FOREIGN KEY(review_code) REFERENCES reviews(review_code) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS point_grants (
  grant_code VARCHAR(191) PRIMARY KEY, member_id BIGINT UNSIGNED NOT NULL, sequence_no INT NOT NULL,
  source VARCHAR(100) NOT NULL, external_reference TEXT, unit_ref VARCHAR(100), order_ref VARCHAR(80), request_code VARCHAR(100),
  expires_on DATE, issued_at DATETIME NOT NULL, issued_points BIGINT UNSIGNED, available_points BIGINT UNSIGNED, held_points BIGINT UNSIGNED,
  expired_points BIGINT UNSIGNED, uncovered_points BIGINT UNSIGNED, revoked BOOLEAN,
  CHECK(source <> 'Purchase' OR expires_on IS NULL),
  CHECK((unit_ref IS NOT NULL)+(order_ref IS NOT NULL)+(request_code IS NOT NULL)+(external_reference IS NOT NULL)<=1),
  UNIQUE(member_id,sequence_no),
  FOREIGN KEY(member_id) REFERENCES members(member_id), FOREIGN KEY(unit_ref) REFERENCES transaction_items(unit_ref), FOREIGN KEY(order_ref) REFERENCES transactions(order_ref),
  FOREIGN KEY(request_code) REFERENCES service_requests(request_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `point_changes` (
  actor_label VARCHAR(191), processed_at DATETIME, channel_label VARCHAR(50),
  grant_code VARCHAR(191) UNIQUE, item_ref VARCHAR(100), external_reference TEXT,
  request_code VARCHAR(100), reason TEXT, tier_id BIGINT UNSIGNED, rule_version VARCHAR(100), reserved_points BIGINT,
  FOREIGN KEY(grant_code) REFERENCES point_grants(grant_code),
  FOREIGN KEY(request_code) REFERENCES service_requests(request_code),
  FOREIGN KEY(item_ref) REFERENCES transaction_items(unit_ref),
  FOREIGN KEY(tier_id) REFERENCES membership_tiers(membership_tier_id),
  FOREIGN KEY(rule_version) REFERENCES program_rules(version_code),
  `change_id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `direct_member_id` BIGINT UNSIGNED DEFAULT NULL,
  `transaction_id` BIGINT UNSIGNED DEFAULT NULL,
  `rule_id` BIGINT UNSIGNED DEFAULT NULL,
  `change_type` varchar(40) NOT NULL,
  `points_amount` BIGINT NOT NULL,
  `change_date` datetime NOT NULL,
  `event_ref` varchar(80) DEFAULT NULL,
  CHECK ((item_ref IS NOT NULL)+(transaction_id IS NOT NULL)+(request_code IS NOT NULL)+(external_reference IS NOT NULL)<=1),
  CHECK ((direct_member_id IS NOT NULL)+(transaction_id IS NOT NULL)+(item_ref IS NOT NULL AND direct_member_id IS NULL)=1),
  PRIMARY KEY (`change_id`),
  UNIQUE KEY `uq_points_ledger_event_ref` (`event_ref`),
  KEY `transaction_id` (`transaction_id`),
  KEY `rule_id` (`rule_id`),
  KEY `direct_member_id` (`direct_member_id`,`change_date`),
  CONSTRAINT `points_ledger_ref_1` FOREIGN KEY (`direct_member_id`) REFERENCES `members` (`member_id`),
  CONSTRAINT `points_ledger_ref_2` FOREIGN KEY (`transaction_id`) REFERENCES `transactions` (`transaction_id`),
  CONSTRAINT `points_ledger_ref_3` FOREIGN KEY (`rule_id`) REFERENCES `calculation_rules` (`rule_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS point_allocations (
  allocation_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, grant_code VARCHAR(191) NOT NULL,
  change_id BIGINT UNSIGNED, transaction_item_id BIGINT UNSIGNED, covered_grant VARCHAR(191), sequence_no INT NOT NULL,
  quantity BIGINT UNSIGNED NOT NULL, expired BOOLEAN, protected BOOLEAN,
  CHECK ((change_id IS NOT NULL)+(transaction_item_id IS NOT NULL)+(covered_grant IS NOT NULL)=1),
  UNIQUE(change_id,sequence_no), UNIQUE(transaction_item_id,sequence_no), UNIQUE(covered_grant,sequence_no),
  FOREIGN KEY(grant_code) REFERENCES point_grants(grant_code),
  FOREIGN KEY(covered_grant) REFERENCES point_grants(grant_code),
  FOREIGN KEY(change_id) REFERENCES point_changes(change_id),
  FOREIGN KEY(transaction_item_id) REFERENCES transaction_items(transaction_item_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS reward_claims (
  redemption_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  reward_id BIGINT UNSIGNED NOT NULL,
  direct_redemption_date DATETIME,
  CHECK ((direct_redemption_date IS NULL) = (change_id IS NOT NULL)),
  direct_member_id BIGINT UNSIGNED,
  direct_channel_id BIGINT UNSIGNED,
  change_id BIGINT UNSIGNED UNIQUE,
  CHECK ((change_id IS NULL AND direct_member_id IS NOT NULL AND direct_channel_id IS NOT NULL)
      OR (change_id IS NOT NULL AND direct_member_id IS NULL AND direct_channel_id IS NULL)),
  FOREIGN KEY (reward_id) REFERENCES rewards(reward_id),
  FOREIGN KEY (direct_member_id) REFERENCES members(member_id),
  FOREIGN KEY (direct_channel_id) REFERENCES sales_channels(sales_channel_id),
  FOREIGN KEY (change_id) REFERENCES point_changes(change_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS discount_claims (
  redemption_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  offer_id BIGINT UNSIGNED,
  direct_transaction_id BIGINT UNSIGNED,
  change_id BIGINT UNSIGNED UNIQUE,
  CHECK ((change_id IS NULL) <> (direct_transaction_id IS NULL)),
  FOREIGN KEY (direct_transaction_id) REFERENCES transactions(transaction_id),
  CHECK ((offer_id IS NULL) = (change_id IS NOT NULL)),
  FOREIGN KEY (offer_id) REFERENCES discount_offers(discount_id),
  FOREIGN KEY (change_id) REFERENCES point_changes(change_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Log, operations and communication

CREATE TABLE IF NOT EXISTS activity_log (
  record_no BIGINT UNSIGNED PRIMARY KEY, reference_code VARCHAR(100) NOT NULL UNIQUE, occurred_at DATETIME NOT NULL,
  actor_label VARCHAR(191), action_name TEXT, subject_reference TEXT, reason TEXT, rule_version VARCHAR(100), admin_id BIGINT UNSIGNED,
  FOREIGN KEY(rule_version) REFERENCES program_rules(version_code), FOREIGN KEY(admin_id) REFERENCES administrators(admin_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS messages (
  message_code VARCHAR(100) PRIMARY KEY, created_at DATETIME, member_code VARCHAR(191) NOT NULL, message_type VARCHAR(100),
  subject_reference VARCHAR(191), channel VARCHAR(100), body TEXT, delivery_status VARCHAR(100), last_attempt DATETIME, attempts INT, promotional BOOLEAN,
  UNIQUE(member_code,message_type,subject_reference,channel), FOREIGN KEY(member_code) REFERENCES members(member_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS alerts (
  alert_id BIGINT UNSIGNED PRIMARY KEY, raised_on DATE NOT NULL, raised_by VARCHAR(191), issue TEXT, subject_reference TEXT,
  resolved_at DATETIME, resolved_by VARCHAR(191), resolution TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS member_access (
  access_id BIGINT UNSIGNED PRIMARY KEY, occurred_at DATETIME, viewer_name VARCHAR(191), member_code VARCHAR(191),
  page VARCHAR(100), FOREIGN KEY(member_code) REFERENCES members(member_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS daily_reconciliations (
  business_day DATE PRIMARY KEY, issue_count INT NOT NULL, order_count INT NOT NULL, change_count INT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS budget_warnings (
  budget_name VARCHAR(100), threshold_percent INT, PRIMARY KEY(budget_name,threshold_percent)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS stock_movements (
  movement_id BIGINT UNSIGNED PRIMARY KEY, sku VARCHAR(100) NOT NULL, store_id BIGINT UNSIGNED NOT NULL, reason TEXT,
  note TEXT, created_at DATETIME, quantity_delta INT, FOREIGN KEY(store_id) REFERENCES sales_channels(sales_channel_id), FOREIGN KEY(sku) REFERENCES products(sku)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS form_submissions (
  submission_code VARCHAR(191) PRIMARY KEY, request_hash CHAR(64) NOT NULL,
  redirect_url TEXT, quote_code VARCHAR(100), CHECK ((redirect_url IS NULL) <> (quote_code IS NULL)),
  FOREIGN KEY(quote_code) REFERENCES checkout_quotes(quote_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS workflow_events (
  event_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, event_type VARCHAR(100) NOT NULL,
  external_reference VARCHAR(100) UNIQUE, occurred_at DATETIME NOT NULL, admin_id BIGINT UNSIGNED, member_id BIGINT UNSIGNED, transaction_id BIGINT UNSIGNED UNIQUE,
  proposal_code VARCHAR(100) UNIQUE, review_code VARCHAR(100) UNIQUE, status VARCHAR(100), reason TEXT, reviewed_by BIGINT UNSIGNED, reviewed_at DATETIME,
  decision_reason TEXT, requested_points BIGINT, sample_count INT, estimated_points BIGINT,
  CHECK ((member_id IS NOT NULL)+(transaction_id IS NOT NULL)+(proposal_code IS NOT NULL)+(review_code IS NOT NULL)=1),
  CHECK(admin_id<>reviewed_by), FOREIGN KEY(admin_id) REFERENCES administrators(admin_id), FOREIGN KEY(member_id) REFERENCES members(member_id), FOREIGN KEY(reviewed_by) REFERENCES administrators(admin_id),
  FOREIGN KEY(transaction_id) REFERENCES transactions(transaction_id),
  FOREIGN KEY(review_code) REFERENCES reviews(review_code), FOREIGN KEY(proposal_code) REFERENCES rule_proposals(proposal_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Read models. Views calculate values that no table stores. Stored historical
-- amounts and states are explained in docs/DATABASE_MODEL.md.

CREATE OR REPLACE SQL SECURITY INVOKER VIEW refund_details AS
 SELECT f.*, COALESCE(f.direct_transaction_id,i.transaction_id) AS transaction_id
 FROM refunds f LEFT JOIN transaction_items i USING(unit_ref);

CREATE OR REPLACE SQL SECURITY INVOKER VIEW item_amounts AS
SELECT i.*,
  CASE WHEN list_price_rsd IS NULL THEN legacy_unit_price WHEN reward_revision IS NOT NULL THEN 0
       ELSE list_price_rsd-discount_rsd-points_used-gift_rsd END AS unit_price,
  CASE WHEN list_price_rsd IS NULL THEN legacy_basis WHEN earns_points THEN list_price_rsd-discount_rsd-points_used ELSE 0 END AS eligible
FROM transaction_items i;
CREATE OR REPLACE SQL SECURITY INVOKER VIEW points_ledger AS
SELECT c.change_id,c.rule_id,c.change_type,c.points_amount,c.change_date,c.event_ref,c.actor_label,
  c.processed_at,c.channel_label,c.grant_code,c.item_ref,c.external_reference,c.request_code,
  c.reason,c.tier_id,c.rule_version,c.reserved_points,c.direct_member_id,
  COALESCE(c.direct_member_id,t.member_id) AS member_id,
  CASE WHEN c.direct_member_id IS NULL THEN t.transaction_id END AS transaction_id
FROM point_changes c LEFT JOIN transaction_items i ON c.item_ref=i.unit_ref
LEFT JOIN transactions t ON t.transaction_id=COALESCE(c.transaction_id,i.transaction_id);
CREATE OR REPLACE SQL SECURITY INVOKER VIEW point_balances AS
SELECT p.*, SUM(points_amount) OVER(PARTITION BY member_id ORDER BY change_id ROWS UNBOUNDED PRECEDING) AS balance_after,
CASE WHEN change_type='Discount' THEN -points_amount ELSE 0 END AS credit_rsd
FROM points_ledger p;

CREATE OR REPLACE SQL SECURITY INVOKER VIEW redeemed_rewards AS
 SELECT r.redemption_id, r.reward_id, COALESCE(r.direct_redemption_date,p.change_date) AS redemption_date,r.change_id,p.transaction_id,
 COALESCE(r.direct_member_id,p.member_id) AS member_id,
 COALESCE(r.direct_channel_id,t.sales_channel_id) AS sales_channel_id
 FROM reward_claims r LEFT JOIN points_ledger p USING(change_id)
 LEFT JOIN transactions t ON t.transaction_id=p.transaction_id;

CREATE OR REPLACE SQL SECURITY INVOKER VIEW redeemed_discounts AS
 SELECT d.redemption_id, COALESCE(d.offer_id,d.redemption_id) AS discount_id, d.change_id, COALESCE(d.direct_transaction_id,p.transaction_id) AS transaction_id
 FROM discount_claims d LEFT JOIN points_ledger p USING(change_id);



CREATE OR REPLACE SQL SECURITY INVOKER VIEW discounts AS
 SELECT discount_id,membership_tier_id,discount_name,discount_percentage,points_required,available_from,available_to
 FROM discount_offers
 UNION ALL
 SELECT d.redemption_id,c.tier_id,CONCAT('Points credit ',c.event_ref),0,-c.points_amount,DATE(c.change_date),DATE(c.change_date)
 FROM discount_claims d JOIN point_changes c USING(change_id);

CREATE OR REPLACE SQL SECURITY INVOKER VIEW event_details AS
SELECT e.*,COALESCE(e.external_reference,e.proposal_code,e.review_code,t.event_ref) AS source_ref,
  COALESCE(e.transaction_id,i.transaction_id) AS related_transaction,
  COALESCE(e.member_id,t.member_id) AS related_member,i.transaction_item_id, r.tier_id AS membership_tier_id,
  r.rate_bps/10000 AS proposed_rate, r.spend_threshold AS proposed_threshold, r.birthday_points AS proposed_birthday,
  e.estimated_points AS estimated_cost
FROM workflow_events e LEFT JOIN reviews v ON v.review_code=e.review_code
LEFT JOIN transaction_items i ON i.unit_ref=v.unit_ref
LEFT JOIN transactions t ON t.transaction_id=COALESCE(e.transaction_id,i.transaction_id)
LEFT JOIN rule_proposals r ON r.proposal_code=e.proposal_code;
CREATE OR REPLACE SQL SECURITY INVOKER VIEW tier_details AS
 SELECT t.*, CONCAT('Eligible delivered spend over 24 months from ',minimum_spend,' RSD') AS `condition`
 FROM membership_tiers t;
INSERT IGNORE INTO loyalty_schema_version(version_no) VALUES(1),(2),(3),(4),(5),(6),(7),(8);
INSERT IGNORE INTO program_rules(version_code,shipping_threshold,spend_months,include_warranty,point_value_rsd) VALUES('2.5',5000,24,1,1);
INSERT IGNORE INTO program_settings(id,active_version) VALUES(1,'2.5');
