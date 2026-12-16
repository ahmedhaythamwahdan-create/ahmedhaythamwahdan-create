-- 01_schema.sql
-- Event & Ticket Booking System
-- Target: MySQL 8.0.16+ (CHECK constraints are enforced from 8.0.16)
-- Engine: InnoDB

DROP DATABASE IF EXISTS event_booking_db;
CREATE DATABASE event_booking_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
USE event_booking_db;

-- 1. VENUES
CREATE TABLE venues (
    venue_id       BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    venue_name     VARCHAR(150) NOT NULL,
    city           VARCHAR(100) NOT NULL,
    address        VARCHAR(255) NOT NULL,
    capacity       INT UNSIGNED NOT NULL,
    PRIMARY KEY (venue_id),
    CONSTRAINT uq_venues_name_city UNIQUE (venue_name, city),
    CONSTRAINT chk_venues_capacity CHECK (capacity > 0)
) ENGINE=InnoDB;

-- 2. USERS
CREATE TABLE users (
    user_id        BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    full_name      VARCHAR(150) NOT NULL,
    email          VARCHAR(254) NOT NULL,
    phone          VARCHAR(30) NULL,
    role           VARCHAR(20) NOT NULL,
    created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT chk_users_role CHECK (role IN ('customer', 'organizer', 'admin'))
) ENGINE=InnoDB;

