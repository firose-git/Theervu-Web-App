# THEERVU (தீர்வு)

### Every problem deserves a solution.

**Understand the problem. Organize the facts. Find the right path. Take the next step.**

THEERVU is a multilingual problem-to-resolution platform designed to help ordinary people understand problems, organize supporting evidence, identify potential resolution routes, and prepare structured complaints or requests.

The platform aims to make complicated resolution processes easier to understand and navigate through a guided, evidence-aware, transparent, and accessible digital experience.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Vision and Mission](#2-vision-and-mission)
3. [The Problem](#3-the-problem)
4. [Our Approach](#4-our-approach)
5. [Core Capabilities](#5-core-capabilities)
6. [Target Users and Initial Scope](#6-target-users-and-initial-scope)
7. [How THEERVU Works](#7-how-theervu-works)
8. [Product Principles](#8-product-principles)
9. [System Architecture](#9-system-architecture)
10. [Technology Stack](#10-technology-stack)
11. [Repository Structure](#11-repository-structure)
12. [Development Environment](#12-development-environment)
13. [Getting Started](#13-getting-started)
14. [Environment Configuration](#14-environment-configuration)
15. [Database and Migrations](#15-database-and-migrations)
16. [Evidence and Document Processing](#16-evidence-and-document-processing)
17. [Resolution and Knowledge Management](#17-resolution-and-knowledge-management)
18. [Security and Privacy](#18-security-and-privacy)
19. [Testing and Code Quality](#19-testing-and-code-quality)
20. [Development Workflow](#20-development-workflow)
21. [Project Roadmap](#21-project-roadmap)
22. [Current Project Status](#22-current-project-status)
23. [Known Limitations](#23-known-limitations)
24. [Future Direction](#24-future-direction)
25. [Contributing](#25-contributing)
26. [Responsible Use and Disclaimer](#26-responsible-use-and-disclaimer)
27. [License](#27-license)

---

## 1. Overview

THEERVU (தீர்வு) is a multilingual digital platform focused on helping people navigate problems that require formal or structured resolution.

People regularly experience difficulties involving:

- Products and warranties.
- Consumer services.
- Billing and payments.
- Refunds and cancellations.
- Orders and deliveries.
- Subscriptions.
- Business transactions.
- Other consumer-related grievances.

Although information about complaint procedures and resolution options may exist, understanding where to begin and what to do next can be difficult.

Users may need to search multiple websites, interpret complicated instructions, organize documents, identify relevant authorities, and prepare formal complaints independently.

THEERVU brings these activities together into a structured problem-to-resolution workflow.

### Our central idea

> A person should not need to understand a complicated process before getting help to navigate it.

THEERVU aims to reduce confusion by helping users move from an unstructured problem description to an organized, evidence-supported resolution plan.

---

## 2. Vision and Mission

### Vision

Make problem resolution more accessible, understandable, and actionable for everyone, regardless of their language or familiarity with formal procedures.

### Mission

Help people move from describing a problem to preparing a structured resolution plan through clear explanations, organized evidence, relevant information, and practical guidance.

### Core objectives

1. Make it easy to explain problems using everyday language.
2. Organize important information and supporting evidence.
3. Identify potentially relevant resolution options.
4. Help users understand applicable organizations and procedures.
5. Prepare editable complaints and request documents.
6. Present clear and practical next steps.
7. Make resolution guidance accessible across supported languages.

---

## 3. The Problem

A person experiencing a consumer-related problem often needs to answer several questions:

- What should I do first?
- Is this something I can formally complain about?
- Which organization should I contact?
- What documents should I collect?
- Which rules or procedures might apply?
- How should I explain the problem?
- What should I do if my first attempt does not work?

These questions can make the resolution process confusing and time-consuming.

| Common difficulty | THEERVU's intended approach |
|---|---|
| Complicated procedures | Explain relevant processes in understandable language |
| Language barriers | Provide multilingual support |
| Unorganized documents | Organize evidence and important information |
| Unclear resolution options | Identify potential routes based on the circumstances |
| Difficult complaint writing | Prepare editable structured drafts |
| Missing information | Identify information that may still be required |
| Unclear next steps | Present an organized action plan |

THEERVU is designed to connect these activities in one coherent experience.

---

## 4. Our Approach

THEERVU is not intended to be just another chatbot, search engine, or collection of complaint templates.

Its central approach is a structured problem-to-resolution workflow.

The platform brings together:

1. Problem understanding.
2. Structured information collection.
3. Evidence organization.
4. Document information extraction.
5. User verification of extracted facts.
6. Problem classification.
7. Jurisdiction-aware reference information.
8. Resolution guidance.
9. Complaint and request preparation.
10. Action planning.

### Evidence-aware assistance

The platform distinguishes between:

- Information directly supplied by the user.
- Information extracted from supporting documents.
- Information obtained from maintained external reference sources.
- Suggested information that still requires user confirmation.

Unverified information must not silently become an established fact.

### Explainable guidance

Where possible, resolution guidance should explain:

- Why a route is suggested.
- Which reference material supports it.
- Which conditions may apply.
- What information remains uncertain.
- What the user should verify.

Accuracy and transparency take priority over unsupported confidence.

---

## 5. Core Capabilities

THEERVU is designed around the following product capabilities.

### 5.1 Guided problem intake

Users can describe their situations in natural language.

The platform organizes relevant information such as:

- What happened.
- When it happened.
- Which business or organization is involved.
- What was expected.
- What actually happened.
- What actions have already been attempted.
- What outcome the user wants.

### 5.2 Evidence management

Users can attach supporting materials such as:

- Receipts.
- Invoices.
- Contracts.
- Screenshots.
- Photographs.
- Emails.
- Other relevant documents.

Evidence is associated with the user's case and handled through private storage and controlled access.

### 5.3 Document processing

The application supports text extraction from suitable digital documents.

Document-processing workflows are designed to identify potentially relevant information while preserving the original document and allowing extracted facts to be reviewed.

OCR provider availability depends on configuration.

### 5.4 Fact review

Extracted information is treated as candidate information rather than automatically accepted as correct.

Users can review and confirm or correct relevant facts.

### 5.5 Resolution guidance

The platform uses structured problem information, applicable categories, maintained reference material, and deterministic rules to support resolution guidance.

Guidance should be restricted to relevant and sufficiently verified information.

### 5.6 Complaint preparation

THEERVU helps prepare editable documents, including:

- Complaint drafts.
- Formal requests.
- Problem summaries.
- Supporting explanations.

Users retain control over reviewing and using these documents.

### 5.7 Case management

Users can organize and revisit their cases, associated evidence, relevant information, and resolution activity.

### 5.8 Notifications

The application provides notification functionality for relevant user activities and updates.

### 5.9 Administration

The administrative workspace supports controlled management of:

- Users and cases.
- Issue categories.
- Knowledge sources.
- Resolution rules.
- System settings.
- Administrative activity and audit information.

### 5.10 Multilingual direction

The initial language priorities are Tamil and English.

The architecture should support additional languages without compromising the accuracy of important facts, names, dates, amounts, and procedural meaning.

---

## 6. Target Users and Initial Scope

### Initial target audience

Ordinary people who need assistance navigating consumer-related problems.

### Initial product focus

The initial problem categories include:

- Product defects and warranty disputes.
- Refund and payment disputes.
- Billing and overcharging issues.
- Poor or incomplete services.
- Subscription and cancellation problems.
- Delivery and order-related disputes.
- Misleading product or service representations.
- Other consumer-related grievances.

### Initial market direction

Tamil Nadu, India.

### Initial languages

- Tamil.
- English.

Additional markets, languages, and problem categories should be introduced only after appropriate research, validation, and source verification.

---

## 7. How THEERVU Works

The intended user journey follows eight stages.

### Stage 1 — Describe the problem

The user explains the situation using a supported language.

### Stage 2 — Organize the situation

The platform organizes relevant facts, dates, organizations, events, and desired outcomes.

### Stage 3 — Add supporting evidence

The user uploads relevant documents and supporting materials.

### Stage 4 — Review extracted information

Potentially relevant information is extracted and presented for user verification.

### Stage 5 — Identify possible resolution routes

The platform considers the problem category, jurisdiction, available reference information, and applicable rules.

### Stage 6 — Prepare resolution documents

The platform assists in preparing editable complaints, requests, and supporting explanations.

### Stage 7 — Present an action plan

The user receives an organized result containing:

- Problem summary.
- Important facts.
- Supporting evidence.
- Missing information.
- Potential resolution routes.
- Relevant reference information.
- Suggested next steps.
- Editable complaint drafts.

### Stage 8 — User-controlled action

The user decides whether, when, and how to use the prepared information.

THEERVU assists with preparation and guidance. It does not guarantee a particular resolution or outcome.

---

## 8. Product Principles

| Principle | Implementation direction |
|---|---|
| Simplicity | Make the experience understandable for non-technical users |
| Accuracy | Do not invent facts, authorities, or procedures |
| Transparency | Explain the basis and limitations of guidance |
| User control | Allow users to review and confirm information |
| Privacy | Protect personal information and uploaded documents |
| Accessibility | Support multilingual and understandable experiences |
| Evidence awareness | Connect important information with available evidence |
| Maintainability | Use organized, testable application components |
| Reliability | Handle errors and incomplete information clearly |
| Security | Apply appropriate authentication, authorization, and data protection |

---

## 9. System Architecture

THEERVU follows a modular monolith architecture organized as a monorepo.

The architecture separates the web application, backend API, background processing, shared contracts, database resources, and infrastructure.

The initial system does not require independent microservices for every business function.

### 9.1 High-level architecture

```text
                         THEERVU
                            |
                    Web Application
                       Next.js
                            |
                     API Integration
                            |
                       FastAPI
                            |
                  Application Modules
                            |
          +-----------------+-----------------+
          |                 |                 |
      Identity          Case Management    Resolution
          |                 |                 |
          +-----------------+-----------------+
                            |
                     PostgreSQL
                            |
          +-----------------+-----------------+
          |                 |                 |
      Knowledge         Evidence          Audit Logs
      Management        Management
          |                 |
          |           Private Storage
          |
    Verified Reference
       Information
          |
   Retrieval and Rules
          |
   Resolution Guidance

              Background Processing
                       |
                 Worker Tasks
                       |
            Document Processing
```

### 9.2 Frontend application

**Technologies:** Next.js, React, TypeScript.

Location: `apps/web/`

Responsibilities:

- Public website.
- Authentication interfaces.
- User workspace.
- Administrative workspace.
- Problem intake.
- Evidence upload.
- Fact review.
- Resolution results.
- Complaint editing.
- Multilingual interface.
- Responsive user experience.

### 9.3 Backend API

**Technologies:** Python, FastAPI, Pydantic.

Location: `services/api/`

Responsibilities:

- API endpoints.
- Request and response validation.
- Authentication and authorization.
- Case-management operations.
- Evidence-management workflows.
- Resolution orchestration.
- Knowledge retrieval.
- Administrative operations.
- Integration with supporting services.

### 9.4 Background worker

**Technology:** Python.

Location: `services/worker/`

Responsibilities:

- Evidence-processing tasks.
- Document extraction.
- Long-running processing.
- Retry and failure handling.
- Background maintenance tasks where required.

Redis and Celery are optional infrastructure components and should be enabled when the approved operational requirements require them.

### 9.5 Database

**Primary database:** PostgreSQL.

Responsibilities:

- User and identity information.
- Case records.
- Evidence metadata.
- Processing records.
- Resolution plans.
- Complaint drafts and versions.
- Knowledge sources.
- Administrative records.
- Audit information.

SQLAlchemy provides the application persistence layer.

Alembic is the authoritative database migration system.

### 9.6 Storage

Supporting documents are handled through private storage.

Application access must enforce ownership and authorization checks. Evidence must not be exposed through publicly accessible storage locations.

### 9.7 Resolution and knowledge layer

The resolution layer combines:

1. Structured problem categories.
2. Verified reference information.
3. Jurisdiction-specific information.
4. Deterministic business rules.
5. Evidence-aware processing.
6. Optional constrained language-model assistance.

A language model must not become the sole source of truth for procedures or resolution guidance.

### 9.8 Search and retrieval

PostgreSQL full-text search provides the initial retrieval foundation.

Additional retrieval mechanisms should be introduced only when justified by measured requirements.

### 9.9 API contracts

The backend exposes versioned API endpoints under:

```text
/api/v1
```

Typed request and response models help maintain consistency between frontend and backend components.

---

## 10. Technology Stack

The following table describes the technology foundation and its intended responsibilities.

| Technology | Purpose |
|---|---|
| Next.js | Web application framework |
| React | User interface |
| TypeScript | Frontend type safety |
| Python | Backend and worker development |
| FastAPI | Backend API framework |
| Pydantic | Data validation and schemas |
| PostgreSQL | Relational database |
| SQLAlchemy | Database access |
| Alembic | Database migrations |
| uv | Python dependency management |
| npm | JavaScript dependency management |
| Redis | Optional background-job infrastructure |
| Celery | Optional task processing |
| PyMuPDF | PDF text extraction |
| OCR provider adapter | Scanned document processing |
| Docker | Containerization |
| Git | Version control |
| GitHub | Repository hosting |
| Pytest | Python testing |
| Playwright | Browser-based testing |
| Ruff | Python linting and formatting |
| mypy | Python static type checking |

Technology choices remain subject to documented architecture decisions and compatibility requirements.

---

## 11. Repository Structure

THEERVU uses an organized monorepo structure.

```text
THEERVU App/
│
├── apps/
│   └── web/
│       ├── public/
│       ├── src/
│       │   ├── app/
│       │   ├── components/
│       │   ├── features/
│       │   ├── hooks/
│       │   ├── lib/
│       │   ├── messages/
│       │   ├── styles/
│       │   └── types/
│       └── tests/
│           ├── unit/
│           └── e2e/
│
├── services/
│   ├── api/
│   │   ├── src/
│   │   │   └── theervu/
│   │   │       ├── api/
│   │   │       ├── core/
│   │   │       ├── modules/
│   │   │       └── providers/
│   │   └── tests/
│   │       ├── unit/
│   │       ├── integration/
│   │       └── fixtures/
│   │
│   └── worker/
│       ├── src/
│       │   └── theervu_worker/
│       │       ├── jobs/
│       │       └── tasks/
│       └── tests/
│
├── packages/
│   ├── contracts/
│   │   ├── openapi/
│   │   └── schemas/
│   └── api-client/
│
├── database/
│   ├── seeds/
│   └── tests/
│
├── supabase/
│   ├── migrations/
│   └── functions/
│
├── scripts/
│   ├── setup/
│   ├── database/
│   ├── development/
│   ├── testing/
│   └── maintenance/
│
├── docs/
│   ├── product/
│   │   ├── proposal/
│   │   ├── market-research/
│   │   ├── user-validation/
│   │   └── requirements/
│   │
│   ├── design/
│   │   ├── ui-ux/
│   │   ├── wireframes/
│   │   └── design-system/
│   │
│   ├── architecture/
│   │   ├── system/
│   │   ├── database/
│   │   ├── api/
│   │   └── infrastructure/
│   │
│   ├── security/
│   ├── development/
│   ├── testing/
│   ├── deployment/
│   ├── operations/
│   └── decisions/
│
├── assets/
│   └── brand/
│
├── infra/
│   └── docker/
│
├── .github/
│   └── workflows/
│
├── .env.example
├── .gitignore
├── README.md
├── SECURITY.md
├── pyproject.toml
└── uv.lock
```

The actual repository may contain additional implementation files and directories.

### Folder ownership

| Directory | Responsibility |
|---|---|
| `apps/web/` | Frontend application |
| `services/api/` | Backend API |
| `services/worker/` | Background processing |
| `packages/contracts/` | Shared contracts and schemas |
| `packages/api-client/` | Reusable API client |
| `database/` | Database support resources |
| `supabase/` | Supabase-related resources |
| `scripts/` | Development and maintenance automation |
| `docs/` | Product and technical documentation |
| `assets/` | Brand and project assets |
| `infra/` | Infrastructure configuration |
| `.github/` | Repository automation and workflows |

**Folder ownership rule:** Place files according to their primary responsibility. Avoid mixing frontend business logic, backend functionality, shared contracts, and database migration responsibilities.

---

## 12. Development Environment

### Supported development environment

The initial development environment is based on:

- Windows 11, 64-bit.
- PowerShell.
- Visual Studio Code.
- Git.
- Node.js.
- Python.
- uv.
- PostgreSQL.
- Docker where required.

### Verified development tool versions

The development environment has previously been reported with the following versions:

| Tool | Reported version |
|---|---|
| Git | 2.48.1 |
| Node.js | 24.24.0 |
| npm | 11.1.0 |
| Python | 3.13.17 |
| uv | 0.14.0 |
| PostgreSQL | 17.10 |

These are recorded development environment versions, not a guarantee that every future environment must use identical patch releases.

Check the relevant project configuration files before changing runtime versions.

---

## 13. Getting Started

### Prerequisites

Install the required development tools:

1. Git.
2. Node.js 24.
3. npm.
4. Python 3.13.
5. uv.
6. PostgreSQL 17.
7. Visual Studio Code.

Docker may be required for particular infrastructure workflows.

### Clone the repository

```powershell
git clone https://github.com/firose-git/Theervu-Web-App.git

cd "Theervu-Web-App"
```

### Check the installed tools

```powershell
git --version
node --version
npm --version
python --version
uv --version
psql --version
```

### Install frontend dependencies

```powershell
npm --prefix apps/web install
```

### Install Python workspace dependencies

Review the root and service-level `pyproject.toml` configuration before installing dependencies.

Use the committed lockfile to maintain reproducible dependency resolution.

For a configured uv workspace, the standard installation command is:

```powershell
uv sync --locked
```

If project configuration uses separate project environments, run the corresponding `uv sync --locked` command in the relevant project directory.

### Configure environment variables

Create local environment files from the safe examples:

```powershell
Copy-Item .env.example .env
```

If a frontend environment example exists:

```powershell
Copy-Item apps/web/.env.example apps/web/.env.local
```

Only create these files when they do not already exist. Do not overwrite existing local configuration.

Update the local values privately according to the project configuration.

### Database preparation

Before applying migrations:

1. Confirm the intended PostgreSQL instance.
2. Confirm the target database.
3. Confirm the application role and permissions.
4. Review the migration status.
5. Back up any database containing data that must be preserved.

Use the repository's approved Alembic workflow for database changes.

### Start development services

The exact start commands should follow the scripts and configuration committed in the relevant frontend and backend projects.

Do not assume that optional services such as Redis, Docker, Supabase, or external AI providers are enabled.

---

## 14. Environment Configuration

THEERVU uses environment-based configuration.

The root `.env.example` documents the available backend and development configuration variables.

Common configuration categories include:

| Configuration | Purpose |
|---|---|
| `APP_ENV` | Application environment |
| `DATABASE_URL` | PostgreSQL connection |
| `SESSION_SECRET` | Session signing and security |
| `ADMIN_EMAIL` | Administrative account configuration |
| `ADMIN_PASSWORD` | Administrative account configuration |
| `CORS_ORIGINS` | Permitted frontend origins |
| `LOCAL_DATABASE_PATH` | Local fallback/test database path |
| `EVIDENCE_STORAGE_DIR` | Private evidence storage location |
| `SUPABASE_URL` | Optional Supabase configuration |
| `SUPABASE_ANON_KEY` | Optional public Supabase key |
| `SUPABASE_SERVICE_ROLE_KEY` | Privileged server-side Supabase credential |
| `REDIS_URL` | Optional background-job broker |
| `LLM_PROVIDER` | Language-model provider selection |
| `LLM_API_KEY` | Optional provider credential |
| `LLM_MODEL` | Optional model configuration |
| `LLM_BASE_URL` | Optional provider endpoint |
| `OCR_PROVIDER` | OCR provider selection |

### Security requirements

- Never commit `.env`.
- Never commit `apps/web/.env.local`.
- Never publish real credentials in `.env.example`.
- Never expose privileged secrets through `NEXT_PUBLIC_*` variables.
- Do not include production passwords or tokens in source code.
- Use secure deployment environment variables or a secrets manager.
- Rotate credentials if they become exposed.

---

## 15. Database and Migrations

PostgreSQL is the primary relational persistence layer.

SQLAlchemy provides asynchronous application database access.

Alembic is the authoritative migration system.

### Database responsibilities

The database supports:

- Identity and authentication.
- User profiles.
- Cases and case events.
- Evidence metadata.
- Document-processing jobs.
- Extracted facts.
- Resolution action plans.
- Complaint drafts and versions.
- Chat conversations and messages.
- Knowledge sources.
- Administrative settings.
- Audit records.

### Migration principles

1. Maintain one authoritative migration history.
2. Review migrations before applying them.
3. Avoid destructive schema changes without an approved migration plan.
4. Preserve existing user data.
5. Test upgrades and rollback behavior.
6. Keep database schema changes documented.

Do not use ad hoc schema changes that bypass the approved migration process.

---

## 16. Evidence and Document Processing

Evidence is an important part of the THEERVU workflow.

The application is designed to process suitable uploaded materials while protecting their original contents.

### Supported processing direction

- Digital PDF text extraction.
- Text document processing.
- Image and scanned-document OCR through an available OCR provider.
- Structured extraction of potentially relevant facts.

### Processing principles

- Preserve original uploaded documents.
- Validate uploaded file types and sizes.
- Store evidence privately.
- Enforce user ownership and access authorization.
- Treat extracted information as potentially imperfect.
- Require user review before treating extracted facts as confirmed.

### OCR configuration

OCR depends on a configured provider.

When OCR is unavailable, scanned documents and images may not have their text extracted automatically. The application should communicate this limitation rather than silently treating the document as successfully processed.

---

## 17. Resolution and Knowledge Management

The resolution layer is one of the central components of THEERVU.

It is responsible for connecting structured problem information with relevant reference material and applicable rules.

### Knowledge source requirements

Reference material should be maintained with appropriate metadata, including:

- Source owner.
- Official URL.
- Jurisdiction.
- Effective date, where available.
- Last verification date.
- Review date.
- Publication or approval status.
- Version and change history.

### Retrieval requirements

Only suitable, verified, approved, and applicable information should support published resolution guidance.

The system should consider:

- Problem category.
- Jurisdiction.
- Source status.
- Applicability.
- Review and expiry dates.
- Available supporting facts.

### Deterministic rules

Business rules should provide consistent and testable behaviour.

Language-model assistance, where enabled, must remain constrained by approved information and application rules.

If reliable information is unavailable, the system should communicate uncertainty or abstain rather than invent an answer.

---

## 18. Security and Privacy

THEERVU may process personal information, financial documents, invoices, contracts, photographs, emails, and other supporting materials.

Security and privacy are therefore essential product requirements.

### Security priorities

1. Secure authentication.
2. Role-based authorization.
3. User and case ownership enforcement.
4. Private evidence storage.
5. Server-side validation.
6. Safe file handling.
7. Protection of credentials and secrets.
8. Controlled administrative access.
9. Secure session management.
10. Appropriate audit logging.
11. Dependency vulnerability monitoring.
12. Database backup and recovery.
13. Protection against cross-user data access.

### Repository security

The repository should contain source code, safe configuration examples, documentation, and required dependency lockfiles.

It must not contain:

- Real `.env` files.
- Private credentials.
- Database dumps containing personal information.
- Private evidence documents.
- Local backups.
- Authentication tokens.

`uv.lock` and other dependency lockfiles are intentionally maintained to support reproducible dependency installation.

### Security reporting

For suspected vulnerabilities, follow the process documented in [`SECURITY.md`](SECURITY.md).

Do not publish sensitive vulnerability details or exposed credentials in public repository issues.

---

## 19. Testing and Code Quality

THEERVU uses automated testing and static analysis to improve reliability.

### Backend quality checks

- Pytest.
- Ruff.
- mypy.
- Database integration tests.
- API behaviour tests.
- Authentication and authorization tests.

### Frontend quality checks

- TypeScript type checking.
- ESLint.
- Production build validation.
- Browser-based testing where configured.

### Important testing areas

- User registration and authentication.
- Session management.
- Case creation and ownership.
- Evidence uploads.
- Document-processing failures.
- Fact confirmation.
- Resolution guidance.
- Complaint draft creation and editing.
- Administrative authorization.
- API error handling.
- Database integrity.
- Cross-user access restrictions.

### Reported Phase 6 validation results

The following checks were reported as passing during Phase 6:

| Validation | Reported result |
|---|---|
| Python Ruff | Passed |
| Python mypy | Passed |
| Backend Pytest | 74 passed |
| Frontend TypeScript | Passed |
| Frontend ESLint | Passed |
| Frontend production build | Passed |
| Production build routes | 62/62 generated |

These are Phase 6 verification results, not a claim that all future security and production-readiness requirements have been completed.

---

## 20. Development Workflow

THEERVU follows a controlled engineering workflow.

1. Review the relevant product requirement.
2. Review the approved design and architecture.
3. Identify the responsible application or service.
4. Define interfaces and data contracts.
5. Implement a focused change.
6. Add or update tests.
7. Run relevant validation.
8. Review security and failure handling.
9. Update documentation.
10. Commit the verified changes with a descriptive Git message.

### Engineering rules

- Research before making significant decisions.
- Do not invent product capabilities.
- Do not silently change approved architecture.
- Avoid unnecessary complexity.
- Preserve existing project files and data.
- Avoid duplicate implementations.
- Keep code modular and maintainable.
- Test changes before committing.
- Document important technical decisions.

### Git workflow

The primary development branch is:

```text
main
```

The GitHub repository is:

https://github.com/firose-git/Theervu-Web-App

Use descriptive commit messages and review the changes before pushing.

---

## 21. Project Roadmap

THEERVU follows a defined ten-phase project journey.

| Phase | Name | Status |
|---|---|---|
| 0 | Project Foundation | Completed |
| 1 | Market Research | Completed |
| 2 | User Validation | Completed |
| 3 | Product Requirements | Completed |
| 4 | UI/UX Design | Completed |
| 5 | Technical Architecture | Completed |
| 6 | Development and Project Setup | Completed |
| 7 | Testing and Security | Next |
| 8 | Pilot Launch | Pending |
| 9 | Expansion | Pending |

Each phase builds upon the decisions and documented outputs of the previous phases.

---

## 22. Current Project Status

**Current milestone: Phase 6 — Development and Project Setup completed.**

### Development foundation

The following work has been reported as completed:

- Git repository initialized.
- GitHub repository created and populated.
- Main monorepo directory structure established.
- Frontend application implemented.
- Backend API implemented.
- PostgreSQL integration established.
- Initial Alembic database migration applied.
- Application persistence repositories implemented.
- Authentication and administrative workflows implemented.
- Case-management workflows implemented.
- Evidence-management workflows implemented.
- Resolution and knowledge-management workflows implemented.
- Complaint draft persistence and versioning implemented.
- Chatbot and knowledge retrieval workflows implemented.
- Background evidence-processing functionality tested.
- Development environment and configuration organized.
- Automated backend and frontend validation completed.

### Current integration direction

The current implementation uses:

- Next.js frontend.
- FastAPI backend.
- PostgreSQL persistence.
- Private evidence storage.
- Deterministic resolution and knowledge retrieval.
- Provider-independent language-model adapter.

### GitHub repository

Source code and committed project history are available at:

https://github.com/firose-git/Theervu-Web-App

### Next milestone

**Phase 7 — Testing and Security.**

The next phase focuses on broader security verification, functional testing, privacy, access control, evidence handling, operational reliability, and production-readiness requirements.

---

## 23. Known Limitations

The following limitations should be considered during continued development.

### OCR availability

Text extraction from suitable digital documents is supported. OCR for scanned PDFs and images requires a configured provider.

### External language-model integration

The current reported configuration uses deterministic grounded mode with `LLM_PROVIDER=none`.

No paid external AI provider is required for this mode.

### Background infrastructure

Background processing functionality has been tested. A continuously running Redis/Celery queue should not be assumed to be enabled unless separately configured and verified.

### Production operations

Production deployment still requires appropriate configuration, credential rotation where necessary, HTTPS, monitoring, automated backups, and recovery validation.

### Resolution coverage

The accuracy and coverage of resolution guidance depend on the quality, applicability, verification, and maintenance of reference material.

The availability of a reference source does not automatically guarantee that every procedure or legal interpretation has been fully validated.

---

## 24. Future Direction

Potential future capabilities include:

- Additional Indian languages.
- Additional consumer problem categories.
- Expansion to additional jurisdictions.
- Improved OCR and evidence extraction.
- Better case progress tracking.
- Additional verified reference sources.
- Improved resolution guidance.
- More advanced document organization.
- Additional integrations.
- Operational reporting and analytics.

These are potential directions rather than commitments to include every capability in the initial release.

New features should be introduced according to validated user needs, documented requirements, and technical feasibility.

---

## 25. Contributing

THEERVU development is guided by documented product requirements, architecture decisions, and engineering standards.

Contributions should:

1. Respect the approved architecture.
2. Follow existing code organization.
3. Include relevant tests.
4. Avoid introducing unnecessary dependencies.
5. Preserve existing functionality.
6. Avoid exposing credentials or personal information.
7. Update documentation where appropriate.

For proposed changes, clearly describe:

- The problem being addressed.
- The proposed solution.
- The affected application or service.
- Any database or API changes.
- Testing performed.
- Security and compatibility considerations.

---

## 26. Responsible Use and Disclaimer

THEERVU is a problem-understanding, preparation, and resolution-guidance platform.

It is not an official government authority, court, regulatory organization, or substitute for qualified legal advice.

The platform:

- Does not guarantee complaint acceptance.
- Does not guarantee refunds, compensation, or successful outcomes.
- Does not make binding legal determinations.
- Does not automatically submit complaints on behalf of users.
- Must communicate uncertainty and limitations.
- Encourages users to verify important procedures with the relevant official organization.

Users remain responsible for reviewing and deciding how to use the information and documents prepared through the platform.

---

## 27. License

A license has not yet been specified for this repository.

Unless and until a license is added, no open-source reuse or redistribution permission should be assumed.

---

## THEERVU (தீர்வு)

**Every problem deserves a solution.**

*Understand the problem. Organize the facts. Find the right path. Take the next step.*

---

**Repository:** https://github.com/firose-git/Theervu-Web-App

**Project:** THEERVU

**Initial language direction:** Tamil and English

**Initial market direction:** Tamil Nadu, India
