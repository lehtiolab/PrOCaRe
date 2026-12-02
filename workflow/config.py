SEP = " AND "
CUP = 'Cancer of Unknown Primary'
MISSING_VALUES = ["", " ", "-", None]
REITERATIONS = 3  # number of times that GPT normalization iterates (after the initial run)
BATCH_SIZE = 150 # if you increase it more, the LLM starts to output a lot of missing

# -------------
ACCEPTED_METS = [
    'N/A',
    'Liver','Lung','Bone','Peritoneum','Non-regional lymph nodes','Brain','Other','None'
]
ACCEPTED_DRUG_CATS = [
    'N/A',
    'PARP inhibitors', 'MEK inhibitors', 'BRAF inhibitors',
    'PD-1/PD-L1 inhibitors', 'CTLA-4 inhibitors', 'EGFR inhibitors', 'ALK/ROS1/NTRK/RET/MET inhibitors',
    'HER2 (ERBB2) inhibitors', 'VEGF/VEGFR inhibitors & anti-angiogenic',
    'FGFR inhibitors', 'KIT/PDGFRA inhibitors', 'PI3K/AKT/mTOR pathway inhibitors',
    'CDK4/6 inhibitors', 'BTK inhibitors', 'BCL2 inhibitors', 'FLT3 inhibitors',
    'JAK inhibitors', 'IDH inhibitors', 'BCR-ABL inhibitors', 'Hedgehog/SMO inhibitors',
    'KRAS inhibitors', 'Proteasome inhibitors', 'HSP inhibitors', 'HDAC inhibitors',
    'DNMT inhibitors', 'EZH2 inhibitors', 'Topoisomerase inhibitors', 'Antimetabolites',
    'Alkylators/Platinums', 'Microtubule agents', 'Hormonal/endocrine therapies',
    'Monoclonal antibodies (other targets)', 'Antibody–drug conjugates', 'Radiopharmaceuticals', 'Other'
]
ACCEPTED_SIGNATURES = [
    'N/A',
    'Microsatellite instability', 'Tumor mutation burden', 'Mismatch repair deficiency',
    'Homologous recombination deficiency', 'Chromosomal instability'
]

# ----------------
# what (mandatory) fields to expect in the JSONs from the GPT extraction

MANUSCRIPT_FIELDS_IN = [
    "title", "journal", "publishing_date", "doi", "authors", "country", "summary"
]
PATIENT_FIELDS_IN = [
    "sex", "age", "cancer_type", "cancer_type_normalized", "clinical_details",
    "clinical_details_normalized", "metastatic_pattern"
]
TREATMENT_FIELDS_IN = [
    "is_MPO", "is_MPO_reason", "molecular_markers",
    "molecular_markers_assay", "additional_molecular_findings",
    "molecular_markers_normalized", "additional_molecular_findings_normalized",
    "treatment", "treatment_type", "treatment_drug_normalized", "treatment_drug_category",
    "treatment_context", "treatment_access",
    "previous_treatment_normalized",
    "clinical_response", "best_clinical_response_normalized", "time_on_treatment", "treatment_status",
    "reason_for_discontinuing_treatment", "discontinuation_AEs", "discontinuation_AEs_normalized",
    "other_AEs", "other_AEs_normalized", "response_comment", "flag_for_manual_review", "comments"
]

# ----------------
# defines which fields and in which order are written in the normalized JSON files

MANUSCRIPT_FIELDS_OUT = [
            "title", "journal", "publishing_date", "doi", "authors", "country", "summary", "patients"
]
PATIENT_FIELDS_OUT = [
            "sex", "age", "cancer_type", "cancer_type_normalized", "cancer_organ_normalized",
            "metastatic_pattern", "clinical_details", "clinical_details_normalized", "treatments"
]

TREATMENT_FIELDS_OUT = [
            "is_MPO", "is_MPO_reason",
            "molecular_markers_assay",
            "molecular_markers", "additional_molecular_findings",
            "molecular_markers_normalized",
            #"treatment", "treatment_type", "treatment_drug_category", "treatment_drug_normalized",
            'treatment', 'treatment_class', 'treatment_details',
            #"treatment_context", "treatment_access",
            "previous_treatment_normalized",
            "clinical_response", "best_clinical_response_normalized", "time_on_treatment", "treatment_status",
            "reason_for_discontinuing_treatment",
            "response_comment",
            "discontinuation_AEs", "other_AEs",
            "AEs_normalized",
            #"flag_for_manual_review",
            "comments"
]

AE_FIELDS_OUT = [
            "ae", "grade", "discontinuation"
]

MM_FIELDS_OUT = [
            "biomarker", "Origin", "Type", "Marker", "Detail", 'Logic'
]