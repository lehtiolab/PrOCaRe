## Supporting data files

The following files contain the data used to reproduce the analyses and figures presented in the PrOCaRe manuscript. They are located in the `data/` directory.

| File | Description |
|---|---|
| `aggreg_data_V6.tsv` | Main PrOCaRe dataset containing patient, biomarker, treatment and clinical outcome information. |
| `FREEZE_v1_all_dois_ordered_by_year_info.tsv` | Publication metadata and information on literature selection and processing. |
| `title_tone_adjudicated.tsv` | LLM-assisted classification of publication titles according to the clinical findings emphasized. |
| `cancer_rarity_adjudicated.tsv` | LLM-assisted rarity classifications of cancer diagnoses. |
| `biomarker_rarity_adjudicated.tsv` | LLM-assisted prevalence classifications of molecular biomarkers within cancer diagnoses. |
| `regulatory_approval_adjudicated_audit.tsv` | LLM-assisted regulatory approval assessments of reported biomarker-guided treatments. |
| `PrOCaRe_alteration_timing_merge_lookup.tsv` | Reviewed classifications of the timing of additional molecular alterations relative to treatment (primary vs acquired resistance). |
| `AE_adjudicated_audit.tsv` | LLM-assisted classification of reported adverse events against regulatory safety information. |
| `PrOCaRe_individual_AEs_extracted.tsv` | Individual adverse events extracted from published cases. |
| `PrOCaRe_AE_canonical_mapping.tsv` | Harmonization of adverse-event descriptions into standardized terms. |
| `PrOCaRe_anticancer_combination_approval_FDA_or_EMA.tsv` | EMA/FDA approval status of anticancer drug combinations. |