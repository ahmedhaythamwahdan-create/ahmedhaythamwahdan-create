-- ============================================================================
-- 06_reports_part2.sql
-- Member 5 — Requirement 4 (Part B): Advanced Manager Reports, Queries 14-26
-- Event & Ticket Booking System — MySQL 8.0.16+ (InnoDB)
-- Run AFTER: 01_schema.sql and 02_seed_data.sql (03/04/05 may also have run).
--
-- Conventions used in every report (same literals as the schema):
--   * "Revenue" / "spend" counts CONFIRMED bookings only
--     (bookings.status = 'confirmed'); pending, cancelled, expired and refunded
--     bookings are not money the business has actually earned.
--   * Ticket revenue = SUM(booking_items.quantity * booking_items.unit_price),
--     i.e. the price snapshot stored at purchase time.
--   * Sell-through % = tickets held / total tickets
--     = SUM(total_qty - available_qty) / SUM(total_qty).
--
-- Coverage map (course requirement -> queries)
--   Compared against group average / max / min / total ... 14, 15, 16
--   Highest, lowest, top-ranked per category (windows) ... 17, 18, 19
--   Correlated subqueries ................................ 20, 21, 22
--   Non-correlated subqueries ............................ 23, 24, 25, 26
--   Multi-level nesting (3+ SELECT levels) ............... 25 (5 levels), 26 (4 levels)
-- ============================================================================

USE event_booking_db;

-- ============================================================================
-- QUERY 14 — COMPARED AGAINST GROUP AVERAGE
-- Business question: "Which ticket tiers are priced above the average tier
-- price of their own event, and by how much?"
-- ============================================================================
SELECT e.title                                   AS event_title,
       tt.tier_name                              AS ticket_tier,
       tt.price                                  AS tier_price,
       ea.avg_tier_price                         AS event_avg_tier_price,
       ROUND(tt.price - ea.avg_tier_price, 2)    AS above_avg_by
FROM ticket_tiers AS tt
INNER JOIN events AS e ON e.event_id = tt.event_id
INNER JOIN (SELECT event_id,
                   ROUND(AVG(price), 2) AS avg_tier_price
            FROM ticket_tiers
            GROUP BY event_id) AS ea
        ON ea.event_id = tt.event_id
WHERE tt.price > ea.avg_tier_price
ORDER BY e.event_id, tt.price DESC;

-- ============================================================================
-- QUERY 15 — COMPARED AGAINST GROUP AVERAGE AND MAXIMUM
-- Business question: "Which confirmed bookings were bigger than the average
-- confirmed booking of the same event, and how close are they to that
-- event's largest booking?"
-- ============================================================================
SELECT e.title                                      AS event_title,
       b.booking_id                                 AS booking_id,
       u.full_name                                  AS customer_name,
       b.total_amount                               AS booking_total,
       es.avg_booking                               AS event_avg_booking,
       es.max_booking                               AS event_max_booking,
       ROUND(b.total_amount * 100 / es.max_booking, 1) AS pct_of_event_max
FROM bookings AS b
INNER JOIN users  AS u ON u.user_id  = b.user_id
INNER JOIN events AS e ON e.event_id = b.event_id
INNER JOIN (SELECT event_id,
                   ROUND(AVG(total_amount), 2) AS avg_booking,
                   MAX(total_amount)           AS max_booking
            FROM bookings
            WHERE status = 'confirmed'
            GROUP BY event_id) AS es
        ON es.event_id = b.event_id
WHERE b.status = 'confirmed'
  AND b.total_amount > es.avg_booking
ORDER BY e.event_id, b.total_amount DESC;

