# THEERVU Database Naming Standard

## 1. General rule

Every table and column must have a clear, descriptive and consistent name.

Use lowercase snake_case for database identifiers.

Avoid vague names such as:

- data
- details
- records
- items
- info
- value

Names must describe the business meaning of the stored information.

## 2. Table naming

Use a domain prefix where it improves organisation.

| Domain | Table | Purpose |
|---|---|---|
| Identity | identity_users | Registered identities |
| Identity | identity_guest_sessions | Temporary guest identities |
| Cases | case_records | Main case records |
| Cases | case_parties | Parties connected to cases |
| Cases | case_events | Case activity history |

Future domains should follow the same approach:

- evidence_*
- knowledge_*
- resolution_*
- feedback_*

Do not create duplicate tables for the same business concept.

## 3. Primary-key naming

Use an entity-specific UUID primary key.

Examples:

- user_id
- guest_session_id
- case_id
- case_party_id
- case_event_id
- evidence_file_id

Do not use a generic `id` column for new domain models.

## 4. Foreign-key naming

Foreign keys must use the referenced entity's primary-key name.

Examples:

- owner_user_id
- guest_session_id
- case_id
- evidence_file_id

A foreign key must reference the correct primary key and have an explicit database constraint.

## 5. Other column names

Use clear names that communicate the meaning and unit where relevant.

Examples:

- preferred_locale
- token_hash
- expires_at
- created_at
- updated_at
- effective_at
- currency_code
- file_size_bytes

Avoid abbreviations unless they are established technical terms.

## 6. Constraints and indexes

Use explicit, descriptive constraint and index names.

The shared SQLAlchemy metadata naming convention generates predictable names for standard constraints.

Add indexes only where query patterns or integrity requirements justify them.

## 7. Domain organisation

Keep model code inside its owning feature module.

Examples:

- modules/identity/models.py
- modules/cases/models.py
- modules/evidence/models.py
- modules/knowledge/models.py
- modules/resolution/models.py
- modules/feedback/models.py

## 8. Change control

Before adding a table or column:

1. Confirm the requirement exists.
2. Check whether an equivalent field already exists.
3. Confirm ownership and relationships.
4. Define nullability and constraints.
5. Add tests.
6. Generate and review an Alembic migration.
7. Apply only after explicit approval.

Never rename or remove a database column casually. Plan data migration and compatibility.