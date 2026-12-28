# Technology decisions

Phase 5.2 pins NumPy 2.3.5 (BSD), ONNX Runtime 1.23.2 (MIT) and tokenizers 0.22.2 (Apache). Distribution metadata checked locally. The [MiniLM model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) identifies the Apache-2.0 model. Use CPU inference and exact in-memory ranking for this experiment. pgvector, persisted indexes and a full Sentence Transformers runtime remain options for later evaluation. [ADR 0013](decisions/0013-local-embeddings.md).

Phase 4.2 uses [ReportLab 4.4.10](https://pypi.org/project/reportlab/4.4.10/) (BSD) and its bundled Bitstream Vera fonts. Dependencies locked with uv include Pillow 13.0.0 (MIT-CMU) and charset-normalizer 3.5.3 (MIT). License metadata checked locally. [ADR 0011](decisions/0011-approved-versions.md) supersedes the proposed Chromium renderer for Classic.

Phase 4.1 adds no Python or npm dependencies. The [gateway](../apps/backend/app/tailoring/gateway.py) uses Python http.client, Pydantic and [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs). No model weights were installed or evaluated.

Phase 3.1 locks [pypdf 7.4.2](https://pypi.org/project/pypdf/7.4.2/) (BSD-3-Clause), [python-multipart 0.0.37](https://pypi.org/project/python-multipart/0.0.37/) (Apache-2.0) and [defusedxml 0.7.1](https://pypi.org/project/defusedxml/0.7.1/) (PSFL). Licenses checked in installed distribution metadata. Python's zipfile and a constrained XML reader handle DOCX input. python-docx and rendering remain prospective. See [ADR 0008](decisions/0008-document-intake.md).

Phase 1 locks the foundation in [uv.lock](../apps/backend/uv.lock) and [package-lock.json](../apps/frontend/package-lock.json). Later rows remain plans for the [product journeys](PRODUCT_REQUIREMENTS.md). Foundation images are pinned by digest. The readiness check uses SQLAlchemy async sessions with psycopg to bound waiting without blocking the FastAPI event loop. Alembic runs synchronously in its own process.

The React ESLint plugin currently installed declares support through ESLint 9. npm flagged 9.39.5 as unsupported. Track replacement or upgrade when compatible. It is a development dependency. Locked versions alone do not establish freedom from vulnerabilities.

## Essential for MVP

Phase 2 registration uses argon2-cffi 25.1.0 (MIT) and email-validator 2.4.0 (Unlicense). The lockfile fixes transitive versions. The small two-field form uses native form inputs and the existing typed client. Pydantic enforces the contract. Revisit a form library for repeated profile fields.

Phase 2.2 adds PyJWT 2.15.1 (MIT), PostgreSQL row locks, browser Web Locks and BroadcastChannel. See [the session decision](decisions/0003-sessions.md).

| Choice | Why it earns a place | Cost or alternative |
| --- | --- | --- |
| Node.js 24 LTS, npm, Next.js 16 App Router, compatible stable React 19, TypeScript, Tailwind CSS 4 | Typed responsive UI with routing and server-rendered public pages. Use client components for editing and review | Two runtimes to maintain. Keep all business rules in Python |
| Accessible native controls, selected shadcn/ui components, React Hook Form and Zod for nested forms | Repeated experience and education fields need useful inline errors | Own the copied components and test keyboard support. Server validation remains authoritative |
| Python 3.13 in containers, FastAPI, Pydantic 2, Uvicorn, REST and OpenAPI | Typed inputs and interactive contracts for a Python document and ML ecosystem | Use sync handlers for blocking DB work. Recheck model wheel compatibility before Phase 5 |
| PostgreSQL 18, psycopg 3, SQLAlchemy 2.0, Alembic | Transactions protect immutable versions and owner relationships. One database also supports lexical search | Requires a database locally. Use real PostgreSQL in integration tests |
| Argon2id via maintained Python library, PyJWT, opaque rotated refresh tokens | Separate password verification, short access and revocation | A session lookup adds work but allows immediate revocation |
| Private local volume, pypdf, python-docx, Jinja2 with escaping, isolated HTML to PDF via Chromium | Read text PDFs and DOCX, preview and print one template locally | Scans and complex tables need manual correction. Disable external resources and active content |
| Pure Python normalization and scoring, provider interface, local Ollama adapter and deterministic fallback | Repeatable comparisons and an AI-assisted path with no mandatory hosted API | Local model quality and memory vary. Confirm model license before downloading |
| PostgreSQL job table and separate worker from Phase 2 | Durable work and retries without a separate broker | Polling adds latency. Limit concurrency and measure backlog |
| Git, Docker Compose on Linux containers, npm lockfile, uv lockfile, Ruff, ESLint, Prettier, pytest, Vitest, Playwright, CI | One reproducible path for development and demonstration | Use local checks when hosted CI is unavailable. Build a local equivalent for each GitHub Actions job |

## Required for production readiness

Use least-privilege Linux containers, TLS at a managed ingress or Nginx, encrypted persistent storage and tested restores, secrets injection, isolated workers, request limits, structured redacted logs, readiness probes, dependency and image scanning, accessibility and end-to-end checks, k6 load tests and alerting. Self-hosted Prometheus and Grafana are the default for metrics and dashboards once operating a service. Keep the local demo independent of them.

## Advanced portfolio enhancement

- Phase 5 adds pgvector, local Sentence Transformers from a license-reviewed Hugging Face model and PostgreSQL full-text search. Start with exact owner-scoped similarity. Measure before adding approximate indexes.
- Add scikit-learn for a reproducible TF-IDF baseline, TanStack Query for shared asynchronous state and polling, and Recharts with accessible tables for analytics when those screens exist.
- Introduce S3-compatible private object storage when multiple hosts need shared objects. Keep the volume adapter. Evaluate MinIO distribution, support and licensing at selection time.
- Add DOCX output and isolated LaTeX export, evaluation datasets and per-model telemetry. Use SSE only for a demonstrated streaming need. Poll job status first.

## Optional future improvement

| Candidate | Trigger |
| --- | --- |
| Redis and Celery | Database queue contention or scheduled routing requirements measured under load. Keep database job records authoritative |
| Gemini or OpenAI-compatible adapters | Explicit privacy consent and verified free availability. Never auto-upgrade billing or fail over to a remote provider |
| LangChain, LangGraph | Repeated adapter complexity or resumable branching workflows beyond the job state machine |
| Zustand, WebSockets | Demonstrated cross-screen local state or bidirectional real-time interaction |
| PyMuPDF, OCR | Parsing benchmarks and acceptable distribution terms. Keep pypdf until then |
| Pre-commit hooks, OpenTelemetry, Terraform, Kubernetes | Optional developer automation, cross-service traces, repeatable approved hosting, or post-release orchestration study respectively |
| Google OAuth, AWS infrastructure | User demand and separate deployment or provider approval. No cloud dependency |

## Official references checked for the design

- [Node releases](https://nodejs.org/en/about/previous-releases), [Next.js support policy](https://nextjs.org/support-policy) and [installation](https://nextjs.org/docs/app/getting-started/installation) inform the runtime pairing. Run lint explicitly in CI.
- [Python support](https://devguide.python.org/versions/), [FastAPI dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/) and [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/) inform runtime selection and validation.
- [PostgreSQL support](https://www.postgresql.org/support/versioning/), [SQLAlchemy session scope](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) and [Alembic autogeneration](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) support one session per unit of work and human-reviewed migrations.
- [Compose startup ordering](https://docs.docker.com/compose/how-tos/startup-order/) and [pgvector filtering](https://github.com/pgvector/pgvector#filtering) inform the deployment and search plans. See [security sources](SECURITY.md) for control selection.
