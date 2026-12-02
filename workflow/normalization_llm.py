import csv
import os
import sys
from pathlib import Path
from typing import Any

import config
import utils


# ================= AUX

def get_batch_size() -> int:
    """
    Use config.BATCH_SIZE but cap very large batches by default.

    Your previous BATCH_SIZE=300 worked for many calls, but it creates very large
    JSON outputs and increases the chance of connection drops or malformed JSON.

    Overrides:
    - PROCARE_BATCH_SIZE=100        sets explicit batch size
    - PROCARE_SAFE_MAX_BATCH_SIZE=300 raises/lowers the default cap
    """
    raw_value = os.getenv("PROCARE_BATCH_SIZE", None)
    if raw_value is not None and raw_value.strip() != "":
        try:
            batch_size = int(raw_value)
        except ValueError:
            print(f"WARNING -- PROCARE_BATCH_SIZE={raw_value!r} is invalid; using config.BATCH_SIZE")
            batch_size = int(getattr(config, "BATCH_SIZE", 100))
    else:
        batch_size = int(getattr(config, "BATCH_SIZE", 100))

    if batch_size <= 0:
        raise ValueError(f"Invalid batch size: {batch_size}")

    if batch_size > SAFE_MAX_BATCH_SIZE:
        print(
            f"WARNING -- Requested BATCH_SIZE={batch_size}, but using {SAFE_MAX_BATCH_SIZE} "
            f"for API stability. Set PROCARE_SAFE_MAX_BATCH_SIZE={batch_size} to override."
        )
        return SAFE_MAX_BATCH_SIZE

    return batch_size


def iter_batches(items: list, batch_size: int):
    for start in range(0, len(items), batch_size):
        yield start, items[start:start + batch_size]


def split_terms(value: Any, sep: str = None) -> list[str]:
    """Safely split terms such as 'A AND B', ignoring N/A/empty values."""
    if sep is None:
        sep = config.SEP

    if value is None:
        return []

    if isinstance(value, list):
        out = []
        for x in value:
            out.extend(split_terms(x, sep=sep))
        return out

    value = str(value).strip()
    if not value or value.upper() == "N/A":
        return []

    return [x.strip() for x in value.split(sep) if x and x.strip()]


def deduplicate_paths(paths: list[Path]) -> list[Path]:
    """Remove duplicated input folders while preserving order."""
    seen = set()
    out = []
    for p in paths:
        p = Path(p)
        key = str(p)
        if key in seen:
            print(f"WARNING -- duplicated input folder ignored: {p}")
            continue
        seen.add(key)
        out.append(p)
    return out


def get_is_mpo_data(in_path_l: list) -> list:

    in_path_l = deduplicate_paths([Path(p) for p in in_path_l])

    for in_path in in_path_l:
        if not Path(in_path).is_dir():
            sys.exit(f"Folder does not exist: {in_path}")

    data_l = []

    json_files = sorted([p for folder in in_path_l for p in folder.glob("*.json")])
    print(f"A total of {len(json_files)} JSONS processed by the LLM to be evaluated")

    for in_file in json_files:
        data = utils.read_gpt_response(in_file)

        if not data:
            continue

        if utils.any_mpo(data):
            data_l.append(data)

    print(f"A total of {len(data_l)} JSONs with MPO cases are kept for downstream analyses")

    return data_l


