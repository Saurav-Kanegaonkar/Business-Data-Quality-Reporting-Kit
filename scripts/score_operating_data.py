import csv
import json
import math
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "analysis" / "outputs"
ANALYSIS_DIR = ROOT / "analysis"

random.seed(42)


SOURCE_SYSTEMS = [
    ("CRM", "Sales operations", "Account and opportunity reporting", 0.92),
    ("ERP", "Finance operations", "Order, invoice, and revenue reporting", 0.88),
    ("Support Desk", "Customer success", "Ticket volume and SLA reporting", 0.84),
    ("Marketing Automation", "Marketing operations", "Campaign and lead funnel reporting", 0.81),
    ("Product Analytics", "Product operations", "Usage and activation reporting", 0.86),
    ("HRIS", "People operations", "Headcount and hiring reporting", 0.89),
]

REPORTS = [
    ("REP001", "Weekly revenue pulse", "Finance", "Excel", ["ERP", "CRM"], 11, "Revenue variance by segment"),
    ("REP002", "Sales pipeline coverage", "Sales", "Power BI", ["CRM"], 9, "Pipeline coverage and aging"),
    ("REP003", "Customer support SLA", "Customer success", "Tableau", ["Support Desk", "CRM"], 7, "SLA miss and backlog trend"),
    ("REP004", "Campaign performance recap", "Marketing", "Power BI", ["Marketing Automation", "CRM"], 8, "Lead conversion and cost per qualified lead"),
    ("REP005", "Product activation dashboard", "Product", "Tableau", ["Product Analytics", "CRM"], 10, "Activation and retention by cohort"),
    ("REP006", "Hiring capacity tracker", "People operations", "Excel", ["HRIS"], 6, "Open role aging and interview throughput"),
    ("REP007", "Executive KPI pack", "Leadership", "Power BI", ["ERP", "CRM", "Support Desk", "Product Analytics"], 12, "Certified KPI summary for weekly review"),
    ("REP008", "Renewal risk workbook", "Customer success", "Excel", ["CRM", "Support Desk", "Product Analytics"], 9, "Renewal risk indicators and action owners"),
]

CHECK_DIMENSIONS = [
    ("Completeness", "missing required fields", 0.28),
    ("Validity", "values outside accepted business rules", 0.22),
    ("Uniqueness", "duplicate business keys", 0.18),
    ("Timeliness", "late refresh or stale extract", 0.20),
    ("Reconciliation", "source total does not tie to control total", 0.24),
    ("Definition", "metric or field definition is unclear", 0.16),
]

BUSINESS_UNITS = ["Finance", "Sales", "Customer success", "Marketing", "Product", "People operations"]
SEVERITIES = ["Low", "Medium", "High", "Critical"]


def pct(value):
    return round(value * 100, 1)


def clamp(value, low, high):
    return max(low, min(high, value))


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_source_extracts():
    rows = []
    extract_id = 1
    for system, owner, purpose, base_trust in SOURCE_SYSTEMS:
        for idx in range(1, 5):
            volatility = random.uniform(0.04, 0.16)
            row_count = random.randint(1800, 74000)
            missing_rate = clamp(random.gauss(0.035 + volatility / 7, 0.018), 0.002, 0.16)
            duplicate_rate = clamp(random.gauss(0.018 + volatility / 10, 0.012), 0, 0.11)
            stale_days = max(0, int(random.gauss(1.2 + volatility * 16, 1.8)))
            schema_changes = 1 if random.random() < 0.18 + volatility else 0
            grain = random.choice(["account_day", "order_line", "ticket", "lead", "user_day", "employee_month"])
            trust_score = clamp(
                100
                * (
                    base_trust
                    - missing_rate * 0.85
                    - duplicate_rate * 0.75
                    - stale_days * 0.018
                    - schema_changes * 0.065
                ),
                45,
                98,
            )
            rows.append(
                {
                    "extract_id": f"EXT{extract_id:03d}",
                    "source_system": system,
                    "extract_name": f"{system} {grain.replace('_', ' ').title()} Extract {idx}",
                    "business_owner": owner,
                    "primary_purpose": purpose,
                    "grain": grain,
                    "refresh_cadence": random.choice(["Daily", "Daily", "Weekly"]),
                    "row_count": row_count,
                    "missing_rate": round(missing_rate, 4),
                    "duplicate_rate": round(duplicate_rate, 4),
                    "stale_days": stale_days,
                    "schema_change_flag": schema_changes,
                    "trust_score": round(trust_score, 1),
                }
            )
            extract_id += 1
    return rows


