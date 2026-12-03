import csv
import json
import os
import random
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import httpx
import numpy as np
import pandas as pd
import requests
from dotenv import load_dotenv
from openai import OpenAI

import config


# =========================
# Generic helpers
# =========================

def create_folder(folder: str):
    """
    Ensure that a folder exists. If it does not, create it.

    Args:
        folder (str): Path to the folder to check/create.
    """
    if not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)
        print(f"Created folder: {folder}")


def confirm(prompt, default=False):
    """Ask a yes/no question via input() and return True/False.
       default=False means Enter = No; default=True means Enter = Yes."""
    suffix = " [Y/n] " if default else " [y/N] "
    while True:
        try:
            ans = input(prompt + suffix).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.")
            sys.exit(1)

        if not ans:
            return default
        if ans in ("y", "yes"):
            return True
        if ans in ("n", "no"):
            return False
        print("Please respond with 'y' or 'n'.")


def unique_preserve_order(s, sep):
    # s = "B AND B AND A" -> "B AND A"
    return sep.join(dict.fromkeys(s.split(sep)))

# =========================
# Reading previous GPT JSONs
# =========================

def read_gpt_response(in_file):
    try:
        with in_file.open("r", encoding="utf-8") as f:
            response = json.load(f)
    except Exception as e:
        raise RuntimeError(f"Failed reading JSON: {in_file} ({e})") from e

    try:
        if "body" in response:
            data_text = response["body"]["output"][1]["content"][0]["text"]
        elif "response" in response:
            data_text = response["response"]["body"]["output"][1]["content"][0]["text"]
        else:
            print(f"Error reading JSON - no 'body' or 'response' main key found in {in_file}")
            return {}
        data = json.loads(data_text)
    except Exception as e:
        print(f"Failed reading JSON: {in_file} ({e})")
        return {}

    return data


def any_mpo(d):
    """
    Return True if there is at least one treatment with is_MPO == Yes.
    """
    return any(
        treatment.get("is_MPO") == "Yes"
        for patient in d.get("patients", [])
        for treatment in patient.get("treatments", [])
    )


def any_match(d, field, value):
    """
    Return 'Yes' if any item in d['patients'][i]['treatments'][j] has
    treatment[field] == value; otherwise 'No'.

    - Ignores malformed entries (wrong types / missing keys)
    - Does exact equality comparison
    """
    patients = d.get("patients")
    if not isinstance(patients, list):
        return "No"

    for patient in patients:
        if not isinstance(patient, dict):
            continue
        treatments = patient.get("treatments")
        if not isinstance(treatments, list):
            continue
        for treatment in treatments:
            if not isinstance(treatment, dict):
                continue
            if treatment.get(field) == value:
                return "Yes"

    return "No"


# =========================
# External metadata helpers
# =========================

"""def get_doi_from_title(title):
    url = "https://api.crossref.org/works"
    params = {"query.title": title, "rows": 1}

    try:
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        items = r.json()["message"]["items"]
    except Exception as e:
        print(f"!!!! error in connecting to {url} for {title}: {e}")
        return "N/A"

    if not items:
        return "N/A"

    return items[0].get("DOI", "N/A")"""

def get_doi_from_title(title, max_retries=5):

    print('..getting a doi here...')
    url = "https://api.crossref.org/works"

    params = {
        "query.title": title,
        "rows": 1,
        "mailto": "YOUR_EMAIL@ki.se",
    }

    headers = {
        "User-Agent": "PrOCaRe/1.0 (mailto:YOUR_EMAIL@ki.se)"
    }

    for attempt in range(max_retries):
        try:
            r = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=20,
            )

            if r.status_code == 429:
                retry_after = r.headers.get("Retry-After")

                if retry_after:
                    wait = float(retry_after)
                else:
                    wait = min(60, 2 ** attempt) + random.uniform(0, 1)

                print(
                    f"Crossref rate limited. "
                    f"Waiting {wait:.1f}s before retry..."
                )
                time.sleep(wait)
                continue

            r.raise_for_status()

            items = r.json()["message"]["items"]

            if not items:
                return "N/A"

            return items[0].get("DOI", "N/A")

        except requests.RequestException as e:
            if attempt == max_retries - 1:
                print(
                    f"!!!! Crossref lookup failed for {title}: {e}"
                )
                return "N/A"

            wait = min(60, 2 ** attempt) + random.uniform(0, 1)
            time.sleep(wait)



"""def get_year_from_doi(doi):

    url = f"https://api.crossref.org/works/{doi}"

    try:
        r = requests.get(url, timeout=30)
        if r.status_code != 200:
            return "N/A"

        data = r.json()["message"]

        if "issued" in data:
            return data["issued"]["date-parts"][0][0]

        if "published-print" in data:
            return data["published-print"]["date-parts"][0][0]

        if "published-online" in data:
            return data["published-online"]["date-parts"][0][0]
    except Exception as e:
        print(f"!!! issue getting year for {doi}: {e}")
        return "N/A"

    return "N/A"
    """


