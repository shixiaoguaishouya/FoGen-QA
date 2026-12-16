# Analysis inputs and scripts

Use the frozen files in [inputs](inputs/) to inspect the analysis without sending data to a service. From the repository root, R entry points read the tables listed below and print to standard output. For example, `Rscript --vanilla analysis/stats/glmer_objective.R` fits the MCQ model. See [the R environment note](../environment/R-packages.txt). Existing results are in [reference](reference/).

| Entry point | Frozen inputs | Purpose |
|---|---|---|
| [stats.R](stats/stats.R) | `obj_items.csv` (7,410), `oe_items.csv` (2,500) | Main and sensitivity comparisons, including thinking mode. Article resampling for open items. |
| [glmer_objective.R](stats/glmer_objective.R) | `objective_long.csv` (88,920) | Three runs per question and model, 0/1 scores. |
| [facts_glmer.R](stats/facts_glmer.R) | `facts_long.csv` (11,628) | First-answer facts. The G400 model uses 9,936 rows, with GK100 included in the joint analysis. |
| [glmer_re_sens.R](stats/glmer_re_sens.R) | `facts_long.csv` | Random-effects sensitivity analyses. |
| [g400_split_check_20261119.py](stats/g400_split_check_20261119.py) | G400 and GK100 indices, numeric flags, main units | Reported comparison restricted to G400 items without numeric rules and all GK100 items. |
| [repeat.py](validation/repeat.py) | 293 anonymized label pairs | Repeat rating agreement. The recorded summary is in [repeat_agreement.json](reference/repeat_agreement.json). |

To inspect the input construction, see [prep.py](prepare/prep.py), [build_strata.py](prepare/build_strata.py) and [prep_facts.py](prepare/prep_facts.py). Run them as scripts, for example `python3 analysis/prepare/prep.py`. They write separate copies in `work/analysis/`. The merged knowledge types and the article coverage correction are already supplied. `oe_items.pid` refers to presentation IDs, while `facts_long.qid` refers to base IDs. The `article` values are shared aliases for the original 367 clusters. The original row order is retained. The main statistics script preserves the original random draw sequence while suppressing an unreported diagnostic.

## Human comparison and validation

[Matched inputs](inputs/paired_long.csv) contain 625 rows for 125 questions and five groups. [prep_paired.py](prepare/prep_paired.py) rebuilds the means. [stats_paired.R](stats/stats_paired.R) computes the S5d question-level comparisons and additional article-level sensitivity checks. [expert.py](validation/expert.py) checks validation against 358 independently rated facts. [The replication guide](../docs/reproducibility.md) identifies the exact statistical units.