def build_validation_checks(source_extracts):
    rows = []
    check_id = 1
    for extract in source_extracts:
        for dimension, issue_label, base_fail_rate in CHECK_DIMENSIONS:
            for week in range(1, 7):
                freshness_penalty = extract["stale_days"] * 0.025 if dimension == "Timeliness" else 0
                schema_penalty = 0.14 if extract["schema_change_flag"] and dimension in {"Validity", "Definition"} else 0
                quality_penalty = (float(extract["missing_rate"]) + float(extract["duplicate_rate"])) * 1.6
                fail_probability = clamp(base_fail_rate + freshness_penalty + schema_penalty + quality_penalty - 0.18, 0.04, 0.78)
                status = "Fail" if random.random() < fail_probability else "Pass"
                severity = "Low"
                if status == "Fail":
                    severity = random.choices(SEVERITIES, weights=[18, 38, 32, 12], k=1)[0]
                observed = random.randint(0, 130) if status == "Fail" else random.randint(0, 8)
                expected = 0 if dimension != "Completeness" else random.randint(0, 12)
                rows.append(
                    {
                        "check_id": f"CHK{check_id:04d}",
                        "extract_id": extract["extract_id"],
                        "source_system": extract["source_system"],
                        "dimension": dimension,
                        "check_name": f"{dimension} check for {issue_label}",
                        "week_number": week,
                        "expected_exceptions": expected,
                        "observed_exceptions": observed,
                        "status": status,
                        "severity": severity,
                        "owner": extract["business_owner"],
                    }
                )
                check_id += 1
    return rows


def build_report_requests():
    rows = []
    today = date(2026, 5, 27)
    request_types = ["New dashboard", "Metric definition", "Ad hoc pull", "Refresh defect", "Excel export", "Stakeholder readout"]
    for i in range(1, 49):
        report = random.choice(REPORTS)
        due = today + timedelta(days=random.randint(-7, 24))
        status = random.choices(["New", "In QA", "Blocked", "Ready", "Shipped"], weights=[17, 24, 14, 25, 20], k=1)[0]
        priority = random.choices(["P1", "P2", "P3"], weights=[20, 50, 30], k=1)[0]
        rows.append(
            {
                "request_id": f"REQ{i:03d}",
                "report_id": report[0],
                "report_name": report[1],
                "business_unit": report[2],
                "requested_output": report[3],
                "request_type": random.choice(request_types),
                "business_question": report[6],
                "priority": priority,
                "status": status,
                "due_date": due.isoformat(),
                "days_until_due": (due - today).days,
                "stakeholder": f"{report[2]} stakeholder {random.randint(1, 5)}",
            }
        )
    return rows


