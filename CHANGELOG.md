# Changelog

## 1.14.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.13.1 — LLM Provider Error Redaction
## 1.13.1 — LLM Provider Error Redaction

### Fixed
- LLM provider adapters: Added API key redaction in `chat_completion()` error path. On `httpx.HTTPStatusError`, error bodies are inspected and authorization headers are stripped before re-raising, preventing key leakage in error messages.

## 1.13.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint
## 1.8.1 — OIDC Authentication Update

### Added
- OIDC authentication via Keycloak: SPA PKCE login flow with state + nonce + PKCE
- JWT token validation against issuer/audience claims
- Role-based authorization dependency (`get_current_user`) with viewer/analyst/admin role mapping
- Logout endpoint with Keycloak end_session URL generation
- Three new tests: `test_oidc_pkce_login_flow`, `test_oidc_login_without_state`, `test_get_current_user_no_authentication`

### Changed
- `backend/app/api/oidc.py`: Added `get_current_user` dependency function
- `tests/test_api.py`: Added OIDC authentication tests

### Fixed
- **Nonce verification bug in PKCE flow**: `oidc_login` now properly stores the OIDC nonce in `_pkce_store` alongside the code verifier, enabling successful verification in `oidc_callback`. Without this fix, the callback would always fail nonce verification because the nonce was generated but never persisted.

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

### Added
- New API endpoint `GET /api/v1/skills/{id}/lint` to retrieve lint report for a discovered skill by database ID
- Fetches skill content from disk and runs validation/linting
- Supports `include_lint` query parameter to optionally skip lint checks

### Verified
- All 71 backend tests pass
- All 5 frontend tests pass
- Skill-linter feature enhanced with lint-by-ID capability

Partial code published for continued development. Known issues: STATUS.md.

## 1.3.0 — work-in-progress checkpoint

### Fixed
- Fixed import error in `backend/tests/test_engine.py` (was `from backend.tests.conftest` now `from tests.conftest`)

### Verified
- All 67 backend tests pass
- All 5 frontend tests pass
- Skill-linter feature complete: completeness scoring, lint checks, validation API endpoint

Partial code published for continued development. See STATUS.md.

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.0.0 — 2026-10-16

### Added
- Skill Discovery Engine: recursively walks directory trees to find all `SKILL.md` files, parses YAML frontmatter, validates structure, and derives topic/scope from directory layout
- SQLite persistence layer for discovered skills with UTC timestamps, pagination, and full-text search
- REST API: `POST /api/v1/skills/discover`, `GET /api/v1/skills/search`, `GET /api/v1/skills/list`, `GET /api/v1/skills/{id}`, `DELETE /api/v1/skills/clear`
- React + TypeScript frontend dashboard with discovery form, searchable sortable skill table, and loading/error/empty states
- Backend test suite: engine unit tests (validation, topic derivation, discovery), API integration tests (HTTP boundary), persistence tests
- Frontend test suite: component behavior tests for dashboard and search
- SkillService layer: business logic separation wrapping discovery engine + SQLite persistence
- Content validators: completeness scoring (0-100) and authoring lint (bare URLs, h1 title, blank lines)
- Dockerfile for backend (nonroot) and frontend (nonroot)
- docker-compose.yaml with backend, frontend, and Keycloak services (Keycloak not yet wired)
- CI workflow: pytest backend, npm frontend build/test, Docker builds
- .env.example with blank credentials
- Architecture diagram and API documentation in README
- AI/ML evaluation section with labeled dataset and metrics

### Known Limitations

- No authentication (OIDC/Keycloak integration is planned)

Wall time: 0.01 seconds
