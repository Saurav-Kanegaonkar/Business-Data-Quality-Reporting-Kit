-- SQL checks mirror the synthetic CSV outputs in this public portfolio artifact.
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
