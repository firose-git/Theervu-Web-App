# THEERVU Classification and Knowledge Data Model

## Scope

This model group stores jurisdiction-scoped issue categories, authority directory entries, verified knowledge sources, deterministic rule versions, and explicit rule-to-source provenance.

## Tables

- `classification_issue_categories`: hierarchical category taxonomy with English and Tamil display names.
- `knowledge_authority_directory`: authority, channel, jurisdiction and official destination URL.
- `knowledge_sources`: source title, publisher, URL, owner, reviewer, effective date, last-check time, review-by date, version and status.
- `knowledge_rules`: rule key, jurisdiction, issue category, version, effective period, status and structured rule definition.
- `knowledge_rule_sources`: explicit many-to-many provenance between rule versions and knowledge sources.

## Integrity and naming

All primary keys are entity-specific UUID columns. Foreign keys use the referenced entity's explicit primary-key name. Category codes are unique within a jurisdiction. Rule versions are unique by rule key, jurisdiction and version number. A rule-source pair may occur only once.

## Review and publication safeguards

Status values remain strings until the approved product requirements define the complete lifecycle. Application services must prevent unreviewed, overdue or withdrawn sources from supporting user-facing guidance. A valid official URL and jurisdiction are required before an authority is used as a live route. Source and rule changes must preserve prior versions and provenance.

## Important implementation boundary

This is a persistence model only. It does not populate real authorities, legal rules, source URLs, deadlines or complaint procedures. Those require separate verification and review. It does not publish guidance or make legal determinations.