def build_sql_query_tests():
    rows = []
    query_templates = [
        ("Row count reconciliation", "count(*) by business_date", "Reconciliation"),
        ("Duplicate key scan", "group by business_key having count(*) > 1", "Uniqueness"),
        ("Null required fields", "sum(case when required_field is null then 1 end)", "Completeness"),
        ("Date freshness check", "max(updated_at) compared with refresh SLA", "Timeliness"),
        ("Join coverage test", "left join to required dimension and count missing matches", "Validity"),
        ("Metric definition check", "case logic compared with documented metric rule", "Definition"),
    ]
    for idx, report in enumerate(REPORTS, start=1):
        for test_name, sql_pattern, dimension in query_templates:
            rows_tested = random.randint(4200, 180000)
            exceptions = random.randint(0, 260)
            if dimension == "Timeliness":
                exceptions += random.randint(0, 40)
            pass_rate = clamp(1 - exceptions / max(rows_tested, 1), 0.88, 1.0)
            rows.append(
                {
                    "query_id": f"SQL{idx:02d}{len(rows) % 6 + 1}",
                    "report_id": report[0],
                    "report_name": report[1],
                    "test_name": test_name,
                    "dimension": dimension,
                    "sql_pattern": sql_pattern,
                    "rows_tested": rows_tested,
                    "exceptions_found": exceptions,
                    "pass_rate": round(pass_rate, 4),
                    "review_status": "Needs analyst review" if exceptions > 120 else "Ready for dashboard refresh",
                }
            )
    return rows


def build_pivot_summary(source_extracts, validation_checks):
    checks_by_system = defaultdict(list)
    for check in validation_checks:
        checks_by_system[check["source_system"]].append(check)

    rows = []
    for system, owner, purpose, _ in SOURCE_SYSTEMS:
        extracts = [row for row in source_extracts if row["source_system"] == system]
        checks = checks_by_system[system]
        fail_count = sum(1 for check in checks if check["status"] == "Fail")
        critical_count = sum(1 for check in checks if check["severity"] == "Critical")
        avg_trust = sum(float(row["trust_score"]) for row in extracts) / len(extracts)
        current_value = random.randint(120, 920)
        prior_value = int(current_value * random.uniform(0.88, 1.09))
        variance = current_value - prior_value
        confidence = clamp(avg_trust - fail_count * 0.22 - critical_count * 1.1, 42, 98)
        rows.append(
            {
                "business_unit": owner,
                "source_system": system,
                "kpi_name": purpose,
                "current_period_value": current_value,
                "prior_period_value": prior_value,
                "variance": variance,
                "variance_pct": round(variance / max(prior_value, 1), 3),
                "failed_checks": fail_count,
                "critical_checks": critical_count,
                "reporting_confidence": round(confidence, 1),
            }
        )
    return rows


def build_recommended_actions(validation_checks, report_requests, source_extracts):
    failed_by_system = defaultdict(list)
    stale_by_system = defaultdict(int)
    for check in validation_checks:
        if check["status"] == "Fail":
            failed_by_system[check["source_system"]].append(check)
    for extract in source_extracts:
        if extract["stale_days"] >= 3:
            stale_by_system[extract["source_system"]] += 1

    request_pressure = defaultdict(int)
    for request in report_requests:
        if request["priority"] == "P1" or request["days_until_due"] <= 3:
            request_pressure[request["report_id"]] += 1

    rows = []
    action_id = 1
    for report in REPORTS:
        report_id, report_name, business_unit, tool, systems, complexity, question = report
        failures = sum(len(failed_by_system[system]) for system in systems)
        criticals = sum(1 for system in systems for check in failed_by_system[system] if check["severity"] == "Critical")
        stale_sources = sum(stale_by_system[system] for system in systems)
        pressure = request_pressure[report_id]
        readiness = clamp(96 - failures * 0.18 - criticals * 1.25 - stale_sources * 1.7 - pressure * 1.6 + complexity * 0.6, 18, 96)
        if readiness < 62:
            recommendation = "Hold dashboard refresh until source checks are cleared"
            owner_next_step = "Run SQL exception query, assign source owner, document metric caveat"
        elif readiness < 78:
            recommendation = "Refresh with caveat and monitor failed checks"
            owner_next_step = "Publish report note, reconcile control totals, schedule follow-up"
        else:
            recommendation = "Publish report and convert recurring ask into template"
            owner_next_step = "Update dashboard, archive SQL result, send stakeholder digest"
        rows.append(
            {
                "action_id": f"ACT{action_id:03d}",
                "report_id": report_id,
                "report_name": report_name,
                "business_unit": business_unit,
                "reporting_tool": tool,
                "business_question": question,
                "source_systems": "; ".join(systems),
                "failed_checks": failures,
                "critical_checks": criticals,
                "stale_sources": stale_sources,
                "request_pressure": pressure,
                "readiness_score": round(readiness, 1),
                "recommendation": recommendation,
                "owner_next_step": owner_next_step,
            }
        )
        action_id += 1
    rows.sort(key=lambda row: (row["readiness_score"], -row["critical_checks"]))
    return rows


