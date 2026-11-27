# OpsBoard

An internal sales dashboard and resource-booking tool, built to practice and
demonstrate a full DevOps delivery path: React frontend, FastAPI backend,
Postgres, containerized with Docker, deployed to Kubernetes (AKS) via an
Azure DevOps CI/CD pipeline.

## What it does

- **Login** — JWT-based authentication.
- **Sales dashboard** — upload a CSV of sales records; view revenue summarized
  by region.
- **Bookings** — book a shared resource (e.g. a meeting room) for a time
  window, with overlap detection so two people can't double-book the same
  resource.

## Architecture

```
                    ┌─────────────────┐
   Browser  ──────▶ │  Ingress (nginx) │
                    └────────┬─────────┘
                 ┌───────────┴────────────┐
                 ▼                        ▼
     ┌───────────────────┐    ┌────────────────────┐
     │ opsboard-frontend  │    │ opsboard-backend    │
     │ (React + nginx)    │───▶│ (FastAPI)           │
     └───────────────────┘    └──────────┬──────────┘
                                          ▼
                               ┌────────────────────┐
                               │  Postgres            │
                               └────────────────────┘
```

## Naming conventions

| Resource type          | Convention                              | Example                          |
|-------------------------|------------------------------------------|-----------------------------------|
| Container image          | `opsboard-<component>`                   | `opsboard-backend`                |
| K8s Deployment            | `opsboard-<component>-deployment`         | `opsboard-backend-deployment`     |
| K8s Service               | `opsboard-<component>-svc`                | `opsboard-backend-svc`            |
| K8s ConfigMap/Secret      | `opsboard-<component>-config` / `-secret` | `opsboard-backend-config`         |
| Namespace                 | `opsboard`                                | —                                  |
| Pipeline stages            | PascalCase, verb-first                     | `Build`, `PublishImages`          |

## Key design decisions & trade-offs

**JWT over server-side sessions.** The frontend and backend scale
independently in Kubernetes (separate Deployments, separate replica counts).
Sessions would need a shared store like Redis to work correctly across
multiple backend pods; a signed, stateless JWT avoids that extra moving part.
Trade-off: revoking a token before it expires isn't free — fine here, the
first thing I'd reconsider if this grew.

**Multi-stage Docker builds for both images.** The backend build stage
installs `gcc`/`libpq-dev` to compile `psycopg2`, then the final image only
carries the compiled output — smaller image, smaller attack surface. Same
idea for the frontend: Node and the full `node_modules` tree never reach the
final image, which just serves the static bundle through nginx.

**Plain Kubernetes Secret, with a documented upgrade path.** The secret
manifest is a template — using it as-is (a base64-encoded Secret) is enough
to run the cluster, but it's not encrypted at rest by default and it's easy
to accidentally commit filled-in values. The intended production path is the
Azure Key Vault Secrets Store CSI driver, mounting secrets from Key Vault
directly into the pod. I left this as an explicit TODO in the pipeline
rather than pretending the simple version is the final answer — it's a
trade-off between "runnable now" and "production-grade," not an oversight.

**Non-root containers.** Both Dockerfiles create and run as a non-root user,
matching `runAsNonRoot: true` in the pod security context. The frontend
listens on 8080 instead of 80 for the same reason — ports below 1024 need
root.

**CSV upload skips bad rows instead of failing the whole batch.** More
usable for a demo (one malformed row doesn't block 500 good ones), but the
honest trade-off is that skipped rows currently aren't reported back to the
uploader individually — just a count. A real production version would need
a per-row error report.

**Image tags are the build ID, never `:latest`.** The pipeline substitutes
the actual `Build.BuildId` into the manifests before applying them, so every
deployment can be traced back to an exact commit and image, and rolling back
means pointing at a previous tag rather than guessing what `:latest` was at
some point in the past.

## Known limitations / what I'd do next

- No automated test suite yet beyond the pipeline placeholder — next
  priority would be `pytest` coverage for the backend routers.
- Secrets management is a template pending the Key Vault CSI migration
  described above.
- CORS is wide open (`allow_origins=["*"]`) for local/demo convenience; the
  AKS deployment should lock this to the actual ingress hostname.

## Running locally

```bash
# Backend
cd backend
pip install -r requirements.txt
export POSTGRES_HOST=localhost POSTGRES_USER=opsboard POSTGRES_PASSWORD=opsboard POSTGRES_DB=opsboard
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

## Running the tests

The backend tests need a running Postgres. With Docker Desktop:

```bash
docker run -d --name opsboard-pg -e POSTGRES_USER=opsboard -e POSTGRES_PASSWORD=opsboard -p 5432:5432 postgres:16
cd backend
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

Each test run creates its own throwaway database (`opsboard_test_*`), so it never touches your dev data.
