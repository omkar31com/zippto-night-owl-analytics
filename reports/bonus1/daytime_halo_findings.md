# Bonus 1 — Daytime Halo vs. Cannibalization

## Business question

Does assignment to free night delivery change customers' daytime ordering behaviour and daytime contribution margin?

## Analysis design

- Population: 42,000 assigned customers.
- Treatment: free_delivery assignment.
- Control: standard delivery-fee assignment.
- Night window: 00:00–03:59 IST.
- Daytime window: 04:00–23:59 IST.
- Primary analysis: randomized intention-to-treat (ITT).
- Adjustment: corresponding pre-launch daytime outcome and city fixed effects.
- Inference: HC3 robust standard errors and 95% confidence intervals.

The ITT analysis compares customers by randomized assignment, whether or not they actually adopted night delivery.

## Primary results

### Daytime contribution margin per assigned customer

- Control mean: ₹331.54
- Free-delivery mean: ₹336.55
- Unadjusted difference: +₹5.01
- Adjusted effect: +₹6.20
- Adjusted 95% CI: +₹1.14 to +₹11.27
- p-value: 0.0164

The adjusted daytime contribution-margin effect is positive and statistically significant at the 5% level.

### Daytime orders per assigned customer

- Control mean: 3.4213
- Free-delivery mean: 3.4539
- Unadjusted difference: +0.0326
- Adjusted effect: +0.0366
- Adjusted 95% CI: -0.0088 to +0.0820
- p-value: 0.1138

The estimated daytime order-frequency effect is positive but not statistically significant at the 5% level.

## Baseline balance

The pre-launch daytime measures show no statistically significant difference between assignment groups:

- Daytime orders per assigned customer: p = 0.8257.
- Daytime contribution margin per assigned customer: p = 0.4845.

These checks support the interpretation of the daytime results, but do not prove that every possible source of imbalance or confounding is absent.

## Interpretation and limitations

The results provide evidence of a positive adjusted daytime contribution-margin effect from free-delivery assignment. They do not establish that adopting night delivery causes customers to change their daytime behaviour.

Night adopters and non-adopters are self-selected groups. Their comparisons are descriptive and must not be interpreted as randomized causal effects.

Daytime contribution margin includes net revenue less rider cost and packaging cost. It excludes night-store fixed overhead because that overhead is associated with night operations.

The analysis measures the effect of assignment to the free-delivery experiment on daytime outcomes. It does not establish that the overall night-delivery programme is profitable. The separate night unit-economics analysis remains relevant to the final business decision.

## Dashboard behaviour

The Bonus 1 section displays full-cohort randomized ITT results and supporting descriptive tables. These results are independent of the dashboard's order-level filters. Applying order filters to customer-level ITT estimates would require a separately defined and validated subgroup experiment analysis.

## Reproducibility

Analysis script: `src/analyze_daytime_halo.py`

Outputs: `reports/bonus1/`

The dashboard reads the generated CSV outputs from `reports/bonus1/`.
