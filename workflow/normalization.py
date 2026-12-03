import json
import re
import shutil
from pathlib import Path
from typing import Any

import utils
import config
#from others.browse_results import year_from_pubdate
#from paper.max_bench_misc import out_fp


###################### AUX

def tsv_to_dict(filepath, add=False):
    d = {}
    with open(filepath, "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            key, value = line.rstrip("\n").split("\t")
            key, value = key.strip(), value.strip()
            # in some cases, i want to keep the original value after Other in the mapped term
            if add and value=='Other':
                value = value + f"({key})"
            d[key] = value
    return d


def map_value(value, d, na=False, biomarker: bool=False):

    result_l = []

    for v in value.split(config.SEP):

        if na and v not in d:
            print(f"!! Warning: '{v}' not found in mapping dict")

        result = d.get(v, v)

        # if it is a biomarker key, if that key has not been harmonized (i.e. contains '||'), transform it to something more friendly
        if biomarker and '||' in result:
            v_s = v.split('||')
            if v_s[2] == 'N/A':
                result = ' '.join([v_s[1], v_s[0]])
            else:
                result = ' '.join([v_s[1], v_s[2]])
        result_l.append(result)

    return config.SEP.join(result_l)


def process_ae(entry, harm_d):

    """ given an original entry of ae, infer AE term and grade and harmonize the former"""

    if entry == 'N/A':
        return 'N/A', 'N/A'

    # Look for patterns like 'grade 1', 'Grade 2', 'GRADE unknown', etc.
    match = re.match(r'(?i)\s*grade\s+(\w+)\s*(.*)', entry)

    if match:
        grade_candidate = match.group(1)
        ae_term = match.group(2).strip()

        # Keep only integer grades; otherwise mark as 'N/A'
        if grade_candidate.isdigit():
            grade = grade_candidate
        else:
            grade = 'N/A'
    else:
        grade = 'N/A'
        ae_term = entry

    # the harmonmization dictionary key includes the grade statement, so use the original entry to check
    if entry in harm_d:
        ae_term = harm_d[entry]

    # remove "- Other, specify"
    ae_term = re.sub(r'\s*-\s*Other, specify\s*$', '', ae_term)

    return ae_term, grade



def harmonize_marker(marker, marker_type=None):

    # ============================================================
    # 0. special condition: bcr-abl1 is somtimes stated even if it is a mutation, so this is a cross-type normalization
    # ============================================================

    special_marker_d = {
        'BCR-ABL1': 'ABL1',
        'ALK REARRANGEMENT': 'ALK',
        'ALK rearrangement': 'ALK',
        'RET FUSION': 'RET',
        'RET fusion': 'RET',
        'NTRK gene fusion': 'NTRK'
    }

    marker = special_marker_d.get(marker, marker)

    # ============================================================
    # 1. GENERAL GENE-SYMBOL CORRECTIONS
    # ============================================================

    gene_alias_d = {
        'KIAA1598': 'SHTN1',
        'SDPR': 'CAVIN2',
        'GCN1L1': 'GCN1',
        'PMX1': 'PRRX1',

        # receptor aliases
        'VEGFR1': 'FLT1',

        # common full names
        'Androgen receptor': 'AR'
    }

    marker = gene_alias_d.get(marker, marker)

    # ============================================================
    # 2. FUSION NORMALIZATION
    #    Do this BEFORE HER2/ERBB2 etc. decoration
    # ============================================================

    if marker_type == 'Fusion':

        # Old / alternative symbols that can occur inside fusion names
        fusion_gene_alias_d = {
            'NUT': 'NUTM1',
            'MLL': 'KMT2A',
            'PLZF': 'ZBTB16'
        }

        # Split the raw fusion
        genes = [
            g.strip().upper()
            for g in re.split(r'::|:|-', marker)
            if g.strip()
        ]

        # Normalize individual partner names
        genes = [
            fusion_gene_alias_d.get(g, g)
            for g in genes
        ]

        # Canonical representation of the fusion
        normalized_fusion = '-'.join(genes)

        # --------------------------------------------------------
        # Fusions where the PAIR itself is biologically/
        # diagnostically important -> DO NOT collapse
        # --------------------------------------------------------

        fusion_defined = {
            'EWSR1-FLI1',
            'PML-RARA',
            'RUNX1-RUNX1T1',
            'CBFB-MYH11',
            'NUP98-RARG'
        }

        if normalized_fusion in fusion_defined:
            marker = normalized_fusion

        else:

            # ----------------------------------------------------
            # Target-driven fusions:
            # partner is secondary for your filtering purpose
            # ----------------------------------------------------

            fusion_driver_genes = {
                'ALK', 'RET', 'ROS1', 'NTRK1', 'NTRK2', 'NTRK3', 'FGFR1', 'FGFR2', 'FGFR3', 'BRAF', 'RAF1',
                'PDGFRA', 'PDGFRB', 'JAK2', 'MET', 'EGFR', 'ERBB2', 'FLT3', 'AKT1', 'NRG1', 'ABL1', 'ABL2',
                'FOXO1', 'DDIT3', 'SS18', 'KMT2A','NUTM1', 'PDGFB','CRLF2','MYC','EGFR','KIT',
                'PDGFB','CCND1','CRLF2','EPOR','MAF','MAFB','NUP98','RARG','TFE3','ERG','MECOM','CSF1R','CSF1','USP6','ZNF384',
                'SYK','MAP3K8','PRKCD','FER','LYN','TFCP2', 'BCL2'
            }

            drivers = [
                g for g in genes
                if g in fusion_driver_genes
            ]

            # Only collapse if there is ONE unambiguous driver
            if len(drivers) == 1:
                marker = drivers[0]

            else:
                # ----------------------------------------------------
                # Unknown / ambiguous fusion:
                # keep the canonicalized complete fusion
                # ----------------------------------------------------
                marker = normalized_fusion


    # ============================================================
    # 3. UNIFIED CLINICAL PROTEIN / GENE NOMENCLATURE
    # ============================================================

    marker_d = {

        # ---------------- HER family ----------------
        'HER2': 'HER2/ERBB2',
        'ERBB2': 'HER2/ERBB2',
        'ERBB2 (HER2)': 'HER2/ERBB2',

        'HER3': 'HER3/ERBB3',
        'ERBB3': 'HER3/ERBB3',

        # ---------------- immune ----------------
        'PD-L1': 'PD-L1/CD274',
        'CD274': 'PD-L1/CD274',
        'PD-L1 (CD274)': 'PD-L1/CD274',
        'Programmed death ligand 1': 'PD-L1/CD274',
        'Programmed death-ligand 1': 'PD-L1/CD274',

        'PD-L2': 'PD-L2/PDCD1LG2',
        'PDCD1LG2': 'PD-L2/PDCD1LG2',

        'PD-1': 'PD-1/PDCD1',
        'PDCD1': 'PD-1/PDCD1',


        # ---------------- hormone receptors ----------------
        'ER': 'ER/ESR1',
        'ESR1': 'ER/ESR1',
        'Estrogen receptor': 'ER/ESR1',

        'PR': 'PR/PGR',
        'PGR': 'PR/PGR',
        'Progesterone receptor': 'PR/PGR',
        'Androgen receptor': 'AR',

        # ---------------- hematology / surface markers ----------------
        'CD20': 'CD20/MS4A1',
        'MS4A1': 'CD20/MS4A1',

        'CD30': 'CD30/TNFRSF8',
        'TNFRSF8': 'CD30/TNFRSF8',

        'CD56': 'CD56/NCAM1',
        'NCAM1': 'CD56/NCAM1',

        'CD123': 'CD123/IL3RA',
        'IL3RA': 'CD123/IL3RA',

        'CD117': 'CD117/KIT',
        'KIT': 'CD117/KIT',

        'BCMA': 'BCMA/TNFRSF17',
        'TNFRSF17': 'BCMA/TNFRSF17',

        # ---------------- pathology markers ----------------
        'DOG1': 'DOG1/ANO1',
        'ANO1': 'DOG1/ANO1',

        'Ki67': 'Ki-67/MKI67',
        'Ki-67': 'Ki-67/MKI67',
        'MKI67': 'Ki-67/MKI67',

        'TTF-1': 'TTF-1/NKX2-1',
        'TTF1': 'TTF-1/NKX2-1',
        'NKX2-1': 'TTF-1/NKX2-1',

        'Nectin-4': 'Nectin-4/NECTIN4',
        'NECTIN4': 'Nectin-4/NECTIN4',

        'p16': 'p16/CDKN2A',
        'p16 (CDKN2A)': 'p16/CDKN2A',
        'CDKN2A': 'p16/CDKN2A',

        'Synaptophysin': 'Synaptophysin/SYP',
        'SYP': 'Synaptophysin/SYP',

        'Chromogranin A': 'Chromogranin A/CHGA',
        'CHGA': 'Chromogranin A/CHGA',

        'CK20': 'CK20/KRT20',
        'KRT20': 'CK20/KRT20',

        'CK7': 'CK7/KRT7',
        'KRT7': 'CK7/KRT7',

        'CEA': 'CEA/CEACAM5',
        'CEACAM5': 'CEA/CEACAM5',


        # ---------------- prostate ----------------
        'PSA': 'PSA/KLK3',
        'KLK3': 'PSA/KLK3',
        'Prostate-specific antigen': 'PSA/KLK3',
        'PSMA': 'PSMA/FOLH1',
        'FOLH1': 'PSMA/FOLH1',
        'Prostate-specific membrane antigen': 'PSMA/FOLH1',


        # ---------------- receptors ----------------
        'VEGFR2': 'VEGFR2/KDR',
        'VEGFR-2': 'VEGFR2/KDR',
        'KDR': 'VEGFR2/KDR',

        'SSTR2': 'SSTR2/SSTR2A',
        'SSTR2A': 'SSTR2/SSTR2A',
        'Somatostatin receptor 2': 'SSTR2/SSTR2A',

        'BCL-2': 'BCL-2/BCL2',
        'BCL2': 'BCL-2/BCL2',

        'VEGF': 'VEGF/VEGFA',
        'VEGF-A': 'VEGF/VEGFA',
        'VEGFA': 'VEGF/VEGFA'
    }

    marker = marker_d.get(marker, marker)

    return marker


def harmonize_met(met):

    accepted_terms = ['Liver','Lung','Bone','Peritoneum','Non-regional lymph nodes','Brain', 'Other', 'None']
    met_d = {'Adrenal gland': 'Other'}

    out = []
    for m in met.split(config.SEP):
        if m not in accepted_terms + ['N/A'] + list(met_d.keys()):
            print(f"!! \n WARNING: invalid met pattern: {m} -- update the harmonize_met dictionary!!")
        if m in met_d:
            m = met_d[m]
        out.append(m)
    # unique and sorted
    out = sorted(set(out))

    return config.SEP.join(out)


def harmonize_treatment_class(cats):

    accepted_terms = ['Antibody–drug conjugates',
                         'PD-1/PD-L1 inhibitors', 'CTLA-4 inhibitors', 'PD-1/PD-L1 and CTLA-4 bispecific antibodies', 'T-cell engagers',
                         'EGFR inhibitors', 'HER2 (ERBB2)-inhibitors (no ADCs)', 'ALK/ROS1/NTRK/RET/MET inhibitors', 'BRAF inhibitors',
                         'MEK inhibitors', 'FGFR inhibitors', 'KIT/PDGFRA inhibitors', 'VEGF/VEGFR inhibitors & anti-angiogenic',
                         'PARP inhibitors', 'PI3K/AKT/mTOR inhibitors', 'CDK4/6 inhibitors', 'BTK inhibitors', 'BCL2 inhibitors',
                         'FLT3 inhibitors', 'JAK inhibitors', 'IDH inhibitors', 'BCR-ABL inhibitors', 'Hedgehog/SMO inhibitors',
                         'KRAS inhibitors', 'Proteasome inhibitors', 'HDAC inhibitors', 'Hypomethylating agents', 'EZH2 inhibitors',
                         'Differentiation therapies', 'Hormonal / endocrine therapies', 'Topoisomerase inhibitors', 'Antimetabolites',
                         'Alkylating agents / platinums', 'Microtubule agents', 'Anthracyclines / antitumor antibiotics',
                         'Radiopharmaceuticals', 'CAR-T/TCR therapies',
                         'Other monoclonal antibodies', 'Other bispecific antibodies', 'Other targeted therapy', 'Other chemotherapy', 'Other',
                      'Radiation', 'Bone marrow transplant', 'Surgery', 'Ablation', 'Transarterial chemoembolization',
                      'N/A', 'N/a'
                      ]
    cat_d = {#'ALK/ROS1/NTRK/RET inhibitors': 'ALK/ROS1/NTRK/RET/MET inhibitors',
             #'Alkylators/platinums': 'Alkylators/Platinums'
            }

    out = []
    for cat in cats.split(config.SEP):

        if cat in cat_d:
            cat = cat_d[cat]

        if cat not in accepted_terms + ['N/A'] + list(cat_d.keys()):
            print(f"\n!! WARNING: invalid tx category: {cat} -- update the harmonize_cat dictionary!!")
            cat = 'Other'

        out.append(cat)
    # unique and sorted
    out = sorted(set(out))

    return config.SEP.join(out)


def get_mm_detail(mm_d, biom_d):
    """
    uses the biomarker harmonization dict and gets the value given the key identifying that biomarker entry
    """
    key = '||'.join([mm_d.get("Type", "N/A"), mm_d.get('Marker', 'N/A'), mm_d.get('Measurement', 'N/A')])
    expression = map_value(key, biom_d, na=False, biomarker=True)

    negative_l = ['wild type', 'negative', 'unmethylated', '0%', 'absent', 'not detected', ' mss', ' pmmr', 'hr-proficient']
    if mm_d.get('Logic') == "Absence":
        if not any(term.lower() in expression.lower() for term in negative_l):
            expression += ' (marker absence)'

    return expression


def get_treatment_class(treatment):

    # class of drug and class of no pharmaceutical treatment
    treatment_type = treatment.get("treatment_type", "")
    drug_cats = treatment.get("treatment_drug_category", "")

    # Split on AND (case-insensitive, flexible spacing)
    parts = re.split(r"\s+AND\s+", treatment_type, flags=re.IGNORECASE)

    # Remove anything containing "Pharmaceutical"
    non_pharma_parts = [p.strip().capitalize() for p in parts if "pharmaceutical" not in p.lower()]

    # If Pharmaceutical is present, prepend drug categories
    if any("pharmaceutical" in p.lower() for p in parts):
        if drug_cats:
            return " AND ".join([drug_cats] + non_pharma_parts)
        else:
            return " AND ".join(non_pharma_parts)

    # If no Pharmaceutical, just return cleaned treatment_type
    return " AND ".join(non_pharma_parts)



def get_treatment_details(treatment):
    # class of drug and class of no pharmaceutical treatment
    treatment_type = treatment.get("treatment_type", "")
    drugs = treatment.get("treatment_drug_normalized", "")

    # Split on AND (case-insensitive, flexible spacing)
    parts = re.split(r"\s+AND\s+", treatment_type, flags=re.IGNORECASE)

    # Remove anything containing "Pharmaceutical"
    exclude_terms = ["pharmaceutical", "radiopharmaceutical"]
    non_pharma_parts = [p.strip().capitalize() for p in parts if not any(term in p.lower() for term in exclude_terms)]

    # If Pharmaceutical is present, prepend drugs
    if any("pharmaceutical" in p.lower() for p in parts):
        if drugs:
            return " AND ".join([drugs] + non_pharma_parts)
        else:
            return " AND ".join(non_pharma_parts)

    # If no Pharmaceutical, just return cleaned drugs
    return " AND ".join(non_pharma_parts)



def reorder_json(data):
    """Return a new dict with keys in the desired order."""

    def reorder_dict(source, fields):
        return {field: source[field] for field in fields}

    new_data = reorder_dict(data, config.MANUSCRIPT_FIELDS_OUT)

    patients_out = []
    for patient in data["patients"]:
        patient_out = reorder_dict(patient, config.PATIENT_FIELDS_OUT)

        treatments_out = []
        for treatment in patient["treatments"]:
            treatment_out = reorder_dict(treatment, config.TREATMENT_FIELDS_OUT)

            aes_out = []
            for ae in treatment['AEs_normalized']:
                ae_out = reorder_dict(ae, config.AE_FIELDS_OUT)
                aes_out.append(ae_out)
            treatment_out['AEs_normalized'] = aes_out

            mms_out = []
            for mm in treatment['molecular_markers_normalized']:
                mm_out = reorder_dict(mm, config.MM_FIELDS_OUT)
                mms_out.append(mm_out)
            treatment_out['molecular_markers_normalized'] = mms_out

            treatments_out.append(treatment_out)

        patient_out["treatments"] = treatments_out
        patients_out.append(patient_out)

    new_data["patients"] = patients_out

    return new_data


def reorder_string(s: str):
    result = config.SEP.join(sorted(s.split(config.SEP)))
    return result


def reorder_two_strings_by_the_first(s1, s2):

    # reorder first string by alphabetical order and keep that order for the second

    l1 = s1.split(config.SEP)
    l2 = s2.split(config.SEP)

    # if the two strings do not have the same number of elements, just sort each string separatedly
    if len(l1) != len(l2):
        print('!! WARNING !! Attempting a coordinated reordering of two strings with different number of elements: {0} -vs- {1}'.format(s1, s2))
        result_s1 = config.SEP.join(sorted(l1))
        result_s2 = config.SEP.join(sorted(l2))
    # else, coordinate the sorting:
    else:
        # Zip together, sort by the first element
        paired = sorted(zip(l1, l2), key=lambda x: x[0])
        # Unzip back
        sorted_l1, sorted_l2 = zip(*paired)
        # Join back into strings
        result_s1 = " AND ".join(sorted_l1)
        result_s2 = " AND ".join(sorted_l2)

    return result_s1, result_s2


def sort_list_of_dicts_by_field(data, field):
    sorted_data = sorted(data, key=lambda d: d[field])
    return sorted_data



def reorder_fields_content(obj: Any) -> Any:

    #if isinstance(obj, dict):
    for p in obj['patients']:

        # NEW: I do not reorder the cancer/organ as the order matters (it represents the diagnosis sequence)
        # what i do is the unique to avoid things like 'cholangio and cholangio'
        if 'AND' in p.get('cancer_type_normalized'):
            p['cancer_type_normalized'] = utils.unique_preserve_order(p['cancer_type_normalized'], ' AND ')
            p['cancer_organ_normalized'] = utils.unique_preserve_order(p['cancer_organ_normalized'], ' AND ')
            #fieldA, fieldB = reorder_two_strings_by_the_first(p['cancer_organ_normalized'], p['cancer_type_normalized'])
            #p['cancer_organ_normalized'] = fieldA
            #p['cancer_type_normalized'] = fieldB

        for tx in p['treatments']:
            # the treatment type can be sorted without taking anything else into account, as the order within a line does not matter
            # (same for biomarker and AE)
            # !! the drug category and the drug name field strings are not 1:1, for some reason!! -> just order each one not coordinated
            tx['treatment_class'] = reorder_string(tx["treatment_class"])
            tx["treatment_details"] = reorder_string(tx["treatment_details"])
            # the biomarker is a list of dictionaries
            ld1 = [d for d in tx["molecular_markers_normalized"] if d['biomarker'] == 'Yes']
            r1 = sort_list_of_dicts_by_field(ld1, 'Marker')
            ld2 = [d for d in tx["molecular_markers_normalized"] if d['biomarker'] != 'Yes']
            r2 = sort_list_of_dicts_by_field(ld2, 'Marker')
            tx["molecular_markers_normalized"] = r1+r2
            # the AEs is a list of dictionaries
            tx["AEs_normalized"] = sort_list_of_dicts_by_field(tx["AEs_normalized"], 'ae')

    return obj



###################### IMPROVE/ADD CONTENT

def fix_fields_content(data, organ_d, cancer_d, oncotree_d,
                       drug_d, drug_class_d, ae_d, biom_d):

    for key in config.MANUSCRIPT_FIELDS_IN:
        # hygiene control
        data.setdefault(key, "N/A")
        if data.get(key) in config.MISSING_VALUES:
            data[key] = "N/A"

    # get doi
    # Try to recover missing DOI
    if data.get('doi') in config.MISSING_VALUES + ["N/A"]:
        data['doi'] = utils.get_doi_from_title(data.get('title'))

    # Normalize DOI only if we actually have one
    if data['doi'] not in config.MISSING_VALUES + ["N/A"]:
        prefix = "https://doi.org/"
        if not data['doi'].startswith(prefix):
            data['doi'] = prefix + data['doi']

    else:
        data['doi'] = "N/A"

    # get year
    if data['publishing_date'] in config.MISSING_VALUES + ["N/A"]:
        if data['doi'] != "N/A":
            year = utils.get_year_from_doi(data['doi'])
        else:
            year = "N/A"
    else:
        year = data["publishing_date"].split("-")[0]

    data['publishing_date'] = str(year)

    for patient in data.get("patients"):

        # hygiene control
        for key in config.PATIENT_FIELDS_IN:
            patient.setdefault(key, "N/A")
            if patient.get(key) in config.MISSING_VALUES:
                patient[key] = "N/A"

        # harmonize cancer type (taking into account 'ANDs') -- note that the code, which is originally included, is removed
        #s = config.SEP.join([e.rsplit("(", 1)[0].strip() for e in patient.get('cancer_type_normalized').split(config.SEP)])
        s = patient.get('cancer_type')
        patient['cancer_type_normalized'] = map_value(s, cancer_d)

        # NEW: transform the harminzied cancer type to level 3 (if possible), taking into account 'ANDs'
        patient['cancer_type_normalized'] = map_value(patient['cancer_type_normalized'], oncotree_d)

        # harmonize metastatic pattern (special function)
        patient['metastatic_pattern'] = harmonize_met(patient['metastatic_pattern'])

        # add cancer organ (taking into account 'ANDs')
        # NEW: I do it deterministically by using the oncotree taxonomy
        patient['cancer_organ_normalized'] = map_value(patient.get('cancer_type_normalized'), organ_d, na=True) # if oncotree dict is used, the key is oncotree cancer term
        #patient['cancer_organ_normalized'] = map_value(patient.get('cancer_type'), organ_d) # if gpt normalization is used, the key is the original cancer term

        for treatment in patient.get("treatments"):

            # hygiene control
            for key in config.TREATMENT_FIELDS_IN:
                if key in ["molecular_markers_normalized", "additional_molecular_findings_normalized"]:
                    # the only ones that are list in the original json
                    treatment.setdefault(key, [])
                    if treatment.get(key) in config.MISSING_VALUES + ['N/A']:
                        treatment[key] = []
                else:
                    treatment.setdefault(key, "N/A")
                    if treatment.get(key) in config.MISSING_VALUES:
                        treatment[key] = "N/A"

            # normalize drug class (taking into account 'ANDs') -> do it before harmonizing the original term!!
            treatment['treatment_drug_category'] = map_value(treatment.get('treatment_drug_normalized'),
                                                                         drug_class_d)

            # harmonize drug (taking into account 'ANDs')
            treatment['treatment_drug_normalized'] = map_value(treatment.get('treatment_drug_normalized'), drug_d)


            # NEW: create the new fields 'treatment_class' and 'treatment details'
            treatment['treatment_class'] = get_treatment_class(treatment)
            treatment['treatment_details'] = get_treatment_details(treatment)

            # normalize treatment class terms (special function)
            treatment['treatment_class'] = harmonize_treatment_class(treatment['treatment_class'])


            # beautify the response
            response_d = {'CR': 'Complete response', 'PR': 'Partial response', 'SD': 'Stable disease', 'PD': 'Progressive disease'}
            response = treatment['best_clinical_response_normalized']
            treatment['best_clinical_response_normalized'] = response_d[response] if response in response_d else response

            # harmonize the biomarker measurement and create the beautified mm detail string, and collapse in a single list of dicts
            # -- these are lists in the original
            merged_mm_l = []
            for biomarker, mm_list in [('Yes', treatment.get("molecular_markers_normalized")),
                                       ('No', treatment.get("additional_molecular_findings_normalized"))]:
                for mm in mm_list:
                    # whether the marker is used as biomarker or not
                    mm['biomarker'] = biomarker

                    # create the detailed marker expression (before changing anything from the original entry, so i do not corrupt the key)
                    mm['Detail'] = get_mm_detail(mm, biom_d)

                    # manually change protein and gene names to correct versions
                    mm['Marker'] = harmonize_marker(mm['Marker'], mm['Type'])

                    # collapse rare marker types to the 'other' category
                    mm['Type'] = 'Other' if mm['Type'] in ['RNA gene expression', 'Methylation'] else mm['Type']

                    if mm['Origin'] == 'Tumor-only':
                        mm['Origin'] = 'Tumor-detected'
                    merged_mm_l.append(mm)
            treatment["molecular_markers_normalized"] = merged_mm_l

            # harmonize the event term + convert AE info in a list of dictionaries
            disc_aes = treatment.get("discontinuation_AEs_normalized")
            other_aes = treatment.get("other_AEs_normalized")
            merged_AEs_l = []
            if disc_aes != 'N/A':
                for ae in disc_aes.split(config.SEP):
                    term, grade = process_ae(ae, ae_d)
                    merged_AEs_l.append({'ae': term, 'grade': grade, "discontinuation": "Yes"})
            if other_aes != 'N/A':
                for ae in other_aes.split(config.SEP):
                    term, grade = process_ae(ae, ae_d)
                    merged_AEs_l.append({'ae': term, 'grade': grade, "discontinuation": "No"})
            treatment["AEs_normalized"] = merged_AEs_l

            # if reason for discontinuation is 'other (..)' remove the parenthesis (as this goes into a pie chart)
            treatment['reason_for_discontinuing_treatment'] = treatment['reason_for_discontinuing_treatment'].split(' (')[0].rstrip()

    return data


##########################

def process_file(in_path: Path, organ_map_d: dict, cancer_harm_d: dict, oncotree_d: dict, drug_harm_d: dict,
                 drug_class_harm_d: dict, ae_harm_d: dict, biom_harm_d: dict, out_dir: Path, out_noMPO_dir: Path) -> dict:

    # read the json
    data = utils.read_gpt_response(in_path)

    if not data:
        return {}

    # Is the paper containing an MPO treatment?
    if not utils.any_mpo(data):
        out_fp = out_noMPO_dir / in_path.name
        shutil.copy2(in_path, out_fp)
        return {}

    # else, do the normalization
    if 'doi' not in data:
        print('WARNING: DOI entry is not present in {0}'.format(in_path))

    # fix all the fields
    data = fix_fields_content(data, organ_map_d, cancer_harm_d, oncotree_d, drug_harm_d, drug_class_harm_d, ae_harm_d, biom_harm_d)

    if not data:
        return {}

    # reorder values within fields consistently (NEW - the unique of 'bowel and bowel' is done here too)
    data = reorder_fields_content(data)

    # keep the keys of interest and reorder them
    data = reorder_json(data)

    # write it (keeping the order of the fields!)
    out_fp = out_dir / in_path.name
    out_fp.parent.mkdir(parents=True, exist_ok=True)
    try:
        with out_fp.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=False)
            f.write("\n")
    except Exception as e:
        raise RuntimeError(f"Failed writing JSON: {out_fp} ({e})") from e

    return data

