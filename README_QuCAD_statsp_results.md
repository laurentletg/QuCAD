# QuCAD simulation: paired waiting-time and safety analysis

## Purpose
Analyze the FDA QuCAD `stats.p` output for binary AI triage of urgent neurocritical findings. The primary benefit is earlier interpretation of true-positive examinations; safety and operational endpoints address false-negative delays and false-positive prioritization. This is a synthetic feasibility run, not clinical evidence.

## Run the analysis
Place `analyze_qucad.py` beside `stats.p` and run:

```bash
python -m pip install pandas numpy matplotlib
python analyze_qucad.py stats.p --out qucad_analysis
```

Only deserialize trusted pickle files: pickle loading can execute arbitrary code. The script was tested against the supplied file.

Outputs: `patients.csv` (paired case data and labels), `summary.csv` (subgroup endpoints), `classification_metrics.csv`, `trial_summary.csv`, `mean_wait.png`, and `fn_delay_ecdf.png`.

## File structure

| Key | Type | Meaning |
|---|---|---|
| `params` | dict | Simulation settings and derived probabilities |
| `wpatients` | DataFrame | Paired waiting times, 10,403 rows × 8 columns |
| `lpatients` | dict of DataFrames | Queue-length observations by subgroup |
| `lstats` | dict | Queue-length summaries |
| `wtstats` | dict | Waiting-time summaries by queue and subgroup |

```python
import pandas as pd
stats = pd.read_pickle('stats.p')
df = stats['wpatients'].copy()
print(stats.keys())
print(df.head())
print(stats['params'])
```

### Patient-level variables

| Column | Interpretation |
|---|---|
| `fifo` | Waiting time under baseline first-in, first-out queue |
| `preresume` | Waiting time under AI priority/preemptive-resume queue |
| `delta` | `preresume - fifo` (minutes); positive = added delay |
| `is_diseased` | Ground truth |
| `is_positive` | AI classification |
| `is_interrupting` | Interrupting emergency case |
| `trial_id`, `patient_id` | Composite case identifier |

These are waiting-time measures, not service duration or report turnaround time. In preemptive-resume workflows, waiting may include interruptions; the exact timestamp definition should be checked in QuCAD source before equating this endpoint to time-to-first-read. The file itself does not contain service start/end timestamps.

Verified: no missing values, no duplicate composite identifiers, and delta equals the paired difference for every row. Pairing is supported by the stored structure; raw arrival times are not exported here.

## Simulation parameters

| Parameter | Value |
|---|---:|
| Radiologists | 1 |
| Utilization (traffic) | 0.80 |
| Target prevalence | 10% |
| Target sensitivity | 90% |
| Target specificity | 80.86% |
| Mean service time (diseased and non-diseased) | 10 min |
| Mean interarrival time | 12.5 min |
| Arrival rate | 4.8 exams/hour |
| Interrupting cases | 0% |
| Trials | 10 |
| Target patients/trial | 1,000 |
| Exported examinations | 10,403 |

## Results: pooled descriptive analysis

| Group | n | Mean baseline wait | Mean AI wait | Mean paired change |
|---|---:|---:|---:|---:|
| TP | 934 | 43.51 | 2.44 | -41.08 |
| FN | 109 | 36.93 | 47.69 | +10.77 |
| FP | 1,757 | 41.93 | 2.61 | -39.32 |
| TN | 7,603 | 43.00 | 57.24 | +14.24 |
| All diseased | 1,043 | 42.83 | 7.17 | -35.66 |
| All non-diseased | 9,360 | 42.80 | 46.99 | +4.19 |
| All | 10,403 | 42.80 | 42.99 | +0.19 |

All times in minutes. Differences calculated before rounding. The overall mean is essentially unchanged in this run: triage redistributes waiting time rather than increasing service capacity. The average benefit for diseased cases masks the harm to missed urgent cases.

### False-negative safety

- Mean added wait: 10.77 min; median: 0 min.
- 95th percentile of paired additional wait: 45.48 min.
- Additional delay >15 min: 25/109 (22.94%).
- Additional delay >30 min: 14/109 (12.84%).

These thresholds are illustrative, not established clinical safety limits. The percentile is a distribution percentile, not a confidence interval. It is calculated from paired differences, not the difference between two marginal percentiles.

### False-positive operational burden

- False-positive prioritizations: 1,757/10,403 (16.89 per 100 exams).
- PPV: 934/2,691 (34.71%); false positives constitute 65.29% of flags.
- False positives per true positive: 1.88.
- Observed sensitivity: 934/1,043 (89.55%); specificity: 7,603/9,360 (81.23%).

Observed performance differs slightly from configured probabilities due to simulation sampling. False-positive burden is a proxy for unnecessary prioritization, not a direct measurement of alert fatigue or adoption.

## Notebook snippets

```python
import numpy as np
eligible = ~df.is_interrupting
df['is_tp'] = eligible & df.is_diseased & df.is_positive
df['is_fn'] = eligible & df.is_diseased & ~df.is_positive
df['is_fp'] = eligible & ~df.is_diseased & df.is_positive
df['is_tn'] = eligible & ~df.is_diseased & ~df.is_positive
fn = df.loc[df.is_fn]
print(fn[['fifo', 'preresume', 'delta']].describe(percentiles=[.5,.9,.95,.99]))
print((fn.delta > 15).mean())
print((fn.delta > 30).mean())
```

Interrupting cases are excluded from classifier-specific metrics but retained in overall workflow summaries. There are none in this run.

## Interpretation and next steps for the grant

Use paired subgroup waiting-time changes as a complement to the aggregate diseased/non-diseased outcomes. Estimate local prevalence, classifier operating point, service times and utilization. Explore sensitivity to utilization (e.g. 0.5, 0.7, 0.9), sensitivity and specificity; consider existing urgent priority pathways. Keep the binary composite outcome for the initial grant.

Limitations: synthetic inputs, ten trials, no interrupting cases, simplified service workload, no direct clinical outcomes or user adoption measurements. Pooled rows are not independent because cases share queues. For uncertainty, increase independent simulation trials and use trial-level summaries or a bootstrap resampling whole trials, not individual patients. The supplied script exports trial summaries but does not calculate confidence intervals. No external source-code verification of waiting-time semantics was performed for this README.

Suggested grant wording: Beyond aggregate waiting-time savings, paired simulation outputs will be stratified by AI classification status to quantify additional delays among false-negative urgent examinations and the burden of false-positive prioritization.

Reference: [FDA QuCAD repository](https://github.com/DIDSR/QuCAD).