def get_universe_terms(data_l: list) -> tuple[list, list, list, list, list]:
    original_cancers_l, cancers_l, drugs_l, bioms_l, aes_l = [], [], [], [], []

    for data in data_l:
        patients = data.get("patients")
        if not isinstance(patients, list):
            continue

        for p in patients:
            if not isinstance(p, dict):
                continue

            # patient-level info
            original_cancers_l += split_terms(p.get("cancer_type"))

            try:
                # important - split the 'AND'
                for cancer in split_terms(p.get("cancer_type_normalized")):
                    # important - remove the cancer code between parenthesis
                    cancers_l.append(cancer.rsplit("(", 1)[0].strip())
            except Exception as e:
                print(f"Problem reading cancer type in {data.get('title')}: {e}")

            treatments = p.get("treatments")
            if not isinstance(treatments, list):
                continue

            # treatment-level info
            for tx in treatments:
                if not isinstance(tx, dict):
                    continue

                """if not tx or tx.get("is_MPO") != "Yes":
                    continue"""  # i include them even if the tx line is not mpo !

                # drugs -> important - split the 'AND'
                drugs_l += split_terms(tx.get("treatment_drug_normalized"))

                # aes -> important - split the 'AND'
                try:
                    aes_l += split_terms(tx.get("discontinuation_AEs_normalized"))
                except Exception as e:
                    print(f"Problem reading disc AEs in {data.get('title')}: {e}")

                try:
                    aes_l += split_terms(tx.get("other_AEs_normalized"))
                except Exception as e:
                    print(f"Problem reading other AEs in {data.get('title')}: {e}")

                # mm-level info; it is in a list of dicts already in the original data
                # NEW -- i retrieve also the molecular markers not used for drug prescription
                for biomarker_field in (
                        "molecular_markers_normalized",
                        "additional_molecular_findings_normalized",
                ):
                    mms = tx.get(biomarker_field)

                    if not isinstance(mms, list):
                        continue

                    for mm in mms:
                        try:
                            if not isinstance(mm, dict):
                                continue

                            biomarker = mm.get("Marker")
                            measurement = mm.get("Measurement")
                            btype = mm.get("Type")

                            if measurement and str(measurement).strip().upper() != "N/A":
                                biomarker_expression = "||".join([
                                    str(btype).strip(),
                                    str(biomarker).strip(),
                                    str(measurement).strip(),
                                ])

                                bioms_l.append(biomarker_expression)

                        except Exception as e:
                            print(
                                f"Problem reading biomarker from "
                                f"{biomarker_field}: {mm}: {e}"
                            )

    # sorting helps the LLM evaluate similar terms in the same batch
    original_cancers_l = sorted(set(original_cancers_l))
    print(f"A total of {len(original_cancers_l)} original cancers")

    cancers_l = sorted(set(cancers_l))
    print(f"A total of {len(cancers_l)} unique cancers")

    drugs_l = sorted(set(drugs_l))
    print(f"A total of {len(drugs_l)} unique drugs")

    bioms_l = sorted(set(bioms_l))
    print(f"A total of {len(bioms_l)} unique biom measurements")

    aes_l = sorted(set(aes_l))
    print(f"A total of {len(aes_l)} unique AEs")

    return original_cancers_l, cancers_l, drugs_l, bioms_l, aes_l


