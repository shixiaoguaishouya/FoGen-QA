# Reproducing the reported analyses

Use Python 3.12 and the root [requirements](../requirements.txt). The offline checks and data loading use the standard library. The comparison and graphics pipeline also uses NumPy and Matplotlib. Requests is needed for the online runner. The local verification used requests 2.31.0, NumPy 2.5.4 and Matplotlib 3.11.2. These are test versions. The study specifies R 4.3.3 with lme4 1.1-35.1. Check with `Rscript --vanilla -e 'print(R.version.string); print(packageVersion("lme4"))'`. Use an isolated library with this version for refitting. No commercial services are needed for the steps below.

1. From the root run `python verify_release.py` for checksums, item keys, mappings, scoring stages and fact coverage. Then run `python analysis/check_results.py` for checks of all retained answer texts, human linkage and main means.
2. Run `python analysis/reproduce.py` to rebuild all five analysis inputs and the 17 plotting CSVs under `work/`. A mismatch against archived bytes stops the run. Use `--plots` to generate 16 panel PDFs and seven assembled PDF and PNG pairs. Use `--stats` to add all five R analyses. Reports are written under `work/statistics/`. No step overwrites the frozen results.
3. Compare the R output to [archived reports](../analysis/reference/). Ignore elapsed seconds and alignment spaces. The combined open model has a near-zero article variance and a singular-fit diagnostic. See the random-effects sensitivity output. Small numerical changes can occur across optimizers, software versions and locales.
4. Use the [source index](../source_data/index.csv) to locate each panel and table. Graphics use the frozen CSVs. Figure 2 and Figure 5 exports parse archived statistical summaries. The optional R refits are independent checks. The supplied revised layout is used for assembly. See [figure dependencies](../figures/README.md) for historical graphics versions. Document typesetting is outside the script test.

| Analysis | Unit and response | Implementation |
|---|---|---|
| Full MCQ accuracy | Final letter, 3 runs per question. Question bootstrap | stats.R, 10,000 draws, seed 20261122 |
| Full GK100 and G400 FCR | Final answer, mean across runs, then questions. Sample whole articles with replacement and retain all their questions | stats.R, same random stream |
| Model pairs | Six comparisons per set. Two-sided paired Wilcoxon signed-rank tests with normal approximation and continuity correction. 7,410 questions or 44 and 329 article means. Paired percentile intervals on the question-weighted differences | stats.R, Holm within each family of six |
| Model minus human | Per-question six-person mean against three initial model runs, 50 MCQ, 25 GK100, 50 G400. Question-level intervals and tests in S5d | stats_paired.R, 10,000 draws, seed 20261208, Holm across four models per set. Article tests and subgroup checks are secondary |
| Figure 2c and Figure 4 | Article resampling for open questions, question resampling for MCQs | 10,000 draws with seed 20261124 for 2c. 2,000 draws with seed 20261125 for 4a–c. Wilson intervals for 4d are in the CSV |
| Regression | 88,920 MCQ responses with a question intercept. 9,936 initial G400 fact decisions with article, question and fact intercepts | glmer_objective.R and facts_glmer.R. Binomial logit, bobyqa, 200,000 maximum evaluations. Wald intervals, single-term likelihood-ratio tests |
| Sensitivity | 11,628 open fact observations, alternative random effects, alternate aggregation and the 228 G400 items with no numerical facts | facts_glmer.R, glmer_re_sens.R, stats.R and g400_split_check_20261119.py |
| Relaxed prompts | Same selected questions in each condition, final categories. Question-level percentile intervals for new aggregate reports | aggregate.py, 10,000 draws, seed 20261103. Figure 6c shows point estimates |
| Thinking mode | One enabled run against three disabled runs. Paired intervals for performance. Initial G400 refusals and substantive errors | stats.R and Supplementary Table S1 |

For complete main and matched estimates use the respective R scripts. The specialist diagnostics at the end of stats.R include **all 100 GK100 items**. They must not be substituted for the 25-question S5d comparison. Article identifiers are restored from the source crosswalk for factor ordering and secondary resampling. Historical R outputs may print zero for extremely small P values. The supplementary CSVs preserve the reported upper bounds.

Recorded responses and scores support offline verification. New model calls can produce different outputs. See the [new inference protocol](evaluation_protocol.md).
