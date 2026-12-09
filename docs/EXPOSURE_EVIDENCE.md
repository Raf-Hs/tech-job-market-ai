# Exposure vs Outcomes: What the Data Can and Cannot Show

> Reproduced by `python scripts/run_exposure_analysis.py` on the 2026-12-05
> snapshot. Results are stored in `mart_exposure_outcomes` and
> `mart_exposure_outcomes_ols`.

## Question

Do occupations with higher measured AI exposure show different projected
employment growth, wages or hiring intensity?

## Design

- **Unit:** detailed 6-digit SOC occupations (1,006 loaded; 739-775 complete
  cases per analysis).
- **Outcomes:** BLS projected employment change 2025-2035 (%); log OEWS median
  wage; annual openings per 1,000 employed.
- **Predictors:** overall exposure, automation and augmentation indices.
- **Methods:** Pearson and Spearman correlations with a 2,000-replicate
  percentile bootstrap; OLS with HC1 robust standard errors and controls for log
  wage and O*NET job zone (an education/experience proxy).

**This is an observational cross-section.** It cannot identify a causal effect of
AI exposure. Exposure is itself built from O*NET task ratings, so it shares a
source with job zone and cognitive measures.

## Bivariate associations

| Outcome | Predictor | Pearson [95% CI] | Spearman [95% CI] | n |
| --- | --- | --- | --- | ---: |
| Projected growth | Overall exposure | **+0.146** [0.073, 0.220] | +0.152 [0.081, 0.223] | 775 |
| Projected growth | Automation | -0.017 [-0.099, 0.068] | +0.017 [-0.061, 0.094] | 742 |
| Projected growth | Augmentation | **+0.271** [0.216, 0.330] | +0.275 [0.209, 0.340] | 742 |
| Log median wage | Overall exposure | **+0.513** [0.467, 0.562] | +0.551 [0.505, 0.596] | 772 |
| Log median wage | Automation | +0.341 [0.275, 0.407] | +0.407 [0.344, 0.468] | 739 |
| Log median wage | Augmentation | **+0.608** [0.563, 0.649] | +0.646 [0.604, 0.687] | 739 |
| Openings per 1,000 | Overall exposure | -0.030 [-0.197, 0.001] | **-0.281** [-0.341, -0.220] | 775 |

Reading:

- Higher-exposure occupations are **higher paid** (r = 0.51). This is expected:
  exposure is concentrated in professional, analytical work.
- **Augmentation**, not automation, is the component positively associated with
  projected growth.
- Automation alone shows **no association** with projected growth.
- Openings intensity is weakly negative (Spearman -0.28): high-exposure
  occupations need fewer openings per employed worker, consistent with lower
  churn or replacement demand.

## Multivariable models (HC1 robust standard errors)

### M1: projected growth ~ exposure + log wage + job zone (n = 739, R² = 0.155)

| Term | Estimate | 95% CI |
| --- | ---: | --- |
| Overall exposure | **-4.95** | [-7.39, -2.52] |
| Log wage | +2.23 | [0.90, 3.56] |
| Job zone | +2.58 | [1.92, 3.24] |

The exposure sign **flips** from +0.15 (bivariate) to -4.95 (conditional). This is
a suppression effect, not a contradiction: high-exposure occupations are also
high-wage and high-job-zone, and those characteristics predict growth. Conditional
on them, more exposure is associated with less projected growth. Neither number is
a causal effect.

### M2: log wage ~ exposure + job zone (n = 739, R² = 0.512)

| Term | Estimate | 95% CI |
| --- | ---: | --- |
| Overall exposure | +0.056 | [-0.046, 0.158] |
| Job zone | **+0.260** | [0.227, 0.293] |

Once job zone is controlled, exposure is **not distinguishable from zero** for
wages. Most of the raw exposure-wage correlation is shared with education and
experience.

### M3: projected growth ~ automation + augmentation + log wage (n = 739, R² = 0.173)

| Term | Estimate | 95% CI |
| --- | ---: | --- |
| Automation | **-18.41** | [-24.33, -12.49] |
| Augmentation | **+16.20** | [11.45, 20.95] |
| Log wage | +3.24 | [1.94, 4.54] |

For a 0-1 index, moving from 0 to 1 on automation is associated with 18
percentage points **less** projected growth; the same move on augmentation is
associated with 16 points **more**. The two constructs are not opposites in the
data (they correlate -0.64), and this model shows why the decomposition matters
more than the aggregate exposure score.

## Ability, knowledge and interest profile (O*NET 29.3)

New O*NET domains were added (abilities, knowledge, RIASEC interests) and joined to
`dim_occupation` as `int_onet_ability_profile`. Selected correlations with
bootstrap 95% intervals:

| Outcome | Predictor | Pearson [95% CI] | n |
| --- | --- | --- | ---: |
| Overall exposure | Investigative interest | **+0.507** [0.458, 0.555] | 771 |
| Overall exposure | Technical knowledge | **+0.400** [0.343, 0.455] | 742 |
| Automation | Conventional interest | **+0.604** [0.558, 0.650] | 742 |
| Log median wage | Analytical ability | **+0.768** [0.743, 0.792] | 739 |

Reading:

- AI-exposed occupations are more investigative (science/analysis-oriented) and
  require more technical knowledge.
- Automation leans toward conventional interests (structure, procedure, detail),
  which is consistent with routine task intensity.
- Analytical ability is the strongest single correlate of wages in the whole
  analysis.

**Circularity warning:** exposure, ability and interest measures all derive from
O*NET ratings, so these correlations partly reflect shared survey structure, not
independent evidence. They describe occupational profiles; they do not identify
what AI does to them.

## Confounders and limits

- **Education and experience:** proxied only by job zone.
- **Occupation size and churn:** not fully controlled.
- **Circularity:** exposure and job zone both derive from O*NET ratings.
- **Projection model:** BLS projections embed their own assumptions; they are
  scenarios, not outcomes.
- **Cross-section:** no time variation, so no within-occupation change can be
  identified.
- **Posting-based outcomes** were not used here because the posting sample is
  small and biased for most SOC codes.

## What can and cannot be concluded

**Supported by the evidence**

- AI exposure is associated with higher wages, mostly through occupational
  skill level.
- The automation and augmentation components have opposite associations with
  projected employment growth.
- The aggregate exposure-growth association is weak and sensitive to controls.

**Not supported**

- "AI exposure reduces employment."
- "AI exposure raises wages."
- "Augmentation creates jobs." These are associations in a cross-section, not
  causal effects, and the outcome is a projection.

## Reproduce

```bash
python scripts/run_exposure_analysis.py
```