def write_tsv(obj: dict, out_fp: Path) -> None:
    Path(out_fp).parent.mkdir(parents=True, exist_ok=True)
    with open(out_fp, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        # Keep the original column spelling to avoid breaking downstream scripts.
        writer.writerow(["original_term", "standarized_term"])
        for k in sorted(obj):
            writer.writerow([k, obj[k]])


def read_tsv_mapping(in_fp: Path) -> dict:
    """Read an existing mapping TSV or a previous .partial.tsv checkpoint if present."""
    if not Path(in_fp).is_file():
        return {}

    out = {}
    with open(in_fp, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            k = row.get("original_term")
            v = row.get("standarized_term")
            if k and v:
                out[k] = v

    return out


def print_append_status(label: str, output_fp: Path, candidate_terms: list[str], existing_mapping: dict) -> None:
    """Print how many candidate terms are already present in an existing output file."""
    candidate_set = set(candidate_terms)
    existing_for_candidates = candidate_set.intersection(existing_mapping.keys())
    n_existing = len(existing_for_candidates)
    n_to_llm = len(candidate_set) - n_existing
    print(
        f"APPEND=True -- {label}: {n_existing} terms already exist in the output file, "
        f"only {n_to_llm} are passed to the LLM. Output file: {output_fp}"
    )


def write_log(log_lines: list[str], output_fp: Path) -> Path:
    log_fp = output_fp.with_suffix(".log")
    Path(log_fp).parent.mkdir(parents=True, exist_ok=True)
    with open(log_fp, "w", encoding="utf-8") as f:
        if log_lines:
            f.write("\n".join(log_lines) + "\n")
        else:
            f.write("No log!\n")

    return log_fp


def build_mapping_prompt(base_prompt: str,
                         input_header: str,
                         input_l: list,
                         standardized_header: str,
                         standarized_l: list) -> str:
    prompt_lines = [base_prompt]
    prompt_lines += [input_header] + [str(x) for x in input_l]
    prompt_lines += [standardized_header] + [str(x) for x in standarized_l]

    return "\n".join(prompt_lines)


def get_terms_not_in_standardized(pending_terms: list,
                                  output_d: dict,
                                  standarized_l: list) -> tuple[list, list]:
    standarized_set = set(standarized_l)
    invalid_terms = []
    missing_terms = []

    for term in pending_terms:
        if term not in output_d:
            missing_terms.append(term)
            continue

        mapped_term = output_d[term]
        if mapped_term is None:
            missing_terms.append(term)
            continue

        mapped_term = str(mapped_term).strip()
        if mapped_term not in standarized_set:
            invalid_terms.append(term)

    return invalid_terms, missing_terms


def unwrap_output_dict(output_d):
    """
    Fallback for cases where the model returns a wrapped dict like:
    {"mappings": {...}} or {"results": {...}} instead of {term: mapped_term}.
    """
    if not isinstance(output_d, dict):
        return output_d

    # already in the expected flat format
    if output_d and all(not isinstance(v, dict) for v in output_d.values()):
        return output_d

    wrapper_keys = [
        "mappings", "mapping", "results", "output", "outputs",
        "data", "items", "terms", "normalized_terms"
    ]

    # preferred known wrapper names
    for key in wrapper_keys:
        inner = output_d.get(key)
        if isinstance(inner, dict):
            return inner

    # generic fallback: if there is exactly one top-level key and its value is a dict, unwrap it
    if len(output_d) == 1:
        only_value = next(iter(output_d.values()))
        if isinstance(only_value, dict):
            return only_value

    return output_d


def _usage_value(raw_resp_d: dict, key: str) -> int:
    usage = raw_resp_d.get("usage", {}) if isinstance(raw_resp_d, dict) else {}
    value = usage.get(key, 0)
    try:
        return int(value or 0)
    except Exception:
        return 0


def run_iterative_normalization(prompt_fp: Path,
                                term_l: list,
                                standarized_l: list,
                                output_fp: Path,
                                input_header: str,
                                standardized_header: str,
                                allow_other: bool = False,
                                append_existing: bool = False,
                                label: str = "mapping") -> dict:
    # the API is not reliable in generating long output JSONs, so I divide them in batches
    output_fp = Path(output_fp)
    output_fp.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_fp = output_fp.with_suffix(".partial.tsv")

    standarized_l = list(standarized_l)
    if allow_other and "Other" not in standarized_l:
        standarized_l.append("Other")

    standarized_l = sorted(set(str(x).strip() for x in standarized_l if str(x).strip()))
    standarized_set = set(standarized_l)

    original_terms = sorted(set(str(x).strip() for x in term_l if str(x).strip()))
    candidate_terms = sorted(set(original_terms).difference(standarized_set))

    mapped_terms_d = {}

    # If requested, load the existing final output so only new terms are sent to the LLM.
    if append_existing and output_fp.is_file():
        existing_mapping = read_tsv_mapping(output_fp)
        mapped_terms_d.update(existing_mapping)
        print_append_status(label, output_fp, candidate_terms, existing_mapping)
    elif output_fp.is_file():
        print(
            f"WARNING -- {label} output file already exists but append_existing=False; "
            f"this function will overwrite it if called directly: {output_fp}"
        )

    # Restore previous partial checkpoint, if any. This can contain newer mappings than the final file.
    checkpoint_mapping = read_tsv_mapping(checkpoint_fp)
    if checkpoint_mapping:
        before = len(mapped_terms_d)
        mapped_terms_d.update(checkpoint_mapping)
        print(
            f"Resuming from checkpoint: {checkpoint_fp} "
            f"({len(checkpoint_mapping)} mappings loaded; {len(mapped_terms_d) - before} new vs existing output)"
        )

    pending_terms = sorted(set(candidate_terms).difference(mapped_terms_d.keys()))

    if append_existing and output_fp.is_file() and not pending_terms:
        print(f"APPEND=True -- {label}: no new terms to map; keeping existing output file unchanged.")
        return mapped_terms_d

    log_lines = []
    input_tokens, output_tokens = 0, 0
    batch_size = get_batch_size()

    base_prompt = prompt_fp.read_text(encoding="utf-8")

    for iteration in range(1, config.REITERATIONS + 1):
        if not pending_terms:
            break

        log_lines.append(f"Iteration {iteration}: mapping {len(pending_terms)} terms..")

        if iteration > 1:
            log_lines.append(f"They are: {','.join(pending_terms)}")

        print(
            f"-- There are {len(pending_terms)} terms not in standardized list "
            f"in iteration {iteration}/{config.REITERATIONS}"
        )

        next_pending_terms = []

        # --- process in batches ---
        for start, batch in iter_batches(pending_terms, batch_size):
            batch_id = start // batch_size + 1

            print(f"Calling GPT for batch {batch_id} ({len(batch)} terms)")

            prompt = build_mapping_prompt(base_prompt,
                                          input_header,
                                          batch,
                                          standardized_header,
                                          standarized_l)

            try:
                raw_resp_d, output_d = utils.run_gpt5_api(prompt, reasoning_effort="low")
            except Exception as e:
                log_lines.append(
                    f"Iteration {iteration}, batch {batch_id}: API failed after retries: {repr(e)}"
                )
                write_tsv(mapped_terms_d, checkpoint_fp)
                write_log(log_lines, output_fp)
                raise

            output_d = unwrap_output_dict(output_d)

            if not isinstance(output_d, dict):
                write_tsv(mapped_terms_d, checkpoint_fp)
                raise ValueError(f"Expected GPT output to be a dictionary (iteration {iteration}, batch {batch_id}).")

            input_batch_tokens = _usage_value(raw_resp_d, "input_tokens")
            output_batch_tokens = _usage_value(raw_resp_d, "output_tokens")
            print(f"Batch input tokens: {input_batch_tokens}: output: {output_batch_tokens}")
            input_tokens += input_batch_tokens
            output_tokens += output_batch_tokens

            input_set = set(batch)
            output_set = set(output_d.keys())

            unexpected_keys = sorted(output_set - input_set)
            missing_keys = sorted(input_set - output_set)

            if unexpected_keys:
                log_lines.append(
                    f"Iteration {iteration}, batch {batch_id}: {len(unexpected_keys)} unexpected keys in model output: "
                    + "; ".join(unexpected_keys)
                )

            if missing_keys:
                log_lines.append(
                    f"Iteration {iteration}, batch {batch_id}: {len(missing_keys)} missing keys in model output: "
                    + "; ".join(missing_keys)
                )

            invalid_terms = []
            invalid_pairs = []
            missing_in_response = []

            # IMPORTANT: iterate over the original batch, not over output_d.items()
            for orig_term in batch:
                mapped_term = output_d.get(orig_term)

                if mapped_term is None:
                    missing_in_response.append(orig_term)
                    next_pending_terms.append(orig_term)
                    continue

                mapped_term = str(mapped_term).strip()

                if mapped_term in standarized_set:
                    mapped_terms_d[orig_term] = mapped_term
                else:
                    invalid_terms.append(orig_term)
                    invalid_pairs.append((orig_term, mapped_term))
                    next_pending_terms.append(orig_term)

            # defensive duplicate protection while preserving order
            next_pending_terms = list(dict.fromkeys(next_pending_terms))

            if missing_in_response:
                log_lines.append(
                    f"Iteration {iteration}, batch {batch_id}: {len(missing_in_response)} terms missing or null in model output: "
                    + "; ".join(missing_in_response)
                )

            if invalid_pairs:
                log_lines.append(
                    f"Iteration {iteration}, batch {batch_id}: {len(invalid_pairs)} invalid mappings: "
                    + "; ".join(f"{k}->{v}" for k, v in invalid_pairs)
                )

            # checkpoint after every successful batch
            write_tsv(mapped_terms_d, checkpoint_fp)
            log_lines.append(
                f"Iteration {iteration}, batch {batch_id}: checkpoint written with {len(mapped_terms_d)} mappings"
            )
            write_log(log_lines, output_fp)

            print(
                f"Batch {batch_id} complete | "
                f"resolved={len(batch) - len(missing_in_response) - len(invalid_terms)} | "
                f"invalid={len(invalid_terms)} | missing={len(missing_in_response)} | "
                f"unexpected_keys={len(unexpected_keys)}"
            )

        # update unresolved terms for next iteration
        pending_terms = list(dict.fromkeys(next_pending_terms))

    if pending_terms:
        log_lines.append(f"Unresolved after {config.REITERATIONS} iterations: {'; '.join(pending_terms)}")

    log_lines.append(f"Done -- {input_tokens} input tokens; {output_tokens} output tokens")

    # write final files
    print(f"-->{len(mapped_terms_d)} out of {len(candidate_terms)} non-standard terms mapped")
    write_tsv(mapped_terms_d, output_fp)
    log_fp = write_log(log_lines, output_fp)

    print(f"File with GPT output created: {output_fp}")
    print(f"Log file created: {log_fp}")
    print(f"Partial checkpoint file: {checkpoint_fp}")

    return mapped_terms_d


# ====================== NORMALIZE CANCER TYPES

def normalize_cancers(prompt_fp: Path, cancer_l: list, standarized_l: list, output_fp: Path, append_existing: bool = False) -> None:
    run_iterative_normalization(prompt_fp=prompt_fp,
                                term_l=cancer_l,
                                standarized_l=standarized_l,
                                output_fp=output_fp,
                                input_header="Input cancer types to map: ",
                                standardized_header="Standardized cancer terms: ",
                                allow_other=True,
                                append_existing=append_existing,
                                label="Cancer harmonization")


# ====================== NORMALIZE ORGANS

def normalize_organs(prompt_fp: Path, cancer_l: list, standarized_l: list, output_fp: Path, append_existing: bool = False) -> None:
    run_iterative_normalization(prompt_fp=prompt_fp,
                                term_l=cancer_l,
                                standarized_l=standarized_l,
                                output_fp=output_fp,
                                input_header="Input cancer types to map: ",
                                standardized_header="Standardized organ terms: ",
                                allow_other=True,
                                append_existing=append_existing,
                                label="Organ harmonization")


# ========= NORMALIZE DRUG NAMES

def normalize_drugs(prompt_fp: Path, drug_l: list, standarized_l: list, output_fp: Path, append_existing: bool = False) -> dict:
    return run_iterative_normalization(prompt_fp=prompt_fp,
                                       term_l=drug_l,
                                       standarized_l=standarized_l,
                                       output_fp=output_fp,
                                       input_header="Input drug names to map: ",
                                       standardized_header="Standardized drug names: ",
                                       allow_other=False,
                                       append_existing=append_existing,
                                       label="Drug harmonization")


# ========= NORMALIZE DRUG CLASSES

def normalize_drug_classes(prompt_fp: Path, drug_l: list, standarized_l: list, output_fp: Path, append_existing: bool = False) -> dict:
    return run_iterative_normalization(prompt_fp=prompt_fp,
                                       term_l=drug_l,
                                       standarized_l=standarized_l,
                                       output_fp=output_fp,
                                       input_header="Input drug names to map: ",
                                       standardized_header="Allowed drug classes: ",
                                       allow_other=True,
                                       append_existing=append_existing,
                                       label="Drug class harmonization")


# ==================== NORMALIZE AEs

def normalize_aes(prompt_fp: Path, ae_l: list, standarized_l: list, output_fp: Path, append_existing: bool = False) -> None:
    run_iterative_normalization(prompt_fp=prompt_fp,
                                term_l=ae_l,
                                standarized_l=standarized_l,
                                output_fp=output_fp,
                                input_header="Input AE terms to map: ",
                                standardized_header="Standardized AE terms: ",
                                allow_other=False,
                                append_existing=append_existing,
                                label="AE harmonization")


# ========================= NORMALIZE BIOMARKER MEASUREMENTS

def normalize_biomarkers(prompt_fp: Path, biom_l: list, gpt_out_fp: Path, append_existing: bool = False) -> None:
    # Since the queries are in batches, sort in alphabetical order to help the LLM
    # see similar terms within the same run.
    biom_l = sorted(set(str(x).strip() for x in biom_l if str(x).strip()))
    gpt_out_fp = Path(gpt_out_fp)
    gpt_out_fp.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_fp = gpt_out_fp.with_suffix(".partial.tsv")

    all_outputs = {}

    # If requested, load the existing final output so only new terms are sent to the LLM.
    if append_existing and gpt_out_fp.is_file():
        existing_mapping = read_tsv_mapping(gpt_out_fp)
        all_outputs.update(existing_mapping)
        print_append_status("Biomarker harmonization", gpt_out_fp, biom_l, existing_mapping)
    elif gpt_out_fp.is_file():
        print(
            f"WARNING -- Biomarker harmonization output file already exists but append_existing=False; "
            f"this function will overwrite it if called directly: {gpt_out_fp}"
        )

    # Resume previous partial checkpoint if present. This can contain newer mappings than the final file.
    checkpoint_mapping = read_tsv_mapping(checkpoint_fp)
    if checkpoint_mapping:
        before = len(all_outputs)
        all_outputs.update(checkpoint_mapping)
        print(
            f"Resuming biomarker harmonization from checkpoint: {checkpoint_fp} "
            f"({len(checkpoint_mapping)} mappings loaded; {len(all_outputs) - before} new vs existing output)"
        )

    # Read base prompt
    base_prompt = prompt_fp.read_text(encoding="utf-8").rstrip("")
    print(f"There are {len(biom_l)} biomarker terms to map")

    total_tokens = 0
    log_lines = []
    batch_size = get_batch_size()

    pending_biom_l = sorted(set(biom_l).difference(all_outputs.keys()))

    if append_existing and gpt_out_fp.is_file() and not pending_biom_l:
        print("APPEND=True -- Biomarker harmonization: no new terms to map; keeping existing output file unchanged.")
        return

    # Split into batches
    for start, batch in iter_batches(pending_biom_l, batch_size):
        batch_id = start // batch_size + 1

        print(f"Calling GPT for batch {batch_id} ({len(batch)} terms)")

        # Build prompt
        prompt_lines = [base_prompt, "Input terms to map:"]
        prompt_lines.extend(str(x) for x in batch)

        # Call GPT
        try:
            raw_resp_d, output_d = utils.run_gpt5_api("\n".join(prompt_lines), reasoning_effort="minimal")
        except Exception as e:
            log_lines.append(f"Batch {batch_id}: API failed after retries: {repr(e)}")
            write_tsv(all_outputs, checkpoint_fp)
            write_log(log_lines, gpt_out_fp)
            raise

        output_d = unwrap_output_dict(output_d)

        batch_tokens = _usage_value(raw_resp_d, "total_tokens")
        total_tokens += batch_tokens

        if not isinstance(output_d, dict):
            write_tsv(all_outputs, checkpoint_fp)
            raise ValueError(f"Expected GPT output to be a dictionary (batch {batch_id}).")

        input_set = set(batch)
        output_set = set(output_d.keys())

        unexpected_keys = sorted(output_set - input_set)
        missing_keys = sorted(input_set - output_set)

        if unexpected_keys:
            log_lines.append(
                f"Batch {batch_id}: {len(unexpected_keys)} unexpected keys in model output: "
                + "; ".join(unexpected_keys)
            )

        if missing_keys:
            log_lines.append(
                f"Batch {batch_id}: {len(missing_keys)} missing keys in model output: "
                + "; ".join(missing_keys)
            )

        missing_in_response = []
        null_values = []

        # IMPORTANT: iterate over the original batch, not over output_d.items()
        for orig_term in batch:
            mapped_term = output_d.get(orig_term)

            if mapped_term is None:
                missing_in_response.append(orig_term)
                continue

            mapped_term = str(mapped_term).strip()
            if mapped_term == "":
                null_values.append(orig_term)
                continue

            all_outputs[orig_term] = mapped_term

        if missing_in_response:
            log_lines.append(
                f"Batch {batch_id}: {len(missing_in_response)} terms missing or null in model output: "
                + "; ".join(missing_in_response)
            )

        if null_values:
            log_lines.append(
                f"Batch {batch_id}: {len(null_values)} empty-string mappings in model output: "
                + "; ".join(null_values)
            )

        # checkpoint after every successful batch
        write_tsv(all_outputs, checkpoint_fp)
        log_lines.append(f"Batch {batch_id}: checkpoint written with {len(all_outputs)} mappings")
        write_log(log_lines, gpt_out_fp)

        print(
            f"Batch {batch_id} complete | "
            f"stored={len(batch) - len(missing_in_response) - len(null_values)} | "
            f"missing={len(missing_in_response)} | "
            f"empty={len(null_values)} | "
            f"unexpected_keys={len(unexpected_keys)}"
        )

    print(f"Total tokens used: {total_tokens}")
    log_lines.append(f"Done -- {total_tokens} tokens")

    unresolved_terms = sorted(set(biom_l) - set(all_outputs.keys()))
    if unresolved_terms:
        log_lines.append(
            f"Unresolved biomarker terms after single pass: {'; '.join(unresolved_terms)}"
        )

    # Write final TSV
    write_tsv(all_outputs, gpt_out_fp)
    log_fp = write_log(log_lines, gpt_out_fp)

    print(f"File with GPT output created: {gpt_out_fp}")
    print(f"Log file created: {log_fp}")
    print(f"Partial checkpoint file: {checkpoint_fp}")


def should_skip_existing(output_fp: str | Path, label: str) -> bool:
    """Return True when an existing output file should make this step skip."""
    output_fp = Path(output_fp)
    if not output_fp.is_file():
        return False
    if APPEND:
        print(f"APPEND=True -- {label} output file exists; checking for new terms to append: {output_fp}")
        return False
    print(f"WARNING -- {label} not attempted as output file already exists: {output_fp}")
    return True

# ====================================
if __name__ == "__main__":

    """
    This creates harmonization dictionary files based on LLM harmonization.

    Notes:
    - resolved = original terms that get mapped to a valid standardized term
    - invalid = mapped but not in the standardized list
    - missing = the key is not in the output
    - unexpected_key = the key was not in the input
    """

    SAFE_MAX_BATCH_SIZE = int(os.getenv("PROCARE_SAFE_MAX_BATCH_SIZE", "150"))

    # If APPEND is True and an output file already exists, the script will not skip that
    # harmonization step. Instead, it will load the existing output file, send only
    # previously unseen original terms to the LLM, and then write the combined mapping
    # back to the same output filename.
    APPEND = True

    current_dir = Path(__file__).resolve().parent
    print(f"APPEND mode: {APPEND}")

    # get the text output from the raw API jsons - limiting to is_mpo == Yes
    print("Reading JSONS..")

    input_dir_l = [
        Path("/home/davtam/Dropbox/procare/api_response_production/oct2025_cc_or_permission"),
        Path("/home/davtam/Dropbox/procare/api_response_production/march2026_first_batch_never_downloaded_CC/responses"),
        Path("/home/davtam/Dropbox/procare/api_response_production/aug2026_first_batch_never_downloaded_noCC_but_permission/responses"),
        Path('/home/davtam/Dropbox/procare/api_response_production/march2026_second_batch_CC/responses'),
        Path("/home/davtam/Dropbox/procare/api_response_production/apr2026_second_batch_no_cc_but_permission/responses"),
    ]

    data_l = get_is_mpo_data(input_dir_l)

    # get all the universe of terms to be normalized
    print("Getting all original terms to harmonize..")
    original_cancers_l, cancers_l, drugs_l, biomarkers_l, aes_l = get_universe_terms(data_l)

    # normalize cancer type
    print("Harmonizing cancer types..")
    prompt_fp = "/home/davtam/Dropbox/procare/prompts/cancer_harmonization_prompt.txt"
    gpt_out_fp = "/home/davtam/Dropbox/procare/other_results/gpt_harm_tmp/gpt_cancer_harmonization.tsv"
    if not should_skip_existing(gpt_out_fp, "Cancer harmonization"):
        standarized_l = utils.load_oncotree_universe_terms(current_dir / "data" / "oncotree.txt")
        # NEW: re-normalize cancer types of all JSONs to OncoTree using original cancer diagnoses.
        normalize_cancers(Path(prompt_fp),
                          original_cancers_l,  # cancers_l,
                          standarized_l,
                          Path(gpt_out_fp),
                          append_existing=APPEND)

    # get cancer type - organ -- using the *original* text
    # NEW: latest version to get organ is deterministic, I skip the LLM here
    """
    print("Mapping cancer organs..")
    prompt_fp = "/home/davtam/Dropbox/procare/prompts/organ_harmonization_prompt.txt"
    gpt_out_fp = "/home/davtam/Dropbox/procare/other_results/gpt_harm_tmp/gpt_organ_harmonization.tsv"
    if not should_skip_existing(gpt_out_fp, "Organ harmonization"):
        standarized_l = utils.load_oncotree_organs(current_dir / "data" / "oncotree.txt")
        if config.CUP not in standarized_l:
            standarized_l.append(config.CUP)
        # here you map original cancer type with oncotree primary site
        normalize_organs(Path(prompt_fp), original_cancers_l, standarized_l, Path(gpt_out_fp), append_existing=APPEND)
    """

    # normalize drugs
    print("Harmonizing drug names..")
    prompt_fp = "/home/davtam/Dropbox/procare/prompts/drug_harmonization_prompt.txt"
    gpt_out_fp = "/home/davtam/Dropbox/procare/other_results/gpt_harm_tmp/gpt_drug_harmonization.tsv"
    if not should_skip_existing(gpt_out_fp, "Drug harmonization"):
        standarized_l = utils.load_hemonc_terms(current_dir / "target_taxonomies" / "HemOnc_drugs.txt")
        normalize_drugs(Path(prompt_fp), drugs_l, standarized_l, Path(gpt_out_fp), append_existing=APPEND)

    # normalize drug classes
    print("Harmonizing drug classes..")
    prompt_fp = "/home/davtam/Dropbox/procare/prompts/drug_class_harmonization_prompt.txt"
    gpt_out_fp = "/home/davtam/Dropbox/procare/other_results/gpt_harm_tmp/gpt_drug_class_harmonization.tsv"
    if not should_skip_existing(gpt_out_fp, "Drug class harmonization"):
        standarized_l = [
            "Antibody–drug conjugates",
            "PD-1/PD-L1 inhibitors",
            "CTLA-4 inhibitors",
            "PD-1/PD-L1 and CTLA-4 bispecific antibodies",
            "T-cell engagers",
            "EGFR inhibitors",
            "HER2 (ERBB2)-inhibitors (no ADCs)",
            "ALK/ROS1/NTRK/RET/MET inhibitors",
            "BRAF inhibitors",
            "MEK inhibitors",
            "FGFR inhibitors",
            "KIT/PDGFRA inhibitors",
            "VEGF/VEGFR inhibitors & anti-angiogenic",
            "PARP inhibitors",
            "PI3K/AKT/mTOR inhibitors",
            "CDK4/6 inhibitors",
            "BTK inhibitors",
            "BCL2 inhibitors",
            "FLT3 inhibitors",
            "JAK inhibitors",
            "IDH inhibitors",
            "BCR-ABL inhibitors",
            "Hedgehog/SMO inhibitors",
            "KRAS inhibitors",
            "Proteasome inhibitors",
            "HDAC inhibitors",
            "Hypomethylating agents",
            "EZH2 inhibitors",
            "Differentiation therapies",
            "Hormonal / endocrine therapies",
            "Topoisomerase inhibitors",
            "Antimetabolites",
            "Alkylating agents / platinums",
            "Microtubule agents",
            "Anthracyclines / antitumor antibiotics",
            "Radiopharmaceuticals",
            "CAR-T/TCR therapies",
            "Other monoclonal antibodies",
            "Other bispecific antibodies",
            "Other targeted therapy",
            "Other chemotherapy",
            "Other",
        ]
        normalize_drug_classes(Path(prompt_fp), drugs_l, standarized_l, Path(gpt_out_fp), append_existing=APPEND)

    # normalize AEs
    print("Harmonizing AEs..")
    prompt_fp = "/home/davtam/Dropbox/procare/prompts/ae_harmonization_prompt.txt"
    gpt_out_fp = "/home/davtam/Dropbox/procare/other_results/gpt_harm_tmp/gpt_ae_harmonization.tsv"
    if not should_skip_existing(gpt_out_fp, "AE harmonization"):
        # remember that you only standardize original terms that do not fit the CTCAE taxonomy to save tokens
        standarized_l = list(utils.load_ctcae_terms(current_dir / "target_taxonomies" / "CTCAE_v5.0.xlsx"))
        normalize_aes(Path(prompt_fp), aes_l, standarized_l, Path(gpt_out_fp), append_existing=APPEND)
    

    # get the unique biomarker measurement entries and call GPT
    print("Harmonizing biomarker measurements..")
    #prompt_fp = "/home/davtam/Dropbox/procare/prompts/biom_measurement_harmonization_prompt.txt"
    prompt_fp = "/home/davtam/Dropbox/procare/prompts/biom_measurement_harmonization_prompt_extended_optimized.txt"
    gpt_out_fp = "/home/davtam/Dropbox/procare/other_results/gpt_harm_tmp/gpt_biom_harmonization.tsv"
    if not should_skip_existing(gpt_out_fp, "Biomarker measurement harmonization"):
        normalize_biomarkers(Path(prompt_fp),
                             biomarkers_l,
                             Path(gpt_out_fp),
                             append_existing=APPEND)
