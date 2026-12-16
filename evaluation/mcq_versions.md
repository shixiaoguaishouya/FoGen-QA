# MCQ execution history

The original runner hashed the bytes of `run_answer.py`, `protocol.py` and `common.py` in that order without a separator. The archived code was recovered independently from the change history and by reversing subsequent changes. The recovered sources agreed byte for byte.

| Historical runner | Combined SHA-256 prefix | Role |
|---|---|---|
| v1.2 | `85db581c778691a3` | GPT, Gemini and DeepSeek run 1. Also used to generate GPT run 1 service retries. |
| v1.3 | `58f070ab3c73001e` | The other nine main launches, including all three Qwen runs. |
| v1.4 | `e19e4bb09d44dd99` | Parser change. This digest was computed from recovered source. No independent launch is counted for it. |
| v1.5 | `abebd3caa9115f03` | GPT run 3 continuation and selected service retries for GPT and Qwen. |
| v1.9 | `04cdb2faabb18458` | GPT replacement batches for all three runs on 2026-11-24. |

All 12 original launch digests matched. Full digests are recorded in [run metadata](../results/run_metadata.json). The public adaptation has separate file digests in the release manifest.

Eight amendment records matched six historical tools. Two builds in v1.6 are distinguished by UTC time. The prefixes below are for individual tool files.

| Tool | SHA-256 prefix | Use |
|---|---|---|
| v1.3 | `8188491cfb456fb6` | GPT run 1 service-retry merge |
| v1.4 | `e1c9bd366aaaaf27` | Qwen run 3 reparse of one existing answer |
| v1.6 12:35:59 | `2ed87e8ec9336cf9` | Qwen run 2 replacement of one failed response |
| v1.6 12:43:09 | `60ba9dc51ffbe24a` | GPT runs 2 and 3 service-retry merges |
| v1.11 | `9a42d3d05caf27f8` | GPT run 3 replacement merge |
| v1.12 | `ed8c7e9cb5cb6ab9` | GPT runs 1 and 2 replacement merges |

The November replacements contribute 6,432, 518 and 372 observations to the three final GPT runs. They are already counted in the 88,920 main observations. The final choices have been reconciled with the per-item table used for Figure 6d. The raw routing logs and historical merge scripts remain outside this repository.
