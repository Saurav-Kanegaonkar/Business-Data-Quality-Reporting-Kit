# Data Dictionary

| Table | Grain | Purpose |
|---|---|---|
| `data/source_extracts.csv` | Source extract | Source-system metadata, owner, grain, row count, quality signals, and trust score. |
| `data/validation_checks.csv` | Extract x check x week | Completeness, validity, uniqueness, timeliness, reconciliation, and definition checks. |
| `data/report_requests.csv` | Stakeholder request | Requested output, business question, priority, due date, and status. |
| `data/sql_query_tests.csv` | SQL QA test | Query purpose, rows tested, exceptions found, pass rate, and review status. |
| `analysis/outputs/pivot_summary.csv` | Source system | Excel-style KPI variance and reporting confidence summary. |
| `analysis/outputs/certification_queue.csv` | Recurring report | Ranked dashboard readiness queue and recommended next step. |
| `analysis/outputs/data_quality_queue.csv` | Source extract | Failed-check risk queue for analyst QA follow-up. |
| `analysis/outputs/stakeholder_digest.csv` | Digest item | Plain-English stakeholder readout generated from the queue. |
| `analysis/outputs/app_payload.json` | App payload | Consolidated JSON used by the browser workbench. |
