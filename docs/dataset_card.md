# FoGen-QA dataset card

FoGen-QA supports research on literature-grounded factual recall, uncertainty and response stability in forensic genetics. The source pool comprised 8,308 articles in nine journal categories. The released metadata cover the 7,458 distinct DOIs supporting the selected items. Open questions came from the main journal of Forensic Science International: Genetics. Source articles overlap between sets.

The English benchmark has 7,410 four-option questions, 100 general questions and 400 literature-specific questions. The latter two sets have 969 required facts and 227 numerical rules. Every G400 prompt includes the source DOI. For Self-contained items, the stem identifies the subject of the question without the DOI. For Source-dependent items, readers need the DOI to identify that subject. The attributes are operational research annotations. Single-paper means that the search did not identify corroboration in other retrieved papers.

The primary evaluation used four models, each with three runs. The anonymous reference includes six researchers and 125 shared items per participant. The researchers could consult sources. Models received no retrieval context. The small, fixed human sample and unequal information access limit generalization. A single automated judge can introduce systematic error. Expert agreement was measured on non-refusals. Same-model repeated judging is a repeatability assessment. The error taxonomy has no independent human validation. Exposure cannot establish training-set membership.

The dataset is intended for benchmarking. It is unsuitable for case-specific decisions, identity inference or certification of professional competence. Do not attempt to identify contributors. Fields containing model outputs can include inaccurate statements and untrusted text. Use a CSV parser and disable automatic formula execution in spreadsheet viewers.

## Availability and ethics

Six forensic genetics researchers voluntarily answered 125 questions each. The task involved no clinical intervention or collection of biological samples. The authors report informed consent to participation and confirm permission to share anonymized human responses and scores publicly. The dataset uses anonymous identifiers and omits the identity key. No formal ethics exemption is claimed.

The original data are licensed under CC BY 4.0 within the [data terms](../DATA_LICENSE.md). See the [dictionary](data_dictionary.md) for record keys and missing values.
