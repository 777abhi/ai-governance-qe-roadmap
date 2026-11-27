# AI Governance, Fairness & Regulated Assurance Roadmap

Offline-first, zero-dependency Python 3 (`unittest`) reference implementation for the 7-day **AI Governance, Fairness & Regulated Assurance** Quality Engineering track.

Every lab runs deterministically using only the Python 3.10+ standard library across regulated financial and consumer services scenarios (credit underwriting decisioning, claims & dispute triage, and customer-facing support).

## 7-Day Curriculum & Labs

| Day | Folder | Governance Focus |
|-----|--------|------------------|
| 1 | `day-1-statistical-thresholds` | Golden dataset evaluation, Wilson score confidence intervals, FP/FN cost trade-offs, repeatability variance |
| 2 | `day-2-fairness-bias` | Demographic parity difference, disparate impact (4/5ths rule), equalized odds (TPR/FPR gaps), proxy-variable correlation detection |
| 3 | `day-3-consumer-outcomes` | Plain-language Flesch readability, fair-value disclosures, mandatory specialist escalation for vulnerable customer signals |
| 4 | `day-4-explainability-uncertainty` | Adverse-action reason-code taxonomy validation, Expected Calibration Error (ECE), low-confidence abstention enforcement |
| 5 | `day-5-auditable-hitl` | Human-in-the-Loop transaction boundary gates, SLA timers, SHA-256 hash-chained override audit ledger, review rights |
| 6 | `day-6-model-risk-drift` | Immutable model/prompt/dataset lineage manifest, Population Stability Index (PSI) & accuracy drift, revalidation triggers |
| 7 | `day-7-governance-ci-gate` | Unified JSON + Markdown regulatory evidence pack generator and CI/CD release gate (`gate.py`) |

## Quickstart

```bash
# Run all 7 test suites + generate regulatory evidence pack
chmod +x run_all.sh
./run_all.sh

# Run an individual day
npm run test:day1
npm run test:day2
npm run test:day7

# Run the CI release gate directly (exit 0 = PASS, exit 1 = FAIL)
python3 day-7-governance-ci-gate/gate.py
```

## Shared Package (`govlab/`)

- `govlab/statistical.py` — Confusion matrix, Wilson binomial CI, FP/FN cost policy, repeatability checks
- `govlab/fairness.py` — DPD, 4/5ths Disparate Impact, Equalized Odds, Pearson proxy detector
- `govlab/consumer.py` — Offline Flesch-Kincaid readability, jargon & disclosure validator, vulnerability signal router
- `govlab/explainability.py` — Reason-code taxonomy validator, ECE over confidence bins, abstention policy
- `govlab/hitl.py` — HITL boundary gate, SLA timer checks, SHA-256 hash-chained `AuditLedger`, review-rights verifier
- `govlab/model_risk.py` — `LineageManifest`, PSI drift calculator, automated MRM revalidation engine
- `govlab/evidence.py` — JSON + Markdown regulatory evidence pack builder