def build_quality_queue(validation_checks):
    grouped = defaultdict(lambda: {"failed_checks": 0, "critical_checks": 0, "exceptions": 0, "dimensions": set(), "owner": ""})
    for check in validation_checks:
        if check["status"] != "Fail":
            continue
        group = grouped[(check["source_system"], check["extract_id"])]
        group["failed_checks"] += 1
        group["critical_checks"] += 1 if check["severity"] == "Critical" else 0
        group["exceptions"] += int(check["observed_exceptions"])
        group["dimensions"].add(check["dimension"])
        group["owner"] = check["owner"]

    rows = []
    for (system, extract_id), values in grouped.items():
        risk_score = values["failed_checks"] * 3 + values["critical_checks"] * 9 + math.log1p(values["exceptions"]) * 6
        rows.append(
            {
                "source_system": system,
                "extract_id": extract_id,
                "owner": values["owner"],
                "failed_checks": values["failed_checks"],
                "critical_checks": values["critical_checks"],
                "observed_exceptions": values["exceptions"],
                "dimensions_impacted": "; ".join(sorted(values["dimensions"])),
                "qa_risk_score": round(risk_score, 1),
            }
        )
    rows.sort(key=lambda row: row["qa_risk_score"], reverse=True)
    return rows


def build_stakeholder_digest(actions, requests):
    open_requests = [row for row in requests if row["status"] in {"New", "In QA", "Blocked"}]
    blocked = [row for row in requests if row["status"] == "Blocked"]
    urgent = [row for row in open_requests if row["priority"] == "P1" or int(row["days_until_due"]) <= 3]
    lowest = actions[0]
    strongest = max(actions, key=lambda row: row["readiness_score"])
    return [
        {
            "section": "Decision needed",
            "message": f"{lowest['report_name']} has the lowest readiness score at {lowest['readiness_score']} because of {lowest['failed_checks']} failed checks.",
            "owner_action": lowest["owner_next_step"],
        },
        {
            "section": "Ready to publish",
            "message": f"{strongest['report_name']} is the cleanest candidate for refresh in {strongest['reporting_tool']}.",
            "owner_action": "Publish the refresh, attach SQL QA evidence, and log stakeholder signoff.",
        },
        {
            "section": "Stakeholder queue",
            "message": f"{len(open_requests)} requests remain open, including {len(blocked)} blocked and {len(urgent)} urgent items.",
            "owner_action": "Use the request queue to sequence SQL validation, Excel pivots, and BI refresh work.",
        },
    ]


