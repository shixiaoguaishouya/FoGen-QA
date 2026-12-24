# FoGen-QA

FoGen-QA is a literature-grounded benchmark for evaluating large language models in forensic genetics. It contains 7,910 questions drawn from 7,458 scientific articles.

**[arXiv:2612.33913](https://arxiv.org/abs/2612.33913)** · [v1.0.0](RELEASE_NOTES.md) · [Dataset card](docs/dataset_card.md) · [Supplementary Protocols P1–P7](docs/FoGen-QA_Supplementary_Protocols.md) · [Reproducibility guide](docs/reproducibility.md)

## Authors and affiliations

Ao Cheng<sup>1,†</sup>, Shengqiu Qu<sup>1,†</sup>, Qiushuo Wu<sup>1</sup>, Meili Lv<sup>1</sup>, Shanshan Wei<sup>1</sup>, Jingchun Xu<sup>1</sup>, Yuting Zhang<sup>1</sup>, Qiuyun Yang<sup>1</sup>, Xiameng Chen<sup>1</sup>, Shiwei Xiao<sup>1</sup>, Chao Song<sup>2,&#42;</sup>, Weibo Liang<sup>1,&#42;</sup>

<sup>1</sup> Department of Forensic Genetics, West China School of Basic Medical Sciences and Forensic Medicine, Sichuan University, Chengdu, China

<sup>2</sup> School of Computer Science and Engineering, University of Electronic Science and Technology of China, Chengdu 611731, China

† Ao Cheng and Shengqiu Qu contributed equally to this work and share first authorship.

\* Corresponding authors are Chao Song and Weibo Liang.

## Overview

FoGen-QA examines how reliably language models answer forensic genetics questions grounded in scientific articles. It separates general knowledge from findings tied to individual studies and measures both the coverage of required facts and the nature of contradictory answers. Three independent runs allow repeated errors to be distinguished from changing responses. Six researchers completed a shared subset with access to literature.

## Benchmark composition

| Set | Questions | Source articles | Required facts | Numerical facts |
|---|---:|---:|---:|---:|
| Multiple choice (MCQ) | 7,410 | 7,410 | — | — |
| General knowledge (GK100) | 100 | 44 | 141 | 0 |
| Literature-specific (G400) | 400 | 329 | 828 | 227 |
| ↳ Self-contained | 200 | 182 | 402 | 100 |
| ↳ Source-dependent | 200 | 187 | 426 | 127 |

The last two rows partition G400. Source articles can appear in more than one set. All G400 prompts included the source DOI. For Self-contained items, the stem identifies the subject of the question without the DOI. For Source-dependent items, readers need the DOI to identify that subject.

Attributes cover knowledge type, specificity, exposure, publication year and consequence of error. Exposure indicates where the evidence appears in a paper. It does not establish whether a model encountered the evidence during training.

## Repository structure

| Directory | Contents |
|---|---|
| [data](data/) | English inputs, keys, open references, fact rubrics, source metadata and crosswalks |
| [results](results/) | Model responses, stage scores, anonymous human records, validation pairs and error types |
| [evaluation](evaluation/) | Inference, follow-up logic, prompts, scoring, judge and error coding |
| [analysis](analysis/) | Frozen inputs and statistical output, preparation scripts and R models |
| [figures](figures/) | Plotting programs, CSV inputs and export scripts for Figs. 1–7 |
| [source_data](source_data/index.csv) | Figure file map, Tables 1–4 and Supplementary Tables S1–S5 |
| [docs](docs/) | [Data dictionary](docs/data_dictionary.md), [dataset card](docs/dataset_card.md), [Supplementary Protocols P1–P7](docs/FoGen-QA_Supplementary_Protocols.md) and [replication instructions](docs/reproducibility.md) |

## Dataset format

UTF-8 JSON Lines separates questions from scoring information. CSV files use a header and quote multiline fields. A real MCQ key record from `data/scoring/mcq_keys.csv` is shown below.

```csv
qid,key
doc-0007efa0444d9b73:B,B
```

Join `qid` to `data/inputs/mcq.jsonl` to read the stem and the ordered A–D options. The open presentation `G-T1V3-C-133` maps to base question `T1V3-C-133` and facts `G001-F1` and `G001-F2`. Use the map, since presentation and base identifiers may differ. The 7,910 identifiers and all scores are retained. The [selection script](evaluation/select_items.py) lists the IDs of all 7,410 MCQs and 500 open questions. The [scoring files](data/scoring/) contain the keys and rubrics. The seven explicitly unknown human answers use an empty text field and `idk=True`.

## Evaluated models

| Model | Requested identifier | Study configuration |
|---|---|---|
| GPT 6.1-sol | `gpt-6.1-sol` | API relay, service defaults |
| Gemini 3.8-Flash | `gemini-3.8-flash` | API relay, service defaults |
| DeepSeek V4.1-Flash | `deepseek-flash` | Provider API, service defaults |
| Qwen 3.8-27B | `Qwen/Qwen3.8-27B` | Local FP8, vLLM 0.28.0, four L40S GPUs, thinking disabled in the main study |

The manuscript reports Qwen sampling defaults of temperature 1.0, top-p 0.95 and top-k 20. Requests did not override sampling parameters. Provider-side versions and defaults may change. See the [run records](results/run_metadata.json) and [protocol](docs/evaluation_protocol.md).

## Evaluation protocol

Each model answered each item in three fresh conversations without retrieval. A parsing failure on an MCQ or a rule-detected refusal on an open question triggered at most one follow-up. The final MCQ option was compared with the key. Judge A v0.4 (Claude Opus 5.5) assessed open responses against individual facts. Fact coverage rate (FCR) is the fraction of required facts marked CORRECT for one answer. Average across runs within each question before averaging questions. [Scoring guidelines](docs/scoring_guidelines.md) explain why a response with positive FCR can still be incorrect.

## Main results

Full-set means use final responses. Values follow the precision of the frozen estimates.

| Model | MCQ accuracy | GK100 FCR | G400 FCR |
|---|---:|---:|---:|
| GPT 6.1-sol | 68.5% | 0.964 | 0.410 |
| Gemini 3.8-Flash | 63.4% | 0.965 | 0.430 |
| DeepSeek V4.1-Flash | 58.5% | 0.978 | 0.390 |
| Qwen 3.8-27B | 48.4% | 0.811 | 0.194 |

On the shared 50-question G400 subset, the human reference mean was 0.771 and initial model FCR ranged from 0.147 to 0.447. Human participants could consult literature. The comparison cannot isolate memory or the effect of retrieval. Among MCQs on which a model chose the same option in all three runs, 22.7–32.8% were consistently wrong.

## Quick start

Use Python 3.12 on Linux. Run commands from the repository root. The integrity check uses only the standard library.

```bash
python3 verify_release.py
python3 -c 'import json; print(json.loads(next(open("data/inputs/mcq.jsonl"))))'
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python analysis/check_results.py
python evaluation/scoring/from_labels.py
Rscript --vanilla analysis/stats/stats_paired.R
python analysis/reproduce.py --plots
```

### Optional new inference

The following commands contact an external service and may incur charges. Use only authorized inputs and an approved provider. Export the variables described in [.env.example](.env.example) in the calling shell first. The scripts do not automatically load a file. The [evaluation guide](docs/evaluation_protocol.md) covers open scoring and the two additional conditions.

```bash
mkdir -p work
python evaluation/select_items.py objective > work/mcq_ids.txt
python evaluation/answering/run_answer.py --arm gpt --set objective --run 1 --ids-file work/mcq_ids.txt --limit 1 --online
python evaluation/scoring/score_objective.py
```

## Reproducibility

`python analysis/reproduce.py --stats --plots` performs offline checks, rebuilds statistical inputs, runs R analyses and regenerates plots using frozen plotting data. Regression fitting may take several minutes. The [replication guide](docs/reproducibility.md) gives seeds, analysis units and comparison families. Replaying retained scores requires no API. Rerunning external inference or judging may produce different responses and decisions.

## Data and code availability

This repository contains the full [benchmark](data/), [evaluation code](evaluation/), [analysis scripts](analysis/) and [source data for figures and tables](source_data/index.csv). The [results](results/) include model responses and scores, anonymized responses and scores from all six participants, and paired ratings for expert validation. The study used automated judging and error coding. Model responses may contain factual errors.

The authors confirm consent to share anonymized human responses and scores publicly. The [dataset card](docs/dataset_card.md) describes the human reference and the scope of this consent.

The repository provides DOIs and evidence locations. It excludes full articles, stand-alone evidence passages, upstream construction code, identity mappings, private logs, credentials and model weights. The [release manifest](release_manifest.json) lists file sizes and SHA-256 checksums.

## License

The project software is licensed under the [MIT License](LICENSE). The original benchmark data and annotations are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) to the extent that the contributors hold the relevant rights. [Data terms](DATA_LICENSE.md) explain exclusions for third-party content, participant contributions and model outputs.

## Citation

Please cite the [FoGen-QA preprint](https://arxiv.org/abs/2612.33913) using the BibTeX entry below. For the dataset citation, see [CITATION.cff](CITATION.cff).

```bibtex
@misc{ChengFoGenQA,
  author = {Cheng, Ao and Qu, Shengqiu and Wu, Qiushuo and Lv, Meili and Wei, Shanshan and Xu, Jingchun and Zhang, Yuting and Yang, Qiuyun and Chen, Xiameng and Xiao, Shiwei and Song, Chao and Liang, Weibo},
  title = {{FoGen-QA}: a literature-grounded benchmark for evaluating large language models in forensic genetics},
  year = {2026},
  eprint = {2612.33913},
  archivePrefix = {arXiv},
  primaryClass = {cs.CL},
  url = {https://arxiv.org/abs/2612.33913}
}
```

## Contact

Correspondence may be addressed to either corresponding author.

- Chao Song · [chaosong@uestc.edu.cn](mailto:chaosong@uestc.edu.cn)
- Weibo Liang · [liangweibo@scu.edu.cn](mailto:liangweibo@scu.edu.cn)
