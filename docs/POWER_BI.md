# Power BI reporting and KPI definitions

The report uses the integrated BigQuery view as Risk Migration and retains Churn Risk Scores, Customer Selector and Date Table. The latter two dimensions filter the facts with single-direction relationships; Customer Selector includes distinct company IDs from complete Risk Migration history. V2 customer status is derived from terminal churn history. Customer 360 defaults to Active while allowing Churned selection. Historical charts must not inherit latest-month or risk filters. Selection measures reject blank IDs and require exactly one customer. History table uses the selection measure as visual filter, not a displayed column.

## Snapshot KPIs (June 2025)

| KPI | Definition | Observed report value (rounded) |
|---|---|---:|
| Active MRR | Sum current MRR of active latest-month accounts | $19.70M |
| Rule-Based MRR Exposure | Active MRR for High/Critical rule risk | $2.0M |
| Worsened MRR | Active MRR where consecutive-month risk worsened | $3.2M |
| Worsened Accounts | Active accounts whose risk rank increased | 410 |
| Improved Accounts | Active accounts whose risk rank decreased | 303 |
| Probability-Weighted MRR Exposure | Sum active scored MRR × probability | $661.9K |
| ML Intervention Accounts | Active accounts with probability >=4% | 494 |
| ML Intervention MRR | MRR of operationally flagged accounts | $5.6M |
| Retention Queue Accounts | Union of operationally flagged and High/Critical active accounts | 559 |
| Retention Queue MRR | MRR of eligible accounts | $5.9M |
| Average Queue Churn Probability | Mean available probability in eligible queue | 5.62% |

Operational values are from the Retention Operations screenshot; executive operational cards should reconcile after final refresh. Report snapshots are synthetic and rounded. `model_flagged_mrr` in BigQuery remains benchmark-based. Do not replace missing probability with zero. Observed MRR including event rows is distinct from closing active MRR; the SQL event-month MRR share is not conventional opening-MRR churn.

## Operational policy DAX (calculated columns in Risk Migration)

```dax
BI Operational ML Flag =
IF('Risk Migration'[is_active_account] = TRUE() &&
NOT(ISBLANK('Risk Migration'[churn_probability])) &&
'Risk Migration'[churn_probability] >= 0.04, 1, 0)

BI Retention Eligible =
IF('Risk Migration'[is_active_account] = TRUE() &&
('Risk Migration'[BI Operational ML Flag] = 1 ||
'Risk Migration'[current_risk_band] IN {"Critical Risk", "High Risk"}), 1, 0)
```

Latest-month intervention count and MRR measures filter on the operational flag, not `predicted_churn`. Retention queue measures filter on eligibility. Rule-based priority is independent of ML policy. The SQL risk score ranges from 0–100: Critical >=70, High 40–69, Medium 20–39, Low <20. Model categories remain 9% / 4.5% bands. Display these distinctions explicitly.

## Acceptance checklist

- Warehouse counts: 50,276 records, 4,360 companies, 1,767 churn events, 2,593 active and scored accounts.
- Executive and retention operational counts agree at 494; combined queue 559. Charts reconcile with filters. Risk migration includes a new/no previous category.
- Customer 360: active account with full history; churned account with blank ML probability and win-back suggestion; no account selected shows blank account visuals. Compare history count and MRR with source for selected accounts.
- Verify source connection and refresh in target environment. Check PDF and PNG exports against final PBIX. No claims of automated PBIX validation; manual tests are required.
