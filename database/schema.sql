-- MariaDB / XAMPP. Run this file against the server.
CREATE DATABASE IF NOT EXISTS loyalty_rs CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE loyalty_rs;

CREATE TABLE IF NOT EXISTS Administrators (
  admin_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  admin_first_name VARCHAR(100) NOT NULL,
  admin_last_name VARCHAR(100) NOT NULL,
  admin_email VARCHAR(254) NOT NULL UNIQUE,
  username VARCHAR(150) NULL UNIQUE,
  password_hash VARCHAR(255) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Membership_Tiers (
  membership_tier_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  tier_name VARCHAR(100) NOT NULL UNIQUE,
  `condition` TEXT NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Sales_Channels (
  sales_channel_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  channel_name VARCHAR(150) NOT NULL,
  channel_type VARCHAR(80) NOT NULL,
  sales_channel_address VARCHAR(255) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Members (
  member_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  admin_id BIGINT UNSIGNED NOT NULL,
  membership_tier_id BIGINT UNSIGNED NOT NULL,
  member_first_name VARCHAR(100) NOT NULL,
  member_last_name VARCHAR(100) NOT NULL,
  date_of_birth DATE NULL,
  member_email VARCHAR(254) NOT NULL UNIQUE,
  member_phone VARCHAR(40) NULL,
  member_address VARCHAR(255) NULL,
  join_date DATE NOT NULL,
  account_status VARCHAR(40) NOT NULL,
  membership_status VARCHAR(40) NOT NULL,
  FOREIGN KEY (admin_id) REFERENCES Administrators(admin_id),
  FOREIGN KEY (membership_tier_id) REFERENCES Membership_Tiers(membership_tier_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Membership_Cards (
  card_number VARCHAR(64) PRIMARY KEY,
  member_id BIGINT UNSIGNED NOT NULL,
  issue_date DATE NOT NULL,
  expiration_date DATE NULL,
  FOREIGN KEY (member_id) REFERENCES Members(member_id),
  CHECK (expiration_date IS NULL OR expiration_date >= issue_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS User_Accounts (
  account_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  member_id BIGINT UNSIGNED NOT NULL,
  admin_id BIGINT UNSIGNED NOT NULL,
  username VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_login_date DATETIME NULL,
  FOREIGN KEY (member_id) REFERENCES Members(member_id),
  FOREIGN KEY (admin_id) REFERENCES Administrators(admin_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Calculation_Rules (
  rule_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  membership_tier_id BIGINT UNSIGNED NOT NULL,
  points_per_unit DECIMAL(12,4) NOT NULL,
  FOREIGN KEY (membership_tier_id) REFERENCES Membership_Tiers(membership_tier_id),
  CHECK (points_per_unit >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Discounts (
  discount_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  membership_tier_id BIGINT UNSIGNED NOT NULL,
  discount_name VARCHAR(150) NOT NULL,
  discount_percentage DECIMAL(5,2) NOT NULL,
  points_required BIGINT UNSIGNED NOT NULL,
  available_from DATE NOT NULL,
  available_to DATE NOT NULL,
  FOREIGN KEY (membership_tier_id) REFERENCES Membership_Tiers(membership_tier_id),
  CHECK (discount_percentage BETWEEN 0 AND 100),
  CHECK (available_to >= available_from)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Rewards (
  reward_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  membership_tier_id BIGINT UNSIGNED NOT NULL,
  reward_name VARCHAR(150) NOT NULL,
  points_required BIGINT UNSIGNED NOT NULL,
  valid_from DATE NOT NULL,
  valid_to DATE NOT NULL,
  FOREIGN KEY (membership_tier_id) REFERENCES Membership_Tiers(membership_tier_id),
  CHECK (valid_to >= valid_from)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Transactions (
  transaction_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  member_id BIGINT UNSIGNED NOT NULL,
  sales_channel_id BIGINT UNSIGNED NOT NULL,
  transaction_date DATETIME NOT NULL,
  amount DECIMAL(15,2) NOT NULL,
  transaction_status VARCHAR(40) NOT NULL,
  FOREIGN KEY (member_id) REFERENCES Members(member_id),
  FOREIGN KEY (sales_channel_id) REFERENCES Sales_Channels(sales_channel_id),
  INDEX (member_id, transaction_date),
  CHECK (amount >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Points_Ledger (
  change_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  member_id BIGINT UNSIGNED NOT NULL,
  transaction_id BIGINT UNSIGNED NULL,
  rule_id BIGINT UNSIGNED NULL,
  change_type VARCHAR(40) NOT NULL,
  points_amount BIGINT NOT NULL,
  change_date DATETIME NOT NULL,
  FOREIGN KEY (member_id) REFERENCES Members(member_id),
  FOREIGN KEY (transaction_id) REFERENCES Transactions(transaction_id),
  FOREIGN KEY (rule_id) REFERENCES Calculation_Rules(rule_id),
  INDEX (member_id, change_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Redeemed_Rewards (
  redemption_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  member_id BIGINT UNSIGNED NOT NULL,
  reward_id BIGINT UNSIGNED NOT NULL,
  sales_channel_id BIGINT UNSIGNED NOT NULL,
  redemption_date DATETIME NOT NULL,
  FOREIGN KEY (member_id) REFERENCES Members(member_id),
  FOREIGN KEY (reward_id) REFERENCES Rewards(reward_id),
  FOREIGN KEY (sales_channel_id) REFERENCES Sales_Channels(sales_channel_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Redeemed_Discounts (
  redemption_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  discount_id BIGINT UNSIGNED NOT NULL,
  transaction_id BIGINT UNSIGNED NOT NULL,
  FOREIGN KEY (discount_id) REFERENCES Discounts(discount_id),
  FOREIGN KEY (transaction_id) REFERENCES Transactions(transaction_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Refunds (
  refund_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  transaction_id BIGINT UNSIGNED NOT NULL,
  refund_date DATETIME NOT NULL,
  refund_amount DECIMAL(15,2) NOT NULL,
  FOREIGN KEY (transaction_id) REFERENCES Transactions(transaction_id),
  CHECK (refund_amount > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Reports (
  report_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  admin_id BIGINT UNSIGNED NOT NULL,
  report_type VARCHAR(100) NOT NULL,
  period_from DATE NOT NULL,
  period_to DATE NOT NULL,
  report_created_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (admin_id) REFERENCES Administrators(admin_id),
  CHECK (period_to >= period_from)
) ENGINE=InnoDB;