def get_year_from_doi(doi, max_retries=3):

    print('..getting a year here...')

    if not doi or doi == "N/A":
        return "N/A"

    # Crossref expects only the DOI, not https://doi.org/...
    doi = doi.strip()
    doi = doi.removeprefix("https://doi.org/")
    doi = doi.removeprefix("http://doi.org/")
    doi = doi.removeprefix("doi:")

    url = f"https://api.crossref.org/works/{doi}"

    for attempt in range(max_retries):
        try:
            r = requests.get(url, timeout=30)

            if r.status_code == 404:
                return "N/A"

            if r.status_code == 429 or 500 <= r.status_code < 600:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return "N/A"

            r.raise_for_status()

            data = r.json()["message"]

            for field in ["issued", "published-print", "published-online"]:
                if field in data:
                    return data[field]["date-parts"][0][0]

            return "N/A"

        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout
        ) as e:
            if attempt < max_retries - 1:
                print(
                    f"Crossref connection issue for {doi}; "
                    f"retrying ({attempt + 1}/{max_retries})"
                )
                time.sleep(2 ** attempt)
                continue

            print(f"!!! issue getting year for {doi}: {e}")
            return "N/A"

        except requests.exceptions.RequestException as e:
            print(f"!!! issue getting year for {doi}: {e}")
            return "N/A"

        except (KeyError, IndexError, TypeError, ValueError) as e:
            print(f"!!! malformed Crossref response for {doi}: {e}")
            return "N/A"

    return "N/A"

# =========================
# Controlled vocabularies
# =========================

def load_oncotree_universe_terms(path: Path) -> List[str]:
    df = pd.read_csv(path, sep="\t")
    cols = ["level_1", "level_2", "level_3", "level_4", "level_5", "level_6", "level_7"]
    terms = df[cols].values.ravel("K")

    # remove blank/nan elements
    terms = [x for x in terms if x not in (None, "") and not (isinstance(x, float) and np.isnan(x))]

    unique_terms = sorted(set(str(x).strip() for x in terms if str(x).strip()))

    # Keep your original behavior: remove Other to avoid tempting the LLM.
    if "Other" in unique_terms:
        unique_terms.remove("Other")

    return unique_terms


def load_oncotree_organs(path: Path) -> List[str]:
    df = pd.read_csv(path, sep="\t")
    return sorted([e.strip() for e in set(df["level_1"]) if str(e).strip()])


def get_organ_conversion_d(path: Path) -> dict:
    df = pd.read_csv(path, sep="\t", dtype=str).fillna("")

    mapping = {}

    for _, row in df.iterrows():
        organ = row["level_1"].strip()
        # include the organ so we can map cancer types stated as organ in the manuscript
        if organ not in mapping:
            mapping[organ] = organ
        for level in [f"level_{i}" for i in range(2, 8)]:
            term = row[level].strip()
            if term:
                mapping[term] = organ

    # change CUP by hand
    for e in [
        "Cancer of Unknown Primary",
        "Cancer of Unknown Primary, NOS",
        "Small Cell Carcinoma of Unknown Primary",
        "Melanoma of Unknown Primary",
        "Head and Neck Squamous Cell Carcinoma of Unknown Primary",
    ]:
        mapping[e] = config.CUP

    return mapping


def load_ctcae_terms(path, sheet="CTCAE v5.0 Clean Copy", col="CTCAE Term"):
    df = pd.read_excel(path, sheet_name=sheet, engine="openpyxl")

    if col not in df.columns:
        raise ValueError(f"Column '{col}' not found in sheet '{sheet}'.")

    unique_terms = set(str(x).strip() for x in df[col].dropna().tolist())

    # Drop any empty strings just in case
    unique_terms.discard("")

    return unique_terms


def load_hemonc_terms(path):
    unique_terms = []

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            # Take text before the first "(" if present
            before_paren = line.split("(", 1)[0].strip()
            unique_terms.append(before_paren)

    return list(set(unique_terms))


def load_gene_terms(path):
    df = pd.read_csv(path, sep="\t")
    unique_terms = set(df[df["Status"] == "Approved"]["Approved symbol"])
    return unique_terms


def load_protein_terms(path):
    with open(path, "r", encoding="utf-8") as f:
        unique_terms = set([line.strip() for line in f if line.strip()])
    return unique_terms


