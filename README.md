# THEERVU (தீர்வு)
### Every problem deserves a solution.

**A multilingual problem-to-resolution platform that helps people turn confusing problems into clear, organized, actionable resolution plans.**

---

## 1. About THEERVU

THEERVU (தீர்வு) is a multilingual digital platform designed to help people understand, organize, and take practical action when they face problems that require a formal or structured resolution.

Many people experience problems with businesses, products, services, billing, payments, warranties, subscriptions, deliveries, and other consumer-related matters. However, knowing what to do next is not always easy.

People may not know:

- Whether their situation qualifies as a complaint.
- Which information and evidence they should collect.
- Which organization or authority may be responsible.
- What rules or procedures may apply.
- How to write a clear and effective complaint.
- What steps they should take next.
- How to follow up if the problem remains unresolved.

THEERVU aims to simplify this journey through a structured, accessible, and multilingual experience.

Instead of simply providing generic information, the platform helps users organize their own situation and understand possible next steps.

**THEERVU is built around one central idea:**

> A person should not need to understand a complicated process before getting help to navigate it.

## 2. Vision and Mission

### Vision

Make problem resolution more accessible, understandable, and actionable for everyone, regardless of their language or familiarity with formal procedures.

### Mission

Help people move from describing a problem to preparing a structured resolution plan through clear explanations, organized evidence, relevant information, and practical guidance.

### Core objectives

1. Make it easy to explain a problem in everyday language.
2. Make important information and supporting evidence easier to organize.
3. Help users understand relevant resolution options.
4. Identify potentially appropriate authorities, organizations, and procedures.
5. Prepare editable, well-structured complaint and request documents.
6. Provide clear next steps rather than leaving users with generic advice.
7. Make the experience accessible across supported languages.

## 3. The Problem THEERVU Solves

A person experiencing a consumer problem often has to search across multiple websites, read complicated instructions, identify the correct authority, understand documentation requirements, and prepare a complaint independently.

This creates several difficulties:

| Existing difficulty | THEERVU's intended approach |
|---|---|
| Confusing complaint procedures | Explain the process in understandable language |
| Language barriers | Provide a multilingual experience |
| Unorganized evidence | Help organize documents and relevant details |
| Unclear resolution options | Identify possible routes based on the situation |
| Complicated complaint writing | Generate editable, structured drafts |
| Uncertainty about next steps | Present a clear action plan |
| Repeated manual research | Organize relevant guidance in one workflow |

THEERVU is intended to make this process more systematic and less overwhelming.

## 4. What Makes THEERVU Different?

THEERVU is not intended to be just another question-and-answer chatbot or a collection of complaint templates.

Its central innovation is a structured problem-to-resolution workflow.

### 4.1 Problem-to-resolution workflow

The platform connects several activities that people usually perform separately:

- Understanding the user's problem.
- Collecting and organizing relevant information.
- Extracting important facts from supporting documents.
- Identifying missing information.
- Reviewing relevant rules and procedures.
- Finding possible resolution routes.
- Preparing complaint or request documents.
- Presenting practical next steps.

The objective is to connect these activities into one coherent user experience.

### 4.2 Guided problem understanding

Users should be able to explain their situation in natural language.

The platform can organize that explanation into structured information, such as:

- What happened?
- When did it happen?
- Which business or organization is involved?
- What was expected?
- What actually happened?
- What has already been attempted?
- What outcome does the user want?

The user remains responsible for reviewing and confirming the information.

### 4.3 Evidence-aware resolution

Users may have invoices, receipts, contracts, photographs, screenshots, emails, or other supporting documents.

THEERVU is designed to help organize these materials and identify relevant information.

Extracted information must be reviewable. The platform must distinguish between information supplied by the user, information extracted from documents, and information obtained from external reference sources.

It must never silently turn uncertain or missing information into established facts.

### 4.4 Jurisdiction-aware guidance

The appropriate resolution route can depend on the location, type of problem, organizations involved, applicable rules, and other circumstances.

THEERVU is designed to use verified, jurisdiction-specific information rather than presenting one generic process for every problem.

Where information is uncertain or incomplete, the platform should communicate that uncertainty clearly.

