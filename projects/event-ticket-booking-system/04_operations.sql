/* =====================================================================
   04_operations.sql  --  Requirement 3: Everyday Operations, Transactions,
                          Rollbacks and Referential Actions
   Event & Ticket Booking System | MySQL 8.0.16+ | InnoDB
   Run AFTER 01_schema.sql and 02_seed_data.sql (Member 2's versions).

   HOW TO USE
   * Run the script section by section. Every operation has a BEFORE block,
     the OPERATION itself, and an AFTER block: screenshot BEFORE and AFTER.
   * Part 2.2 / 2.3 contain statements that are SUPPOSED to fail (ERROR 1451).
     Run those one statement at a time (Workbench: Ctrl+Enter), or start the
     CLI with `mysql --force`, so the error does not stop the whole script.
   * Operations change data. To repeat the demo, rebuild the database by
     running 01_schema.sql and 02_seed_data.sql again.

   CONVENTIONS TAKEN FROM THE SCHEMA
   * bookings.status: 'pending','confirmed','cancelled','expired','refunded'.
     Pending and confirmed bookings HOLD stock; cancelled ones have released it
     (same inventory rule as 02_seed_data.sql).
   * There is no promo table: the 4 promo codes used in the seed data are
     mapped to their discount inside sp_apply_promo
     (SUMMER10=10%, EARLY15=15%, STUDENT20=20%, WELCOME5=5%).
   * booking_items.unit_price / booking_addons.unit_price are price snapshots,
     so a later price change (Operation 5) never alters old bookings.
   ===================================================================== */

USE event_booking_db;

/* ---------------------------------------------------------------------
   DEMO PARAMETERS (all taken from the seed data)
   --------------------------------------------------------------------- */
SET @event_id  = 9;    -- Egypt Basketball Super Cup Final (published)
SET @tier_up   = 20;   -- Upper Tier   (event 9, price 200,  max 8 per booking)
SET @tier_low  = 21;   -- Lower Tier   (event 9, price 450,  max 6 per booking)
SET @tier_crt  = 22;   -- Courtside    (event 9, only 2 seats left, max 4)
SET @user_op1  = 24;   -- Habiba Osama   (registered, no bookings yet)
SET @user_op4  = 25;   -- Seif Abdelrahman (registered, no bookings yet)
SET @cancel_id = 34;   -- confirmed booking (event 11) with tickets AND add-ons
SET @addon_bt  = 10;   -- Backstage Tour: stock 20, never ordered

/* ---------------------------------------------------------------------
   STORED PROCEDURES
   Procedures are used because MySQL only allows IF / SIGNAL / SAVEPOINT
   logic inside stored programs. Each one owns its own transaction and has
   an EXIT HANDLER that rolls back on ANY SQL error and re-raises it.
   --------------------------------------------------------------------- */
DELIMITER $$

/* OP 1 -- place and confirm a two-tier ticket booking, atomically ------- */
DROP PROCEDURE IF EXISTS sp_place_booking $$
CREATE PROCEDURE sp_place_booking(
  IN  p_user    BIGINT UNSIGNED, IN p_event  BIGINT UNSIGNED,
  IN  p_tier_a  BIGINT UNSIGNED, IN p_qty_a  INT UNSIGNED,
  IN  p_tier_b  BIGINT UNSIGNED, IN p_qty_b  INT UNSIGNED,
  OUT p_booking_id BIGINT UNSIGNED)
