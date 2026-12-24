# FoGen-QA v1.0.0 release notes

FoGen-QA v1.0.0 includes the benchmark, evaluation protocols, recorded responses and code for reproducing the analyses reported in the [FoGen-QA preprint (arXiv:2612.33913)](https://arxiv.org/abs/2612.33913).

- The [benchmark](data/) contains 7,410 multiple-choice questions, 100 general knowledge questions and 400 literature-specific questions. The open questions have scoring rules for 969 required facts.
- The [Supplementary Protocols P1–P7](docs/FoGen-QA_Supplementary_Protocols.md) cover question construction, annotation, model evaluation, error classification and human participation. English translations follow the Chinese instructions and examples.
- The [model results](results/) contain 103,334 question–run records across the main evaluation, two relaxed-prompt conditions and one thinking-enabled run. Each condition has its own files.
- The [human reference](results/human/) includes all 750 anonymized responses and 942 fact-level decisions. [Validation data](results/validation/) include expert ratings and repeat assessments.
- The [reproducibility guide](docs/reproducibility.md) covers the five R analyses and the [source data](source_data/index.csv) for seven figures, four main tables and five supplementary tables.

The authors confirm consent to share anonymized human responses and scores publicly. The repository excludes full articles and stand-alone evidence passages. The software uses the [MIT License](LICENSE). The [data license](DATA_LICENSE.md) defines the scope of CC BY 4.0 for original data and annotations.