### 4.5 Editable complaint preparation

The platform can help prepare structured complaint letters, requests, summaries, and supporting explanations.

Users should be able to review and edit the content before using it.

THEERVU does not automatically submit complaints or make decisions on behalf of users.

### 4.6 Multilingual accessibility

Language should not be a barrier to understanding a resolution process.

The initial product direction prioritizes Tamil and English, with an architecture that can support additional languages over time.

Translation must preserve important facts, names, dates, amounts, and procedural meaning.

### 4.7 Explainable guidance

Users should understand why a particular route or next step is being suggested.

Where possible, guidance should identify its supporting source, applicable conditions, and limitations.

The platform should prioritize correctness and transparency over confident-sounding but unsupported answers.

## 5. Who Is THEERVU For?

THEERVU is initially designed for individuals who need help navigating consumer-related problems.

Potential problem categories include:

- Product defects and warranty disputes.
- Poor or incomplete services.
- Refund and payment disputes.
- Billing and overcharging issues.
- Subscription and cancellation problems.
- Delivery and order-related disputes.
- Misleading product or service representations.
- Other consumer-related grievances.

These are intended problem areas, not a guarantee that every case can be resolved through the same procedure.

The product can expand into additional problem categories and jurisdictions after their requirements and information sources have been properly researched and validated.

## 6. How THEERVU Works

The intended user journey is divided into structured stages.

### Stage 1 — Describe the problem

The user explains what happened using their preferred supported language.

### Stage 2 — Organize the situation

The platform organizes the explanation into relevant facts, dates, organizations, events, and the user's desired outcome.

### Stage 3 — Add supporting evidence

The user can provide relevant documents and other supporting materials.

### Stage 4 — Review extracted information

The platform identifies information that may be relevant and allows the user to correct or confirm it.

### Stage 5 — Understand possible resolution routes

The platform evaluates the problem category, relevant jurisdiction, available verified information, and applicable procedures.

### Stage 6 — Prepare the resolution documents

The platform helps prepare an editable complaint, request, or other relevant document.

### Stage 7 — Present the action plan

The user receives a structured result containing:

- Problem summary.
- Important facts.
- Supporting evidence.
- Missing information, if any.
- Potential resolution route.
- Relevant reference information.
- Suggested next steps.
- Editable document drafts.

### Stage 8 — User-controlled action

The user decides whether, when, and how to use the prepared material.

THEERVU assists with preparation and guidance. It does not guarantee acceptance, success, compensation, or a particular outcome.

## 7. Product Principles

THEERVU will be developed according to the following principles.

| Principle | Meaning |
|---|---|
| Simplicity over complexity | Make the experience easy to understand |
| Explainability over mystery | Explain why guidance is provided |
| Accuracy over confidence | Do not invent facts or legal requirements |
| User control | Users review and approve their information |
| Privacy by design | Protect personal information and documents |
| Accessibility | Support multilingual and understandable experiences |
| Evidence awareness | Connect important claims with available evidence |
| Maintainability | Keep the architecture organized and testable |
| Reliability | Handle errors and incomplete information clearly |

## 8. Technology Architecture

THEERVU follows a modular, service-oriented application architecture organized as a monorepo.

The intended architecture separates the web application, backend API, background processing, shared contracts, database resources, and infrastructure.

### 8.1 Frontend

**Planned technologies:** Next.js, React, TypeScript.

Responsibilities:

- User interface and navigation.
- User problem submission.
- Evidence upload experience.
- Review and correction of extracted information.
- Resolution results and action plans.
- Complaint document editing.
- Multilingual interface.
- Responsive and accessible design.

Location: `apps/web/`

### 8.2 Backend API

**Planned technologies:** Python, FastAPI, Pydantic.

Responsibilities:

- API endpoints.
- Request validation.
- Authentication and authorization integration.
- Problem-management workflows.
- Document-processing coordination.
- Resolution workflow orchestration.
- Business rules and application services.
- Integration with external providers.

Location: `services/api/`

### 8.3 Background Worker

**Planned technologies:** Python and a background job system using Redis and Celery, subject to the final implementation decisions.

