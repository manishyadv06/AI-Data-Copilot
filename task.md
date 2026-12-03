# Release Audit and Hardening Tasks

## Phase 0 — Git & Repository Audit
- [ ] Scan codebase for TODO, FIXME, HACK, TEMP, DEBUG, experimental/placeholder logic

## Phase 1 — Dead Code & File Cleanup
- [ ] Delete `exploration.tsx`
- [ ] Delete `test_redis.py`
- [ ] Delete `task.md` (this file will be kept as tracking task.md under .agents/ or artifacts directory)
- [ ] Delete `test_dataforge.db`
- [ ] Create `scripts/` directory
- [ ] Move `validate_deps.py` -> `scripts/validate_deps.py`
- [ ] Move `startup.bat` -> `scripts/startup.bat`
- [ ] Move `setup_instructions.md` -> `docs/setup_instructions.md`

## Phase 2 — Repository Structure Hardening
- [ ] Structure folder alignment: backend, frontend, tests, docs, monitoring, .github, scripts, assets
- [ ] Remove root clutter

## Phase 3 — Dependency Audit
- [ ] Audit requirements.txt
- [ ] Generate clean requirements.txt
- [ ] Generate requirements-lock.txt

## Phase 4 — Security Audit
- [ ] Audit hardcoded values and configs
- [ ] Confirm .env is ignored and .env.example is populated
- [ ] Verify docker service networking

## Phase 5 — Docker & Infrastructure Audit
- [ ] Audit Dockerfile and docker-compose.yml (remove version, verify dependencies/healthchecks)

## Phase 6 — README Rewrite (Premium)
- [ ] Complete rewrite of README.md with diagrams, tech stacks, setup, API details, and roadmap

## Phase 7 — .gitignore Audit
- [ ] Review and update .gitignore with standard exclusions

## Phase 8.5 — Portfolio Asset Generation
- [ ] Generate asset screenshots: dashboard, sql-generator, profiler, er-diagram, docs-center, grafana-dashboard, login-screen, hero banner

## Phase 9 — Release Readiness Report
- [ ] Generate final release readiness report scorecard
