# THEERVU Python Naming Convention

## 1. General rules

- Use lowercase `snake_case` for Python module and file names.
- Choose descriptive names that communicate one clear responsibility.
- Prefer domain terminology used by THEERVU.
- Avoid vague names such as `helper.py`, `utils.py`, `common.py`, and `stuff.py`.
- Do not use unexplained abbreviations.
- Keep Python package initialization files named `__init__.py`.

## 2. File role suffixes

| Responsibility | Naming pattern | Example |
|---|---|---|
| Application entry point | `application.py` | `application.py` |
| Configuration | `*_config.py` | `app_config.py` |
| Environment settings | `*_settings.py` | `environment_settings.py` |
| API routes | `*_routes.py` | `health_routes.py` |
| Business logic | `*_service.py` | `complaint_service.py` |
| Data access | `*_repository.py` | `complaint_repository.py` |
| Database models | `*_model.py` | `user_model.py` |
| Validation schemas | `*_schema.py` | `complaint_request_schema.py` |
| Background tasks | `*_task.py` | `evidence_extraction_task.py` |
| Background jobs | `*_job.py` | `document_processing_job.py` |
| Tests | `test_*.py` | `test_complaint_service.py` |

## 3. Domain terminology

Use clear THEERVU domain names such as:

- `user`
- `complaint`
- `evidence`
- `document`
- `resolution`
- `knowledge`
- `notification`

## 4. Worker conventions

Use descriptive worker files such as:

- `worker_application.py`
- `worker_config.py`
- `document_processing_job.py`
- `evidence_extraction_task.py`

## 5. Consistency

The same naming conventions apply to the API, worker, tests, scripts, and future Python modules.

Do not rename established files without checking their imports, tests, and references first.