Responsibilities:

- Document processing.
- OCR and extraction tasks.
- Asynchronous workflows.
- Long-running processing.
- Retry and failure handling.
- Scheduled maintenance tasks where required.

Location: `services/worker/`

### 8.4 Database and storage

**Planned technologies:** PostgreSQL and Supabase.

Responsibilities:

- User and application data.
- Problem records.
- Evidence metadata.
- Resolution workflow information.
- Reference and knowledge data.
- Access control.
- Secure document storage integration.

Location:

- `supabase/`
- `database/`

Database schema changes must follow one authoritative migration strategy. Duplicate migration histories must not be introduced.

### 8.5 Document processing

The planned document-processing layer may use:

- PDF text extraction.
- OCR for scanned documents.
- Structured data extraction.
- Document classification.
- Validation and user review.

PyMuPDF and an OCR provider/adapter are among the planned technical options.

Extraction must be treated as potentially imperfect. The platform should preserve the distinction between original documents and extracted data.

### 8.6 Resolution and knowledge layer

This is a central part of THEERVU.

It is intended to combine:

1. Structured problem categories.
2. Verified reference information.
3. Jurisdiction-specific procedures.
4. Deterministic validation and decision rules.
5. Evidence-aware reasoning.
6. Optional language-model assistance under controlled constraints.

The platform should not rely on an unrestricted language model as its source of truth.

Rules, reference material, and applicable conditions should be reviewable and maintainable.

### 8.7 Search and retrieval

The architecture may use PostgreSQL full-text search and other suitable retrieval mechanisms to identify relevant reference information.

Search results should be grounded in maintained reference material and should not be presented as authoritative merely because they appear relevant.

### 8.8 Testing and quality

Planned testing technologies include:

- Pytest for Python services.
- Playwright for browser-based application testing.
- TypeScript and frontend checks.
- Static analysis and linting.
- Database and integration tests.

### 8.9 Infrastructure and delivery

Planned supporting technologies include:

- Docker.
- Git and GitHub.
- GitHub Actions.
- Environment-based configuration.
- Deployment and monitoring infrastructure.

Specific services and production deployment choices should follow the approved technical architecture and documented decisions.

## 9. Complete Repository Structure

The following is the intended repository organization. Some directories are currently empty and will receive implementation files as the relevant development work begins.

```text
THEERVU App/
│
├── apps/
│   └── web/
│       ├── public/
│       │
│       ├── src/
│       │   ├── app/
│       │   ├── components/
│       │   ├── features/
│       │   ├── hooks/
│       │   ├── lib/
│       │   ├── messages/
│       │   ├── styles/
│       │   └── types/
│       │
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
│   │   │
│   │   ├── tests/
│   │   │   ├── unit/
│   │   │   ├── integration/
│   │   │   └── fixtures/
│   │   │
│   │   └── pyproject.toml
│   │
│   └── worker/
│       ├── src/
│       │   └── theervu_worker/
│       │       ├── jobs/
│       │       └── tasks/
│       │
│       ├── tests/
│       └── pyproject.toml
│
├── packages/
│   ├── contracts/
│   │   ├── openapi/
│   │   └── schemas/
│   │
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
│   ├── decisions/
│   │
│   └── README.md
│
├── assets/
│   └── brand/
│
├── infra/
│   ├── docker/
│   ├── deployment/
│   └── monitoring/
│
├── .github/
│   ├── workflows/
│   └── ISSUE_TEMPLATE/
│
├── .editorconfig
├── .env.example
├── .gitattributes
├── .gitignore
├── README.md
├── SECURITY.md
├── pyproject.toml
└── uv.lock
```

### 9.1 Folder ownership and responsibilities