BEGIN
  DECLARE v_ev_status VARCHAR(20) DEFAULT NULL;
  DECLARE v_avail_a INT UNSIGNED DEFAULT NULL;  DECLARE v_max_a INT UNSIGNED DEFAULT NULL;
  DECLARE v_avail_b INT UNSIGNED DEFAULT NULL;  DECLARE v_max_b INT UNSIGNED DEFAULT NULL;

  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN ROLLBACK; RESIGNAL; END;

  START TRANSACTION;

  SELECT status INTO v_ev_status FROM events WHERE event_id = p_event;
  IF v_ev_status IS NULL OR v_ev_status <> 'published' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Event not found or not open for booking';
  END IF;
  IF p_tier_a = p_tier_b THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Use two different tiers';
  END IF;

  -- Lock both tier rows (also proves each tier belongs to THIS event: rule E)
  SELECT available_qty, max_per_booking INTO v_avail_a, v_max_a
    FROM ticket_tiers WHERE tier_id = p_tier_a AND event_id = p_event FOR UPDATE;
  SELECT available_qty, max_per_booking INTO v_avail_b, v_max_b
    FROM ticket_tiers WHERE tier_id = p_tier_b AND event_id = p_event FOR UPDATE;

  IF v_avail_a IS NULL OR v_avail_b IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Tier does not belong to this event';
  END IF;
  IF p_qty_a = 0 OR p_qty_b = 0 OR p_qty_a > v_max_a OR p_qty_b > v_max_b THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Quantity violates max_per_booking';
  END IF;
  IF p_qty_a > v_avail_a OR p_qty_b > v_avail_b THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient tickets available';
  END IF;

  INSERT INTO bookings (user_id, event_id, status, total_amount)
  VALUES (p_user, p_event, 'pending', 0);
  SET p_booking_id = LAST_INSERT_ID();

  INSERT INTO booking_items (booking_id, tier_id, quantity, unit_price)
  SELECT p_booking_id, tier_id, p_qty_a, price FROM ticket_tiers WHERE tier_id = p_tier_a;
  INSERT INTO booking_items (booking_id, tier_id, quantity, unit_price)
  SELECT p_booking_id, tier_id, p_qty_b, price FROM ticket_tiers WHERE tier_id = p_tier_b;

  UPDATE ticket_tiers SET available_qty = available_qty - p_qty_a WHERE tier_id = p_tier_a;
  UPDATE ticket_tiers SET available_qty = available_qty - p_qty_b WHERE tier_id = p_tier_b;

  -- total comes from the child rows, then the booking is confirmed
  UPDATE bookings
     SET total_amount = (SELECT SUM(quantity * unit_price)
                           FROM booking_items WHERE booking_id = p_booking_id),
         status = 'confirmed'
   WHERE booking_id = p_booking_id;

  COMMIT;
END $$

/* OP 2 -- cancel a booking and give tickets + add-ons back, exactly once  */
DROP PROCEDURE IF EXISTS sp_cancel_booking $$
CREATE PROCEDURE sp_cancel_booking(IN p_booking BIGINT UNSIGNED)
BEGIN
  DECLARE v_status VARCHAR(20) DEFAULT NULL;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN ROLLBACK; RESIGNAL; END;

  START TRANSACTION;

  -- Row lock + status check = stock can never be restored twice (rule 12)
  SELECT status INTO v_status FROM bookings WHERE booking_id = p_booking FOR UPDATE;
  IF v_status IS NULL OR v_status NOT IN ('confirmed','pending') THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'Only a confirmed/pending booking can be cancelled';
  END IF;

  -- booking_items has UNIQUE (booking_id, tier_id): one row per tier, so the
  -- joined UPDATE adds back each quantity exactly once
  UPDATE ticket_tiers t
    JOIN booking_items bi ON bi.tier_id = t.tier_id
     SET t.available_qty = t.available_qty + bi.quantity
   WHERE bi.booking_id = p_booking;

  UPDATE addons a
    JOIN booking_addons ba ON ba.addon_id = a.addon_id
     SET a.stock_qty = a.stock_qty + ba.quantity
   WHERE ba.booking_id = p_booking;

  UPDATE bookings SET status = 'cancelled' WHERE booking_id = p_booking;

  COMMIT;
END $$

/* OP 3 -- FULL rollback: shortage is detected MIDWAY, after rows were
           already inserted, and everything is undone ------------------- */
DROP PROCEDURE IF EXISTS sp_full_rollback_demo $$
CREATE PROCEDURE sp_full_rollback_demo(
  IN p_user BIGINT UNSIGNED, IN p_event BIGINT UNSIGNED,
  IN p_tier BIGINT UNSIGNED, IN p_qty INT UNSIGNED)
