# Structured outcomes

Each condition has an `answers/` index. A row identifies a question and run, the chosen stage and whether a follow-up occurred. The initial stage and any follow-up retain the model-generated response text. Model outputs may contain factual errors. For MCQ records `id` is the question key. For open records it is the presentation ID.

| Condition | MCQ observations | Open observations | Open stages | Fact labels |
|---|---:|---:|---:|---:|
| [Main](main/per_unit.csv) | 88,920 | 6,000 | 7,193 | 14,135 |
| [GPT relaxed v2](relaxed/gpt_v2/per_unit.csv) | — | 318 | 461 | 992 |
| [Qwen relaxed v1](relaxed/qwen_v1/per_unit.csv) | — | 186 | 186 | 351 |
| [Qwen thinking](qwen_thinking/per_unit.csv) | 7,410 | 500 | 502 | 975 |

[Run metadata](run_metadata.json) records only selected configuration fields. The code digests identify historical source versions. For the MCQ changes see [version history](../evaluation/mcq_versions.md).

## Reading the tables

- [Main choices](main/mcq_choices.csv) holds the answer letter for each model and run in `<model>_r1` through `<model>_r3` and the corresponding key and subtype. [Thinking choices](qwen_thinking/mcq_choices.csv) uses `qwen_think_r1`. A stable wrong response in Figure 6d requires the same incorrect letter in all three runs.
- In `per_unit.csv` use the condition folder plus `gen,run,presentation_id,stage`. `is_first=True` and `is_final=True` each select 6,000 main observations. Both flags may refer to the same row. Each selected set has 11,628 labels. The repeated stage is never counted twice within one selection.
- `fact_labels` is a JSON array containing only `fact_id` and `label`. Labels are CORRECT, CONTRADICTED or MISSING. `fcr` is the correct fraction of required facts. `category` and the three decision flags are preserved. `label_source` distinguishes judge, exact-refusal and fallback labels. Four main Qwen units use a fallback. Eight GPT relaxed rows lack the unit-level instruction digest and normalization version. Run-level information remains available.
- [error_types.csv](error_types.csv) covers 2,388 contradicted facts from G400 first answers. Join by `gen,run,presentation_id,base_id,fact_id` within the main condition. Reasons and quotations have been removed. The historical two-pass agreement denominator of 2,390 precedes the final reconciliation. These 2,388 rows alone cannot reproduce that earlier comparison.
- [Repeat validation](validation/repeat_units.csv) pairs 150 answers across two scoring runs. Join [fact pairs](validation/repeat_fact_pairs.csv) by `pair_id` and use `fact_order` within a pair. All 293 pairs are anonymous, including 130 O200 fact pairs used only for this validation. Pair IDs do not map to main-run identifiers.
- [Human results](human/README.md) and independent [expert rating pairs](validation/expert_pairs.csv) are separate from repeated judging.