def write_sql_checks():
    content = """-- SQL checks mirror the synthetic CSV outputs in this public portfolio artifact.
-- Table names match the CSV files in /data and /analysis/outputs.

-- 1. Find source extracts with stale refreshes or schema changes.
select
  source_system,
  extract_id,
  extract_name,
  stale_days,
  schema_change_flag,
  trust_score
from source_extracts
where stale_days >= 3
   or schema_change_flag = 1
order by stale_days desc, trust_score asc;

-- 2. Summarize failed data quality checks by dimension.
select
  source_system,
  dimension,
  count(*) as failed_checks,
  sum(observed_exceptions) as observed_exceptions
from validation_checks
where status = 'Fail'
group by source_system, dimension
order by failed_checks desc, observed_exceptions desc;

-- 3. Validate BI report readiness before refresh.
select
  report_name,
  reporting_tool,
  readiness_score,
  failed_checks,
  critical_checks,
  recommendation
from certification_queue
where readiness_score < 78
order by readiness_score asc;

-- 4. Recreate the Excel-style pivot confidence view.
select
  business_unit,
  source_system,
  sum(current_period_value) as current_value,
  sum(prior_period_value) as prior_value,
  avg(reporting_confidence) as avg_reporting_confidence,
  sum(failed_checks) as failed_checks
from pivot_summary
group by business_unit, source_system
order by avg_reporting_confidence asc;
"""
    write_text(ANALYSIS_DIR / "sql_checks.sql", content)


