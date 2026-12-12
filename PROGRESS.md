# Project Progress

**Last updated:** 2026-12-12

## Current phase

V1 planning and product discovery. The web application has not started because the course requires customer validation and an approved design before product code.

## Completed

- Created the public GitHub repository `Olzhas-KHusain/kezekAI`.
- Added initial repository documentation: README.md, SPEC.md, PROGRESS.md, PLAN.md, and AGENTS.md.
- Recorded the product direction as a configurable service-business operations platform.
- Recorded that the initial target segment, stack, integrations, and feature scope still need decisions and validation.
- Installed 20 approved upstream skills under .agents/skills/; source and revision data are recorded in skills-lock.json.
- Removed the obsolete root SKILLS.md placeholder in [PR #3](https://github.com/Olzhas-KHusain/kezekAI/pull/3), closing [Issue #2](https://github.com/Olzhas-KHusain/kezekAI/issues/2).
- Added booking-rules, role-access, and status-flow project skills under .agents/skills/ in [PR #6](https://github.com/Olzhas-KHusain/kezekAI/pull/6), closing [Issue #5](https://github.com/Olzhas-KHusain/kezekAI/issues/5).
- Created [Issue #10](https://github.com/Olzhas-KHusain/kezekAI/issues/10) to track the V1 roadmap, owner-intervention log, and design/validation gates.
- Drafted the V1 design and roadmap and created equivalent office-hours, CEO, design, and engineering reviews using installed project skills; these remain unapproved and make no claim of market validation.

## In progress

- Review the V1 roadmap and respond to the blockers in `docs/OPEN_QUESTIONS.md`.
- Confirm the first segment and collect genuine customer evidence before product coding.
- Approve/revise the V1 design and select the stack before implementation.

## Not started

- Application code is tracked separately in PR #14.
- No customer interviews, demand experiments, or pilot results are recorded yet.
- No third-party APIs have been integrated.
- Planning artifacts have used the `brainstorming`, `frontend-design`, `writing-plans`, and project `booking-rules`, `role-access`, and `status-flow` skills; the application code and test harness are not present.
- The V1 design proposal is draft only; owner approval and product-validation evidence are pending.
- The 20 approved upstream skills are installed in the original local checkout but are not all tracked on GitHub `main`; review/integration remains open in [Issue #1](https://github.com/Olzhas-KHusain/kezekAI/issues/1).
- No load tests have been recorded.

## k3s deployment, 12 December 2026

- Platform scope and deployment evidence are tracked under [Issue #13](https://github.com/Olzhas-KHusain/kezekAI/issues/13). The [k3s runbook](k8s/README.md) records image builds, Secret bootstrap, and rollout checks.
- `sh -n k8s/bootstrap.sh`, `sh k8s/bootstrap.sh`, `kubectl apply --dry-run=server -f k8s/`, and `kubectl apply -f k8s/` completed against the k3s node. The existing runtime Secret was reused and `pgdata` remained bound to its original 10 GiB volume.
- `kubectl -n kezekai rollout status deploy/postgres --timeout=110s` completed. The Ubuntu kernel was denying signals between PostgreSQL processes under containerd's default AppArmor profile. The deployed container uses a PostgreSQL-only enforcing profile with the exact stacked peer rule from [containerd PR #14487](https://github.com/containerd/containerd/pull/14487). A PostgreSQL catalog query confirmed `btree_gist` and that the application role has no superuser privileges.
- `docker build --platform linux/amd64 --build-arg VITE_API_BASE_URL=/api/v1 -t kezekai/web:ed3896a frontend` passed, and `k3s ctr images import --platform linux/amd64` imported the React image. `curl` returned HTTP 200 over trusted HTTPS for the root and HTTP 301 from port 80 to HTTPS. The Let's Encrypt certificate is Ready.

- `docker build --platform linux/amd64 -t kezekai/api:ed3896a backend` succeeded, but the newly resolved FastAPI release refused the legacy `openapi_version` constructor argument. The corrected `kezekai/api:ed3896a-k8s1` image reuses those dependency layers. A container import and schema generation check confirmed OpenAPI 3.1.0.
- After SSH import and a second `kubectl apply -f k8s/`, `kubectl -n kezekai rollout status deployment/<name> --timeout=50s` succeeded for PostgreSQL, API and web. `kubectl -n kezekai get deploy,pods,pvc,certificate` reported all three pods `Running`, `1/1` and zero restarts. FastAPI reported startup complete and created 11 application tables.
- A PostgreSQL catalog check showed the status and idempotency constraints and the UTC GiST exclusion constraint. A `psql` transaction on a temporary clone of `bookings` rejected overlap with the buffer (`23P01`) and accepted the slot after cancellation. The transaction was rolled back.
- `curl` verified trusted TLS and HTTP 200 at the root, HTTP 401 at `/api/v1/auth/me` without a session, and the expected business-not-found HTTP 404 from the database-backed public business route.

## Evidence policy

Update this file when work is actually completed. Add links to issues, pull requests, commits, reports, and demos where available. Never mark planned work as completed or enter fabricated metrics.
