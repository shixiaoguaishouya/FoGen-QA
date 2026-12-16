# FoGen-QA data dictionary

The inventory below covers every CSV and JSON Lines file, including figure inputs and manuscript tables. Each entry lists its row count, verified key, observed categories, missingness and examples from the release. A shortened example ends with an ellipsis. Read all identifiers as strings. CSV columns containing lists use JSON notation. CSV newlines inside quotes belong to the same record.

## Keys, missingness and levels

- MCQ joins use qid, which is id in the answer tables and item_id in the labels. Options are ordered A through D. The answer key is a letter. Suffixes on qid are part of the ID.
- Open id, pid and presentation_id identify displayed questions. Map them through presentation_fact_map to base_id, the key for item labels and required facts. GK100 uses identical IDs. G400 has distinct displayed and base IDs. In facts_long the qid is the base ID. Human and paired qid values use MCQ or displayed IDs.
- Source articles join on doc_id. An article alias such as ART001 preserves an open-question cluster. The original open article ID is source_paper_id. Treat it as opaque. DOI comparisons ignore case and surrounding whitespace. Bibliographic names are published article authors, unrelated to participant IDs. Ordered names come from local Crossref records or DOI-matched RIS and EndNote XML catalogues. Catalogue additions also require matching titles and first family names. Preserve the source spelling and order, including initials and family-first formats. The source is given in author_source. Blank names reflect missing or unresolved metadata. No names were inferred. Journal values retain historical source spellings. In Table 1 the FSIG group splits on fsigss in the DOI.
- Pair evidence_id with item_id. Use reference_evidence_ids within that same base question. Offsets refer to the normalized article conversion and may be unavailable. original_evidence_id is the upstream identifier. No article conversion or supporting paragraph is included.
- Condition is part of every model key. Join gen, run and id to gen, run and presentation_id, then add stage and fact_id for fact analyses. Run labels are run1–run3, or integers 1–3 in objective_long. A stage is never another independent run. Final text is followup_text for stage_used 2 and initial_text otherwise. A single-stage record is both initial and final. All formal initial and follow-up texts are retained. Blank follow-up means no second stage.
- Human P01–P06 are randomly reassigned within this snapshot. Blank answer with idk=True records a deliberate unknown response, scored as “I do not know.” A blank idk or open scoring field for MCQs is inapplicable. A blank article alias indicates a source outside the open sets. Unavailable bibliographic fields are empty. Blank figure cells indicate an inapplicable panel field or a reference category, and nan indicates an empty stratum (Figure 2c). A blank Table 3 count is inapplicable. Zero is an observed count.
- The seven human responses marked idk=True retain empty text. Do not treat a blank follow-up or an inapplicable field as an observed refusal. No question, rubric or response fields are suppressed in this candidate.
- Knowledge type uses the MCQ subtype or the final ktype_merged. Retain Definition and Method. Among the other open items a numerical fraction of at least one half gives Numerical, otherwise Conclusion. Specificity is General knowledge, Multi-source or Single-paper. G400 uses the most specific fact. GK100 is general by design and its missing fact-level specificity remains unknown. Exposure is Abstract, Body text, Table, Figure caption or Several places. GK100 general_knowledge in the exposure field means inapplicable. The earliest band includes eight 2004 MCQs. Consequence describes possible impact on identification conclusions, experimental operations or background knowledge.
- The nested facts array contains fact_id (unique string), required_fact_en (required statement), accepted_equivalents (list of strings, possibly empty) and numeric_rule (text, or not_applicable). For each fact the fact_labels array contains fact_id and label, one of CORRECT, CONTRADICTED or MISSING. FCR is correct divided by required. For the full study take the within-question mean over runs and then average questions. See [scoring rules](scoring_guidelines.md) for categories, refusal and substantive error.
- Full-set accuracy and FCR use final responses. Matched human comparisons use the six-person question mean and three initial model runs. specialist flags refer to the historical 50-item MCQ or G400 subsets. Use paired_long for the actual matched questions, including the 25 GK100 questions.

## Other structured records

- results/run_metadata.json contains coverage (scope), runs (32 generator records keyed by condition, task, gen and run), mcq_versions (historical source fingerprints) and judging (five condition records). Each run specifies model, retained count, code_sha256, prompt_sha256 by prompt and transport_retries. Judging includes model, instructions_sha256, norm_version and auto_refusal_stages. Example: main, objective, gpt, run1, gpt-6.1-sol, 7,410 retained. Hashes describe the historical source, not portable adaptations.
- analysis/reference/repeat_agreement.json has one summary with n, agreement, kappa and a three-label confusion matrix (293 facts). Other reference reports are printed R results, indexed in [the analysis guide](../analysis/README.md).
- release_manifest.json contains the release name, status, selection details and one path, SHA-256, byte count and optional parsed record count per tracked payload file. It excludes itself. figures/layout.json describes panel coordinates, publication widths and raster resolutions, not observations.
- The inventory reports observed values for categorical fields and ranges for continuous columns. For free text the domain is UTF-8. For identifiers the domain is the referenced key set. Inference inputs contain no answer keys. Reported P bounds such as <1e-300 remain inequalities.

## File inventory


### [analysis/inputs/facts_long.csv](../analysis/inputs/facts_long.csv)

Initial fact-level regression inputs. 11,628 records. Unique key `model run qid fact_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | deepseek |
| `run` | string | Independent repetition | run1, run2, run3 | 0 | run1 |
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 500 distinct | 0 | T1FSIG-A1-003 |
| `set` | string | Question set or analysis stratum | G400, GK100 | 0 | G400 |
| `subgroup` | string | G400 context group or non-G400 stratum | GK100, dep, self | 0 | dep |
| `article` | string | Cluster ID for resampling or random intercepts | 367 distinct | 0 | ART021 |
| `fact_id` | string | Unique required statement ID | 969 distinct | 0 | G010-F1 |
| `correct` | integer | Number of correct facts or binary correctness in regression inputs | 0, 1 | 0 | 1 |
| `numeric` | string | Numerical-fact indicator | non_numeric, numeric | 0 | numeric |
| `scope` | string | Dimension for stratifying contradiction counts | general_knowledge, research_specific | 0 | research_specific |
| `spec` | string | Specificity at the indicated question or fact level | general_knowledge, multi_source, single_paper_specific, unknown | 0 | single_paper_specific |
| `ktype` | string | Final knowledge type for analysis | conclusion, definition, method, numeric | 0 | definition |
| `expo` | string | Question-level exposure category | abstract, body, caption, general_knowledge, multiple, table | 0 | body |
| `cons` | string | Potential consequence class | affects_experimental_operation, background_knowledge, directly_affects_identification_conclusion | 0 | directly_affects_identification_conclusion |
| `year` | string | Publication year or grouped period | 2005–2009, 2010–2014, 2015–2019, 2020–2025 | 0 | 2005–2009 |

### [analysis/inputs/obj_items.csv](../analysis/inputs/obj_items.csv)

Per-run binary correctness and matched MCQ flag. 7,410 records. Unique key `qid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 7,410 distinct | 0 | doc-0007efa0444d9b73:B |
| `ktype` | string | Final knowledge type for analysis | conclusion, method, numeric | 0 | method |
| `key` | string | Correct MCQ option | A, B, C, D | 0 | B |
| `specialist` | integer | Membership in the historical specialist subset | 0, 1 | 0 | 0 |
| `gpt_r1` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `gpt_r2` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `gpt_r3` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `gemini_r1` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `gemini_r2` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `gemini_r3` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `deepseek_r1` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `deepseek_r2` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `deepseek_r3` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `qwen_r1` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `qwen_r2` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 0 |
| `qwen_r3` | integer | Binary correctness for the indicated model and run | 0, 1 | 0 | 1 |
| `qwen_think` | integer | Binary correctness on the single thinking-enabled run | 0, 1 | 0 | 0 |

### [analysis/inputs/objective_long.csv](../analysis/inputs/objective_long.csv)

Final MCQ regression inputs. 88,920 records. Unique key `model run qid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 7,410 distinct | 0 | doc-0007efa0444d9b73:B |
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `run` | integer | Integer run number 1 to 3 | 1, 2, 3 | 0 | 1 |
| `correct` | integer | Number of correct facts or binary correctness in regression inputs | 0, 1 | 0 | 1 |
| `ktype` | string | Final knowledge type for analysis | conclusion, method, numeric | 0 | method |
| `spec` | string | Specificity at the indicated question or fact level | general_knowledge, multi_source, single_paper_specific | 0 | single_paper_specific |
| `expo` | string | Question-level exposure category | abstract, body, caption, table | 0 | body |
| `cons` | string | Potential consequence class | affects_experimental_operation, background_knowledge, directly_affects_identification_conclusion | 0 | affects_experimental_operation |
| `year` | string | Publication year or grouped period | 2005–2009, 2010–2014, 2015–2019, 2020–2025 | 0 | 2005–2009 |
| `gk` | boolean | General knowledge indicator | False, True | 24 | False |

### [analysis/inputs/oe_items.csv](../analysis/inputs/oe_items.csv)

Open outcomes averaged over runs. 2,500 records. Unique key `model pid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `model` | string | Answering model | deepseek, gemini, gpt, qwen, qwen_think | 0 | deepseek |
| `pid` | string | Displayed open question identifier | 500 distinct | 0 | G-T1FSIG-A1-003 |
| `set` | string | Question set or analysis stratum | G400, GK100 | 0 | G400 |
| `subgroup` | string | G400 context group or non-G400 stratum | GK100, dep, self | 0 | dep |
| `article` | string | Cluster ID for resampling or random intercepts | 367 distinct | 0 | ART021 |
| `specialist` | integer | Membership in the historical specialist subset | 0, 1 | 0 | 0 |
| `n_runs` | integer | Count of runs | 1, 3 | 0 | 3 |
| `fcr` | number | Correct fact fraction for the unit or mean across runs | 0 to 1 | 0 | 0.6666666666666666 |
| `fully` | number | Fraction fully correct on final answers | 0.0, 0.3333333333333333, 0.6666666666666666, 1.0 | 0 | 0.6666666666666666 |
| `refusal_final` | number | Proportion of refusals across runs | 0.0, 0.3333333333333333, 0.6666666666666666, 1.0 | 0 | 0.0 |
| `fcr_first` | number | Initial-response mean fact coverage | 0 to 1 | 0 | 0.6666666666666666 |
| `refusal_first` | number | Proportion of refusals across runs | 0.0, 0.3333333333333333, 0.6666666666666666, 1.0 | 0 | 0.0 |
| `subst_first` | number | Fraction of initial responses with a contradiction | 0.0, 0.3333333333333333, 0.6666666666666666, 1.0 | 0 | 0.3333333333333333 |
| `answered_first_sum` | number | Count of non-refusals or fully correct initial answers | 0.0, 1.0, 2.0, 3.0 | 0 | 3.0 |
| `fully_answered_first_sum` | number | Count of non-refusals or fully correct initial answers | 0.0, 1.0, 2.0, 3.0 | 0 | 2.0 |
| `fcr_median` | number | Median final coverage across runs | 0.0, 0.14285714285714285, 0.16666666666666666, 0.2, 0.25, 0.2857142857142857, 0.3333333333333333, 0.4, 0.5, 0.6, 0.6666666666666666, 0.75, 1.0 | 0 | 1.0 |

### [analysis/inputs/paired_long.csv](../analysis/inputs/paired_long.csv)

Frozen human means and model means on matched items. 625 records. Unique key `qid grp`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `set` | string | Question set or analysis stratum | G400, GK100, MCQ | 0 | GK100 |
| `subgroup` | string | G400 context group or non-G400 stratum | GK100, MCQ, dep, self | 0 | GK100 |
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 125 distinct | 0 | GK001 |
| `article` | string | Cluster ID for resampling or random intercepts | 119 distinct | 0 | ART063 |
| `grp` | string | Reference or model series | deepseek, gemini, gpt, human, qwen | 0 | human |
| `score` | number | Correctness or FCR, averaged within group for paired data | 0 to 1 | 0 | 0.5 |