| Location | What belongs here |
|---|---|
| `apps/web/src/app/` | Application routes and layouts |
| `apps/web/src/components/` | Reusable interface components |
| `apps/web/src/features/` | Feature-specific frontend functionality |
| `apps/web/src/hooks/` | Reusable React hooks |
| `apps/web/src/lib/` | Frontend utilities and integrations |
| `apps/web/src/messages/` | Translation and localization messages |
| `apps/web/src/styles/` | Global styles and design foundations |
| `apps/web/src/types/` | Frontend TypeScript types |
| `services/api/src/theervu/api/` | API routing and request handling |
| `services/api/src/theervu/core/` | Shared backend configuration and core services |
| `services/api/src/theervu/modules/` | Backend business modules |
| `services/api/src/theervu/providers/` | External service integrations |
| `services/worker/src/theervu_worker/jobs/` | Background job definitions |
| `services/worker/src/theervu_worker/tasks/` | Background task implementations |
| `packages/contracts/` | Shared API and data contracts |
| `packages/api-client/` | Reusable API client |
| `database/seeds/` | Controlled development and test seed data |
| `database/tests/` | Database behavior tests |
| `supabase/migrations/` | Authoritative database migrations |
| `supabase/functions/` | Supabase functions, when required |
| `scripts/setup/` | Initial setup automation |
| `scripts/database/` | Database-related scripts |
| `scripts/development/` | Local development helpers |
| `scripts/testing/` | Test automation |
| `scripts/maintenance/` | Maintenance and cleanup scripts |
| `docs/product/` | Product research and requirements |
| `docs/design/` | UI/UX and design documentation |
| `docs/architecture/` | Technical architecture documentation |
| `docs/security/` | Security documentation |
| `docs/decisions/` | Architecture Decision Records |
| `infra/docker/` | Docker-related configuration |
| `infra/deployment/` | Deployment resources |
| `infra/monitoring/` | Monitoring and observability resources |



**frontend folder struture**

THEERVU App/
│
├── apps/
│   └── web/                         # FRONTEND ONLY
│       │
│       ├── public/
│       │   ├── images/
│       │   │   ├── brand/
│       │   │   ├── illustrations/
│       │   │   └── icons/
│       │   └── fonts/
│       │
│       ├── src/
│       │   ├── app/
│       │   │   ├── layout.tsx
│       │   │   │
│       │   │   ├── (public)/
│       │   │   │   ├── layout.tsx
│       │   │   │   ├── page.tsx
│       │   │   │   ├── how-it-works/page.tsx
│       │   │   │   ├── about/page.tsx
│       │   │   │   ├── supported-issues/page.tsx
│       │   │   │   ├── help/page.tsx
│       │   │   │   ├── contact/page.tsx
│       │   │   │   ├── privacy/page.tsx
│       │   │   │   └── terms/page.tsx
│       │   │   │
│       │   │   ├── (auth)/
│       │   │   │   ├── layout.tsx
│       │   │   │   ├── login/page.tsx
│       │   │   │   ├── register/page.tsx
│       │   │   │   └── forgot-password/page.tsx
│       │   │   │
│       │   │   ├── (workspace)/
│       │   │   │   └── app/
│       │   │   │       ├── layout.tsx
│       │   │   │       ├── page.tsx
│       │   │   │       ├── problem/
│       │   │   │       │   ├── start/page.tsx
│       │   │   │       │   ├── describe/page.tsx
│       │   │   │       │   ├── evidence/page.tsx
│       │   │   │       │   ├── processing/page.tsx
│       │   │   │       │   ├── review-facts/page.tsx
│       │   │   │       │   ├── summary/page.tsx
│       │   │   │       │   ├── resolution/page.tsx
│       │   │   │       │   ├── evidence-checklist/page.tsx
│       │   │   │       │   ├── complaint-preparation/page.tsx
│       │   │   │       │   └── next-steps/page.tsx
│       │   │       │       └── cases/
│       │   │       │           ├── page.tsx
│       │   │       │           └── [caseId]/page.tsx
│       │   │
│       │   ├── app/
│       │   │   ├── (admin-auth)/
│       │   │   │   └── admin/login/page.tsx
│       │   │   └── (admin-workspace)/
│       │   │       └── admin/
│       │   │           ├── layout.tsx
│       │   │           ├── page.tsx
│       │   │           ├── users/page.tsx
│       │   │           ├── cases/page.tsx
│       │   │           ├── content/page.tsx
│       │   │           ├── categories/page.tsx
│       │   │           ├── knowledge-sources/page.tsx
│       │   │           ├── resolution-rules/page.tsx
│       │   │           ├── audit-logs/page.tsx
│       │   │           └── staff-permissions/page.tsx
│       │   │
│       │   ├── components/
│       │   │   ├── layout/
│       │   │   │   ├── public-site-header.tsx
│       │   │   │   ├── public-site-footer.tsx
│       │   │   │   ├── public-site-shell.tsx
│       │   │   │   ├── user-workspace-header.tsx
│       │   │   │   ├── user-workspace-footer.tsx
│       │   │   │   ├── user-workspace-shell.tsx
│       │   │   │   ├── admin-sidebar.tsx
│       │   │   │   └── admin-shell.tsx
│       │   │   │
│       │   │   ├── navigation/
│       │   │   │   ├── main-navigation.tsx
│       │   │   │   └── language-switcher.tsx
│       │   │   │
│       │   │   ├── chatbot/
│       │   │   │   ├── assistant-launcher.tsx
│       │   │   │   ├── assistant-window.tsx
│       │   │   │   └── assistant-message.tsx
│       │   │   │
│       │   │   ├── carousel/
│       │   │   │   ├── review-carousel.tsx
│       │   │   │   └── carousel-controls.tsx
│       │   │   │
│       │   │   └── ui/
│       │   │       ├── primary-button.tsx
│       │   │       ├── form-field.tsx
│       │   │       ├── loading-indicator.tsx
│       │   │       └── error-message.tsx
│       │   │
│       │   ├── features/
│       │   │   ├── authentication/
│       │   │   ├── problem-intake/
│       │   │   ├── evidence-management/
│       │   │   ├── fact-review/
│       │   │   ├── resolution-guidance/
│       │   │   ├── complaint-preparation/
│       │   │   ├── case-management/
│       │   │   ├── admin-management/
│       │   │   ├── chatbot/
│       │   │   └── reviews/
│       │   │
│       │   ├── hooks/
│       │   ├── lib/
│       │   │   ├── api/
│       │   │   ├── auth/
│       │   │   ├── configuration/
│       │   │   └── validation/
│       │   │
│       │   ├── messages/
│       │   ├── providers/
│       │   ├── styles/
│       │   ├── types/
│       │   └── utils/
│       │
│       ├── tests/
│       │   ├── unit/
│       │   ├── integration/
│       │   └── e2e/
│       │
│       └── README.md
│
├── services/
│   └── api/                          # BACKEND ONLY
│
├── packages/
│   ├── contracts/                    # Shared API contracts
│   └── api-client/                   # Generated/typed API client
│
└── docs/
    ├── development/
    └── decisions/