-- ============================================================================
-- QUERY 16 — COMPARED AGAINST GROUP TOTAL, AVERAGE, MAXIMUM AND MINIMUM
-- Business question: "For every add-on, how many units did confirmed
-- bookings buy, what share of total add-on revenue does it bring, and is it
-- the best seller, the worst seller, above or below the average add-on?"
-- (Add-ons never ordered count as 0 units.)
-- ============================================================================
WITH addon_sales AS (
    SELECT a.addon_id,
           a.addon_name,
           COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN ba.quantity END), 0)                AS units_sold,
           COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN ba.quantity * ba.unit_price END), 0) AS addon_revenue
    FROM addons AS a
    LEFT JOIN booking_addons AS ba ON ba.addon_id  = a.addon_id
    LEFT JOIN bookings       AS b  ON b.booking_id = ba.booking_id
    GROUP BY a.addon_id, a.addon_name
),
totals AS (
    SELECT SUM(addon_revenue)        AS total_revenue,
           AVG(units_sold)           AS avg_units,
           MAX(units_sold)           AS max_units,
           MIN(units_sold)           AS min_units
    FROM addon_sales
)
SELECT s.addon_name                                         AS addon_name,
       s.units_sold                                         AS units_sold,
       s.addon_revenue                                      AS addon_revenue,
       ROUND(s.addon_revenue * 100 / t.total_revenue, 1)    AS pct_of_total_revenue,
       ROUND(t.avg_units, 1)                                AS avg_units_per_addon,
       CASE
           WHEN s.units_sold = t.max_units THEN 'Best seller'
           WHEN s.units_sold = t.min_units THEN 'Worst seller'
           WHEN s.units_sold > t.avg_units THEN 'Above average'
           ELSE 'Below average'
       END                                                  AS performance
FROM addon_sales AS s
CROSS JOIN totals AS t
ORDER BY s.units_sold DESC, s.addon_name;

-- ============================================================================
-- QUERY 17 — TOP-RANKED WITHIN EACH CATEGORY (RANK)
-- Business question: "Rank the events inside each category by confirmed
-- ticket revenue — which event leads its category, and which trails it?"
-- (Events with no confirmed sales are shown with 0 revenue.)
-- ============================================================================
WITH event_revenue AS (
    SELECT e.event_id,
           e.title,
           e.category,
           COALESCE(SUM(CASE WHEN b.status = 'confirmed'
                             THEN bi.quantity * bi.unit_price END), 0) AS ticket_revenue
    FROM events AS e
    LEFT JOIN bookings      AS b  ON b.event_id    = e.event_id
    LEFT JOIN booking_items AS bi ON bi.booking_id = b.booking_id
    GROUP BY e.event_id, e.title, e.category
)
SELECT category                                                    AS event_category,
       title                                                       AS event_title,
       ticket_revenue                                              AS ticket_revenue,
       RANK() OVER (PARTITION BY category ORDER BY ticket_revenue DESC) AS rank_in_category,
       COUNT(*) OVER (PARTITION BY category)                       AS events_in_category
FROM event_revenue
ORDER BY category, rank_in_category;

-- ============================================================================
-- QUERY 18 — TOP-RANKED WITHIN EACH CITY (DENSE_RANK)
-- Business question: "Who are the top 2 spending customers in each city
-- where we hold events?" (spend = confirmed bookings for events in that city)
-- ============================================================================
WITH city_spend AS (
    SELECT v.city,
           u.user_id,
           u.full_name,
           COUNT(b.booking_id)  AS bookings_in_city,
           SUM(b.total_amount)  AS spend_in_city
    FROM bookings AS b
    INNER JOIN users  AS u ON u.user_id  = b.user_id
    INNER JOIN events AS e ON e.event_id = b.event_id
    INNER JOIN venues AS v ON v.venue_id = e.venue_id
    WHERE b.status = 'confirmed'
    GROUP BY v.city, u.user_id, u.full_name
),
ranked AS (
    SELECT city, full_name, bookings_in_city, spend_in_city,
           DENSE_RANK() OVER (PARTITION BY city ORDER BY spend_in_city DESC) AS city_rank
    FROM city_spend
)
SELECT city              AS venue_city,
       city_rank         AS city_rank,
       full_name         AS customer_name,
       bookings_in_city  AS confirmed_bookings,
       spend_in_city     AS total_spend
FROM ranked
WHERE city_rank <= 2
ORDER BY city, city_rank, customer_name;

