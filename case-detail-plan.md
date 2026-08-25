# Case Detail Page — Investigation Workbench Plan

## Top-Level Overview

Transform the Reports table from a read-only list into an analyst investigation center.
Every scan result row becomes a clickable entry point into a full **Case Detail Page**
that surfaces evidence, supports analyst decisions, tracks status, enables assignment
and comments, and writes every action to the existing immutable audit trail.

**Scope (MVP Operational — Phase 1 of the roadmap described in the request):**
- Clickable rows → `/reports/:id` detail page
- Extended `ScanResult` model: `status`, `assignee_id`, case-level metadata
- New backend endpoints: update case status, assign analyst, add comment
- New `CaseComment` model for internal notes
- Enhanced `ReportDetail` response: full `signals[]` array, `raw_input`, `assignee`, audit history
- Frontend `CaseDetail` page with four panels: Summary, Evidence, Decision, History

**Out of scope for this plan (Phase 2–5 per roadmap):**
- OCR / video analysis
- Redirect chain tracing / domain reputation API calls
- pgvector / Neo4j entity graph
- AI copilot panel
- SLA alerting / bulk actions

---

## Architecture Diagram

```
Reports Table (frontend/src/pages/Reports.tsx)
  row click → navigate to /reports/:id

App.tsx  →  Route /reports/:id  →  CaseDetail.tsx
              │
              ├── GET /reports/:id        ← enhanced ReportDetail
              ├── POST /reports/:id/comments
              ├── PATCH /reports/:id/status
              ├── PATCH /reports/:id/assign
              └── GET /audit/?target_id=:id  ← existing audit endpoint

ScanResult (DB)  +  new fields: status, assignee_id
CaseComment (DB) — new table: id, scan_id, author_id, body, created_at
AuditLog (DB)    — existing, reused for history panel
```

---

## Sub-Tasks

---

### Sub-Task 1 — Extend `ScanResult` model with `status` and `assignee_id`

**Intent**
Add two new columns to the existing `scan_results` table so each case can track
its workflow state and assigned analyst. These are the minimum fields needed before
any frontend work can proceed.

**Expected Outcomes**
- `ScanResult` has two new optional fields: `status` (string, default `"baru"`) and
  `assignee_id` (int FK → `users.id`, nullable).
- Valid status values: `baru | dalam_review | perlu_bukti | diteruskan | selesai | ditolak`
- SQLite migration handled via `SQLModel.metadata.create_all()` with `checkfirst=True`
  (existing prototype approach — no Alembic needed for SQLite prototype).
- `ReportListItem` schema exposes `status` field for the table column.

**Todo List**
1. In `backend/models/scan.py` add `status: str` (default `"baru"`, max 32) and
   `assignee_id: Optional[int]` (FK → `users.id`) to `ScanResult`.
2. In `backend/schemas/report.py` add `status: str` to `ReportListItem`.
3. In `backend/routers/reports.py` `list_reports()` map the new `status` field into
   each `ReportListItem` returned.
4. Add a `status` column to the `Reports.tsx` table (after Classification column).

**Relevant Context**
- `backend/models/scan.py` — `ScanResult` model (line 7–18)
- `backend/schemas/report.py` — `ReportListItem` (line 6–13)
- `backend/routers/reports.py` — `list_reports()` (line 57–85)
- `frontend/src/pages/Reports.tsx` — table columns (line 134–141)
- `backend/database.py` — `create_all` call to verify checkfirst pattern

**Status** — [x] done

---

### Sub-Task 2 — Add `CaseComment` model

**Intent**
Analysts need to leave internal notes on a case. A dedicated `case_comments` table
keeps notes separate from audit logs (which record system-level actions) and from
the main scan result record.

**Expected Outcomes**
- New file `backend/models/comment.py` with `CaseComment` table model.
- Fields: `id`, `scan_id` (FK → `scan_results.id`), `author_id` (FK → `users.id`),
  `body` (text, max 2000), `created_at`.
- Model imported in `backend/main.py` (or wherever `create_all` is called) so the
  table is created on startup.
- New Pydantic schemas in `backend/schemas/comment.py`:
  `CommentCreate` (body), `CommentRead` (id, scan_id, author_id, author_username, body, created_at).