def write_docs(summary, actions, quality_queue, source_extracts, validation_checks, requests):
    lowest = actions[0]
    high_quality = max(actions, key=lambda row: row["readiness_score"])
    top_quality = quality_queue[0]
    readme_data = f"""# Business Data Quality Reporting Kit

An interactive portfolio artifact for a junior data analyst role supporting cross-functional business reporting. The kit shows how an analyst can collect source extracts, validate data quality, write SQL checks, prepare Excel-style pivots, and turn dashboard readiness into stakeholder-ready recommendations.

## Screenshots

![Reporting readiness command center](docs/images/readiness.png)

The readiness command center ranks recurring Excel, Power BI, and Tableau reports by source trust, failed checks, stakeholder pressure, and recommended next action.

![SQL and data quality validation lab](docs/images/validation.png)

The validation lab converts completeness, validity, uniqueness, timeliness, reconciliation, and definition checks into an analyst QA queue.

![Excel and BI handoff surface](docs/images/handoff.png)

The handoff surface shows pivot-style KPI confidence, urgent stakeholder requests, and the exact next steps needed before publishing a report refresh.

## What This Project Demonstrates

- Cleaning and validating multi-source reporting data before dashboard refreshes.
- Writing SQL-style checks for nulls, duplicates, stale extracts, reconciliation gaps, and metric definitions.
- Building Excel-style pivot summaries that expose variance and reporting confidence.
- Translating data quality findings into Power BI, Tableau, and Excel-ready stakeholder actions.
- Documenting assumptions, data definitions, and methodology so an analyst can defend the work in an interview.

## Data Sources

All data is deterministic synthetic data generated by `scripts/score_operating_data.py`. It is modeled on common business reporting workflows, not on any real company, customer, employee, source system, BI tenant, or private operational dataset.

The generator creates:

- `data/source_extracts.csv`: 24 recurring extracts across CRM, ERP, support desk, marketing automation, product analytics, and HRIS style systems.
- `data/validation_checks.csv`: 864 validation checks across completeness, validity, uniqueness, timeliness, reconciliation, and metric definition dimensions.
- `data/report_requests.csv`: 48 stakeholder reporting requests with priority, due dates, status, business unit, and requested output.
- `data/sql_query_tests.csv`: 48 SQL QA test records showing query intent, rows tested, exceptions, pass rate, and review status.
- `analysis/outputs/pivot_summary.csv`: Excel-style source-system KPI pivots with variance and reporting confidence.
- `analysis/outputs/certification_queue.csv`: ranked report readiness queue with recommended next action.
- `analysis/outputs/data_quality_queue.csv`: source extract QA risk queue.
- `analysis/outputs/stakeholder_digest.csv`: concise stakeholder readout generated from the analysis.
- `analysis/outputs/app_payload.json`: browser payload used by the interactive workbench.

The assumptions are intentionally transparent:

- Missing values, duplicate keys, stale refreshes, schema changes, and unclear metric definitions reduce source trust.
- Reports that depend on multiple systems inherit more readiness risk than single-source reports.
- Critical failed checks and urgent stakeholder requests lower readiness before a dashboard is refreshed.
- Excel-style pivot confidence is based on source trust, failed checks, and exception severity.
- The recommended action favors evidence collection before publishing when readiness is below the QA threshold.

## Analysis Outputs

The current run generated {summary['total_extracts']} source extracts, {summary['total_checks']} validation checks, {summary['failed_checks']} failed checks, and {summary['open_requests']} open stakeholder requests.

The lowest-readiness report is `{lowest['report_name']}` with a readiness score of {lowest['readiness_score']}. The cleanest publish candidate is `{high_quality['report_name']}` with a readiness score of {high_quality['readiness_score']}. The highest QA risk item is `{top_quality['extract_id']}` from `{top_quality['source_system']}`.

## How To Run

```bash
npm run analyze
npm start
```

Then open `http://localhost:4173`.

## Role Fit

This artifact is built for a junior data analyst role that emphasizes Excel, SQL, data cleaning, dashboard support, documentation, and clear communication. It shows the full reporting workflow: collect source data, validate it, query it, summarize it, prepare BI outputs, and explain the decision.

## Scope

This is a static portfolio artifact with reproducible synthetic data and transparent scoring logic. It does not connect to live databases, Excel workbooks, Power BI, Tableau, CRM, ERP, HRIS, support platforms, product analytics systems, or private company data. It shows a defensible reporting QA workflow that can be adapted to real data after access, security, and stakeholder signoff are in place.
"""
    write_text(ROOT / "README.md", readme_data)

    data_readme = """# Data README

All datasets in this folder are deterministic synthetic data for a public portfolio artifact. They do not represent real company performance, customer records, employee records, source-system exports, dashboard usage, or stakeholder requests.

The data is generated by `scripts/score_operating_data.py` with a fixed random seed. It models common analyst workflows where source extracts feed recurring Excel, Power BI, and Tableau reporting. The synthetic structure includes source systems, report owners, validation checks, SQL QA tests, reporting requests, and confidence scores.
"""
    write_text(DATA_DIR / "README.md", data_readme)

    analysis_plan = """# Analysis Plan

1. Profile each source extract for missing values, duplicate keys, stale refreshes, and schema changes.
2. Run validation checks across completeness, validity, uniqueness, timeliness, reconciliation, and metric definition dimensions.
3. Summarize source-system KPI confidence in an Excel-style pivot output.
4. Score each recurring report by failed checks, critical checks, stale sources, request pressure, and dashboard complexity.
5. Convert the ranked queue into stakeholder-ready recommendations and SQL QA evidence.
"""
    write_text(ANALYSIS_DIR / "analysis_plan.md", analysis_plan)

    methodology = """# Methodology

The readiness score starts from 100 and subtracts risk from failed checks, critical checks, stale source extracts, and urgent stakeholder pressure. Reports with more complex or cross-system reporting needs receive a small complexity adjustment so the queue reflects recurring business importance as well as raw data quality.

The data quality queue groups failed checks by source extract. QA risk increases with failed checks, critical severity, and observed exception volume.

The Excel-style pivot confidence score starts from average source trust and subtracts weight for failed checks and critical exceptions. This mirrors the kind of spreadsheet review a junior analyst might prepare before a dashboard refresh or stakeholder readout.
"""
    write_text(ANALYSIS_DIR / "methodology.md", methodology)

    executive_findings = f"""# Executive Findings

## What I analyzed

I joined {summary['total_extracts']} source extracts, {summary['total_checks']} validation checks, {len(requests)} stakeholder requests, and {len(actions)} recurring reports.

## Findings

- `{lowest['report_name']}` needs analyst review first because its readiness score is {lowest['readiness_score']}.
- `{high_quality['report_name']}` is the strongest publish candidate with a readiness score of {high_quality['readiness_score']}.
- `{top_quality['extract_id']}` has the highest source QA risk, driven by {top_quality['failed_checks']} failed checks and {top_quality['observed_exceptions']} observed exceptions.

## Recommendation

Refresh reports only after the SQL QA evidence is archived, metric caveats are documented, and stakeholder owners have signed off on any unresolved source quality risk.
"""
    write_text(ANALYSIS_DIR / "executive_findings.md", executive_findings)

    dictionary = """# Data Dictionary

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
"""
    write_text(ROOT / "data_dictionary.md", dictionary)

    status = """# Status

- Status: upgraded through the Portfolio Artifact Upgrade Workflow.
- Artifact type: junior data analyst reporting QA and dashboard-readiness workbench.
- Data: deterministic synthetic data generated from documented reporting workflow assumptions.
- Safe to link as a junior data analyst portfolio artifact after changes are pushed.
"""
    write_text(ROOT / "STATUS.md", status)