-- ============================================================================
-- QUERY 19 — HIGHEST AND LOWEST WITHIN EACH GROUP (ROW_NUMBER)
-- Business question: "For every event, what is its most expensive and its
-- cheapest ticket tier, and how many seats are left in each?"
-- ============================================================================
WITH tier_order AS (
    SELECT e.title,
           tt.tier_name,
           tt.price,
           tt.available_qty,
           ROW_NUMBER() OVER (PARTITION BY tt.event_id ORDER BY tt.price DESC, tt.tier_id) AS rn_high,
           ROW_NUMBER() OVER (PARTITION BY tt.event_id ORDER BY tt.price ASC,  tt.tier_id) AS rn_low
    FROM ticket_tiers AS tt
    INNER JOIN events AS e ON e.event_id = tt.event_id
)
SELECT title                                                     AS event_title,
       MAX(CASE WHEN rn_high = 1 THEN tier_name END)             AS highest_tier,
       MAX(CASE WHEN rn_high = 1 THEN price END)                 AS highest_price,
       MAX(CASE WHEN rn_high = 1 THEN available_qty END)         AS highest_seats_left,
       MAX(CASE WHEN rn_low  = 1 THEN tier_name END)             AS lowest_tier,
       MAX(CASE WHEN rn_low  = 1 THEN price END)                 AS lowest_price,
       MAX(CASE WHEN rn_low  = 1 THEN available_qty END)         AS lowest_seats_left
FROM tier_order
GROUP BY title
ORDER BY highest_price DESC;

-- ============================================================================
-- QUERY 20 — CORRELATED SUBQUERY
-- Business question: "Which bookings did a customer make that were larger
-- than that same customer's own average booking?" (confirmed only)
-- The inner query re-runs for every outer row, using b.user_id.
-- ============================================================================
SELECT u.full_name                                   AS customer_name,
       b.booking_id                                  AS booking_id,
       e.title                                       AS event_title,
       b.total_amount                                AS booking_total,
       (SELECT ROUND(AVG(b2.total_amount), 2)
        FROM bookings AS b2
        WHERE b2.user_id = b.user_id
          AND b2.status  = 'confirmed')              AS customer_avg_booking
FROM bookings AS b
INNER JOIN users  AS u ON u.user_id  = b.user_id
INNER JOIN events AS e ON e.event_id = b.event_id
WHERE b.status = 'confirmed'
  AND b.total_amount > (SELECT AVG(b3.total_amount)
                        FROM bookings AS b3
                        WHERE b3.user_id = b.user_id      -- correlation
                          AND b3.status  = 'confirmed')
ORDER BY u.full_name, b.total_amount DESC;

-- ============================================================================
-- QUERY 21 — CORRELATED SUBQUERY
-- Business question: "Which events sell a larger share of their seats than
-- the average event in the same category?"
-- The inner query computes the category average for the outer event's category.
-- ============================================================================
SELECT e.title                                                AS event_title,
       e.category                                             AS event_category,
       ROUND(SUM(tt.total_qty - tt.available_qty) * 100.0
             / SUM(tt.total_qty), 2)                          AS sell_through_pct,
       (SELECT ROUND(AVG(x.pct), 2)
        FROM (SELECT e2.category,
                     SUM(t2.total_qty - t2.available_qty) * 100.0 / SUM(t2.total_qty) AS pct
              FROM events AS e2
              INNER JOIN ticket_tiers AS t2 ON t2.event_id = e2.event_id
              GROUP BY e2.event_id, e2.category) AS x
        WHERE x.category = e.category)                        AS category_avg_pct
FROM events AS e
INNER JOIN ticket_tiers AS tt ON tt.event_id = e.event_id
GROUP BY e.event_id, e.title, e.category
HAVING sell_through_pct > category_avg_pct
ORDER BY e.category, sell_through_pct DESC;