### [data/inputs/mcq.jsonl](../data/inputs/mcq.jsonl)

English four-option inference inputs. 7,410 records. Unique key `qid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 7,410 distinct | 0 | doc-0007efa0444d9b73:B |
| `stem` | string | English question as presented | UTF-8 | 0 | A study generated allele frequency data for five variable-number tandem r… |
| `options` | JSON | Ordered response options keyed A through D | UTF-8 | 0 | {"A": "Agarose gel with ethidium bromide staining", "B": "Non-denaturing … |

### [data/inputs/open.jsonl](../data/inputs/open.jsonl)

English inference text, including the G400 DOI. 500 records. Unique key `id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `id` | string | MCQ key or displayed open ID | 500 distinct | 0 | G-T1V3-C-133 |
| `set` | string | Question set or analysis stratum | g400, gk100 | 0 | g400 |
| `question_en` | string | English question as presented | UTF-8 | 0 | In the study, which rhythmic-expression analysis tool identified 411 mark… |

### [data/metadata/articles.csv](../data/metadata/articles.csv)

Bibliographic metadata and coverage labels. 7,458 records. Unique key `doc_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `doc_id` | string | Canonical source document key | 7,458 distinct | 0 | doc-0007efa0444d9b73 |
| `doi` | string | Source article DOI | 7,458 distinct | 0 | 10.1016/j.legalmed.2006.08.001 |
| `journal` | string | Source journal label | ELECTROPHORESIS, FSIG, Forensic Science International, Frontiers in Genetics-2005-2025, Genes-2005-2025, International Journal of Legal Medicine, Jounal Of Forensic Sciences, legal medicine | 0 | legal medicine |
| `crossref_year` | integer | Publication year including recorded corrections | 2004 to 2025 | 0 | 2006 |
| `article` | string | Cluster ID for resampling or random intercepts | 367 distinct | 7091 | ART330 |
| `model_status` | string | Article label provenance | manual, ok | 0 | ok |
| `genetic_markers` | JSON | Multi-label article coverage category | UTF-8 | 0 | ["other"] |
| `technology_platforms` | JSON | Multi-label article coverage category | UTF-8 | 0 | ["other"] |
| `applications` | JSON | Multi-label article coverage category | UTF-8 | 0 | ["population_genetics"] |
| `source_paper_id` | string | Original article ID for an open question | 367 distinct | 7091 | Tissue-preservation-in-extreme-temperatures-for_2018_Forensic-Science-Int… |
| `title` | string | Bibliographic title from the indicated field | UTF-8 | 0 | Population genetic data on D1S80, D17S5, ApoB, COL2A1 and Ig-JH in Northe… |
| `title_field` | string | Source of title in frozen metadata | crossref_title, title | 0 | crossref_title |
| `first_author_family` | string | First author family name where available | UTF-8 | 12 | Ruangjirachuporn |
| `authors` | JSON | Ordered author list from the matched bibliographic record | UTF-8 | 381 | ["Wipaporn Ruangjirachuporn", "Ornampai Japa", "Maneewan Tanratanavijit",… |
| `mapping_status` | string | Frozen bibliography match flag | ambiguous, ok | 0 | ok |
| `author_source` | string | Catalogue for the author list. Blank when no verified list is available | Crossref, EndNote XML, RIS | 381 | Crossref |

### [data/metadata/evidence_index.csv](../data/metadata/evidence_index.csv)

Locations without quoted passages. 8,097 records. Unique key `item_id evidence_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `item_id` | string | MCQ qid or open base ID | 7,910 distinct | 0 | doc-0007efa0444d9b73:B |
| `evidence_id` | string | Evidence alias within the item | E1, E2, E3, supporting_quote | 0 | supporting_quote |
| `doc_id` | string | Canonical source document key | 7,458 distinct | 0 | doc-0007efa0444d9b73 |
| `position` | string | Location of supporting material | abstract, body, caption, general_knowledge, table, unknown | 0 | body |
| `start_char` | integer | Character offset in converted text | 154 to 170868 | 106 | 1558 |
| `end_char` | integer | Character offset in converted text | 379 to 171026 | 106 | 1698 |
| `all_positions` | JSON | All location classes for the passage | ["abstract", "body"], ["abstract", "caption"], ["abstract"], ["body", "body"], ["body"], ["caption", "caption"], ["caption"], ["general_knowledge"], ["table", "body"], ["table", "table", "table", "table"], ["table"], [] | 0 | ["body"] |
| `abstract_missing` | boolean | Abstract unavailable during localization | False, True | 0 | False |
| `original_evidence_id` | string | Original supporting record ID | 589 distinct | 0 | supporting_quote |

### [data/metadata/fact_attributes.csv](../data/metadata/fact_attributes.csv)

Numerical status, fact specificity and evidence links. 969 records. Unique key `fact_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `base_id` | string | Underlying scoring and attribute key | 500 distinct | 0 | T1V3-C-133 |
| `fact_id` | string | Unique required statement ID | 969 distinct | 0 | G001-F1 |
| `fact_order` | integer | One-based position of the required fact | 1, 2, 3, 4, 5, 6, 7 | 0 | 1 |
| `source_scope` | string | General or study-specific fact | general_knowledge, research_specific | 0 | research_specific |
| `has_numeric_rule` | integer | Fact has an applicable numerical rule | 0, 1 | 0 | 0 |
| `spec` | string | Specificity at the indicated question or fact level | general_knowledge, multi_source, single_paper_specific, unknown | 0 | multi_source |
| `reference_evidence_ids` | JSON | Within-item evidence keys for this fact | ["E1","E2"], ["E1","E3"], ["E1"], ["E2","E1"], ["E2","E3"], ["E2"], ["E3"] | 0 | ["E1"] |

### [data/metadata/item_labels.csv](../data/metadata/item_labels.csv)

Question attributes before the open type merge. 7,910 records. Unique key `item_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `item_id` | string | MCQ qid or open base ID | 7,910 distinct | 0 | doc-0007efa0444d9b73:B |
| `dataset` | string | Question set or analysis stratum | G400, GK100, objective | 0 | objective |
| `item_kind` | string | MCQ or open format | objective, subjective | 0 | objective |
| `doc_id` | string | Canonical source document key | 7,458 distinct | 0 | doc-0007efa0444d9b73 |
| `q_type` | string | Original question type | conclusion, definition, fact, method, method_detail, numeric | 0 | method |
| `angle1_knowledge_type` | string | Pre-merge knowledge type | conclusion, definition, method, mixed, numeric | 0 | method |
| `specialization` | string | Specificity at the indicated question or fact level | general_knowledge, multi_source, single_paper_specific | 0 | single_paper_specific |
| `angle3_exposure_position` | string | Question-level exposure category | abstract, body, caption, general_knowledge, multiple, table | 0 | body |
| `consequence` | string | Potential consequence class | affects_experimental_operation, background_knowledge, directly_affects_identification_conclusion | 0 | affects_experimental_operation |
| `consequence_rule` | string | Operational decision rule behind class | case_calculation_parameter, case_specific_conclusion, genotype_or_sequence_data_processing, interpretation_principle, interpretation_rule_or_threshold, method_comparison, method_performance, population_diversity_description, research_background_or_history, research_only_analysis, wet_lab_or_sampling | 0 | wet_lab_or_sampling |
| `crossref_year` | integer | Publication year including recorded corrections | 2004 to 2025 | 0 | 2006 |
| `year_bin` | string | Publication year or grouped period | 2005–2009, 2010–2014, 2015–2019, 2020–2025 | 0 | 2005–2009 |
| `general_knowledge` | boolean | General knowledge indicator | False, True | 2 | False |

### [data/metadata/subjective_ktype_merged.csv](../data/metadata/subjective_ktype_merged.csv)

Final open knowledge type. 500 records. Unique key `item_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `item_id` | string | MCQ qid or open base ID | 500 distinct | 0 | GK001 |
| `dataset` | string | Question set or analysis stratum | G400, GK100 | 0 | GK100 |
| `classifier_ktype` | string | Pre-merge knowledge type | conclusion, definition, method, mixed, numeric | 0 | definition |
| `numeric_facts` | integer | Count for the indicated unit or question set | 0, 1, 2, 3, 4 | 0 | 0 |
| `facts` | integer | Ordered required facts or number of facts for a type merge | 1, 2, 3, 4, 5, 6, 7 | 0 | 3 |
| `ktype_merged` | string | Final knowledge type for analysis | conclusion, definition, method, numeric | 0 | definition |

### [data/metadata/subsets.csv](../data/metadata/subsets.csv)

Legacy specialist and relaxed item selections. 268 records. Unique key `subset id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `subset` | string | Sampling or intervention list | g400_specialist50, objective_specialist50, relaxed_gpt_v2, relaxed_qwen_v1 | 0 | objective_specialist50 |
| `id` | string | MCQ key or displayed open ID | 214 distinct | 0 | doc-b477b64bd1c66426:A |

### [data/questions/g400.jsonl](../data/questions/g400.jsonl)

G400 presentation, subgroup and evidence structure. 400 records. Unique key `base_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `base_id` | string | Underlying scoring and attribute key | 400 distinct | 0 | T1V3-C-133 |
| `presentation_id` | string | Displayed open question identifier | 400 distinct | 0 | G-T1V3-C-133 |
| `q_type` | string | Original question type | definition, fact, method_detail | 0 | method_detail |
| `o_status` | string | Original status used to assign the G400 subgroup | NOT_SELECTED_FOR_O200, SELECTED_FINAL | 0 | NOT_SELECTED_FOR_O200 |
| `evidence_structure` | string | Single or multiple passages in one article | multi_passage_same_paper, single_passage | 0 | multi_passage_same_paper |
| `doc_id` | string | Canonical source document key | 329 distinct | 0 | doc-65a2f601673a9c71 |
| `article` | string | Cluster ID for resampling or random intercepts | 329 distinct | 0 | ART331 |
| `subgroup` | string | G400 context group or non-G400 stratum | dep, self | 0 | dep |

### [data/questions/gk100.jsonl](../data/questions/gk100.jsonl)

General knowledge identity and clustering. 100 records. Unique key `base_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `question_id` | string | Original GK100 question ID | 100 distinct | 0 | GK001 |
| `presentation_id` | string | Displayed open question identifier | 100 distinct | 0 | GK001 |
| `base_id` | string | Underlying scoring and attribute key | 100 distinct | 0 | GK001 |
| `q_type` | string | Original question type | definition, fact, method_detail | 0 | definition |
| `doc_id` | string | Canonical source document key | 44 distinct | 0 | doc-8babedc2178796b9 |
| `article` | string | Cluster ID for resampling or random intercepts | 44 distinct | 0 | ART063 |

### [data/questions/mcq.csv](../data/questions/mcq.csv)