**Folder ownership rule:** Put a file in the directory responsible for its primary purpose. Avoid placing business logic in frontend utility folders, API-specific code in shared packages, or database migration files in general-purpose scripts.

## 10. Documentation Organization

THEERVU development is guided by documented project phases.

| Phase | Document | Location |
|---|---|---|
| Project proposal | Project Proposal | `docs/product/proposal/` |
| Phase 1 | Market Research | `docs/product/market-research/` |
| Phase 2 | User Validation | `docs/product/user-validation/` |
| Phase 3 | Product Requirements | `docs/product/requirements/` |
| Phase 4 | Complete UI/UX Design | `docs/design/ui-ux/` |
| Phase 5 | Technical Architecture | `docs/architecture/system/` |
| Phase 6 | Development and Project Setup | Repository and development documentation |

The original phase documents are retained as project reference materials.

Important implementation changes should be documented rather than silently changing previously approved architectural decisions.

## 11. Development Environment

### Main development environment

The initial development environment is based on Windows 11, PowerShell, and Visual Studio Code.

### Planned tools

| Tool | Purpose |
|---|---|
| Git | Source control |
| GitHub | Repository hosting and collaboration |
| Node.js | Frontend development |
| npm | Frontend dependency management |
| Python | Backend and worker development |
| uv | Python workspace and dependency management |
| Docker | Local service and container management |
| PostgreSQL | Relational database |
| Supabase | Managed backend platform services |
| VS Code | Development environment |

### Python dependency management