-- ============================================================================
-- QUERY 22 — CORRELATED SUBQUERIES (in SELECT list and in EXISTS)
-- Business question: "For every organizer who has earned money from at
-- least one confirmed booking, how many events have they run, how much
-- confirmed revenue did they bring in, and when was their latest sale?"
-- ============================================================================
SELECT u.full_name                                         AS organizer_name,
       op.organization_name                                AS organization,
       IF(op.verified_flag, 'Yes', 'No')                   AS verified,
       (SELECT COUNT(*)
        FROM events AS e
        WHERE e.organizer_id = u.user_id)                  AS events_organized,
       (SELECT SUM(b.total_amount)
        FROM bookings AS b
        INNER JOIN events AS e ON e.event_id = b.event_id
        WHERE e.organizer_id = u.user_id
          AND b.status = 'confirmed')                      AS confirmed_revenue,
       (SELECT MAX(b.booking_date)
        FROM bookings AS b
        INNER JOIN events AS e ON e.event_id = b.event_id
        WHERE e.organizer_id = u.user_id
          AND b.status = 'confirmed')                      AS latest_sale
FROM users AS u
INNER JOIN organizer_profiles AS op ON op.user_id = u.user_id
WHERE EXISTS (SELECT 1
              FROM bookings AS b
              INNER JOIN events AS e ON e.event_id = b.event_id
              WHERE e.organizer_id = u.user_id          -- correlation
                AND b.status = 'confirmed')
ORDER BY confirmed_revenue DESC;

-- ============================================================================
-- QUERY 23 — NON-CORRELATED SUBQUERY (scalar)
-- Business question: "Which confirmed bookings are worth more than the
-- average confirmed booking across the whole platform?"
-- The subquery runs once and returns a single number.
-- ============================================================================
SELECT b.booking_id                                       AS booking_id,
       u.full_name                                        AS customer_name,
       e.title                                            AS event_title,
       b.total_amount                                     AS booking_total,
       (SELECT ROUND(AVG(total_amount), 2)
        FROM bookings WHERE status = 'confirmed')         AS platform_avg_booking
FROM bookings AS b
INNER JOIN users  AS u ON u.user_id  = b.user_id
INNER JOIN events AS e ON e.event_id = b.event_id
WHERE b.status = 'confirmed'
  AND b.total_amount > (SELECT AVG(total_amount)
                        FROM bookings
                        WHERE status = 'confirmed')
ORDER BY b.total_amount DESC;

-- ============================================================================
-- QUERY 24 — NON-CORRELATED SUBQUERIES (IN / NOT IN)
-- Business question: "Which customers attend our Cairo events but have never
-- booked a Sports event? We want to cross-sell the Basketball Super Cup Final
-- to them."
-- Each subquery runs once on its own and returns a list of user IDs.
-- ============================================================================
SELECT u.user_id        AS user_id,
       u.full_name      AS customer_name,
       u.email          AS customer_email
FROM users AS u
WHERE u.role = 'customer'
  AND u.user_id IN (SELECT b.user_id
                    FROM bookings AS b
                    INNER JOIN events AS e ON e.event_id = b.event_id
                    INNER JOIN venues AS v ON v.venue_id = e.venue_id
                    WHERE v.city = 'Cairo'
                      AND b.status = 'confirmed')
  AND u.user_id NOT IN (SELECT b.user_id          -- user_id is NOT NULL, so NOT IN is safe
                        FROM bookings AS b
                        INNER JOIN events AS e ON e.event_id = b.event_id
                        WHERE e.category = 'Sports')
ORDER BY u.full_name;

-- ============================================================================
-- QUERY 25 — MULTI-LEVEL NESTED SUBQUERY (5 SELECT levels)
-- Business question: "Which customers bought premium tickets (tier price of
-- 1,000 or more) for events held in cities whose total confirmed ticket
-- revenue is higher than the average city's revenue?"
--   Level 1: customers
--   Level 2: customers with a confirmed premium booking item ...
--   Level 3: ... for events in qualifying cities
--   Level 4: cities whose revenue is above the average city revenue
--   Level 5: the average city revenue (itself built from a derived table)
-- ============================================================================
SELECT u.user_id      AS user_id,
       u.full_name    AS customer_name,
       u.email        AS customer_email