def main():
    DATA_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    source_extracts = build_source_extracts()
    validation_checks = build_validation_checks(source_extracts)
    report_requests = build_report_requests()
    sql_query_tests = build_sql_query_tests()
    pivot_summary = build_pivot_summary(source_extracts, validation_checks)
    actions = build_recommended_actions(validation_checks, report_requests, source_extracts)
    quality_queue = build_quality_queue(validation_checks)
    stakeholder_digest = build_stakeholder_digest(actions, report_requests)

    write_csv(DATA_DIR / "source_extracts.csv", source_extracts, list(source_extracts[0].keys()))
    write_csv(DATA_DIR / "validation_checks.csv", validation_checks, list(validation_checks[0].keys()))
    write_csv(DATA_DIR / "report_requests.csv", report_requests, list(report_requests[0].keys()))
    write_csv(DATA_DIR / "sql_query_tests.csv", sql_query_tests, list(sql_query_tests[0].keys()))
    write_csv(OUTPUT_DIR / "pivot_summary.csv", pivot_summary, list(pivot_summary[0].keys()))
    write_csv(OUTPUT_DIR / "certification_queue.csv", actions, list(actions[0].keys()))
    write_csv(OUTPUT_DIR / "data_quality_queue.csv", quality_queue, list(quality_queue[0].keys()))
    write_csv(OUTPUT_DIR / "stakeholder_digest.csv", stakeholder_digest, list(stakeholder_digest[0].keys()))

    summary = {
        "total_extracts": len(source_extracts),
        "total_checks": len(validation_checks),
        "failed_checks": sum(1 for check in validation_checks if check["status"] == "Fail"),
        "critical_checks": sum(1 for check in validation_checks if check["severity"] == "Critical"),
        "open_requests": sum(1 for request in report_requests if request["status"] in {"New", "In QA", "Blocked"}),
        "avg_readiness": round(sum(float(row["readiness_score"]) for row in actions) / len(actions), 1),
        "avg_confidence": round(sum(float(row["reporting_confidence"]) for row in pivot_summary) / len(pivot_summary), 1),
    }

    payload = {
        "summary": summary,
        "certificationQueue": actions,
        "qualityQueue": quality_queue[:12],
        "pivotSummary": pivot_summary,
        "stakeholderDigest": stakeholder_digest,
        "requests": sorted(report_requests, key=lambda row: (row["days_until_due"], row["priority"]))[:16],
        "sqlTests": sql_query_tests,
        "sourceExtracts": source_extracts,
    }
    write_text(OUTPUT_DIR / "summary.json", json.dumps(summary, indent=2))
    write_text(OUTPUT_DIR / "app_payload.json", json.dumps(payload, indent=2))
    write_sql_checks()
    write_docs(summary, actions, quality_queue, source_extracts, validation_checks, report_requests)

    print(
        f"Generated {summary['total_extracts']} extracts, {summary['total_checks']} checks, "
        f"{summary['failed_checks']} failures, and {len(actions)} report readiness rows."
    )


if __name__ == "__main__":
    main()