**Todo List**
1. Create `backend/models/comment.py` with `CaseComment` SQLModel.
2. Create `backend/schemas/comment.py` with `CommentCreate` and `CommentRead`.
3. Import `CaseComment` in `backend/main.py` before `create_all()` runs so the table
   is auto-created on next startup.

**Relevant Context**
- `backend/models/audit.py` — pattern to follow for a new model
- `backend/main.py` — where `SQLModel.metadata.create_all(engine)` is called
- `backend/schemas/audit.py` — pattern for read schemas

**Status** — [x] done

---

### Sub-Task 3 — Enhanced `GET /reports/{report_id}` response

**Intent**
The existing endpoint returns only `raw_input` and a plain-text `signals_summary` string.
The detail page needs the full structured `signals[]` array, the `assignee` username,
and current `status` so the frontend can render the Evidence panel and Decision panel
without additional requests.

**Expected Outcomes**
- `ReportDetail` schema extended with:
  - `signals: list[SignalItem]` — the full structured array (already in `schemas/scan.py`)
  - `status: str`
  - `assignee_id: Optional[int]`
  - `assignee_username: Optional[str]` — looked up from users table in the router
  - `scanned_by_username: Optional[str]` — looked up from users table
- `GET /reports/{report_id}` router updated to populate all new fields.
- `signals_summary` kept for backward compatibility.

**Todo List**
1. In `backend/schemas/report.py` extend `ReportDetail` with the new fields listed above.
   Import `SignalItem` from `schemas/scan.py`.
2. In `backend/routers/reports.py` `get_report()`:
   - Parse `record.signals` JSON into a list of `SignalItem`.
   - Look up `assignee_username` and `scanned_by_username` from the `users` table.
   - Populate the new fields in the returned `ReportDetail`.

**Relevant Context**
- `backend/schemas/report.py` — `ReportDetail` (line 16–18)
- `backend/schemas/scan.py` — `SignalItem` (line 12–16)
- `backend/routers/reports.py` — `get_report()` (line 154–175)
- `backend/models/user.py` — `User` model for username lookup

**Status** — [x] done

---

### Sub-Task 4 — New case mutation endpoints

**Intent**
The frontend needs three write operations: update status, assign analyst, and post a
comment. These map to three new routes on the `/reports` router. Each write must be
audit-logged using the existing `log_action()` utility.

**Expected Outcomes**

**`PATCH /reports/{id}/status`**
- Body: `{ "status": "dalam_review" }`, validated against the six allowed values.
- Roles: admin, operator.
- Saves new status on `ScanResult`.
- Audit log: action `"case_status_change"`, target_id = scan_id, detail includes
  `old_status`, `new_status`.
- Returns updated `ReportDetail`.

**`PATCH /reports/{id}/assign`**
- Body: `{ "assignee_id": 3 }` (or `null` to unassign).
- Roles: admin, operator.
- Validates that `assignee_id` references an existing active user.
- Saves `assignee_id` on `ScanResult`.
- Audit log: action `"case_assign"`, detail includes `assignee_id`, `assignee_username`.
- Returns updated `ReportDetail`.

**`POST /reports/{id}/comments`**
- Body: `CommentCreate` (body string, max 2000, non-empty after strip).
- Roles: admin, operator, auditor.
- Saves new `CaseComment` row.
- Audit log: action `"case_comment"`, target_id = scan_id, detail includes `comment_id`.
- Returns `CommentRead`.

**`GET /reports/{id}/comments`**
- Roles: all authenticated.
- Returns `list[CommentRead]` ordered by `created_at` asc.
- Joins `users` table to populate `author_username`.

**Todo List**
1. In `backend/schemas/report.py` add `StatusUpdate` (body: `status: str`) and
   `AssignUpdate` (body: `assignee_id: Optional[int]`) request schemas with validation.
2. In `backend/routers/reports.py` add the four new route handlers.
3. Ensure `CaseComment` is imported in the router file.
4. Register new audit action literals in comments (no enum needed — strings match
   the existing pattern in `utils/audit.py`).

**Relevant Context**
- `backend/routers/reports.py` — existing router, add at end
- `backend/utils/audit.py` — `log_action()` signature
- `backend/schemas/comment.py` — created in Sub-Task 2
- `backend/auth/dependencies.py` — `require_role()` factory