BEGIN
  DECLARE v_avail INT UNSIGNED DEFAULT NULL;
  DECLARE v_booking BIGINT UNSIGNED;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN ROLLBACK; RESIGNAL; END;

  START TRANSACTION;

  INSERT INTO bookings (user_id, event_id, status, total_amount)
  VALUES (p_user, p_event, 'pending', 0);
  SET v_booking = LAST_INSERT_ID();

  INSERT INTO booking_items (booking_id, tier_id, quantity, unit_price)
  SELECT v_booking, tier_id, p_qty, price FROM ticket_tiers
   WHERE tier_id = p_tier AND event_id = p_event;

  -- screenshot-friendly: the uncommitted rows are visible INSIDE the transaction
  SELECT 'INSIDE TXN (not committed yet)' AS stage, v_booking AS booking_id,
         (SELECT COUNT(*) FROM booking_items WHERE booking_id = v_booking) AS items_inserted;

  SELECT available_qty INTO v_avail FROM ticket_tiers WHERE tier_id = p_tier FOR UPDATE;

  IF v_avail IS NULL OR v_avail < p_qty THEN
    ROLLBACK;     -- undoes the bookings + booking_items inserts
    SELECT 'ROLLBACK executed: not enough tickets' AS result,
           p_qty AS requested, v_avail AS available;
  ELSE
    UPDATE ticket_tiers SET available_qty = available_qty - p_qty WHERE tier_id = p_tier;
    UPDATE bookings
       SET status = 'confirmed',
           total_amount = (SELECT SUM(quantity*unit_price) FROM booking_items
                            WHERE booking_id = v_booking)
     WHERE booking_id = v_booking;
    COMMIT;
    SELECT 'COMMITTED (stock was sufficient)' AS result;
  END IF;
END $$

/* OP 4 -- PARTIAL rollback with SAVEPOINT: tickets stay, add-on is undone */
DROP PROCEDURE IF EXISTS sp_partial_rollback_demo $$
CREATE PROCEDURE sp_partial_rollback_demo(
  IN p_user BIGINT UNSIGNED, IN p_event BIGINT UNSIGNED,
  IN p_tier BIGINT UNSIGNED, IN p_qty INT UNSIGNED,
  IN p_addon BIGINT UNSIGNED, IN p_addon_qty INT UNSIGNED,
  OUT p_booking_id BIGINT UNSIGNED)
BEGIN
  DECLARE v_avail INT UNSIGNED DEFAULT NULL;
  DECLARE v_max   INT UNSIGNED DEFAULT NULL;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN ROLLBACK; RESIGNAL; END;

  START TRANSACTION;

  SELECT available_qty, max_per_booking INTO v_avail, v_max
    FROM ticket_tiers WHERE tier_id = p_tier AND event_id = p_event FOR UPDATE;
  IF v_avail IS NULL OR p_qty = 0 OR p_qty > v_max OR p_qty > v_avail THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Tickets unavailable or quantity not allowed';
  END IF;

  INSERT INTO bookings (user_id, event_id, status, total_amount)
  VALUES (p_user, p_event, 'pending', 0);
  SET p_booking_id = LAST_INSERT_ID();

  INSERT INTO booking_items (booking_id, tier_id, quantity, unit_price)
  SELECT p_booking_id, tier_id, p_qty, price FROM ticket_tiers WHERE tier_id = p_tier;
  UPDATE ticket_tiers SET available_qty = available_qty - p_qty WHERE tier_id = p_tier;

  SAVEPOINT after_tickets;

  -- Attempt the add-on: insert the bridge row, then take stock with a guarded
  -- UPDATE. If stock is too low no row is touched (ROW_COUNT() = 0).
  INSERT INTO booking_addons (booking_id, addon_id, quantity, unit_price)
  SELECT p_booking_id, addon_id, p_addon_qty, price FROM addons WHERE addon_id = p_addon;

  UPDATE addons SET stock_qty = stock_qty - p_addon_qty
   WHERE addon_id = p_addon AND stock_qty >= p_addon_qty;

  IF ROW_COUNT() = 0 THEN
    ROLLBACK TO SAVEPOINT after_tickets;   -- removes ONLY the booking_addons row
    SELECT 'Add-on out of stock: rolled back to SAVEPOINT after_tickets' AS note;
  END IF;

  UPDATE bookings
     SET total_amount =
           (SELECT COALESCE(SUM(quantity*unit_price),0) FROM booking_items  WHERE booking_id = p_booking_id)
         + (SELECT COALESCE(SUM(quantity*unit_price),0) FROM booking_addons WHERE booking_id = p_booking_id),
         status = 'confirmed'
   WHERE booking_id = p_booking_id;

  COMMIT;     -- the ticket booking is saved cleanly
END $$

