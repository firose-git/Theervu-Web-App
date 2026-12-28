# THEERVU Evidence and Extracted-Fact Data Model

## 1. Purpose

This document records the initial SQLAlchemy model design for evidence
metadata and facts extracted from user-provided material.

The database stores evidence metadata. The original file bytes remain in
private object storage.

## 2. Tables

### `evidence_files`

| Column | Purpose |
|---|---|
| `evidence_file_id` | Evidence record UUID primary key |
| `case_id` | Related case |
| `object_key` | Opaque private-storage object key |
| `original_filename` | Safe display filename, not a storage path |
| `media_type` | Validated media type |
| `file_size_bytes` | Actual file size in bytes |
| `checksum_sha256` | SHA-256 checksum |
| `status` | Evidence lifecycle state |
| `validated_at` | Time server-side validation completed |
| `deleted_at` | Recorded deletion time, if applicable |
| `created_at` | Record creation timestamp |
| `updated_at` | Last ORM-managed update timestamp |

The object key is unique. Original filenames must never be used as storage
paths. File bytes must not be stored in this table.

### `extracted_facts`

| Column | Purpose |
|---|---|
| `extracted_fact_id` | Extracted-fact UUID primary key |
| `case_id` | Related case |
| `evidence_file_id` | Related evidence record; nullable for non-file input |
| `fact_type` | Type of fact identified |
| `candidate_value` | Unconfirmed extracted or proposed value |
| `confirmed_value` | Value explicitly confirmed or corrected by the user |
| `status` | Fact review state |
| `source_page_number` | One-based source page, when applicable |
| `source_region` | Structured page/region provenance, when available |
| `confirmed_at` | Time user confirmation was recorded |
| `created_at` | Record creation timestamp |
| `updated_at` | Last ORM-managed update timestamp |

Candidate and confirmed values are deliberately separate. Extraction does
not itself confirm a fact.

## 3. Naming rules

- Tables use clear domain names.
- Primary keys use entity-specific names.
- Foreign keys use the referenced entity's primary-key name.
- Columns use descriptive names and explicit units where relevant.
- Avoid generic primary-key names such as `id`.

## 4. Security and storage boundaries

- Evidence bytes remain in private object storage.
- `object_key` is opaque and must not contain the original filename.
- Storage access must be authorised by the API for the owning case.
- Checksums support integrity and duplicate detection.
- Do not log file bytes, full extracted text, signed URLs or credentials.
- Evidence deletion and retention behaviour must be implemented through
  an explicit lifecycle policy; a timestamp alone does not perform deletion.

## 5. Deliberately unresolved policies

The following must be confirmed against the approved product requirements
and implementation policy before upload functionality is enabled:

- Supported file formats.
- Maximum file size, page count and image dimensions.
- Evidence lifecycle status values and allowed transitions.
- Fact status values and confirmation attribution.
- Evidence and extracted-data retention periods.
- Malware scanning and OCR provider selection.

No database migration is generated or applied by creating these models.
