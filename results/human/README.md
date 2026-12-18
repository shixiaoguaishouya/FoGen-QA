# Anonymous human reference

Each of the six participants (P01–P06) completed the same 50 MCQs, 25 GK100 items and 50 G400 items. The G400 subset includes 25 items from each subgroup. Participant IDs are specific to this dataset. The files omit the identity map, educational background, timestamps and response times.

Join [responses](responses.csv) and [scores](scores.csv) on participant_id and qid. For open questions, [fact scores](fact_scores.csv) adds fact_id. There are 942 fact decisions. An explicit unknown choice is represented by an empty answer and idk=True. All recorded responses and scoring decisions are retained. The authors confirm consent to public sharing of these anonymized responses and scores. See the [data terms](../../DATA_LICENSE.md).

Use the [paired analysis](../../analysis/inputs/paired_long.csv) for the six-person mean on each question. Expert ratings of model answers form a [separate validation set](../validation/expert_pairs.csv).