############################################

if __name__ == "__main__":

    base_dir = Path('/home/davtam/Dropbox/procare/other_results/gpt_harm')
    cancer_harm_fp = base_dir / 'gpt_cancer_harmonization.tsv'
    # org_harm_fp = base_dir / 'gpt_organ_harmonization.tsv'
    drug_harm_fp = base_dir / 'gpt_drug_harmonization.tsv'
    drug_class_harm_fp = base_dir / 'gpt_drug_class_harmonization.tsv'
    ae_harm_fp = base_dir / 'gpt_ae_harmonization.tsv'
    biom_harm_fp = base_dir / 'gpt_biom_harmonization.tsv'

    input_dir_l = [
        Path("/home/davtam/Dropbox/procare/api_response_production/oct2025_cc_or_permission"),
        Path("/home/davtam/Dropbox/procare/api_response_production/march2026_first_batch_never_downloaded_CC/responses"),
        Path("/home/davtam/Dropbox/procare/api_response_production/aug2026_first_batch_never_downloaded_noCC_but_permission/responses"),
        Path('/home/davtam/Dropbox/procare/api_response_production/march2026_second_batch_CC/responses'),
        Path("/home/davtam/Dropbox/procare/api_response_production/apr2026_second_batch_no_cc_but_permission/responses"),
    ]
    output_dir = Path('/home/davtam/Desktop/tmp/corrected_jsons_ordered_tmpv6.2')
    output_dir_noMPO= output_dir / '_noMPO'

    output_dir.mkdir(parents=True, exist_ok=True)
    output_dir_noMPO.mkdir(parents=True, exist_ok=True)

    json_files = sorted([p for folder in input_dir_l for p in folder.glob("*.json")])

    # the harmonization dictionaries created by the LLM harmonization
    # -- sometimes i want to add the original term to the 'Other', so i do not lose that info if it was not mapped
    #    (do it only in fields shown in tables)
    cancer_d = tsv_to_dict(cancer_harm_fp, add=True)
    drug_d = tsv_to_dict(drug_harm_fp, add=True)
    drug_class_d = tsv_to_dict(drug_class_harm_fp, add=False) # add is to add original term to 'Other'
    ae_d = tsv_to_dict(ae_harm_fp, add=True)
    biom_d = tsv_to_dict(biom_harm_fp)

    # for the cancer -> primary site conversion
    organ_d = utils.get_organ_conversion_d(Path(__file__).resolve().parent / 'data' / 'oncotree.txt') # deterministic based on oncotree tax
    #organ_d = tsv_to_dict(org_harm_fp) # the one retrieved by OpeanAI

    # to map normalized cancer type (oncotree) to the level 3
    current_dir = Path(__file__).resolve().parent
    oncotree_d = utils.build_oncotree_mapping(current_dir / 'data' / 'oncotree.txt')

    print(f"{len(json_files)} JSONs to processs..")
    processed_count = 0
    for i, in_path in enumerate(json_files, start=1):
        if i % 500 == 0:
            print(f"Processing JSON {i}")
        data = process_file(in_path, organ_d, cancer_d, oncotree_d, drug_d, drug_class_d, ae_d, biom_d, output_dir, output_dir_noMPO)
        if data:
            processed_count += 1
    print(f"Done - {processed_count} MPO JSON files processed and written to {output_dir}")