FROM users AS u
WHERE u.user_id IN (                                                  -- level 2
    SELECT b.user_id
    FROM bookings AS b
    INNER JOIN booking_items AS bi ON bi.booking_id = b.booking_id
    INNER JOIN ticket_tiers  AS tt ON tt.tier_id    = bi.tier_id
    WHERE b.status = 'confirmed'
      AND tt.price >= 1000
      AND b.event_id IN (                                             -- level 3
          SELECT e.event_id
          FROM events AS e
          INNER JOIN venues AS v ON v.venue_id = e.venue_id
          WHERE v.city IN (                                           -- level 4
              SELECT v2.city
              FROM venues AS v2
              INNER JOIN events        AS e2  ON e2.venue_id   = v2.venue_id
              INNER JOIN bookings      AS b2  ON b2.event_id   = e2.event_id
              INNER JOIN booking_items AS bi2 ON bi2.booking_id = b2.booking_id
              WHERE b2.status = 'confirmed'
              GROUP BY v2.city
              HAVING SUM(bi2.quantity * bi2.unit_price) > (           -- level 5
                  SELECT AVG(city_rev.revenue)
                  FROM (SELECT v3.city,
                               SUM(bi3.quantity * bi3.unit_price) AS revenue
                        FROM venues AS v3
                        INNER JOIN events        AS e3  ON e3.venue_id   = v3.venue_id
                        INNER JOIN bookings      AS b3  ON b3.event_id   = e3.event_id
                        INNER JOIN booking_items AS bi3 ON bi3.booking_id = b3.booking_id
                        WHERE b3.status = 'confirmed'
                        GROUP BY v3.city) AS city_rev
              )
          )
      )
)
ORDER BY u.full_name;

-- Supporting view for the report screenshot: revenue per city vs. the average.
SELECT v.city                                       AS venue_city,
       SUM(bi.quantity * bi.unit_price)             AS city_ticket_revenue
FROM venues AS v
INNER JOIN events        AS e  ON e.venue_id    = v.venue_id
INNER JOIN bookings      AS b  ON b.event_id    = e.event_id
INNER JOIN booking_items AS bi ON bi.booking_id = b.booking_id
WHERE b.status = 'confirmed'
GROUP BY v.city
ORDER BY city_ticket_revenue DESC;

-- ============================================================================
-- QUERY 26 — MULTI-LEVEL NESTED SUBQUERY (4 SELECT levels)
-- Business question: "Which venues host events from categories whose total
-- confirmed ticket revenue beats the average category, and which of those
-- events are they?"
--   Level 1: venues and their events
--   Level 2: categories with above-average revenue
--   Level 3: the average category revenue
--   Level 4: revenue per category (derived table)
-- ============================================================================
SELECT v.venue_name     AS venue_name,
       v.city           AS venue_city,
       e.title          AS event_title,
       e.category       AS event_category
FROM venues AS v
INNER JOIN events AS e ON e.venue_id = v.venue_id
WHERE e.category IN (                                                -- level 2
    SELECT e2.category
    FROM events AS e2
    INNER JOIN bookings      AS b2  ON b2.event_id   = e2.event_id
    INNER JOIN booking_items AS bi2 ON bi2.booking_id = b2.booking_id
    WHERE b2.status = 'confirmed'
    GROUP BY e2.category
    HAVING SUM(bi2.quantity * bi2.unit_price) > (                    -- level 3
        SELECT AVG(cat.revenue)
        FROM (SELECT e3.category,                                    -- level 4
                     SUM(bi3.quantity * bi3.unit_price) AS revenue
              FROM events AS e3
              INNER JOIN bookings      AS b3  ON b3.event_id   = e3.event_id
              INNER JOIN booking_items AS bi3 ON bi3.booking_id = b3.booking_id
              WHERE b3.status = 'confirmed'
              GROUP BY e3.category) AS cat
    )
)
ORDER BY e.category, v.venue_name;

-- ============================================================================
-- END OF 06_reports_part2.sql
-- ============================================================================

[executed on device: wahdans-MacBook-Air.local (c256ef3f-77ab-4c39-9287-ae133c8606e0)]