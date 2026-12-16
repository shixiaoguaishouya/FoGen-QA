# Evaluation protocol

## Retained experiments

Each item starts a new conversation, with no retrieval or source passages. The initial user message contains the task prompt, then the question and any options. Both G400 subgroups include the DOI. The main evaluation uses three independent runs for each of the four models. Requests set model and messages only. Service defaults may be unavailable for historical endpoints.

| Condition under results | Selection | Independent question–run records | Open scoring stages |
|---|---|---:|---:|
| main | All questions, four models | 88,920 MCQ and 6,000 open | 7,193 |
| relaxed/gpt_v2 | 106 G400 questions, GPT, three runs | 318 | 461 |
| relaxed/qwen_v1 | 62 G400 questions, Qwen, three runs | 186 | 186 |
| qwen_thinking | One Qwen run | 7,410 MCQ and 500 open | 502 |

MCQs request the last line in the form `Answer: X`. The parser checks the last standalone answer line, then a unique answer marker at a line ending. No extractable option triggers a follow-up. For open questions, the prescribed refusal and short refusal expressions without substantive content trigger a follow-up. A follow-up retains the earlier messages and adds one instruction. Final means stage 2 when present and otherwise stage 1. Technical retries and service resubmissions do not count as additional runs. See the [historical parser and batch versions](../evaluation/mcq_versions.md).

Relaxed sets were selected by persistent refusal after follow-up in at least one original run. Each new prompt places the question before the relaxed instruction. Qwen retained its original detector. GPT used a broader refusal detector. This comparison changes both instructions and, for GPT, follow-up eligibility. Thinking mode is a separate single run using the same prompts and Qwen weights. The server must use the appropriate thinking template setting, off for the main run and on with the qwen3 reasoning parser for the ablation. The client arm name only selects the model and output location. Reasoning traces are excluded from scores.

## New inference and scoring

Run from the repository root in a Python 3.12 environment with requests. Use Linux for the judge, which uses file locking. Set FOGEN_CHAT_URL and FOGEN_CHAT_KEY for an approved chat-completions endpoint. Set FOGEN_JUDGE_URL, FOGEN_JUDGE_KEY and FOGEN_JUDGE_MODEL separately. The study identifier for the judge is `claude-opus-5-5`. Keep credentials outside tracked files. Online commands require explicit `--online` and may incur charges. Each output directory must be fresh. A provider may only receive text that you are entitled to send.

```bash
mkdir -p work
python evaluation/select_items.py subjective > work/open_ids.txt
python evaluation/answering/run_answer.py --set subjective --arm gpt --run 1 --ids-file work/open_ids.txt --limit 1 --online
python evaluation/scoring/build_units.py --out-dir work/units --auto-refusal-stages 1,2
python evaluation/scoring/judge_runner.py --units work/units/units.jsonl --out-dir work/judged --online
python evaluation/scoring/aggregate.py --out-dir work/judged
```

The limited run is a connectivity example. Unselected items are counted in the coverage report as missing. Omit the limit to run the selected set and use distinct runs 1–3. The configuration file lists variable names. Use the identifiers in the README or specify a provider model with `--model`. Never send the response archive to the inference service. The scoring command sends only the judge payload. Stored scores cover the full study sample.

```bash
python evaluation/select_items.py relaxed_gpt_v2 > work/relaxed_gpt.txt
python evaluation/select_items.py relaxed_qwen_v1 > work/relaxed_qwen.txt
python evaluation/answering/run_answer.py --arm gpt --set subjective --run 1 --protocol relaxed_v2 --ids-file work/relaxed_gpt.txt --online
python evaluation/answering/run_answer.py --arm qwen --set subjective --run 1 --protocol relaxed_v1 --ids-file work/relaxed_qwen.txt --online
python evaluation/answering/run_answer.py --arm qwen_think --set subjective --run 1 --ids-file work/open_ids.txt --online
python evaluation/scoring/build_units.py --closedbook-root work/relaxed_v2/runs/subjective --out-dir work/gpt_relaxed_units --auto-refusal-stages 1,2
```

Run each model against its own service. For Qwen relaxed and thinking, substitute `work/relaxed_v1/runs/subjective` or `work/qwen_thinking/runs/subjective`, and use a separate units directory and judge directory for each condition. For thinking-enabled MCQs, select objective IDs and score with `python evaluation/scoring/score_objective.py --root work/qwen_thinking`. The released selections reproduce the 106 GPT and 62 Qwen questions used in the study. Do not combine the results across directories.

## Human reference

Six researchers responded once to the same 125 questions with no follow-up or correctness feedback. The sample used seed 20261117, independently of model performance. Literature and internet access were allowed. AI assistance and answers from other people were prohibited. The interface provided source articles for MCQs and G400. The study documents a possible Windows image-display issue for two earlier interface users. Occurrence was unconfirmed. See [the dataset card](dataset_card.md) for limitations.
