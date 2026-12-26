# THEERVU (தீர்வு)

**Every problem deserves a solution.**

THEERVU is a multilingual problem-to-resolution platform. Its purpose is to help people organize a problem, understand relevant information, identify possible resolution routes, and prepare clear documentation and next steps.

## Project status

The repository is currently in Phase 6: Development and Project Setup.

Product requirements, user validation, UI/UX design, and technical architecture are documented under `docs/`.

Application implementation has not started.

## Repository structure

| Directory | Responsibility |
|---|---|
| `apps/web/` | Web application |
| `services/api/` | Backend API |
| `services/worker/` | Background processing |
| `packages/` | Shared contracts and client libraries |
| `database/` | Database seeds and tests |
| `supabase/` | Supabase migrations and functions |
| `scripts/` | Development and maintenance scripts |
| `docs/` | Product, design, architecture, and operational documentation |
| `assets/` | Project assets |
| `infra/` | Infrastructure and deployment configuration |

## Project documentation

Start with [`docs/README.md`](docs/README.md).

The project proposal and phase documents are organized under `docs/product/`, `docs/design/`, and `docs/architecture/`.

## Technology overview

The planned architecture includes:

- Next.js, React, and TypeScript for the web application.
- Python and FastAPI for backend services.
- PostgreSQL and Supabase for managed database and platform services.
- Redis and background workers for asynchronous processing.
- Automated tests and CI checks.

Refer to the approved technical architecture document before changing architectural decisions.

## Development setup

Development setup instructions will be added as the environment configuration and application foundations are implemented.

Do not commit local environment files, credentials, access tokens, private keys, or production data.

## Engineering principles

- Prefer simple and maintainable solutions.
- Keep resolution guidance explainable.
- Do not fabricate user facts or supporting evidence.
- Keep users in control of complaint content and submission.
- Validate inputs and handle failures clearly.
- Protect personal information and uploaded documents.

## Project status and decisions

Important implementation decisions and approved changes should be documented under `docs/decisions/`.