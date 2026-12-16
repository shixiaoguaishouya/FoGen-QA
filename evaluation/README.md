# Evaluating answers

The [evaluation protocol](../docs/evaluation_protocol.md) provides executable examples, experiment selection and service configuration. [Scoring guidelines](../docs/scoring_guidelines.md) describe the rule order. For historical parser changes see [MCQ versions](mcq_versions.md).

The [main prompts](prompts/main/), [relaxed prompts](prompts/relaxed/), [judge instructions](prompts/judge/), [expert rubric](prompts/expert/) and [coding prompts](prompts/error_coding/) retain the study wording. Send only material authorized for the selected service. Never place secrets in config.example.json.

For a new two-pass error coding exercise, prepare work/error_coding/codes_input.csv with label_id, question_en, required_fact_en, accepted_equivalents, numeric_rule, answer_en and judge_reason. Supply work/error_coding/codes_key.csv with label_id, gen, run, presentation_id, base_id, fact_id, subgroup, q_type and has_numeric_rule. IDs must be unique and identical across files. The model receives the blinded input. Run `python evaluation/error_coding/classify.py --online` only with authorized text. This step requires new judging reasons and is independent of reproducing the existing error figures.
