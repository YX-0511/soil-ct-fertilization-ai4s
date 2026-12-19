# Statistical and provenance guardrails

1. **One experimental unit per row.** A CT sample belongs to a plot/aggregate replicate. Average technical duplicate scans before treatment tests.
2. **Separate provenance tiers.** Never mix exact published values, vector-digitised means, measured replicates, and synthetic phantoms without a `provenance` column.
3. **No fabricated significance.** Compact letters in the reproduced benchmark are copied from the published figure/table. Synthetic data receive no published-style letter unless an explicit test and correction are run.
4. **Benchmark statistics.** Ding et al. (2025) report one-way ANOVA with LSD post-hoc comparisons at P < 0.05, using Kruskal–Wallis when ANOVA assumptions fail. Do not re-run ANOVA on digitised group means because the variance and replicate covariance are unavailable.
5. **New measured-data statistics.** Check residual normality and homoscedasticity; use one-way ANOVA with Tukey or Holm-adjusted contrasts on plot-level observations, or Kruskal–Wallis when assumptions fail. Report n, mean, SD/SE, test statistic, p-value, and effect size with uncertainty.
6. **Multiplicity.** For many pore metrics and five sites, distinguish the prespecified primary metrics from exploratory metrics. A false-discovery-rate or family-wise note is required when screening all network descriptors.
7. **Cross-site inference.** Site × fertilizer interaction is the scientific target if asking whether effects are consistent. A common effect should be tested with a mixed model containing site and treatment rather than counting significant site-level stars.
8. **Provenance checks.** Verify DOI/URL access dates and inspect stated code repositories. In this project the Ding et al. GitHub link was inspected and did not contain the stated custom pore-analysis code; record that limitation instead of silently ignoring it.