**Status** — [x] done

---

### Sub-Task 5 — Frontend routing: add `/reports/:id` route

**Intent**
Wire the new `CaseDetail` page into React Router and make every row in the Reports
table navigate to it on click.

**Expected Outcomes**
- `frontend/src/App.tsx` has a new nested route `reports/:id` → `<CaseDetail />`.
- `frontend/src/pages/Reports.tsx` table rows have `onClick` that calls
  `navigate(`/reports/${r.id}`)` and have `cursor-pointer` CSS class.
- A stub `frontend/src/pages/CaseDetail.tsx` file exists (can be minimal; filled in
  Sub-Task 6).

**Todo List**
1. Create stub `frontend/src/pages/CaseDetail.tsx` that renders `<div>Loading…</div>`.
2. In `frontend/src/App.tsx` import `CaseDetail` and add `<Route path="reports/:id" element={<CaseDetail />} />`.
3. In `frontend/src/pages/Reports.tsx` import `useNavigate` and add `onClick` to `<tr>`.

**Relevant Context**
- `frontend/src/App.tsx` — routing (line 28–34)
- `frontend/src/pages/Reports.tsx` — table row (line 144–158)

**Status** — [x] done

---

### Sub-Task 6 — Build `CaseDetail` page — Summary + Evidence panels

**Intent**
Implement the top half of the Case Detail page: the Summary card (case metadata) and
the Evidence panel (structured signal list with highlighted matched text, and the
full raw_input display).

**Expected Outcomes**
- `CaseDetail.tsx` fetches `GET /reports/:id` on mount and shows a loading/error state.
- **Summary panel** displays: Case ID, input type, source text/URL (truncated with expand),
  scan timestamp, classification tag, risk score badge, scan mode, status badge,
  assigned analyst (or "Belum ditugaskan"), scanned by.
- **Evidence panel** displays:
  - Ordered list of triggered signals, each showing `rule_name`, `category` badge,
    `matched_text` (highlighted in a `<mark>` tag if found in `raw_input`), and `weight`.
  - A "No signals" empty state if signals array is empty.
  - For **text** input type: display `raw_input` with matched phrases highlighted
    using a `String.replace` + `dangerouslySetInnerHTML` approach (raw_input is
    already sanitized at ingest).
  - For **URL** input type: display the raw URL as a plain `<a>` link (no highlight);
    the signals list alone is sufficient evidence.
- Back button → `navigate(-1)`.

**Todo List**
1. Define TypeScript interfaces in `CaseDetail.tsx`:
   `CaseDetailData` matching the extended `ReportDetail` backend response.
2. Fetch on mount using `api.get<CaseDetailData>(`/reports/${id}`)`.
3. Render Summary panel as a two-column grid of label/value pairs.
4. Render Evidence panel as a sorted signal list (descending by `weight`).
5. Add raw input display: URL → plain `<a>` link; text → phrase-highlighted paragraph.
6. Style consistently with existing Tailwind patterns in `Reports.tsx` and `Scan.tsx`.

**Relevant Context**
- `frontend/src/components/SignalList.tsx` — existing signal rendering component
  (consider reusing or extending rather than reimplementing)
- `frontend/src/components/RiskBadge.tsx` — reuse
- `frontend/src/components/ClassificationTag.tsx` — reuse
- `frontend/src/pages/Scan.tsx` — inline result display pattern to follow (line 120–183)

**Status** — [x] done

---

### Sub-Task 7 — Build `CaseDetail` page — Decision + History panels

**Intent**
Implement the bottom half of the Case Detail page: the Decision panel (status change,
assign analyst, export evidence button) and the History panel (comments + audit log).

**Expected Outcomes**
- **Decision panel** (admin/operator only via role check from `useAuth`):
  - Status dropdown with the six valid values; on change calls
    `PATCH /reports/:id/status` and refreshes the case.
  - Assign dropdown populated from `GET /users/`; filtered client-side to only users
    with `role === "admin" || role === "operator"` (auditors are read-only and must
    not receive assignments); on change calls `PATCH /reports/:id/assign` and refreshes.
  - "Export bukti" button that downloads the existing JSON export for this single case
    (reuse `/reports/export?format=json` with an id filter, or construct a client-side
    JSON blob from the already-fetched data — prefer the simpler client-side approach).