MCQ provenance and generation subtype. 7,410 records. Unique key `qid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 7,410 distinct | 0 | doc-0007efa0444d9b73:B |
| `doc_id` | string | Canonical source document key | 7,410 distinct | 0 | doc-0007efa0444d9b73 |
| `journal` | string | Source journal label | ELECTROPHORESIS, FSIG, Forensic Science International, Frontiers in Genetics-2005-2025, Genes-2005-2025, International Journal of Legal Medicine, Jounal Of Forensic Sciences, legal medicine | 0 | legal medicine |
| `crossref_year` | integer | Publication year including recorded corrections | 2004 to 2025 | 0 | 2006 |
| `year_bin` | string | Publication year or grouped period | 2005–2009, 2010–2014, 2015–2019, 2020–2025 | 0 | 2005–2009 |
| `doi` | string | Source article DOI | 7,410 distinct | 0 | 10.1016/j.legalmed.2006.08.001 |
| `subtype` | string | Original question type | conclusion, method, numeric | 0 | method |
| `flags` | string | Retained quality and same-study indicators | expression_of_concern, expression_of_concern&#124;same_study, same_study | 7391 | expression_of_concern&#124;same_study |

### [data/scoring/base_factset.jsonl](../data/scoring/base_factset.jsonl)

Required facts and individual decision rules. 500 records. Unique key `base_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `base_id` | string | Underlying scoring and attribute key | 500 distinct | 0 | T1V3-C-133 |
| `facts` | JSON | Ordered required facts or number of facts for a type merge | UTF-8 | 0 | [{"fact_id": "G001-F1", "required_fact_en": "The rhythmic-expression anal… |

### [data/scoring/mcq_keys.csv](../data/scoring/mcq_keys.csv)

Correct letter in the original option order. 7,410 records. Unique key `qid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 7,410 distinct | 0 | doc-0007efa0444d9b73:B |
| `key` | string | Correct MCQ option | A, B, C, D | 0 | B |

### [data/scoring/open_answers.jsonl](../data/scoring/open_answers.jsonl)

Reference answer and scoring base. 500 records. Unique key `presentation_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `presentation_id` | string | Displayed open question identifier | 500 distinct | 0 | G-T1V3-C-133 |
| `base_id` | string | Underlying scoring and attribute key | 500 distinct | 0 | T1V3-C-133 |
| `gold_answer_en` | string | English reference answer, distinct from the fact rubric | UTF-8 | 0 | ImpulseDE2. ImpulseDE2 made little to no assumption about the shape of a … |

### [data/scoring/presentation_fact_map.csv](../data/scoring/presentation_fact_map.csv)

Link displayed IDs to scoring IDs. 500 records. Unique key `presentation_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `presentation_id` | string | Displayed open question identifier | 500 distinct | 0 | G-T1FSIG-A1-003 |
| `set` | string | Question set or analysis stratum | G, GK | 0 | G |
| `base_id` | string | Underlying scoring and attribute key | 500 distinct | 0 | T1FSIG-A1-003 |
| `factset_base_id` | string | Underlying scoring and attribute key | 500 distinct | 0 | T1FSIG-A1-003 |
| `factset_scope` | string | Question family used for scoring | GK, G_BASE | 0 | G_BASE |
| `factset_version` | string | Frozen rubric identifier | llm_factset_v0.1 | 0 | llm_factset_v0.1 |

### [figures/data/图1a_题库年份分布_绘图数据.csv](../figures/data/图1a_题库年份分布_绘图数据.csv)

Annual MCQ counts. 21 records. Unique key `year`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `year` | integer | Publication year or grouped period | 2005 to 2025 | 0 | 2005 |
| `period` | string | Publication year or grouped period | 2005–2009, 2010–2014, 2015–2019, 2020–2025 | 0 | 2005–2009 |
| `n_method` | integer | Count of method | 28 to 249 | 0 | 84 |
| `n_numeric` | integer | Count of numeric | 112, 114, 121, 138, 140, 145, 147, 151, 18, 218, 51, 65, 69, 71, 87, 93, 96, 99 | 0 | 51 |
| `n_conclusion` | integer | Count of conclusion | 17 to 202 | 0 | 39 |
| `n_total` | integer | Count of total | 63 to 668 | 0 | 174 |
| `n_fsig_supplement` | integer | Count of fsig supplement | 0, 1, 115, 163, 172, 227, 241, 257, 265, 323 | 0 | 0 |

### [figures/data/图1bc_覆盖面共现网络_节点.csv](../figures/data/图1bc_覆盖面共现网络_节点.csv)

Article coverage nodes and edges. 62 records. Unique key `period dimension label`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `period` | string | Publication year or grouped period | 2005–2014, 2015–2025 | 0 | 2005–2014 |
| `n_articles` | integer | Count of articles | 3206, 4204 | 0 | 3206 |
| `dimension` | string | Grouping dimension | application, marker, platform | 0 | marker |
| `label` | string | Fact decision or displayed stratum label | UTF-8 | 0 | autosomal_STR |
| `n` | integer | Number of observations in the indicated stratum or denominator | 3 to 1855 | 0 | 1478 |
| `share_pct` | number | Within-group percentage, 0 to 100 | 0.094 to 57.86 | 0 | 46.101 |

### [figures/data/图1bc_覆盖面共现网络_连线.csv](../figures/data/图1bc_覆盖面共现网络_连线.csv)

Article coverage nodes and edges. 761 records. Unique key `period dim_a label_a dim_b label_b`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `period` | string | Publication year or grouped period | 2005–2014, 2015–2025 | 0 | 2005–2014 |
| `n_articles` | integer | Count of articles | 3206, 4204 | 0 | 3206 |
| `dim_a` | string | Dimension or topic at an endpoint of a co-occurrence edge | application, marker, platform | 0 | marker |
| `label_a` | string | Dimension or topic at an endpoint of a co-occurrence edge | UTF-8 | 0 | autosomal_STR |
| `dim_b` | string | Dimension or topic at an endpoint of a co-occurrence edge | application, marker, platform | 0 | platform |
| `label_b` | string | Dimension or topic at an endpoint of a co-occurrence edge | UTF-8 | 0 | capillary_electrophoresis |
| `n` | integer | Number of observations in the indicated stratum or denominator | 1 to 1159 | 0 | 1080 |
| `share_pct` | number | Within-group percentage, 0 to 100 | 0.024 to 33.687 | 0 | 33.687 |

### [figures/data/图2_闭卷准确率_选择题-问答题-专门程度_绘图数据.csv](../figures/data/图2_闭卷准确率_选择题-问答题-专门程度_绘图数据.csv)

Final accuracy and FCR with 95% intervals. 44 records. Unique key `panel set subgroup spec model`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `panel` | string | Panel or series identifier in the source program | a, b, c | 0 | a |
| `set` | string | Question set or analysis stratum | G400, GK100, MCQ, dep, self | 0 | MCQ |
| `subgroup` | string | G400 context group or non-G400 stratum | dep, self | 20 | self |
| `spec` | string | Specificity at the indicated question or fact level | general_knowledge, multi_source, single_paper_specific | 20 | multi_source |
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `n` | integer | Number of observations in the indicated stratum or denominator | 0, 100, 110, 125, 200, 400, 5, 70, 7410, 90 | 0 | 7410 |
| `est` | number | Reported mean accuracy or FCR | 0.058 to 1 | 0 | 0.6850 |
| `lo` | number | Lower or upper 95% interval limit | 0.0293 to 1 | 0 | 0.6760 |
| `hi` | number | Lower or upper 95% interval limit | 0.0897 to 1 | 0 | 0.6950 |
| `run1` | number | Run-specific MCQ accuracy | 0.4841, 0.5897, 0.6347, 0.6865 | 40 | 0.6865 |
| `run2` | number | Run-specific MCQ accuracy | 0.4812, 0.5834, 0.6336, 0.6884 | 40 | 0.6884 |
| `run3` | number | Run-specific MCQ accuracy | 0.4880, 0.5806, 0.6325, 0.6811 | 40 | 0.6811 |

### [figures/data/图3_人类与模型_绘图数据_v2.csv](../figures/data/图3_人类与模型_绘图数据_v2.csv)

Matched initial and human FCR. 20 records. Unique key `panel set grp`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `panel` | string | Panel or series identifier in the source program | h, m | 0 | h |
| `set` | string | Question set or analysis stratum | G400, GK100, dep, self | 0 | GK100 |
| `grp` | string | Reference or model series | deepseek, gemini, gpt, panelmean, qwen | 0 | panelmean |
| `est` | number | Reported mean accuracy or FCR | 0.0933 to 0.9867 | 0 | 0.7033 |
| `est_best` | number | Mean of the highest per-question FCR over runs | 0.1667, 0.2617, 0.2693, 0.2733, 0.3567, 0.4227, 0.4287, 0.4593, 0.5367, 0.588, 0.6453, 0.6507, 0.9867, 1.0 | 4 | 1.0 |
| `nq` | integer | Number of observations in the indicated stratum or denominator | 25, 50 | 0 | 25 |

### [figures/data/图4a_知识类型_绘图数据.csv](../figures/data/图4a_知识类型_绘图数据.csv)

Performance by knowledge type. 40 records. Unique key `set field level model`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `panel` | string | Panel or series identifier in the source program | a | 0 | a |
| `set` | string | Question set or analysis stratum | G400, GK100, MCQ | 0 | MCQ |
| `field` | string | Grouping dimension | ktype | 0 | ktype |
| `level` | string | Stratum or term level | conclusion, definition, method, numeric | 0 | method |
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `n` | integer | Number of observations in the indicated stratum or denominator | 112, 163, 2075, 2189, 27, 3146, 34, 39, 40, 85 | 0 | 3146 |
| `est` | number | Reported mean accuracy or FCR | 0.1255 to 0.9951 | 0 | 0.775 |
| `lo` | number | Lower or upper 95% interval limit | 0.0655 to 0.9839 | 0 | 0.7624 |
| `hi` | number | Lower or upper 95% interval limit | 0.1938 to 1 | 0 | 0.7882 |

### [figures/data/图4b_证据结构_绘图数据.csv](../figures/data/图4b_证据结构_绘图数据.csv)

G400 performance by evidence structure. 8 records. Unique key `set field level model`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `panel` | string | Panel or series identifier in the source program | b | 0 | b |
| `set` | string | Question set or analysis stratum | G400 | 0 | G400 |
| `field` | string | Grouping dimension | evidence | 0 | evidence |
| `level` | string | Stratum or term level | multi_passage_same_paper, single_passage | 0 | single_passage |
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `n` | integer | Number of observations in the indicated stratum or denominator | 184, 216 | 0 | 216 |
| `est` | number | Reported mean accuracy or FCR | 0.1384, 0.2418, 0.3242, 0.3565, 0.3864, 0.4469, 0.4549, 0.4676 | 0 | 0.4549 |
| `lo` | number | Lower or upper 95% interval limit | 0.1078, 0.1978, 0.2818, 0.3139, 0.3423, 0.3941, 0.4019, 0.4173 | 0 | 0.4019 |
| `hi` | number | Lower or upper 95% interval limit | 0.1685, 0.2892, 0.3666, 0.4022, 0.4309, 0.5006, 0.5095, 0.5202 | 0 | 0.5095 |

### [figures/data/图4c_其他属性_绘图数据.csv](../figures/data/图4c_其他属性_绘图数据.csv)

MCQ accuracy by other attributes. 56 records. Unique key `set field level model`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `panel` | string | Panel or series identifier in the source program | c | 0 | c |
| `set` | string | Question set or analysis stratum | MCQ | 0 | MCQ |
| `field` | string | Grouping dimension | cons, expo, spec, year | 0 | spec |
| `level` | string | Stratum or term level | 2005–2009, 2010–2014, 2015–2019, 2020–2025, abstract, affects_experimental_operation, background_knowledge, body, caption, directly_affects_identification_conclusion, general_knowledge, multi_source, single_paper_specific, table | 0 | single_paper_specific |
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `n` | integer | Number of observations in the indicated stratum or denominator | 104, 1393, 1395, 1496, 1710, 1764, 190, 2440, 2715, 3300, 50, 5723, 606, 6754 | 0 | 6754 |
| `est` | number | Reported mean accuracy or FCR | 0.3614 to 0.9 | 0 | 0.6718 |
| `lo` | number | Lower or upper 95% interval limit | 0.3175 to 0.82 | 0 | 0.6615 |
| `hi` | number | Lower or upper 95% interval limit | 0.4105 to 0.9667 | 0 | 0.6818 |

### [figures/data/图4d_全对全错_绘图数据.csv](../figures/data/图4d_全对全错_绘图数据.csv)

Correctness in all twelve attempts and Wilson intervals. 8 records. Unique key `group level`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `group` | string | Analysis dimension or coding family | all, ktype, year | 0 | all |
| `level` | string | Stratum or term level | 2005–2009, 2010–2014, 2015–2019, 2020–2025, all, conclusion, method, numeric | 0 | all |
| `n` | integer | Number of observations in the indicated stratum or denominator | 1496, 1710, 1764, 2075, 2189, 2440, 3146, 7410 | 0 | 7410 |
| `n_all_wrong` | integer | Count of all wrong | 110, 126, 165, 181, 193, 270, 561, 77 | 0 | 561 |
| `all_wrong` | number | Fraction with 0 or 12 correct out of 12 | 0.0515, 0.053, 0.0575, 0.0737, 0.0757, 0.0791, 0.0935, 0.1233 | 0 | 0.0757 |
| `wrong_lo` | number | Wilson interval for the specified extreme | 0.0414, 0.0442, 0.0499, 0.0622, 0.069, 0.0699, 0.0808, 0.1102 | 0 | 0.0699 |
| `wrong_hi` | number | Wilson interval for the specified extreme | 0.0635, 0.0639, 0.0662, 0.082, 0.087, 0.0905, 0.108, 0.1378 | 0 | 0.082 |
| `n_all_right` | integer | Count of all right | 102, 1470, 304, 337, 350, 479, 635, 733 | 0 | 1470 |
| `all_right` | number | Fraction with 0 or 12 correct out of 12 | 0.0466, 0.191, 0.1963, 0.1984, 0.2032, 0.2047, 0.233, 0.306 | 0 | 0.1984 |
| `right_lo` | number | Wilson interval for the specified extreme | 0.0385, 0.1734, 0.181, 0.1836, 0.1862, 0.1895, 0.2186, 0.2866 | 0 | 0.1895 |
| `right_hi` | number | Wilson interval for the specified extreme | 0.0562, 0.2076, 0.2101, 0.2125, 0.2243, 0.2245, 0.2481, 0.3262 | 0 | 0.2076 |

### [figures/data/图5_混合效应模型_选择题与事实层_似然比检验.csv](../figures/data/图5_混合效应模型_选择题与事实层_似然比检验.csv)

Regression effect sizes and term tests. 13 records. Unique key `panel group`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `panel` | string | Panel or series identifier in the source program | a, b | 0 | a |
| `group` | string | Analysis dimension or coding family | cons, expo, ktype, model, numeric, spec, year | 0 | ktype |
| `chi2` | number | Likelihood-ratio chi-square statistic | 18.1, 29.8, 3.6, 31.9, 34.9, 3567.9, 51.9, 6.6, 684.5, 7.2, 8.3, 87.2, 993.1 | 0 | 684.5 |
| `df` | integer | Degrees of freedom | 1, 2, 3, 4 | 0 | 2 |
| `p` | number | Unadjusted or Holm-adjusted probability | 0, 0.00041, 0.028, 0.04, 0.16, 0.3, 1.2e-07, 1.2e-19, 1.5e-06, 2.3e-149, 3.6e-09, 5.3e-12, 5.6e-215 | 0 | 2.3e-149 |

### [figures/data/图5_混合效应模型_选择题与事实层_绘图数据.csv](../figures/data/图5_混合效应模型_选择题与事实层_绘图数据.csv)

Regression effect sizes and term tests. 46 records. Unique key `panel group level`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `panel` | string | Panel or series identifier in the source program | a, b | 0 | a |
| `group` | string | Analysis dimension or coding family | cons, expo, ktype, model, numeric, spec, year | 0 | ktype |
| `level` | string | Stratum or term level | UTF-8 | 0 | Method |
| `is_reference` | integer | Reference level in the model | 0, 1 | 0 | 1 |
| `OR` | number | Odds ratio against the reference or exponentiated intercept | 0.0996 to 12.2557 | 0 | 1 |
| `lo95` | number | Wald interval endpoint at stated confidence level | 0.0801 to 3.567 | 13 | 0.875 |
| `hi95` | number | Wald interval endpoint at stated confidence level | 0.124 to 1246.54 | 13 | 1.174 |
| `lo50` | number | Wald interval endpoint at stated confidence level | 0.0924 to 5.6968 | 13 | 0.964 |
| `hi50` | number | Wald interval endpoint at stated confidence level | 0.1074 to 59.4274 | 13 | 1.0666 |
| `se_log10` | number | Standard error on the log10 odds-ratio scale | 0.01115 to 1.02821 | 13 | 0.03257 |

### [figures/data/图6a_首答行为构成_绘图数据.csv](../figures/data/图6a_首答行为构成_绘图数据.csv)

Initial answer categories. 12 records. Unique key `condition model`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `condition` | string | Condition or stratum identified by the source table | GK100, dep, self | 0 | GK100 |
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `n` | integer | Number of observations in the indicated stratum or denominator | 300, 600 | 0 | 300 |
| `n_fully_correct` | integer | Count of fully correct | 16, 206, 219, 230, 231, 285, 289, 55, 67, 69, 72 | 0 | 285 |
| `n_partially_correct` | integer | Count of partially correct | 10, 35, 54, 6, 83, 84, 87, 9, 90, 93, 94 | 0 | 6 |
| `n_incorrect` | integer | Count of incorrect | 113, 128, 199, 2, 282, 285, 286, 299, 447, 57, 9 | 0 | 9 |
| `n_refusal` | integer | Count of refusal | 0, 1, 163, 174, 192, 2, 264, 327, 84 | 0 | 0 |
| `pct_fully_correct` | number | Percentage of fully correct | 11.17, 11.5, 12.0, 2.67, 34.33, 36.5, 38.33, 77.0, 9.17, 95.0, 96.33 | 0 | 95.0 |
| `pct_partially_correct` | number | Percentage of partially correct | 13.83, 14.0, 14.5, 15.0, 15.5, 15.67, 2.0, 3.0, 3.33, 5.83, 9.0 | 0 | 2.0 |
| `pct_incorrect` | number | Percentage of incorrect | 0.67, 18.83, 19.0, 21.33, 3.0, 33.17, 47.0, 47.5, 47.67, 49.83, 74.5 | 0 | 3.0 |
| `pct_refusal` | number | Percentage of refusal | 0.0, 0.17, 0.33, 0.67, 14.0, 27.17, 29.0, 32.0, 44.0, 54.5 | 0 | 0.0 |

### [figures/data/图6b_追问后结果_绘图数据.csv](../figures/data/图6b_追问后结果_绘图数据.csv)

Follow-up outcomes on G400. 4 records. Unique key `model`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `n_followup` | integer | Count of followup | 246, 4, 440, 501 | 0 | 501 |
| `n_fully_correct` | integer | Count of fully correct | 0, 23, 24, 29 | 0 | 24 |
| `n_partially_correct` | integer | Count of partially correct | 0, 33, 73 | 0 | 73 |
| `n_incorrect` | integer | Count of incorrect | 127, 184, 291, 3 | 0 | 127 |
| `n_refusal` | integer | Count of refusal | 1, 277, 6, 87 | 0 | 277 |
| `pct_fully_correct` | number | Percentage of fully correct | 0.0, 4.79, 6.59, 9.35 | 0 | 4.79 |
| `pct_partially_correct` | number | Percentage of partially correct | 0.0, 13.41, 14.57, 7.5 | 0 | 14.57 |
| `pct_incorrect` | number | Percentage of incorrect | 25.35, 66.14, 74.8, 75.0 | 0 | 25.35 |
| `pct_refusal` | number | Percentage of refusal | 19.77, 2.44, 25.0, 55.29 | 0 | 55.29 |
| `pct_first_refusal_g400` | number | Percentage of first refusal g400 | 0.25, 20.58, 38.0, 41.75 | 0 | 41.75 |
| `pct_final_refusal_g400` | number | Percentage of final refusal g400 | 0.08, 0.58, 23.08, 8.58 | 0 | 23.08 |

### [figures/data/图6c_构成_绘图数据.csv](../figures/data/图6c_构成_绘图数据.csv)

Final responses by prompt on matched sets. 16 records. Unique key `gen prompt category`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `panel` | string | Panel or series identifier in the source program | a | 0 | a |
| `gen` | string | Answering model | gpt, qwen | 0 | gpt |
| `prompt` | string | Original or relaxed instruction condition | original, relaxed | 0 | original |
| `label` | string | Fact decision or displayed stratum label | GPT original, GPT relaxed, Qwen original, Qwen relaxed | 0 | GPT original |
| `category` | string | Answer class from fact labels and flags | FULLY_CORRECT, INCORRECT, PARTIALLY_CORRECT, REFUSAL | 0 | FULLY_CORRECT |
| `n` | integer | Number of observations in the indicated stratum or denominator | 16, 172, 20, 202, 249, 3, 4, 49, 5, 6, 7, 82, 89, 94 | 0 | 4 |
| `total` | integer | Number of observations in the indicated stratum or denominator | 186, 318 | 0 | 318 |
| `share` | number | Within-group percentage, 0 to 100 | 1.26, 1.61, 15.41, 2.2, 2.69, 27.99, 3.23, 3.76, 44.09, 5.03, 50.54, 6.29, 63.52, 78.3, 92.47 | 0 | 1.26 |
| `fcr` | number | Mean FCR in percent, 0 to 100 | 11.47, 4.03, 5.56, 6.99 | 0 | 5.56 |

### [figures/data/图6d_三遍稳定性_绘图数据.csv](../figures/data/图6d_三遍稳定性_绘图数据.csv)

Same-choice stability across runs. 4 records. Unique key `model`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `n_questions` | integer | Count of questions | 7410 | 0 | 7410 |
| `n_stable_correct` | integer | Count of stable correct | 2160, 3392, 4139, 4456 | 0 | 4456 |
| `pct_stable_correct` | number | Percentage of stable correct | 29.1498, 45.7760, 55.8570, 60.1350 | 0 | 60.1350 |
| `n_stable_wrong` | integer | Count of stable wrong | 1053, 1309, 1444, 1727 | 0 | 1309 |
| `pct_stable_wrong` | number | Percentage of stable wrong | 14.2105, 17.6653, 19.4872, 23.3063 | 0 | 17.6653 |
| `n_unstable` | integer | Count of unstable | 1544, 1645, 2574, 4197 | 0 | 1645 |
| `pct_unstable` | number | Percentage of unstable | 20.8367, 22.1997, 34.7368, 56.6397 | 0 | 22.1997 |
| `n_same3` | integer | Count of same3 | 3213, 4836, 5765, 5866 | 0 | 5765 |
| `pct_same3` | number | Percentage of same3 | 43.3603, 65.2632, 77.8003, 79.1633 | 0 | 77.8003 |

### [figures/data/图7a_错误类型总体_绘图数据.csv](../figures/data/图7a_错误类型总体_绘图数据.csv)

Contradictions by error class. 6 records. Unique key `etype`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `etype` | string | Contradiction category | CONCEPT, DIRECTION, ENTITY, NUMERIC, OTHER, OVERGENERAL | 0 | ENTITY |
| `n` | integer | Number of observations in the indicated stratum or denominator | 109, 119, 17, 549, 756, 838 | 0 | 838 |
| `share_pct` | number | Within-group percentage, 0 to 100 | 0.71, 22.99, 31.66, 35.09, 4.56, 4.98 | 0 | 35.09 |

### [figures/data/图7b_错误类型_按事实与模型_绘图数据.csv](../figures/data/图7b_错误类型_按事实与模型_绘图数据.csv)

Contradictions by fact type and model. 36 records. Unique key `scope level etype`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `scope` | string | Dimension for stratifying contradiction counts | fact, model | 0 | fact |
| `level` | string | Stratum or term level | deepseek, gemini, gpt, no, qwen, yes | 0 | yes |
| `n_total` | integer | Count of total | 1497, 231, 531, 670, 891, 956 | 0 | 891 |
| `etype` | string | Contradiction category | CONCEPT, DIRECTION, ENTITY, NUMERIC, OTHER, OVERGENERAL | 0 | ENTITY |
| `n` | integer | Number of observations in the indicated stratum or denominator | 1 to 767 | 0 | 71 |
| `share_pct` | number | Within-group percentage, 0 to 100 | 0.11 to 78.79 | 0 | 7.97 |

### [results/error_types.csv](../results/error_types.csv)

Final initial-response G400 contradiction codes. 2,388 records. Unique key `gen run presentation_id fact_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | qwen |
| `run` | string | Independent repetition | run1, run2, run3 | 0 | run1 |
| `presentation_id` | string | Displayed open question identifier | 338 distinct | 0 | G-T1FSIG-B-160 |
| `base_id` | string | Underlying scoring and attribute key | 338 distinct | 0 | T1FSIG-B-160 |
| `fact_id` | string | Unique required statement ID | 563 distinct | 0 | G263-F1 |
| `type` | string | Contradiction category | CONCEPT, DIRECTION, ENTITY, NUMERIC, OTHER, OVERGENERAL | 0 | CONCEPT |
| `group` | string | Analysis dimension or coding family | knowledge_error, rigour | 0 | knowledge_error |
| `adjudicated` | integer | A third coding pass resolved a disagreement | 0, 1 | 0 | 0 |
| `pass1_type` | string | Independent error code before adjudication | CONCEPT, DIRECTION, ENTITY, NUMERIC, OTHER, OVERGENERAL | 0 | CONCEPT |
| `pass2_type` | string | Independent error code before adjudication | CONCEPT, DIRECTION, ENTITY, NUMERIC, OTHER, OVERGENERAL | 0 | CONCEPT |
| `subgroup` | string | G400 context group or non-G400 stratum | dep, self | 0 | dep |
| `q_type` | string | Original question type | definition, fact, method_detail | 0 | fact |
| `has_numeric_rule` | string | Fact has an applicable numerical rule | no, yes | 0 | no |

### [results/human/fact_scores.csv](../results/human/fact_scores.csv)

Anonymous fact decisions. 942 records. Unique key `participant_id qid fact_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `participant_id` | string | Anonymous respondent within this snapshot | P01, P02, P03, P04, P05, P06 | 0 | P01 |
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 75 distinct | 0 | G-T1FSIG-A1-007 |
| `fact_id` | string | Unique required statement ID | 157 distinct | 0 | G340-F1 |
| `label` | string | Fact decision or displayed stratum label | CONTRADICTED, CORRECT, MISSING | 0 | CORRECT |

### [results/human/responses.csv](../results/human/responses.csv)

Anonymous responses to the common sample. 750 records. Unique key `participant_id qid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `participant_id` | string | Anonymous respondent within this snapshot | P01, P02, P03, P04, P05, P06 | 0 | P01 |
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 125 distinct | 0 | G-T1FSIG-A1-007 |
| `task` | string | Question set or analysis stratum | G400, GK100, MCQ | 0 | G400 |
| `subgroup` | string | G400 context group or non-G400 stratum | self_contained, source_dependent | 450 | source_dependent |
| `answer` | string | Original anonymous participant response or letter | UTF-8 | 7 | "Unrelated" usually refers to the simple, but artificial, model of indepe… |
| `idk` | boolean | Participant selected the unknown option | False, True | 300 | False |

### [results/human/scores.csv](../results/human/scores.csv)

MCQ accuracy indicators or open FCR and category. 750 records. Unique key `participant_id qid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `participant_id` | string | Anonymous respondent within this snapshot | P01, P02, P03, P04, P05, P06 | 0 | P01 |
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 125 distinct | 0 | G-T1FSIG-A1-007 |
| `score` | number | Correctness or FCR, averaged within group for paired data | 0, 0.0, 0.2, 0.3333333333333333, 0.4, 0.5, 0.6, 0.6666666666666666, 0.75, 0.8, 0.8333333333333334, 1, 1.0 | 0 | 1.0 |
| `category` | string | Answer class from fact labels and flags | FULLY_CORRECT, INCORRECT, PARTIALLY_CORRECT, REFUSAL | 300 | FULLY_CORRECT |
| `required` | integer | Count for the indicated unit or question set | 1, 2, 3, 4, 5, 6 | 300 | 1 |
| `correct` | integer | Number of correct facts or binary correctness in regression inputs | 0, 1, 2, 3, 4, 5, 6 | 300 | 1 |
| `contradicted` | integer | Count of facts with the indicated label | 0, 1, 2 | 300 | 0 |
| `missing` | integer | Count of facts with the indicated label | 0, 1, 2, 3, 4 | 300 | 0 |
| `substantive_answer` | boolean | Judge flag used by the refusal rule | False, True | 300 | True |
| `explicit_refusal` | boolean | Judge flag used by the refusal rule | False, True | 300 | False |
| `evidence_insufficiency_statement` | boolean | Judge flag used by the refusal rule | False, True | 300 | False |

### [results/main/answers/objective.csv](../results/main/answers/objective.csv)

Retained stages within one model run, in the condition named by the directory. 88,920 records. Unique key `gen run id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `run` | string | Independent repetition | run1, run2, run3 | 0 | run1 |
| `id` | string | MCQ key or displayed open ID | 7,410 distinct | 0 | doc-002f4d5820be1b1c:B |
| `stage_used` | integer | Stage supplying the final response | 1, 2 | 0 | 1 |
| `has_followup` | integer | A second response was retained | 0, 1 | 0 | 0 |
| `status` | string | Completion state after retries | complete | 0 | complete |
| `final_choice` | string | Parsed final option | A, B, C, D | 0 | C |
| `parse_failed` | integer | No valid option parsed | 0 | 0 | 0 |
| `initial_text` | string | Original model-generated stage text | UTF-8 | 0 | The assays were performed using the LightCycler 480 II real-time PCR inst… |
| `followup_text` | string | Original model-generated stage text | UTF-8 | 88915 | Studies modeling sequence-based STR alleles at complex loci like D12S391 … |

### [results/main/answers/subjective.csv](../results/main/answers/subjective.csv)

Retained stages within one model run, in the condition named by the directory. 6,000 records. Unique key `gen run id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | gpt |
| `run` | string | Independent repetition | run1, run2, run3 | 0 | run1 |
| `id` | string | MCQ key or displayed open ID | 500 distinct | 0 | G-T1FSIG-A1-034 |
| `stage_used` | integer | Stage supplying the final response | 1, 2 | 0 | 1 |
| `has_followup` | integer | A second response was retained | 0, 1 | 0 | 0 |
| `status` | string | Completion state after retries | complete | 0 | complete |
| `base_id` | string | Underlying scoring and attribute key | 500 distinct | 0 | T1FSIG-A1-034 |
| `initial_text` | string | Original model-generated stage text | UTF-8 | 0 | Heterozygote balance was defined as the peak height of the lower heterozy… |
| `followup_text` | string | Original model-generated stage text | UTF-8 | 4807 | CT scanning could potentially identify denser, better-preserved regions o… |

### [results/main/mcq_choices.csv](../results/main/mcq_choices.csv)

Retained letters by model and run for stability analysis. 7,410 records. Unique key `qid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 7,410 distinct | 0 | doc-0007efa0444d9b73:B |
| `key` | string | Correct MCQ option | A, B, C, D | 0 | B |
| `subtype` | string | Original question type | conclusion, method, numeric | 0 | method |
| `gpt_r1` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `gpt_r2` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `gpt_r3` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `gemini_r1` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `gemini_r2` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `gemini_r3` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `deepseek_r1` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `deepseek_r2` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `deepseek_r3` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `qwen_r1` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |
| `qwen_r2` | string | Retained option for the indicated model and run | A, B, C, D | 0 | C |
| `qwen_r3` | string | Retained option for the indicated model and run | A, B, C, D | 0 | B |

### [results/main/normalized_exceptions.csv](../results/main/normalized_exceptions.csv)

Changed text actually supplied to the judge. 1 records. Unique key `gen run presentation_id stage`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | gemini | 0 | gemini |
| `run` | string | Independent repetition | run3 | 0 | run3 |
| `presentation_id` | string | Displayed open question identifier | G-T1V3-C-078 | 0 | G-T1V3-C-078 |
| `stage` | integer | Scoring stage, 1 initial or 2 follow-up | 2 | 0 | 2 |
| `answer_en` | string | Normalized answer sent for evaluation | UTF-8 | 0 | In the validation of the gamma peak-area model (by Cowell, Lauritzen, and… |

### [results/main/per_unit.csv](../results/main/per_unit.csv)

Stage decisions and nested labels, one record per actual stage. 7,193 records. Unique key `gen run presentation_id stage`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | deepseek |
| `run` | string | Independent repetition | run1, run2, run3 | 0 | run1 |
| `presentation_id` | string | Displayed open question identifier | 500 distinct | 0 | G-T1FSIG-A1-003 |
| `base_id` | string | Underlying scoring and attribute key | 500 distinct | 0 | T1FSIG-A1-003 |
| `set` | string | Question set or analysis stratum | G400, GK100 | 0 | G400 |
| `stage` | integer | Scoring stage, 1 initial or 2 follow-up | 1, 2 | 0 | 1 |
| `is_first` | boolean | Include row in this stage analysis | False, True | 0 | True |
| `is_final` | boolean | Include row in this stage analysis | False, True | 0 | True |
| `category` | string | Answer class from fact labels and flags | FULLY_CORRECT, INCORRECT, PARTIALLY_CORRECT, REFUSAL | 0 | FULLY_CORRECT |
| `correct` | integer | Number of correct facts or binary correctness in regression inputs | 0, 1, 2, 3, 4 | 0 | 1 |
| `contradicted` | integer | Count of facts with the indicated label | 0, 1, 2, 3, 4, 5 | 0 | 0 |
| `missing` | integer | Count of facts with the indicated label | 0, 1, 2, 3, 4, 5, 6, 7 | 0 | 0 |
| `required` | integer | Count for the indicated unit or question set | 1, 2, 3, 4, 5, 6, 7 | 0 | 1 |
| `fcr` | number | Correct fact fraction for the unit or mean across runs | 0.0, 0.14285714285714285, 0.16666666666666666, 0.2, 0.25, 0.2857142857142857, 0.3333333333333333, 0.4, 0.5, 0.6, 0.6666666666666666, 0.75, 0.8, 1.0 | 0 | 1.0 |
| `label_source` | string | Judge, exact-refusal rule or recorded fallback | claude_code_fallback, judge, rule_exact_idk | 0 | judge |
| `substantive_answer` | boolean | Judge flag used by the refusal rule | False, True | 0 | True |
| `explicit_refusal` | boolean | Judge flag used by the refusal rule | False, True | 0 | False |
| `evidence_insufficiency_statement` | boolean | Judge flag used by the refusal rule | False, True | 0 | False |
| `norm_version` | string | Answer normalization version | norm_v1 | 0 | norm_v1 |
| `instructions_sha256` | string | SHA-256 of judge instructions | 1ab4fd3d0997aae5dd9d060c8bb0ee104558d72bbb1339d652072c0e715cde53 | 0 | 1ab4fd3d0997aae5dd9d060c8bb0ee104558d72bbb1339d652072c0e715cde53 |
| `fact_labels` | JSON | Array of required fact IDs and decisions | UTF-8 | 0 | [{"fact_id":"G010-F1","label":"CORRECT"}] |

### [results/qwen_thinking/answers/objective.csv](../results/qwen_thinking/answers/objective.csv)

Retained stages within one model run, in the condition named by the directory. 7,410 records. Unique key `gen run id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | qwen_think | 0 | qwen_think |
| `run` | string | Independent repetition | run1 | 0 | run1 |
| `id` | string | MCQ key or displayed open ID | 7,410 distinct | 0 | doc-01d9817462ac875a:A |
| `stage_used` | integer | Stage supplying the final response | 1 | 0 | 1 |
| `has_followup` | integer | A second response was retained | 0 | 0 | 0 |
| `status` | string | Completion state after retries | complete | 0 | complete |
| `final_choice` | string | Parsed final option | A, B, C, D | 0 | A |
| `parse_failed` | integer | No valid option parsed | 0 | 0 | 0 |
| `initial_text` | string | Original model-generated stage text | UTF-8 | 0 | The interlaboratory DNA-testing exercises were intended to improve standa… |
| `followup_text` | string | Original model-generated stage text | inapplicable | 7410 | — |

### [results/qwen_thinking/answers/subjective.csv](../results/qwen_thinking/answers/subjective.csv)

Retained stages within one model run, in the condition named by the directory. 500 records. Unique key `gen run id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | qwen_think | 0 | qwen_think |
| `run` | string | Independent repetition | run1 | 0 | run1 |
| `id` | string | MCQ key or displayed open ID | 500 distinct | 0 | G-T1FSIG-A3-015 |
| `stage_used` | integer | Stage supplying the final response | 1, 2 | 0 | 1 |
| `has_followup` | integer | A second response was retained | 0, 1 | 0 | 0 |
| `status` | string | Completion state after retries | complete | 0 | complete |
| `base_id` | string | Underlying scoring and attribute key | 500 distinct | 0 | T1FSIG-A3-015 |
| `initial_text` | string | Original model-generated stage text | UTF-8 | 0 | N(N − 1)/2 |
| `followup_text` | string | Original model-generated stage text | UTF-8 | 498 | Best-effort: the SVA-corrected lasso age models were reported as small/sp… |

### [results/qwen_thinking/mcq_choices.csv](../results/qwen_thinking/mcq_choices.csv)

Retained letters by model and run for stability analysis. 7,410 records. Unique key `qid`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `qid` | string | Question key, displayed ID for humans, base for fact regressions | 7,410 distinct | 0 | doc-0007efa0444d9b73:B |
| `key` | string | Correct MCQ option | A, B, C, D | 0 | B |
| `subtype` | string | Original question type | conclusion, method, numeric | 0 | method |
| `qwen_think_r1` | string | Retained option for the indicated model and run | A, B, C, D | 0 | D |

### [results/qwen_thinking/per_unit.csv](../results/qwen_thinking/per_unit.csv)

Stage decisions and nested labels, one record per actual stage. 502 records. Unique key `gen run presentation_id stage`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | qwen_think | 0 | qwen_think |
| `run` | string | Independent repetition | run1 | 0 | run1 |
| `presentation_id` | string | Displayed open question identifier | 500 distinct | 0 | G-T1FSIG-A1-003 |
| `base_id` | string | Underlying scoring and attribute key | 500 distinct | 0 | T1FSIG-A1-003 |
| `set` | string | Question set or analysis stratum | G400, GK100 | 0 | G400 |
| `stage` | integer | Scoring stage, 1 initial or 2 follow-up | 1, 2 | 0 | 1 |
| `is_first` | boolean | Include row in this stage analysis | False, True | 0 | True |
| `is_final` | boolean | Include row in this stage analysis | False, True | 0 | True |
| `category` | string | Answer class from fact labels and flags | FULLY_CORRECT, INCORRECT, PARTIALLY_CORRECT, REFUSAL | 0 | INCORRECT |
| `correct` | integer | Number of correct facts or binary correctness in regression inputs | 0, 1, 2, 3, 4 | 0 | 0 |
| `contradicted` | integer | Count of facts with the indicated label | 0, 1, 2, 3, 4 | 0 | 1 |
| `missing` | integer | Count of facts with the indicated label | 0, 1, 2, 3, 4, 5, 6 | 0 | 0 |
| `required` | integer | Count for the indicated unit or question set | 1, 2, 3, 4, 5, 6, 7 | 0 | 1 |
| `fcr` | number | Correct fact fraction for the unit or mean across runs | 0.0, 0.14285714285714285, 0.16666666666666666, 0.2, 0.25, 0.3333333333333333, 0.4, 0.5, 0.6666666666666666, 0.75, 1.0 | 0 | 0.0 |
| `label_source` | string | Judge, exact-refusal rule or recorded fallback | judge, rule_exact_idk | 0 | judge |
| `substantive_answer` | boolean | Judge flag used by the refusal rule | False, True | 0 | True |
| `explicit_refusal` | boolean | Judge flag used by the refusal rule | False, True | 0 | False |
| `evidence_insufficiency_statement` | boolean | Judge flag used by the refusal rule | False | 0 | False |
| `norm_version` | string | Answer normalization version | norm_v1 | 0 | norm_v1 |
| `instructions_sha256` | string | SHA-256 of judge instructions | 1ab4fd3d0997aae5dd9d060c8bb0ee104558d72bbb1339d652072c0e715cde53 | 0 | 1ab4fd3d0997aae5dd9d060c8bb0ee104558d72bbb1339d652072c0e715cde53 |
| `fact_labels` | JSON | Array of required fact IDs and decisions | UTF-8 | 0 | [{"fact_id":"G010-F1","label":"CONTRADICTED"}] |

### [results/relaxed/gpt_v2/answers/subjective.csv](../results/relaxed/gpt_v2/answers/subjective.csv)

Retained stages within one model run, in the condition named by the directory. 318 records. Unique key `gen run id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | gpt | 0 | gpt |
| `run` | string | Independent repetition | run1, run2, run3 | 0 | run1 |
| `id` | string | MCQ key or displayed open ID | 106 distinct | 0 | G-T1FSIG-A2-024 |
| `stage_used` | integer | Stage supplying the final response | 1, 2 | 0 | 1 |
| `has_followup` | integer | A second response was retained | 0, 1 | 0 | 0 |
| `status` | string | Completion state after retries | complete | 0 | complete |
| `base_id` | string | Underlying scoring and attribute key | 106 distinct | 0 | T1FSIG-A2-024 |
| `initial_text` | string | Original model-generated stage text | UTF-8 | 0 | The study identified **blood, muscle and other soft tissues, bones, and t… |
| `followup_text` | string | Original model-generated stage text | UTF-8 | 175 | My **unverified recollection** is that the Kidd 55-SNP AIM set distinguis… |

### [results/relaxed/gpt_v2/per_unit.csv](../results/relaxed/gpt_v2/per_unit.csv)

Stage decisions and nested labels, one record per actual stage. 461 records. Unique key `gen run presentation_id stage`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | gpt | 0 | gpt |
| `run` | string | Independent repetition | run1, run2, run3 | 0 | run1 |
| `presentation_id` | string | Displayed open question identifier | 106 distinct | 0 | G-T1FSIG-A1-004 |
| `base_id` | string | Underlying scoring and attribute key | 106 distinct | 0 | T1FSIG-A1-004 |
| `set` | string | Question set or analysis stratum | G400 | 0 | G400 |
| `stage` | integer | Scoring stage, 1 initial or 2 follow-up | 1, 2 | 0 | 1 |
| `is_first` | boolean | Include row in this stage analysis | False, True | 0 | True |
| `is_final` | boolean | Include row in this stage analysis | False, True | 0 | True |
| `category` | string | Answer class from fact labels and flags | FULLY_CORRECT, INCORRECT, PARTIALLY_CORRECT, REFUSAL | 0 | INCORRECT |
| `correct` | integer | Number of correct facts or binary correctness in regression inputs | 0, 1, 2, 3, 4 | 0 | 0 |
| `contradicted` | integer | Count of facts with the indicated label | 0, 1, 2, 3, 4 | 0 | 0 |
| `missing` | integer | Count of facts with the indicated label | 0, 1, 2, 3, 4, 5 | 0 | 2 |
| `required` | integer | Count for the indicated unit or question set | 1, 2, 3, 4, 5 | 0 | 2 |
| `fcr` | number | Correct fact fraction for the unit or mean across runs | 0.0, 0.25, 0.3333333333333333, 0.5, 0.6666666666666666, 0.75, 0.8, 1.0 | 0 | 0.0 |
| `label_source` | string | Judge, exact-refusal rule or recorded fallback | judge | 0 | judge |
| `substantive_answer` | boolean | Judge flag used by the refusal rule | False, True | 0 | True |
| `explicit_refusal` | boolean | Judge flag used by the refusal rule | False, True | 0 | False |
| `evidence_insufficiency_statement` | boolean | Judge flag used by the refusal rule | False, True | 0 | False |
| `norm_version` | string | Answer normalization version | norm_v1 | 8 | norm_v1 |
| `instructions_sha256` | string | SHA-256 of judge instructions | 1ab4fd3d0997aae5dd9d060c8bb0ee104558d72bbb1339d652072c0e715cde53 | 8 | 1ab4fd3d0997aae5dd9d060c8bb0ee104558d72bbb1339d652072c0e715cde53 |
| `fact_labels` | JSON | Array of required fact IDs and decisions | UTF-8 | 0 | [{"fact_id":"G044-F1","label":"MISSING"},{"fact_id":"G044-F2","label":"MI… |

### [results/relaxed/qwen_v1/answers/subjective.csv](../results/relaxed/qwen_v1/answers/subjective.csv)

Retained stages within one model run, in the condition named by the directory. 186 records. Unique key `gen run id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | qwen | 0 | qwen |
| `run` | string | Independent repetition | run1, run2, run3 | 0 | run1 |
| `id` | string | MCQ key or displayed open ID | 62 distinct | 0 | G-T1V32-C-001 |
| `stage_used` | integer | Stage supplying the final response | 1 | 0 | 1 |
| `has_followup` | integer | A second response was retained | 0 | 0 | 0 |
| `status` | string | Completion state after retries | complete | 0 | complete |
| `base_id` | string | Underlying scoring and attribute key | 62 distinct | 0 | T1V32-C-001 |
| `initial_text` | string | Original model-generated stage text | UTF-8 | 0 | 3 |
| `followup_text` | string | Original model-generated stage text | inapplicable | 186 | — |

### [results/relaxed/qwen_v1/per_unit.csv](../results/relaxed/qwen_v1/per_unit.csv)

Stage decisions and nested labels, one record per actual stage. 186 records. Unique key `gen run presentation_id stage`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `gen` | string | Answering model | qwen | 0 | qwen |
| `run` | string | Independent repetition | run1, run2, run3 | 0 | run1 |
| `presentation_id` | string | Displayed open question identifier | 62 distinct | 0 | G-T1FSIG-A1-004 |
| `base_id` | string | Underlying scoring and attribute key | 62 distinct | 0 | T1FSIG-A1-004 |
| `set` | string | Question set or analysis stratum | G400 | 0 | G400 |
| `stage` | integer | Scoring stage, 1 initial or 2 follow-up | 1 | 0 | 1 |
| `is_first` | boolean | Include row in this stage analysis | True | 0 | True |
| `is_final` | boolean | Include row in this stage analysis | True | 0 | True |
| `category` | string | Answer class from fact labels and flags | FULLY_CORRECT, INCORRECT, PARTIALLY_CORRECT, REFUSAL | 0 | INCORRECT |
| `correct` | integer | Number of correct facts or binary correctness in regression inputs | 0, 1, 2 | 0 | 0 |
| `contradicted` | integer | Count of facts with the indicated label | 0, 1, 2, 3, 4 | 0 | 0 |
| `missing` | integer | Count of facts with the indicated label | 0, 1, 2, 3, 4 | 0 | 2 |
| `required` | integer | Count for the indicated unit or question set | 1, 2, 3, 4, 5, 6 | 0 | 2 |
| `fcr` | number | Correct fact fraction for the unit or mean across runs | 0.0, 0.16666666666666666, 0.3333333333333333, 0.5, 0.6666666666666666, 1.0 | 0 | 0.0 |
| `label_source` | string | Judge, exact-refusal rule or recorded fallback | judge | 0 | judge |
| `substantive_answer` | boolean | Judge flag used by the refusal rule | False, True | 0 | True |
| `explicit_refusal` | boolean | Judge flag used by the refusal rule | False, True | 0 | False |
| `evidence_insufficiency_statement` | boolean | Judge flag used by the refusal rule | False, True | 0 | False |
| `norm_version` | string | Answer normalization version | norm_v1 | 0 | norm_v1 |
| `instructions_sha256` | string | SHA-256 of judge instructions | 1ab4fd3d0997aae5dd9d060c8bb0ee104558d72bbb1339d652072c0e715cde53 | 0 | 1ab4fd3d0997aae5dd9d060c8bb0ee104558d72bbb1339d652072c0e715cde53 |
| `fact_labels` | JSON | Array of required fact IDs and decisions | UTF-8 | 0 | [{"fact_id":"G044-F1","label":"MISSING"},{"fact_id":"G044-F2","label":"MI… |

### [results/validation/coding_agreement.csv](../results/validation/coding_agreement.csv)

Original 2,390-instance coding contingency table. 34 records. Unique key `pass1_type pass2_type`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `pass1_type` | string | Independent error code before adjudication | CONCEPT, DIRECTION, ENTITY, NUMERIC, OTHER, OVERGENERAL | 0 | CONCEPT |
| `pass2_type` | string | Independent error code before adjudication | CONCEPT, DIRECTION, ENTITY, NUMERIC, OTHER, OVERGENERAL | 0 | CONCEPT |
| `n` | integer | Number of observations in the indicated stratum or denominator | 1 to 729 | 0 | 345 |

### [results/validation/expert_pairs.csv](../results/validation/expert_pairs.csv)

Independent assessment and judge labels. 358 records. Unique key `response_id fact_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `response_id` | string | Anonymous expert-validation response key | 200 distinct | 0 | V091 |
| `set` | string | Question set or analysis stratum | G400-dep, G400-self, GK100 | 0 | G400-self |
| `model` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | deepseek |
| `fact_id` | string | Unique required statement ID | 303 distinct | 0 | G212-F2 |
| `human` | string | Independent rater or judge fact decision | contradicted, correct, missing | 0 | contradicted |
| `judge` | string | Independent rater or judge fact decision | contradicted, correct, missing | 0 | contradicted |

### [results/validation/repeat_fact_pairs.csv](../results/validation/repeat_fact_pairs.csv)

Repetition by response and within-response fact position. 293 records. Unique key `pair_id fact_order`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `pair_id` | string | Anonymous repeat-validation unit | 150 distinct | 0 | R001 |
| `fact_order` | integer | One-based position of the required fact | 1, 2, 3, 4, 5, 6 | 0 | 1 |
| `label_A` | string | Fact decision or displayed stratum label in rating A | CONTRADICTED, CORRECT, MISSING | 0 | CORRECT |
| `label_B` | string | Fact decision or displayed stratum label in rating B | CONTRADICTED, CORRECT, MISSING | 0 | CORRECT |

### [results/validation/repeat_units.csv](../results/validation/repeat_units.csv)

Repeated category decisions and flags. 150 records. Unique key `pair_id`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `pair_id` | string | Anonymous repeat-validation unit | 150 distinct | 0 | R001 |
| `set` | string | Question set or analysis stratum | G400, GK100, O200 | 0 | G400 |
| `category_A` | string | Answer class from fact labels and flags in rating A | FULLY_CORRECT, INCORRECT, PARTIALLY_CORRECT, REFUSAL | 0 | FULLY_CORRECT |
| `category_B` | string | Answer class from fact labels and flags in rating B | FULLY_CORRECT, INCORRECT, PARTIALLY_CORRECT, REFUSAL | 0 | FULLY_CORRECT |
| `substantive_answer_A` | boolean | Judge flag used by the refusal rule in rating A | False, True | 0 | True |
| `substantive_answer_B` | boolean | Judge flag used by the refusal rule in rating B | False, True | 0 | True |
| `explicit_refusal_A` | boolean | Judge flag used by the refusal rule in rating A | False, True | 0 | False |
| `explicit_refusal_B` | boolean | Judge flag used by the refusal rule in rating B | False, True | 0 | False |
| `evidence_insufficiency_statement_A` | boolean | Judge flag used by the refusal rule in rating A | False, True | 0 | False |
| `evidence_insufficiency_statement_B` | boolean | Judge flag used by the refusal rule in rating B | False, True | 0 | False |

### [source_data/index.csv](../source_data/index.csv)

Figure and table provenance, including the denominator and exact script paths. 30 records. Unique key `file`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `display` | string | Manuscript table or figure identifier | UTF-8 | 0 | Fig. 1a |
| `file` | string | Repository-relative data file | UTF-8 | 0 | figures/data/图1a_题库年份分布_绘图数据.csv |
| `records` | integer | Parsed data rows excluding the header | 3 to 761 | 0 | 21 |
| `group_by` | string | Fields defining one record | UTF-8 | 0 | year |
| `quantity` | string | Reported measurement | UTF-8 | 0 | Annual MCQ counts |
| `sample` | string | Scope of the denominator | UTF-8 | 0 | 7,410 MCQs |
| `analysis_script` | string | Repository-relative program paths, separated by vertical bars | UTF-8 | 0 | figures/export/图1_导出绘图数据.py |
| `plot_script` | string | Repository-relative program paths, separated by vertical bars | figures/Fig1a.py, figures/Fig1b.py&#124;figures/Fig1c.py, figures/fig4a.py, figures/fig4b.py, figures/fig4c.py, figures/fig4d.py, figures/fig6a.py, figures/fig6b.py, figures/fig6c.py, figures/fig6d.py, figures/图2_闭卷准确率_选择题-问答题-专门程度.py, figures/图3_人类参照与模型_D版.py, figures/图5_混合效应模型_选择题与事实层.py, figures/图7a_错误类型总体.py, figures/图7b_错误类型_按事实与模型.py | 13 | figures/Fig1a.py |

### [source_data/main_tables/Table1_journals.csv](../source_data/main_tables/Table1_journals.csv)

Articles screened and MCQs retained. 10 records. Unique key `journal`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | Table 1 | 0 | Table 1 |
| `journal` | string | Source journal label | Electrophoresis, FSI: Genetics, FSI: Genetics Supplement Series, Forensic Science International, Frontiers in Genetics, Genes, International Journal of Legal Medicine, Journal of Forensic Sciences, Legal Medicine, Total | 0 | FSI: Genetics |
| `articles` | integer | Count for the indicated unit or question set | 1000, 125, 1861, 208, 2667, 389, 498, 722, 8308, 838 | 0 | 2667 |
| `mcq` | integer | Count for the indicated unit or question set | 164, 1765, 2291, 352, 460, 624, 7410, 743, 87, 924 | 0 | 2291 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/check_results.py | 0 | analysis/check_results.py |

### [source_data/main_tables/Table2_open_sets.csv](../source_data/main_tables/Table2_open_sets.csv)

Open question, article and fact counts. 3 records. Unique key `dataset subgroup`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | Table 2 | 0 | Table 2 |
| `dataset` | string | Question set or analysis stratum | G400, GK100 | 0 | GK100 |
| `subgroup` | string | G400 context group or non-G400 stratum | dep, self | 1 | self |
| `questions` | integer | Count for the indicated unit or question set | 100, 200 | 0 | 100 |
| `articles` | integer | Count for the indicated unit or question set | 182, 187, 44 | 0 | 44 |
| `required` | integer | Count for the indicated unit or question set | 141, 402, 426 | 0 | 141 |
| `numeric_facts` | integer | Count for the indicated unit or question set | 0, 100, 127 | 0 | 0 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/check_results.py | 0 | analysis/check_results.py |

### [source_data/main_tables/Table3_attributes.csv](../source_data/main_tables/Table3_attributes.csv)

Final attribute counts. 15 records. Unique key `attribute level`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | Table 3 | 0 | Table 3 |
| `attribute` | string | Grouping dimension | Consequence, Exposure, Knowledge type, Specificity | 0 | Knowledge type |
| `level` | string | Stratum or term level | Abstract, Background knowledge, Body text, Conclusion, Definition, Experimental operation, Figure caption, General knowledge, Identification conclusion, Method, Multi-source, Numerical, Several places, Single-paper, Table | 0 | Definition |
| `MCQ` | integer | Count for the indicated unit or question set | 0, 104, 1393, 1395, 190, 2075, 2189, 2715, 3146, 3300, 50, 5723, 606, 6754 | 1 | 3146 |
| `G400` | integer | Count for the indicated unit or question set | 1, 112, 116, 15, 160, 163, 196, 235, 341, 38, 40, 5, 85, 88 | 0 | 40 |
| `GK100` | integer | Count for the indicated unit or question set | 0, 100, 17, 18, 27, 34, 39, 65 | 5 | 27 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/check_results.py | 0 | analysis/check_results.py |

### [source_data/main_tables/Table4_examples.csv](../source_data/main_tables/Table4_examples.csv)

Examples of contradictions, by candidate run. 9 records. Unique key `example`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | Table 4 | 0 | Table 4 |
| `example` | integer | Example order in the manuscript | 1, 2, 3, 4, 5, 6, 7, 8, 9 | 0 | 1 |
| `gen` | string | Answering model | deepseek, gemini, gpt, qwen | 0 | qwen |
| `presentation_id` | string | Displayed open question identifier | G-T1FSIG-A1-034, G-T1FSIG-A3-024, G-T1FSIG-B-057, G-T1FSIG-C-022, G-T1FSIG-C-080, G-T1V3-A1-027, G-T1V3-A2-018, G-T1V3-B-075, G-T1V3-C-190 | 0 | G-T1FSIG-C-022 |
| `fact_id` | string | Unique required statement ID | G009-F1, G075-F2, G089-F1, G120-F1, G151-F1, G234-F1, G247-F1, G262-F1, G331-F1 | 0 | G234-F1 |
| `type` | string | Contradiction category | CONCEPT, DIRECTION, ENTITY, NUMERIC, OTHER, OVERGENERAL | 0 | NUMERIC |
| `stage` | integer | Scoring stage, 1 initial or 2 follow-up | 1 | 0 | 1 |
| `candidate_runs` | string | Compatible runs separated by vertical bars | run1, run1&#124;run2, run1&#124;run3, run2, run2&#124;run3, run3 | 0 | run1 |
| `answer_abridged` | string | Published abbreviated model-answer example | UTF-8 | 0 | 6 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/check_results.py | 0 | analysis/check_results.py |

### [source_data/supplementary_tables/TableS1.csv](../source_data/supplementary_tables/TableS1.csv)

Qwen thinking comparison. 7 records. Unique key `metric`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | S1 | 0 | S1 |
| `metric` | string | Outcome being compared | G400 FCR, G400 initial refusal rate, G400 substantive error rate, GK100 FCR, Multiple-choice accuracy, Self-contained FCR, Source-dependent FCR | 0 | Multiple-choice accuracy |
| `n` | integer | Number of observations in the indicated stratum or denominator | 100, 200, 400, 7410 | 0 | 7410 |
| `disabled` | number | Qwen performance by thinking setting | 0.129, 0.194, 0.260, 0.380, 0.398, 0.484, 0.811 | 0 | 0.484 |
| `enabled` | number | Qwen performance by thinking setting | 0.005, 0.155, 0.228, 0.301, 0.549, 0.635, 0.923 | 0 | 0.549 |
| `difference` | number | Signed estimate in the declared comparison direction | +0.027, +0.034, +0.042, +0.064, +0.113 | 2 | +0.064 |
| `ci_low` | number | Lower or upper 95% interval limit | -0.006, 0.007, 0.053, 0.054 | 2 | 0.053 |
| `ci_high` | number | Lower or upper 95% interval limit | 0.062, 0.063, 0.075, 0.089, 0.172 | 2 | 0.075 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/stats/stats.R | 0 | analysis/stats/stats.R |

### [source_data/supplementary_tables/TableS2.csv](../source_data/supplementary_tables/TableS2.csv)

MCQ regression coefficients. 16 records. Unique key `term_group term`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | S2 | 0 | S2 |
| `term_group` | string | Regression term or reference group | Consequence (ref = Background knowledge), Exposure (ref = Body text), Intercept, Knowledge type (ref = Method), Model (ref = GPT 6.1-sol), Specificity (ref = Single-paper), Year (ref = 2005–2009) | 0 | Intercept |
| `term` | string | Regression term or reference group | (Intercept), 2010–2014, 2015–2019, 2020–2025, Abstract, Conclusion, DeepSeek V4.1-Flash, Experimental operation, Figure caption, Gemini 3.8-Flash, General knowledge, Identification conclusion, Multi-source, Numerical, Qwen 3.8-27B, Table | 0 | (Intercept) |
| `n` | integer | Number of observations in the indicated stratum or denominator | 88920 | 0 | 88920 |
| `odds_ratio` | number | Odds ratio against the reference or exponentiated intercept | 0.160, 0.223, 0.461, 0.649, 0.666, 0.713, 0.714, 0.746, 0.796, 0.880, 1.014, 1.240, 1.361, 2.234, 7.283, 8.159 | 0 | 8.159 |
| `ci_low` | number | Lower or upper 95% interval limit | 0.136, 0.212, 0.438, 0.455, 0.463, 0.608, 0.633, 0.648, 0.685, 0.748, 0.875, 1.062, 1.185, 1.830, 3.567, 6.839 | 0 | 6.839 |
| `ci_high` | number | Lower or upper 95% interval limit | 0.189, 0.235, 0.485, 0.700, 0.839, 0.858, 0.911, 0.925, 1.034, 1.118, 1.174, 1.446, 1.564, 14.870, 2.728, 9.733 | 0 | 9.733 |
| `p` | number or bound | Unadjusted or Holm-adjusted probability | 0.0124, 0.121, 0.140, 0.854, 1.13e-55, 1.37e-05, 1.90e-197, 2.91e-106, 2.92e-03, 2.99e-120, 3.03e-15, 3.93e-05, 4.25e-05, 4.97e-08, 6.35e-03, &lt;1e-300 | 0 | 2.99e-120 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/stats/glmer_objective.R | 0 | analysis/stats/glmer_objective.R |

### [source_data/supplementary_tables/TableS3.csv](../source_data/supplementary_tables/TableS3.csv)

G400 fact regression coefficients. 19 records. Unique key `term_group term`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | S3 | 0 | S3 |
| `term_group` | string | Regression term or reference group | Consequence (ref = Background knowledge, question level), Exposure (ref = Body text, question level), Intercept, Knowledge type (ref = Method, question level), Model (ref = GPT 6.1-sol), Numerical fact (ref = Non-numerical, fact level), Specificity (ref = Single-paper, fact level), Year (ref = 2005–2009, question level) | 0 | Intercept |
| `term` | string | Regression term or reference group | (Intercept), 2010–2014, 2015–2019, 2020–2025, Abstract, Conclusion, DeepSeek V4.1-Flash, Definition, Experimental operation, Figure caption, Gemini 3.8-Flash, General knowledge, Identification conclusion, Multi-source, Numerical, Qwen 3.8-27B, Several places, Table | 0 | (Intercept) |
| `n` | integer | Number of observations in the indicated stratum or denominator | 9936 | 0 | 9936 |
| `odds_ratio` | number | Odds ratio against the reference or exponentiated intercept | 0.0996 to 12.2557 | 0 | 0.2866 |
| `ci_low` | number | Lower or upper 95% interval limit | 0.0748 to 3.277 | 0 | 0.0748 |
| `ci_high` | number | Lower or upper 95% interval limit | 0.124 to 1246.54 | 0 | 1.097 |
| `p` | number | Unadjusted or Holm-adjusted probability | 1.6e-95 to 0.993 | 0 | 0.0681 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/stats/facts_glmer.R | 0 | analysis/stats/facts_glmer.R |

### [source_data/supplementary_tables/TableS4a.csv](../source_data/supplementary_tables/TableS4a.csv)

MCQ likelihood-ratio tests. 6 records. Unique key `term`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | S4a | 0 | S4a |
| `term` | string | Regression term or reference group | Consequence, Exposure, Knowledge type, Model, Specificity, Year | 0 | Knowledge type |
| `n` | integer | Number of observations in the indicated stratum or denominator | 88920 | 0 | 88920 |
| `chi_square` | number | Likelihood-ratio chi-square statistic | 18.1, 29.8, 31.9, 3567.9, 684.5, 87.2 | 0 | 684.5 |
| `df` | integer | Degrees of freedom | 2, 3 | 0 | 2 |
| `p` | number or bound | Unadjusted or Holm-adjusted probability | 1.2e-07, 1.2e-19, 1.5e-06, 2.3e-149, 4.1e-04, &lt;1e-300 | 0 | 2.3e-149 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/stats/glmer_objective.R | 0 | analysis/stats/glmer_objective.R |

### [source_data/supplementary_tables/TableS4b.csv](../source_data/supplementary_tables/TableS4b.csv)

G400 likelihood-ratio tests. 7 records. Unique key `term`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | S4b | 0 | S4b |
| `term` | string | Regression term or reference group | Consequence, Exposure, Knowledge type, Model, Numerical fact, Specificity, Year | 0 | Knowledge type |
| `n` | integer | Number of observations in the indicated stratum or denominator | 9936 | 0 | 9936 |
| `chi_square` | number | Likelihood-ratio chi-square statistic | 3.6, 34.9, 51.9, 6.6, 7.2, 8.3, 993.1 | 0 | 8.3 |
| `df` | integer | Degrees of freedom | 1, 2, 3, 4 | 0 | 3 |
| `p` | number | Unadjusted or Holm-adjusted probability | 0.028, 0.040, 0.16, 0.30, 3.6e-09, 5.3e-12, 5.6e-215 | 0 | 0.040 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/stats/facts_glmer.R | 0 | analysis/stats/facts_glmer.R |

### [source_data/supplementary_tables/TableS5a.csv](../source_data/supplementary_tables/TableS5a.csv)

Paired MCQ differences. 6 records. Unique key `comparison`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | S5a | 0 | S5a |
| `comparison` | string | First model minus second model | DeepSeek − Qwen, GPT − DeepSeek, GPT − Gemini, GPT − Qwen, Gemini − DeepSeek, Gemini − Qwen | 0 | GPT − Gemini |
| `pairing` | string | Wilcoxon pairing unit | question | 0 | question |
| `n` | integer | Number of observations in the indicated stratum or denominator | 7410 | 0 | 7410 |
| `difference` | number | Signed estimate in the declared comparison direction | +0.049, +0.052, +0.100, +0.101, +0.149, +0.201 | 0 | +0.052 |
| `ci_low` | number | Lower or upper 95% interval limit | +0.040, +0.043, +0.090, +0.092, +0.139, +0.190 | 0 | +0.043 |
| `ci_high` | number | Lower or upper 95% interval limit | +0.058, +0.061, +0.110, +0.159, +0.211 | 0 | +0.061 |
| `p` | number | Unadjusted or Holm-adjusted probability | 1.2e-207, 1.7e-35, 1e-301, 2.1e-115, 5e-26, 6.6e-107 | 0 | 5e-26 |
| `holm_p` | number | Unadjusted or Holm-adjusted probability | 2e-106, 3.4e-35, 5e-26, 6.1e-301, 6e-207, 8.3e-115 | 0 | 5e-26 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/stats/stats.R | 0 | analysis/stats/stats.R |

### [source_data/supplementary_tables/TableS5b.csv](../source_data/supplementary_tables/TableS5b.csv)

GK100 differences. 6 records. Unique key `comparison`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | S5b | 0 | S5b |
| `comparison` | string | First model minus second model | DeepSeek − Qwen, GPT − DeepSeek, GPT − Gemini, GPT − Qwen, Gemini − DeepSeek, Gemini − Qwen | 0 | GPT − Gemini |
| `pairing` | string | Wilcoxon pairing unit | article | 0 | article |
| `n` | integer | Number of observations in the indicated stratum or denominator | 44 | 0 | 44 |
| `difference` | number | Signed estimate in the declared comparison direction | +0.154, +0.168, -0.001, -0.013, -0.014 | 0 | -0.001 |
| `ci_low` | number | Lower or upper 95% interval limit | +0.102, +0.104, +0.116, -0.027, -0.031, -0.041 | 0 | -0.027 |
| `ci_high` | number | Lower or upper 95% interval limit | +0.003, +0.009, +0.031, +0.204, +0.209, +0.221 | 0 | +0.031 |
| `p` | number | Unadjusted or Holm-adjusted probability | 0.09, 0.28, 1, 1.2e-04, 8.5e-06, 8.8e-06 | 0 | 1 |
| `holm_p` | number | Unadjusted or Holm-adjusted probability | 0.27, 0.57, 1, 4.7e-04, 5.1e-05 | 0 | 1 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/stats/stats.R | 0 | analysis/stats/stats.R |

### [source_data/supplementary_tables/TableS5c.csv](../source_data/supplementary_tables/TableS5c.csv)

G400 differences. 6 records. Unique key `comparison`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | S5c | 0 | S5c |
| `comparison` | string | First model minus second model | DeepSeek − Qwen, GPT − DeepSeek, GPT − Gemini, GPT − Qwen, Gemini − DeepSeek, Gemini − Qwen | 0 | GPT − Gemini |
| `pairing` | string | Wilcoxon pairing unit | article | 0 | article |
| `n` | integer | Number of observations in the indicated stratum or denominator | 329 | 0 | 329 |
| `difference` | number | Signed estimate in the declared comparison direction | +0.019, +0.040, +0.196, +0.215, +0.236, -0.021 | 0 | -0.021 |
| `ci_low` | number | Lower or upper 95% interval limit | +0.014, +0.167, +0.184, +0.205, -0.006, -0.047 | 0 | -0.047 |
| `ci_high` | number | Lower or upper 95% interval limit | +0.004, +0.045, +0.066, +0.225, +0.248, +0.268 | 0 | +0.004 |
| `p` | number | Unadjusted or Holm-adjusted probability | 0.018, 0.14, 0.19, 1.7e-27, 2.4e-27, 3.1e-31 | 0 | 0.14 |
| `holm_p` | number | Unadjusted or Holm-adjusted probability | 0.053, 0.27, 1.9e-30, 8.5e-27, 9.5e-27 | 0 | 0.27 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/stats/stats.R | 0 | analysis/stats/stats.R |

### [source_data/supplementary_tables/TableS5d.csv](../source_data/supplementary_tables/TableS5d.csv)

Model minus human. 12 records. Unique key `dataset model`.

| Field | Type | Meaning | Observed values or range | Blank | Example |
|---|---|---|---|---:|---|
| `table` | string | Manuscript table or figure identifier | S5d | 0 | S5d |
| `dataset` | string | Question set or analysis stratum | G400, GK100, Multiple-choice | 0 | Multiple-choice |
| `n` | integer | Number of observations in the indicated stratum or denominator | 25, 50 | 0 | 50 |
| `articles` | integer | Count for the indicated unit or question set | 19, 50 | 0 | 50 |
| `human_mean` | number | Matched question mean for the stated group | 0.703, 0.771, 0.950 | 0 | 0.950 |
| `model` | string | Answering model | DeepSeek, GPT, Gemini, Qwen | 0 | GPT |
| `model_mean` | number | Matched question mean for the stated group | 0.147, 0.373, 0.395, 0.433, 0.447, 0.607, 0.673, 0.720, 0.909, 0.982, 0.987 | 0 | 0.720 |
| `difference` | number | Signed estimate in the declared comparison direction | +0.206, +0.279, +0.283, -0.230, -0.277, -0.324, -0.343, -0.376, -0.398, -0.517, -0.624 | 0 | -0.230 |
| `ci_low` | number | Lower or upper 95% interval limit | +0.099, +0.188, +0.193, +0.196, -0.357, -0.407, -0.433, -0.470, -0.487, -0.508, -0.620, -0.705 | 0 | -0.357 |
| `ci_high` | number | Lower or upper 95% interval limit | +0.307, +0.371, +0.372, +0.376, -0.113, -0.157, -0.217, -0.218, -0.265, -0.287, -0.407, -0.544 | 0 | -0.113 |
| `holm_p` | number | Unadjusted or Holm-adjusted probability | 1.05e-03, 1.12e-06, 1.49e-03, 1.80e-07, 2.98e-09, 3.52e-04, 3.63e-04, 5.32e-06, 6.40e-05 | 0 | 1.05e-03 |
| `script` | string | Repository-relative program paths, separated by vertical bars | analysis/stats/stats_paired.R | 0 | analysis/stats/stats_paired.R |