THEERVU uses `uv` and `pyproject.toml` for Python project configuration and dependency management.

`uv.lock` records the resolved dependency versions.

The API and worker have their own project configurations. Dependencies should be added to the project that owns them.

Avoid maintaining duplicate dependency lists in manually managed `requirements.txt` files.

### Environment configuration

- `.env.example` contains safe configuration placeholders.
- `.env` is reserved for local configuration and must never be committed.
- Production secrets must be supplied through the deployment environment or a suitable secrets manager.
- Privileged credentials must never be exposed to browser-side code.

## 12. Security and Privacy

THEERVU may handle sensitive personal information, financial records, invoices, contracts, photographs, emails, and other supporting documents.

Security and privacy must therefore be part of the architecture from the beginning.

Key requirements include:

1. Secure authentication and authorization.
2. Private storage for uploaded documents.
3. Server-side validation and access checks.
4. Appropriate database access policies.
5. Protection against cross-user and cross-tenant data access.
6. Secure handling of environment variables and secrets.
7. Safe document-processing workflows.
8. Appropriate logging without exposing sensitive information.
9. Dependency and vulnerability monitoring.
10. Clear data retention and deletion policies.

Users must remain in control of their information and the documents they choose to use.

See [`SECURITY.md`](SECURITY.md) for the initial security policy.

## 13. Accuracy, Trust, and Responsible Guidance

THEERVU is intended to assist users in understanding and preparing for resolution processes. It must not present uncertain information as established fact.

The platform should:

- Distinguish user-provided facts from extracted information.
- Identify missing information instead of inventing it.
- Use maintained and verified reference material.
- Identify the jurisdiction and applicability of guidance.
- Communicate uncertainty and limitations.
- Allow users to review and correct generated documents.
- Avoid guaranteeing legal outcomes, refunds, compensation, or successful complaints.
- Never submit complaints automatically without an explicitly designed and authorized user-controlled process.

THEERVU is a support and preparation platform, not a substitute for qualified legal advice or an official decision-making authority.

## 14. Scalability and Future Expansion

The architecture should support future growth without introducing unnecessary complexity into the first release.

Potential future capabilities include:

- Additional Indian languages.
- Additional consumer problem categories.
- Additional jurisdictions and verified procedures.
- More advanced evidence organization.
- Improved document extraction.
- Case progress and follow-up tracking.
- Additional integrations with relevant services.
- Improved reporting and user guidance.

These are potential future directions, not commitments to include every feature in the first release.

New capabilities should be introduced only when supported by product requirements, research, and technical validation.

## 15. Current Project Status

**Current phase: Phase 6 — Development and Project Setup.**

Completed project foundations include:

- Project repository initialized with Git.
- Main repository directory structure created.
- Product and architecture documents organized.
- Local reference brand asset organized.
- Git ignore and file-handling rules established.
- Root project documentation and configuration files created.
- Python workspace initialized using `uv`.
- API and worker project metadata established.
- Dependency lockfile generated.

The current work is focused on establishing a reliable development foundation before implementing application functionality.

The existence of folders or configuration files does not mean their corresponding application features are implemented or production-ready.

## 16. Engineering Workflow

Development should follow a controlled workflow:

1. Review the relevant product requirement.
2. Review the approved UI/UX design and technical architecture.
3. Identify the responsible application or service.
4. Define interfaces and data contracts.
5. Implement the smallest appropriate change.
6. Add or update tests.
7. Run relevant validation and quality checks.
8. Review security and failure handling.
9. Update documentation where necessary.
10. Commit the verified change with a descriptive Git message.

Avoid large, unreviewed changes that combine unrelated features.

Do not replace existing project files or architectural decisions without first reviewing their purpose and impact.

## 17. Project Philosophy

THEERVU should not simply tell people what they might do.

It should help them understand:

- What happened.
- What information matters.
- What evidence supports their situation.
- Which options may be available.
- Why a particular next step is relevant.
- What they can prepare and do next.

The goal is to reduce confusion and make resolution processes more accessible.

---

### THEERVU (தீர்வு)

**Every problem deserves a solution.**

*Understand the problem. Organize the facts. Find the right path. Take the next step.*