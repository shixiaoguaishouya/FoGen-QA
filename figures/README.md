# Figures 1–7

Run `python analysis/reproduce.py --plots` from the repository root. Each panel reads the [CSV inputs](data/) and writes to work/figures. [build_figures.py](build_figures.py) uses [layout.json](layout.json) to assemble the panels into seven PDF and PNG pairs under work/combined. The layout uses PDF points and specifies the translation of each panel, the Word width and the rasterization DPI. The revised Figure 3 positions are already in its program. Do not add older layout overrides.

| Figure | Subject | Frozen inputs and procedures |
|---|---|---|
| 1 | Annual counts and topic coverage | One annual series, node and edge tables. The node table is shared by 1b and 1c. |
| 2 | MCQ accuracy, open FCR and specificity | The full-set estimates use archived R output. Empty strata retain n=0 and nan. |
| 3 | Human and model means | Shared initial-response comparison. est_best is an auxiliary measure. |
| 4 | Attributes and shared gaps | The fourth panel counts all twelve choices correct or all twelve wrong. |
| 5 | Mixed models | First run the parser in export/fig5_stage1, then the second export. |
| 6 | Initial responses, follow-ups, relaxed prompts and stability | The historical Figure 7 export generates 6c. Stability uses the same option across three runs. |
| 7 | Contradicted facts | The historical Figure 6 export generates 7a and 7b. |

See the [source map](../source_data/index.csv) for file names. The revised source package reported Matplotlib 3.10.8 for Figures 1, 4 and 6 and 3.11.1 for the remaining panels. Assembly used pypdf 6.21.4, pypdfium2 5.13.0 and Pillow 13.0.0. Install Times New Roman separately where licensed. Font substitution and different Matplotlib versions may affect pixels and text placement. No proprietary fonts are included.