- **Comment input** (admin/operator/auditor):
  - Textarea + "Kirim" button; calls `POST /reports/:id/comments`.
  - Comment list fetched from `GET /reports/:id/comments` on mount and after each post.
  - Each comment shows: author username, timestamp, body.
- **History / Audit panel**:
  - Calls `GET /audit/?target_id=:id` (existing endpoint, filtered by `target_id`).
  - Shows a timeline of: action type, acting user, timestamp, detail summary.
  - Auditor and admin can see; operator sees only their own actions (enforced by
    backend role check on the `/audit/` endpoint — no frontend filter needed).
- Mutation error states shown as inline error text (no toasts needed for prototype).

**Todo List**
1. Add `users` fetch (for assign dropdown) behind role guard in `CaseDetail.tsx`.
2. Implement `handleStatusChange()` calling `PATCH /reports/:id/status`.
3. Implement `handleAssign()` calling `PATCH /reports/:id/assign`.
4. Implement comment fetch + post cycle.
5. Implement audit history fetch from `GET /audit/?target_id=:id`.
6. Render all panels; add "export evidence" client-side JSON download.
7. Add `target_id` filter support to `GET /audit/` backend endpoint if not already
   present (check `backend/routers/audit.py`).

**Relevant Context**
- `backend/routers/audit.py` — check if `target_id` query param already supported
- `frontend/src/context/AuthContext.tsx` — `useAuth()` exposes `user.role`
- `frontend/src/lib/api.ts` — Axios instance
- `frontend/src/pages/AuditLog.tsx` — existing audit fetch pattern to follow

**Status** — [x] done

---

### Sub-Task 8 — Audit endpoint: add `target_id` filter

**Intent**
The History panel needs `GET /audit/?target_id=:id` to retrieve only the audit entries
related to a specific case. The current audit endpoint may not support this query param.

**Expected Outcomes**
- `GET /audit/` accepts an optional `target_id: int` query parameter.
- When provided, results are filtered to `audit_logs.target_id = :target_id`.
- Existing filters (user_id, action, date range, pagination) still work.

**Todo List**
1. Read `backend/routers/audit.py` to confirm whether `target_id` filter is missing.
2. If missing, add `target_id: Optional[int] = Query(None)` parameter and a
   `.where(AuditLog.target_id == target_id)` clause to the query builder.

**Relevant Context**
- `backend/routers/audit.py` — full file
- `backend/models/audit.py` — `AuditLog.target_id` field already exists

**Status** — [x] done

---

## Implementation Order

The sub-tasks must be executed in this order because of dependencies:

```
Sub-Task 1  (DB model + schema + list column)
    ↓
Sub-Task 2  (CaseComment model + schema)
    ↓
Sub-Task 3  (enhanced GET /reports/:id response)
    ↓
Sub-Task 4  (PATCH status, PATCH assign, POST/GET comments)
    ↓
Sub-Task 8  (audit target_id filter — can run in parallel with 4)
    ↓
Sub-Task 5  (frontend routing + stub page)
    ↓
Sub-Task 6  (CaseDetail: Summary + Evidence panels)
    ↓
Sub-Task 7  (CaseDetail: Decision + History panels)
```

---

## Files Touched Summary

| File | Change |
|---|---|
| `backend/models/scan.py` | Add `status`, `assignee_id` fields |
| `backend/models/comment.py` | **NEW** — `CaseComment` model |
| `backend/schemas/report.py` | Extend `ReportDetail`, add `ReportListItem.status`, add `StatusUpdate`, `AssignUpdate` |
| `backend/schemas/comment.py` | **NEW** — `CommentCreate`, `CommentRead` |
| `backend/routers/reports.py` | Extend `get_report`, extend `list_reports`, add 4 new routes |
| `backend/routers/audit.py` | Add `target_id` query filter |
| `backend/main.py` | Import `CaseComment` model for table creation |
| `frontend/src/App.tsx` | Add `/reports/:id` route |
| `frontend/src/pages/Reports.tsx` | Make rows clickable, add status column |
| `frontend/src/pages/CaseDetail.tsx` | **NEW** — full detail page |

No new dependencies are needed. All existing patterns (SQLModel, FastAPI, React Router,
Tailwind, Axios, useAuth) are reused.
