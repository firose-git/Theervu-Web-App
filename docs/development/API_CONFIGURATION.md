# THEERVU API Configuration

## 1. Purpose

This document describes the current configuration approach for the THEERVU API.

The configuration is centralised in:

`services/api/src/theervu/core/app_config.py`

## 2. Configuration Management

THEERVU uses Pydantic Settings (`pydantic-settings`) to load and validate API application settings.

Configuration is loaded from:

1. Environment variables.
2. The repository-root `.env` file, when present.
3. Application defaults.

Environment variable names are case-insensitive.

Unknown configuration entries are currently ignored by the API settings model.

## 3. Application Environment

The `APP_ENV` variable controls the application environment.

Supported values:

| Value | Purpose |
|---|---|
| `development` | Local development |
| `testing` | Automated testing |
| `production` | Production deployment |

Default:

`development`

Unsupported values are rejected during settings validation.

The `staging` environment is not currently supported.

## 4. Application Settings

The current API settings include:

| Setting | Environment Variable | Default |
|---|---|---|
| Application name | Not configured through an environment variable | `THEERVU API` |
| Application version | Not configured through an environment variable | `0.1.0` |
| Environment | `APP_ENV` | `development` |
| API prefix | Not configured through an environment variable | `/api/v1` |

Operational health endpoints remain outside the versioned business API prefix.

Current health endpoints:

- `/health/live`
- `/health/ready`

## 5. Environment Files

The repository root contains `.env.example`.

This file provides a template for local configuration.

A developer may create a local `.env` file from this template when the relevant integrations are configured.

The `.env` file:

- Must remain local.
- Must never be committed to Git.
- Must not contain credentials in shared documentation.
- Must not be uploaded or exposed publicly.

The `.gitignore` configuration excludes `.env` while allowing `.env.example`.

## 6. Documented Environment Variables

The current `.env.example` contains:

| Variable | Current purpose | Implementation status |
|---|---|---|
| `APP_ENV` | Application environment | Implemented and validated |
| `DATABASE_URL` | PostgreSQL connection | Placeholder; integration not configured |
| `SUPABASE_URL` | Supabase project URL | Placeholder; integration not configured |
| `SUPABASE_ANON_KEY` | Supabase anonymous key | Placeholder; integration not configured |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service-role key | Placeholder; integration not configured |
| `REDIS_URL` | Redis connection | Placeholder; integration not configured |

The presence of a variable in `.env.example` does not mean that its service integration is implemented.

Database, Supabase and Redis configuration must be introduced and validated as their respective integrations are developed.

## 7. Security Requirements

- Never commit `.env` or real credentials.
- Keep `.env.example` limited to safe placeholders and non-secret defaults.
- Never expose the Supabase service-role key to frontend code.
- Do not print credentials or secret values in application logs.
- Use separate configuration and credentials for development, testing and production.
- Validate required configuration before starting integrations that depend on it.

These are configuration requirements; they do not represent a completed production security audit.

## 8. Current Implementation Status

Completed:

- Centralised API settings using Pydantic Settings.
- Repository-root `.env` path resolution.
- `APP_ENV` validation.
- Default development environment.
- Tests for supported and unsupported environments.
- Git protection for local environment files.

Not yet implemented:

- PostgreSQL connection configuration and lifecycle management.
- Supabase integration.
- Redis connection configuration and lifecycle management.
- Production secret management.
- Environment-specific deployment configuration.

## 9. Change Management

Configuration changes must:

1. Follow the approved THEERVU architecture.
2. Be documented when they affect application behaviour or deployment.
3. Include appropriate automated tests.
4. Avoid introducing unused or duplicate settings.
5. Never silently change existing configuration contracts.

---

**Document status:** Phase 6 — Development

**Scope:** Current API configuration implementation and policy.

**Important:** This document describes the implemented state at the time of writing. Future integrations must update this document when their configuration becomes operational.