-- 3. ORGANIZER_PROFILES: each profile belongs to exactly one user.
CREATE TABLE organizer_profiles (
    user_id             BIGINT UNSIGNED NOT NULL,
    organization_name   VARCHAR(180) NOT NULL,
    tax_id              VARCHAR(60) NOT NULL,
    verified_flag       BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (user_id),
    CONSTRAINT uq_organizer_profiles_tax_id UNIQUE (tax_id),
    CONSTRAINT fk_organizer_profiles_user
        FOREIGN KEY (user_id) REFERENCES users (user_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 4. STAFF: supervisor_id points to another staff row (or NULL for top-level staff).
CREATE TABLE staff (
    staff_id        BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    full_name       VARCHAR(150) NOT NULL,
    role_title      VARCHAR(100) NOT NULL,
    email           VARCHAR(254) NOT NULL,
    supervisor_id   BIGINT UNSIGNED NULL,
    PRIMARY KEY (staff_id),
    CONSTRAINT uq_staff_email UNIQUE (email),
    CONSTRAINT chk_staff_not_own_supervisor
        CHECK (supervisor_id IS NULL OR staff_id <> supervisor_id),
    CONSTRAINT fk_staff_supervisor
        FOREIGN KEY (supervisor_id) REFERENCES staff (staff_id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 5. EVENTS
CREATE TABLE events (
    event_id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    venue_id         BIGINT UNSIGNED NOT NULL,
    organizer_id     BIGINT UNSIGNED NOT NULL,
    title            VARCHAR(200) NOT NULL,
    category         VARCHAR(80) NOT NULL,
    start_datetime   DATETIME NOT NULL,
    end_datetime     DATETIME NOT NULL,
    status           VARCHAR(20) NOT NULL DEFAULT 'draft',
    PRIMARY KEY (event_id),
    KEY idx_events_venue_schedule (venue_id, start_datetime, end_datetime),
    KEY idx_events_organizer (organizer_id),
    CONSTRAINT chk_events_valid_period CHECK (end_datetime > start_datetime),
    CONSTRAINT chk_events_status
        CHECK (status IN ('draft', 'published', 'cancelled', 'completed')),
    CONSTRAINT fk_events_venue
        FOREIGN KEY (venue_id) REFERENCES venues (venue_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_events_organizer
        FOREIGN KEY (organizer_id) REFERENCES users (user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 6. TICKET_TIERS
CREATE TABLE ticket_tiers (
    tier_id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    event_id          BIGINT UNSIGNED NOT NULL,
    tier_name         VARCHAR(100) NOT NULL,
    price             DECIMAL(10,2) NOT NULL,
    total_qty         INT UNSIGNED NOT NULL,
    available_qty     INT UNSIGNED NOT NULL,
    max_per_booking   INT UNSIGNED NOT NULL,
    PRIMARY KEY (tier_id),
    CONSTRAINT uq_ticket_tiers_event_name UNIQUE (event_id, tier_name),
    CONSTRAINT chk_ticket_tiers_price CHECK (price >= 0),
    CONSTRAINT chk_ticket_tiers_quantities
        CHECK (total_qty > 0 AND available_qty <= total_qty),
    CONSTRAINT chk_ticket_tiers_booking_limit
        CHECK (max_per_booking > 0),
    CONSTRAINT fk_ticket_tiers_event
        FOREIGN KEY (event_id) REFERENCES events (event_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 7. BOOKINGS
CREATE TABLE bookings (
    booking_id      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id         BIGINT UNSIGNED NOT NULL,
    event_id        BIGINT UNSIGNED NOT NULL,
    booking_date    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    promo_code      VARCHAR(50) NULL,
    total_amount    DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    status          VARCHAR(20) NOT NULL DEFAULT 'pending',
    PRIMARY KEY (booking_id),
    KEY idx_bookings_user (user_id),
    KEY idx_bookings_event (event_id),
    CONSTRAINT chk_bookings_total CHECK (total_amount >= 0),
    CONSTRAINT chk_bookings_status
        CHECK (status IN ('pending', 'confirmed', 'cancelled', 'expired', 'refunded')),
    CONSTRAINT fk_bookings_user
        FOREIGN KEY (user_id) REFERENCES users (user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_bookings_event
        FOREIGN KEY (event_id) REFERENCES events (event_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 8. BOOKING_ITEMS
CREATE TABLE booking_items (
    booking_item_id   BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    booking_id        BIGINT UNSIGNED NOT NULL,
    tier_id           BIGINT UNSIGNED NOT NULL,
    quantity          INT UNSIGNED NOT NULL,
    unit_price        DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (booking_item_id),
    CONSTRAINT uq_booking_items_booking_tier UNIQUE (booking_id, tier_id),
    CONSTRAINT chk_booking_items_quantity CHECK (quantity > 0),
    CONSTRAINT chk_booking_items_unit_price CHECK (unit_price >= 0),
    CONSTRAINT fk_booking_items_booking
        FOREIGN KEY (booking_id) REFERENCES bookings (booking_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_booking_items_tier
        FOREIGN KEY (tier_id) REFERENCES ticket_tiers (tier_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 9. ADDONS
CREATE TABLE addons (
    addon_id       BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    addon_name     VARCHAR(150) NOT NULL,
    price          DECIMAL(10,2) NOT NULL,
    stock_qty      INT UNSIGNED NOT NULL,
    PRIMARY KEY (addon_id),
    CONSTRAINT uq_addons_name UNIQUE (addon_name),
    CONSTRAINT chk_addons_price CHECK (price >= 0)
) ENGINE=InnoDB;

-- 10. BOOKING_ADDONS: bridge table implementing the M:N relationship.
CREATE TABLE booking_addons (
    booking_id    BIGINT UNSIGNED NOT NULL,
    addon_id      BIGINT UNSIGNED NOT NULL,
    quantity      INT UNSIGNED NOT NULL,
    unit_price    DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (booking_id, addon_id),
    CONSTRAINT chk_booking_addons_quantity CHECK (quantity > 0),
    CONSTRAINT chk_booking_addons_unit_price CHECK (unit_price >= 0),
    CONSTRAINT fk_booking_addons_booking
        FOREIGN KEY (booking_id) REFERENCES bookings (booking_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_booking_addons_addon
        FOREIGN KEY (addon_id) REFERENCES addons (addon_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- IMPORTANT APPLICATION TRANSACTION REQUIREMENTS:
-- A) Prevent venue schedule overlaps by serializing schedule changes for a venue:
--    START TRANSACTION; SELECT venue_id FROM venues WHERE venue_id=? FOR UPDATE;
--    Then test for an existing event where start_datetime < new_end
--    AND end_datetime > new_start (excluding the event being edited).
--    Reject if one exists; otherwise INSERT/UPDATE and COMMIT.
-- B) For ticket purchases, lock the relevant ticket_tiers row(s) FOR UPDATE,
--    verify requested quantity <= available_qty and <= max_per_booking,
--    decrement available_qty, create booking + booking_items, then COMMIT.
--    Roll back all changes on any failure. Validate aggregate quantity per tier.
-- C) For add-ons, lock addons rows FOR UPDATE, check stock_qty, decrement stock,
--    and insert booking_addons in the same transaction.
-- D) On cancellation/refund, restore ticket/add-on inventory exactly once, in the
--    same transaction as the status change. Prevent duplicate restoration by
--    checking the prior status while holding the booking row FOR UPDATE.
-- E) Validate that each booking_item tier belongs to the same event as its
--    booking; this cross-table rule needs transaction/application validation
--    (or an additional trigger/schema redesign). Also validate organizer role
--    and staff hierarchy cycles in application logic.

[executed on device: wahdans-MacBook-Air.local (c256ef3f-77ab-4c39-9287-ae133c8606e0)]