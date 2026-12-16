# Event & Ticket Booking System

A five-member university database project built with **MySQL 8 and InnoDB**. The system models event publishing, venues, organizers, ticket tiers, customer bookings, optional add-ons, inventory, and management reporting.

## My contribution

My assigned responsibility was **Requirement 3: transactional operations and rollback handling**. The `04_operations.sql` script demonstrates multi-step booking workflows, inventory changes, explicit transactions, error handling, full rollback, and partial rollback with a savepoint.

This is a team project; the repository labels the scripts by their original project filenames and does not claim that I authored every component.

## Repository contents

- `01_schema.sql` — relational schema, primary/foreign keys, unique constraints, checks, indexes, and referential actions.
- `04_operations.sql` — stored procedures and transactional business operations, including rollback demonstrations.
- `06_reports_part2.sql` — advanced reporting queries using joins, aggregates, window functions, and correlated/nested subqueries (team deliverable).

## Technical concepts

- Relational modelling and normalization
- InnoDB transactions and ACID-oriented workflows
- Row-level locking with `SELECT ... FOR UPDATE`
- Stored procedures, exception handlers, `SIGNAL`, and `RESIGNAL`
- `COMMIT`, `ROLLBACK`, and `SAVEPOINT`
- Inventory consistency and referential integrity
- Aggregations, CTEs, window functions, and nested queries

## Running the scripts

Use **MySQL 8.0.16+** (the schema uses enforced `CHECK` constraints) and run scripts in MySQL Workbench or the MySQL CLI.

1. Review `01_schema.sql` before executing it. It contains `DROP DATABASE IF EXISTS event_booking_db` and will replace an existing database with that name.
2. Run the team's seed-data script (`02_seed_data.sql`) to populate the database. That file is not included in this portfolio snapshot.
3. Run `04_operations.sql` section by section. Some statements are intentionally expected to fail to demonstrate referential constraints; the script comments explain how to run those cases.
4. Run `06_reports_part2.sql` after the required schema and seed data are available.

**Important:** this repository snapshot is for code review and demonstration. A complete clean-build sequence cannot be reproduced from these files alone because the team's seed-data and other supporting scripts are not included.

## Credits

University team project (five students). The project division assigned Requirement 3 to me; other scripts are identified as shared/team deliverables.
