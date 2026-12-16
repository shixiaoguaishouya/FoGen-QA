# Source data

[index.csv](index.csv) is the machine-readable map. Each row names a manuscript display, the source table, its statistical unit, grouping fields, data-generating or checking script and plotting script when applicable. Multiple paths are pipe-delimited. The plot inputs are shared with figures/data to avoid duplication. See the [field dictionary](../docs/data_dictionary.md) for units and examples.

[Main tables](main_tables/) retain the manuscript counts and nine examples. Table 1 contains the original corpus counts. Only metadata for the selected benchmark are distributed. Table 2 subgroup article counts overlap. Table 3 leaves inapplicable cells empty. For Table 4, join presentation_id to the displayed question, fact_id to the fact rubric and gen plus candidate_runs to initial answers. Where several runs fit an abbreviated quotation, the record lists candidates without asserting a unique historical run.

[Supplementary tables](supplementary_tables/) preserve the manuscript values at their printed precision, with separate columns for interval limits and scientific notation for probabilities. Inequality signs denote bounds. S4 and S5 are split by analysis. The S5d differences use initial model answers and question-level pairing. The supplementary information contains no separately numbered supplementary figures.