/* OP 6 -- apply a promo code and recalculate total from the child rows --- */
DROP PROCEDURE IF EXISTS sp_apply_promo $$
CREATE PROCEDURE sp_apply_promo(IN p_booking BIGINT UNSIGNED, IN p_code VARCHAR(50))
BEGIN
  DECLARE v_pct DECIMAL(5,2) DEFAULT NULL;
  DECLARE v_status VARCHAR(20) DEFAULT NULL;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN ROLLBACK; RESIGNAL; END;

  SET v_pct = CASE UPPER(p_code)
                WHEN 'SUMMER10'  THEN 10 WHEN 'EARLY15' THEN 15
                WHEN 'STUDENT20' THEN 20 WHEN 'WELCOME5' THEN 5
                ELSE NULL END;
  IF v_pct IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Invalid promo code';
  END IF;

  START TRANSACTION;

  SELECT status INTO v_status FROM bookings WHERE booking_id = p_booking FOR UPDATE;
  IF v_status IS NULL OR v_status NOT IN ('pending','confirmed') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Promo can only be applied to an active booking';
  END IF;

  -- Recomputed from the children every time, so applying twice never stacks
  UPDATE bookings
     SET promo_code = UPPER(p_code),
         total_amount = ROUND((
           (SELECT COALESCE(SUM(quantity*unit_price),0) FROM booking_items  WHERE booking_id = p_booking)
         + (SELECT COALESCE(SUM(quantity*unit_price),0) FROM booking_addons WHERE booking_id = p_booking)
         ) * (1 - v_pct/100), 2)
   WHERE booking_id = p_booking;

  COMMIT;
END $$

DELIMITER ;

/* =====================================================================
   OPERATION 1 : Place and confirm a multi-tier booking
                 (Habiba buys 2 Upper Tier + 2 Lower Tier for event 9)
   ===================================================================== */
-- BEFORE
SELECT tier_id, tier_name, price, total_qty, available_qty
  FROM ticket_tiers WHERE tier_id IN (@tier_up, @tier_low);
SELECT booking_id, user_id, status, total_amount
  FROM bookings WHERE user_id = @user_op1;                    -- expect empty

-- OPERATION
CALL sp_place_booking(@user_op1, @event_id, @tier_up, 2, @tier_low, 2, @booking_op1);
SELECT @booking_op1 AS new_booking_id;

-- AFTER
SELECT tier_id, tier_name, price, total_qty, available_qty
  FROM ticket_tiers WHERE tier_id IN (@tier_up, @tier_low);   -- each down by 2
SELECT booking_id, user_id, status, total_amount
  FROM bookings WHERE booking_id = @booking_op1;              -- confirmed, 1300.00
SELECT booking_item_id, booking_id, tier_id, quantity, unit_price,
       quantity * unit_price AS line_total
  FROM booking_items WHERE booking_id = @booking_op1;

/* =====================================================================
   OPERATION 2 : Cancel an existing confirmed booking (seed booking 34)
                 and restore ticket + add-on stock
   ===================================================================== */
-- BEFORE
SELECT booking_id, user_id, status, total_amount FROM bookings WHERE booking_id = @cancel_id;
SELECT bi.tier_id, t.tier_name, bi.quantity AS qty_in_booking, t.available_qty
  FROM booking_items bi JOIN ticket_tiers t ON t.tier_id = bi.tier_id
 WHERE bi.booking_id = @cancel_id;
SELECT ba.addon_id, a.addon_name, ba.quantity AS qty_in_booking, a.stock_qty
  FROM booking_addons ba JOIN addons a ON a.addon_id = ba.addon_id
 WHERE ba.booking_id = @cancel_id;

-- OPERATION
CALL sp_cancel_booking(@cancel_id);

-- AFTER (status cancelled; available_qty / stock_qty each increased by qty_in_booking)
SELECT booking_id, user_id, status, total_amount FROM bookings WHERE booking_id = @cancel_id;
SELECT bi.tier_id, t.tier_name, bi.quantity AS qty_in_booking, t.available_qty
  FROM booking_items bi JOIN ticket_tiers t ON t.tier_id = bi.tier_id
 WHERE bi.booking_id = @cancel_id;
SELECT ba.addon_id, a.addon_name, ba.quantity AS qty_in_booking, a.stock_qty
  FROM booking_addons ba JOIN addons a ON a.addon_id = ba.addon_id
 WHERE ba.booking_id = @cancel_id;

-- Negative test: cancelling again must fail (stock is NOT restored twice)
-- Expect: ERROR 1644 (45000): Only a confirmed/pending booking can be cancelled
-- CALL sp_cancel_booking(@cancel_id);

/* =====================================================================
   OPERATION 3 : FULL ROLLBACK
                 Courtside (tier 22) has only 2 seats left; request 3
   ===================================================================== */
-- BEFORE
SELECT tier_id, tier_name, total_qty, available_qty FROM ticket_tiers WHERE tier_id = @tier_crt;
SELECT (SELECT COUNT(*) FROM bookings)      AS bookings_count,
       (SELECT COUNT(*) FROM booking_items) AS booking_items_count;

