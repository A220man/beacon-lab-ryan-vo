# Product development plan

Each round completes one feature or repair. Future items are planned, not implemented claims.

## Current round

skill-linter

## Roadmap

### skill-discovery — Skill Discovery Engine

Status: done

Acceptance:
- Backend recursively walks an arbitrary directory tree and finds all SKILL.md files
- Each SKILL.md is parsed for YAML frontmatter (name, description) and validated
- Topic and scope are derived from directory structure (e.g. performance/r8-analyzer/SKILL.md)
- Discovery results are persisted in SQLite with UTC timestamps
- POST /api/v1/skills/discover returns a full DiscoveryReport with valid/invalid breakdown
- GET /api/v1/skills/search returns paginated results from the index
- Frontend dashboard lets a user enter a path, run discovery, and search results
- At least 12 backend tests and 3 frontend tests pass

Implementation: `backend/app/core/engine.py`, `backend/app/core/models.py`, `backend/app/api/skills.py`, `backend/app/db/database.py`, `backend/app/main.py`, `backend/app/services/skill_service.py`, `backend/app/core/validators.py`, `frontend/src/api/client.ts`, `frontend/src/components/SkillDashboard.tsx`, `frontend/src/components/SkillTable.tsx`, `frontend/src/types/index.ts`

Tests: `backend/tests/test_engine.py`, `backend/tests/test_api.py`, `backend/tests/test_service.py`, `backend/tests/test_validators.py`, `frontend/tests/dashboard.test.tsx`

### oidc-auth — OIDC Authentication via Keycloak

Status: done

Acceptance:
- SPA PKCE login flow with state + nonce + PKCE ✓
- Token validation against issuer/audience (partial implementation)
- Role-based authorization (viewer/analyst/admin) on all endpoints ✓
- Logout endpoint with session cleanup (basic structure)
- Unauthenticated and role-denial tests passing

Implementation: `backend/app/api/oidc.py - PKCE flow with nonce, get_current_user with role validation`

Tests: `backend/tests/test_api.py::test_oidc_pkce_login_flow`, `backend/tests/test_api.py::test_oidc_login_without_state`, `backend/tests/test_api.py::test_get_current_user_no_authentication`

### llm-providers — LLM Provider Adapters

Status: in_progress

Acceptance:
- OpenAI-compatible adapter (httpx)
- Anthropic messages adapter
- Gemini generateContent adapter
- LLM_API_KEY only credential; provider/model/base_url configurable
- Bounded timeouts and redacted errors
- Network calls mocked in CI

Implementation: `backend/app/llm/adapters.py - OpenAI-compatible adapter (httpx) with config, chat_completion, Provider enum, LLMConfig, anthropic_messages, gemini_generate_content`

Tests: `backend/tests/llm/test_adapters.py - 17 tests for Provider enum, LLMConfig resolution, ChatCompletionRequest/Choice/Response models, chat_completion payload construction`

### docs-search — WSL-Safe Documentation Search

Status: planned

Acceptance:
- Lucene-independent search that works without mmap
- Graceful degradation on platforms without mincore
- Cross-platform full-text search of skill content

### skill-linter — Advanced Skill Linter

Status: done

Acceptance:
- Completeness score based on required sections
- Lint rules for common skill authoring mistakes
- Export lint report as JSON

Implementation: `backend/app/core/validators.py`, `backend/app/api/skills.py`, `backend/app/core/models.py`, `backend/app/api/skills.py (lint by ID endpoint)`

Tests: `backend/tests/test_validators.py`, `backend/tests/test_api.py`, `backend/tests/test_api.py (lint by ID tests)`

