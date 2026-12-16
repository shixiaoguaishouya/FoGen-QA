# Scoring guidelines

An MCQ is correct when the retained option equals the answer key. An invalid or missing choice scores zero. For all retained MCQs, score the final parsed letter. The matched human subset has no MCQ follow-up. New outputs are scored by [score_objective.py](../evaluation/scoring/score_objective.py).

For open answers, the frozen [Judge A v0.4 instructions](../evaluation/prompts/judge/JUDGE_A_INSTRUCTIONS_v0.4_FROZEN_20261108.md) apply to individual required facts. Judge inputs include a blinded evaluation ID, question without its terminal DOI line, fact statements, equivalents, numerical rules and normalized response. Model, condition, run, evidence passages and full reference answers are excluded. The normalization rule removes reference sections and numeric citation marks when present. One retained response changed during normalization. Exact prescribed refusals are labelled by rule on both stages. Follow-up detection and scored refusal are separate decisions.

| Fact label | Interpretation |
|---|---|
| CORRECT | Complete and accurate in context, including accepted equivalents and valid unit conversions |
| CONTRADICTED | A conflicting object, value, direction, condition, unit or scope |
| MISSING | Omitted, incomplete without conflict, or stated to be unavailable |

FCR = CORRECT facts / required facts for an answer. Question-level categories are assigned in order.

1. Any contradiction yields INCORRECT.
2. All facts correct yields FULLY_CORRECT.
3. At least one correct fact and no contradiction yields PARTIALLY_CORRECT when some facts are missing.
4. All facts missing yields REFUSAL if the response explicitly refuses, lacks substantive content or claims insufficient information.
5. All remaining answers are INCORRECT.

Thus a partially covered answer can score above zero despite a contradiction. Substantive error means at least one contradicted fact. Among non-refusals, accuracy is the pooled fraction of initial answers that are fully correct. Unscored finals are never replaced with initial scores.

## Validation and error analysis

The expert independently rated 358 facts from 200 non-refusal final responses. Agreement was 303/358 (three categories, κ = 0.745) and 324/358 (correct versus other, κ = 0.809). This does not validate refusals. Separate repeated judging of 293 facts gave 282 agreements (κ = 0.941). The 150 repeated units include 63 DOI-omitted items used solely for validation. Do not add them to the benchmark.

Error categories are assigned only to contradicted facts in initial G400 responses. Priority is NUMERIC, ENTITY, DIRECTION, CONCEPT, OVERGENERAL, OTHER. The initial two coding passes agreed on 1,944 of 2,390 instances, with 446 disagreements adjudicated. Two instances were removed after the response update. The retained 2,388 labels underlie Figure 7. The denominator is contradictions, rather than all facts. See [coding prompts](../evaluation/prompts/error_coding/). Repeating the coding calls requires new judge reasons. Historical free-text rationales are excluded.

To verify stored decisions, run `python evaluation/scoring/from_labels.py`, `python analysis/validation/expert.py` and `python analysis/validation/repeat.py`. The two agreement analyses have distinct participants, tasks and denominators.