-- OPERATION (the procedure shows the rows INSIDE the txn, then rolls back)
CALL sp_full_rollback_demo(@user_op1, @event_id, @tier_crt, 3);

-- AFTER: both counts are identical to BEFORE => nothing was saved
SELECT tier_id, tier_name, total_qty, available_qty FROM ticket_tiers WHERE tier_id = @tier_crt;
SELECT (SELECT COUNT(*) FROM bookings)      AS bookings_count,
       (SELECT COUNT(*) FROM booking_items) AS booking_items_count;
-- Note: AUTO_INCREMENT still advances after a rollback. Gaps in booking_id
-- are normal InnoDB behaviour; no data is saved.

/* =====================================================================
   OPERATION 4 : PARTIAL ROLLBACK with SAVEPOINT
                 Seif books 2 Lower Tier seats, then asks for 25 Backstage
                 Tours (only 20 in stock) -> add-on step is rolled back,
                 the ticket booking is committed.
   ===================================================================== */
-- BEFORE
SELECT tier_id, tier_name, available_qty FROM ticket_tiers WHERE tier_id = @tier_low;
SELECT addon_id, addon_name, price, stock_qty FROM addons WHERE addon_id = @addon_bt;

-- OPERATION
CALL sp_partial_rollback_demo(@user_op4, @event_id, @tier_low, 2, @addon_bt, 25, @booking_op4);
SELECT @booking_op4 AS new_booking_id;

-- AFTER
SELECT booking_id, user_id, status, total_amount
  FROM bookings WHERE booking_id = @booking_op4;               -- confirmed, 900.00
SELECT * FROM booking_items  WHERE booking_id = @booking_op4;  -- tickets kept
SELECT * FROM booking_addons WHERE booking_id = @booking_op4;  -- empty set (add-on undone)
SELECT tier_id, tier_name, available_qty FROM ticket_tiers WHERE tier_id = @tier_low;  -- reduced by 2
SELECT addon_id, addon_name, stock_qty FROM addons WHERE addon_id = @addon_bt;         -- still 20

/* =====================================================================
   OPERATION 5 : Query-driven price update
                 +10% on tiers whose active sales (confirmed + pending
                 bookings) in booking_items exceed @sold_threshold.
   ===================================================================== */
SET @sold_threshold = 9;

-- BEFORE: qualifying tiers with their current price
SELECT t.tier_id, t.tier_name, t.price AS old_price, s.total_sold
  FROM ticket_tiers t
  JOIN (SELECT bi.tier_id, SUM(bi.quantity) AS total_sold
          FROM booking_items bi
          JOIN bookings b ON b.booking_id = bi.booking_id
         WHERE b.status IN ('confirmed','pending')
         GROUP BY bi.tier_id
        HAVING SUM(bi.quantity) > @sold_threshold) s ON s.tier_id = t.tier_id
 ORDER BY t.tier_id;

-- OPERATION
START TRANSACTION;
UPDATE ticket_tiers t
  JOIN (SELECT bi.tier_id, SUM(bi.quantity) AS total_sold
          FROM booking_items bi
          JOIN bookings b ON b.booking_id = bi.booking_id
         WHERE b.status IN ('confirmed','pending')
         GROUP BY bi.tier_id
        HAVING SUM(bi.quantity) > @sold_threshold) s ON s.tier_id = t.tier_id
   SET t.price = ROUND(t.price * 1.10, 2);
SELECT ROW_COUNT() AS tiers_updated;
COMMIT;

-- AFTER: same tiers, new_price = old_price * 1.10
SELECT t.tier_id, t.tier_name, t.price AS new_price, s.total_sold
  FROM ticket_tiers t
  JOIN (SELECT bi.tier_id, SUM(bi.quantity) AS total_sold
          FROM booking_items bi
          JOIN bookings b ON b.booking_id = bi.booking_id
         WHERE b.status IN ('confirmed','pending')
         GROUP BY bi.tier_id
        HAVING SUM(bi.quantity) > @sold_threshold) s ON s.tier_id = t.tier_id
 ORDER BY t.tier_id;
-- Run this once per demo (a second run would add another 10% on top).
-- Existing bookings keep their old unit_price snapshot (see Operation 6).

/* =====================================================================
   OPERATION 6 : Apply a valid promo code and recalculate bookings.total_amount
                 from booking_items + booking_addons (booking from Op 4)
   ===================================================================== */