def build_oncotree_mapping(tsv_path):
    mapping = {}

    with open(tsv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")

        required_cols = {"level_3", "level_4", "level_5", "level_6", "level_7"}
        missing = required_cols - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing required columns: {sorted(missing)}")

        for row in reader:
            level_3 = row.get("level_3", "").strip()

            if not level_3:
                continue

            for col in ["level_4", "level_5", "level_6", "level_7"]:
                term = row.get(col, "").strip()
                if term and term not in mapping:
                    mapping[term] = level_3

    return mapping


# =========================
# OpenAI / Azure OpenAI API helper
# =========================

def _get_env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or str(value).strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        print(f"WARNING -- environment variable {name}={value!r} is not an integer; using {default}")
        return default


def _get_env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None or str(value).strip() == "":
        return default
    try:
        return float(value)
    except ValueError:
        print(f"WARNING -- environment variable {name}={value!r} is not a float; using {default}")
        return default


def _is_probably_retryable_error(exc: Exception) -> bool:
    """
    Conservative retry filter for transient network/API failures.
    Unknown OpenAI SDK exceptions are treated as retryable because the goal
    of this batch script is robustness over long unattended runs.
    """
    retryable_types = (
        httpx.TimeoutException,
        httpx.ConnectError,
        httpx.NetworkError,
        httpx.RemoteProtocolError,
        httpx.ReadError,
        httpx.WriteError,
    )
    if isinstance(exc, retryable_types):
        return True

    status_code = getattr(exc, "status_code", None)
    if status_code in {408, 409, 429, 500, 502, 503, 504}:
        return True

    # OpenAI SDK errors are not all imported here to avoid version-specific imports.
    # Most errors during long batch jobs are transient, so retry by default.
    return True


def run_gpt5_api(
    prompt_text,
    reasoning_effort="minimal",  # minimal, low, medium, high
    max_attempts: int | None = None,
    timeout_s: float | None = None,
    max_output_tokens: int | None = None,
):
    """
    Call GPT-5 through Azure OpenAI Responses API and parse JSON output.

    Important changes compared with the previous version:
    - Does NOT call sys.exit() on connection errors.
    - Retries transient connection/API/JSON parsing failures with exponential backoff.
    - Raises a Python exception after repeated failure, so the caller exits non-zero and
      any checkpoint files remain usable.

    Environment overrides:
    - AZURE_OPENAI_API_KEY: required
    - AZURE_OPENAI_BASE_URL: default https://procare.services.ai.azure.com/openai/v1
    - OPENAI_MODEL: default gpt-5
    - OPENAI_TIMEOUT_S: default 1200
    - OPENAI_MAX_ATTEMPTS: default 8
    - OPENAI_MAX_OUTPUT_TOKENS: default 100000
    """
    load_dotenv()

    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("AZURE_OPENAI_API_KEY is not set. Check your .env file or shell environment.")

    base_url = os.getenv("AZURE_OPENAI_BASE_URL")
    if not base_url:
        raise RuntimeError("AZURE_OPENAI_BASE_URL is not set. ", "Check your .env file or shell environment.")
    model = os.getenv("OPENAI_MODEL", "gpt-5")
    timeout_s = timeout_s if timeout_s is not None else _get_env_float("OPENAI_TIMEOUT_S", 1200.0)
    max_attempts = max_attempts if max_attempts is not None else _get_env_int("OPENAI_MAX_ATTEMPTS", 8)
    max_output_tokens = (
        max_output_tokens
        if max_output_tokens is not None
        else _get_env_int("OPENAI_MAX_OUTPUT_TOKENS", 100000)
    )

    kwargs = {
        "model": model,
        "input": [
            {
                "role": "system",
                "content": [{"type": "input_text", "text": prompt_text}],
            },
        ],
        "text": {"format": {"type": "json_object"}},
        "reasoning": {"effort": reasoning_effort},
        "max_output_tokens": max_output_tokens,
    }

    last_error: Exception | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            with httpx.Client(timeout=httpx.Timeout(timeout_s)) as http_client:
                client = OpenAI(
                    base_url=base_url,
                    api_key=api_key,
                    http_client=http_client,
                )

                resp = client.responses.create(**kwargs)

            if resp.status != "completed":
                incomplete_details = getattr(resp, "incomplete_details", None)
                reason = getattr(incomplete_details, "reason", None)
                raise RuntimeError(
                    f"Response not complete; status={resp.status!r}, reason={reason!r}"
                )

            raw_output_d = resp.model_dump()

            try:
                output_text_d = json.loads(resp.output_text)
            except json.JSONDecodeError as e:
                preview = (resp.output_text or "")[:2000]
                raise RuntimeError(
                    "GPT response was not valid JSON. First 2000 chars:\n" + preview
                ) from e

            return raw_output_d, output_text_d

        except Exception as e:
            last_error = e
            retryable = _is_probably_retryable_error(e)
            print(f"  ! API call failed on attempt {attempt}/{max_attempts}: {repr(e)}")

            if attempt >= max_attempts or not retryable:
                break

            # Exponential backoff with jitter. Cap keeps it practical for long batch runs.
            wait_s = min(120.0, (2 ** attempt) + random.uniform(0, 3))
            print(f"  -> Retrying in {wait_s:.1f} seconds...")
            time.sleep(wait_s)

    raise RuntimeError(f"GPT API failed after {max_attempts} attempts") from last_error