-- BEFORE
SELECT booking_id, promo_code, status, total_amount FROM bookings WHERE booking_id = @booking_op4;
SELECT (SELECT COALESCE(SUM(quantity*unit_price),0) FROM booking_items  WHERE booking_id = @booking_op4)
     + (SELECT COALESCE(SUM(quantity*unit_price),0) FROM booking_addons WHERE booking_id = @booking_op4)
       AS children_subtotal;

-- OPERATION: STUDENT20 = 20% off
CALL sp_apply_promo(@booking_op4, 'STUDENT20');

-- AFTER: total_amount = children_subtotal * 0.80, promo_code = STUDENT20
SELECT booking_id, promo_code, status, total_amount FROM bookings WHERE booking_id = @booking_op4;

-- Negative test (expect ERROR 1644: Invalid promo code):
-- CALL sp_apply_promo(@booking_op4, 'FAKECODE');

/* =====================================================================
   PART 2 : REFERENTIAL ACTIONS  (rules defined in 01_schema.sql)
   ===================================================================== */
-- 2.0 The rules actually stored in the database (screenshot this)
SELECT TABLE_NAME, CONSTRAINT_NAME, REFERENCED_TABLE_NAME, UPDATE_RULE, DELETE_RULE
  FROM information_schema.REFERENTIAL_CONSTRAINTS
 WHERE CONSTRAINT_SCHEMA = DATABASE()
 ORDER BY TABLE_NAME, CONSTRAINT_NAME;

-- 2.1 ON DELETE CASCADE : deleting a cancelled booking removes its children.
--     Booking 6 is 'cancelled' and has 1 item + 1 add-on. Rolled back afterwards.
START TRANSACTION;
-- BEFORE
SELECT 'bookings' AS tbl, COUNT(*) AS rows_found FROM bookings        WHERE booking_id = 6
UNION ALL SELECT 'booking_items',  COUNT(*) FROM booking_items  WHERE booking_id = 6
UNION ALL SELECT 'booking_addons', COUNT(*) FROM booking_addons WHERE booking_id = 6;
-- OPERATION (only draft-like / cancelled bookings may be deleted)
DELETE FROM bookings WHERE booking_id = 6 AND status IN ('pending','cancelled');
-- AFTER: all three counts are 0 => children were deleted automatically
SELECT 'bookings' AS tbl, COUNT(*) AS rows_found FROM bookings        WHERE booking_id = 6
UNION ALL SELECT 'booking_items',  COUNT(*) FROM booking_items  WHERE booking_id = 6
UNION ALL SELECT 'booking_addons', COUNT(*) FROM booking_addons WHERE booking_id = 6;
ROLLBACK;   -- restore the data for the remaining demos
SELECT COUNT(*) AS bookings_6_restored FROM bookings WHERE booking_id = 6;   -- 1

-- 2.2 ON DELETE RESTRICT : a venue with historical bookings cannot be deleted.
--     Venue 4 hosts events 1 and 11, which have bookings (events.venue_id RESTRICT).
--     Expect: ERROR 1451 (23000): Cannot delete or update a parent row:
--             a foreign key constraint fails (... fk_events_venue ...)
SELECT venue_id, venue_name FROM venues WHERE venue_id = 4;     -- BEFORE
DELETE FROM venues WHERE venue_id = 4;                          -- fails
SELECT venue_id, venue_name FROM venues WHERE venue_id = 4;     -- AFTER: still there

-- 2.3 ON DELETE RESTRICT : a user with historical bookings cannot be deleted.
--     Expect: ERROR 1451 (23000) ... fk_bookings_user ...
SELECT user_id, full_name FROM users WHERE user_id = 14;        -- BEFORE
DELETE FROM users WHERE user_id = 14;                           -- fails
SELECT user_id, full_name FROM users WHERE user_id = 14;        -- AFTER: still there

-- 2.4 ON UPDATE CASCADE : changing a parent key updates the children.
--     Rolled back afterwards so the real IDs stay unchanged.
START TRANSACTION;
SELECT booking_id, user_id FROM bookings WHERE user_id = 14;    -- BEFORE (user_id 14)
UPDATE users SET user_id = 1014 WHERE user_id = 14;
SELECT booking_id, user_id FROM bookings WHERE user_id = 1014;  -- AFTER: same bookings, new key
ROLLBACK;
SELECT user_id, full_name FROM users WHERE user_id = 14;        -- back to 14

[executed on device: wahdans-MacBook-Air.local (c256ef3f-77ab-4c39-9287-ae133c8606e0)]