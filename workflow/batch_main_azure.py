#!/usr/bin/env python3
import argparse
import os, sys, json, uuid, pathlib, time, random, hashlib
import utils
from typing import List, Dict, Iterable, Literal, Optional
from dotenv import load_dotenv
from openai import OpenAI
from collections import Counter
from typing import Any
from pathlib import Path


# =========================
# -------- SDK CLIENT -----
# =========================
def client() -> OpenAI:
    load_dotenv()

    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    base_url = os.getenv("AZURE_OPENAI_BASE_URL")

    if not api_key:
        raise ValueError("AZURE_OPENAI_API_KEY is not defined")

    if not base_url:
        raise ValueError("AZURE_OPENAI_BASE_URL is not defined")

    return OpenAI(
        api_key=api_key,
        base_url=base_url,
    )

# =========================
# -------- UTIL -----------
# =========================
def ensure_dirs(dirs):
    for d in dirs:
        os.makedirs(d, exist_ok=True)

def load_json(path: str, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path: str, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

def append_jsonl(path: str, obj: dict):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

def chunked(seq: List[str], size: int):
    for i in range(0, len(seq), size):
        yield seq[i:i+size]

def custom_id_for(pdf_fp: str) -> str:
    stem = pathlib.Path(pdf_fp).stem
    return f"{stem}__{uuid.uuid5(uuid.NAMESPACE_URL, pdf_fp)}"

def out_path_from_custom_id(custom_id: str, out_dir: str) -> str:
    stem = custom_id.split("__", 1)[0]
    return str(pathlib.Path(out_dir) / f"{stem}.json")

def build_line(model: str, reasoning: str, verbosity: str, prompt_text: str, file_id: str, max_output_tokens: int) -> dict:
    body = {
        "model": model,
        "reasoning": {"effort": reasoning},
        "input": [
            {"role": "system", "content": [{"type": "input_text", "text": prompt_text}]},
            {"role": "user",   "content": [{"type": "input_file", "file_id": file_id}]},
        ],
        "max_output_tokens": max_output_tokens,
        "text": {"format": {"type": "json_object"}, "verbosity": verbosity},
    }
    return {"method": "POST", "url": "/v1/responses", "body": body}

def write_jsonl(lines: Iterable[dict], path: str):
    with open(path, "w", encoding="utf-8") as f:
        for obj in lines:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")

def read_jsonl(path: str) -> Iterable[dict]:
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)

# =========================
# --- NEW: Retry Helpers --
# =========================
RETRIABLE_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}

def _extract_http_status(e: Exception) -> Optional[int]:
    # Try a few common SDK patterns without importing SDK-specific error classes
    for attr in ("status", "status_code", "http_status", "code"):
        val = getattr(e, attr, None)
        if isinstance(val, int):
            return val
    # Heuristic fallback if the message contains a status-like token
    msg = str(e)
    for token in RETRIABLE_STATUS:
        if f"{token}" in msg:
            return int(token)
    return None

def _retry_after_seconds(e: Exception) -> Optional[float]:
    # If the SDK exposes headers, honor Retry-After
    headers = getattr(e, "headers", None)
    if isinstance(headers, dict):
        ra = headers.get("retry-after") or headers.get("Retry-After")
        if ra:
            try:
                return float(ra)
            except Exception:
                pass
    return None

def do_with_retries(fn, *, what: str, max_retries: int = 6, base_delay: float = 1.0, max_delay: float = 30.0):
    """
    Calls fn() with exponential backoff + jitter for transient errors (429/5xx incl. 504).
    Returns (ok, value_or_exception).
    """
    attempt = 0
    while True:
        try:
            val = fn()
            return True, val
        except Exception as e:
            status = _extract_http_status(e)
            transient = (status in RETRIABLE_STATUS) or any(
                s in str(e).lower()
                for s in ["timeout", "timed out", "connection reset", "temporarily unavailable"]
            )
            attempt += 1
            if not transient or attempt > max_retries:
                print(f"[{what}] giving up after {attempt} attempt(s): {e}")
                return False, e

            ra = _retry_after_seconds(e)
            if ra is not None:
                delay = max(ra, base_delay)  # obey minimum base
            else:
                # Exponential backoff with jitter
                delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
                delay = delay * (0.5 + random.random())  # jitter 0.5x–1.5x

            print(f"[{what}] transient error ({status or 'n/a'}): {e} — retrying in {delay:.1f}s (attempt {attempt}/{max_retries})")
            time.sleep(delay)

# =========================
# --- RESULT VALIDATION ---
# =========================
def validate_batch_response(obj):
    """Validate API success, completion and JSON syntax (not clinical correctness)."""
    if not isinstance(obj, dict):
        return False, "Batch result is not an object"
    if obj.get("error"):
        return False, f"API error: {error_to_text(obj['error'])}"
    response = obj.get("response")
    if not isinstance(response, dict):
        return False, "Missing response object"
    if response.get("status_code") != 200:
        return False, f"HTTP status {response.get('status_code')}"
    body = response.get("body")
    if not isinstance(body, dict):
        return False, "Missing response body"
    if body.get("error"):
        return False, f"Response error: {error_to_text(body['error'])}"
    if body.get("status") != "completed":
        return False, f"Model status: {body.get('status')}"
    if body.get("incomplete_details"):
        return False, f"Incomplete response: {body['incomplete_details']}"

    texts = []
    for item in body.get("output", []):
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        if item.get("status") not in (None, "completed"):
            return False, "Incomplete output message"
        for part in item.get("content", []):
            if isinstance(part, dict) and part.get("type") == "output_text":
                texts.append(part.get("text", ""))
    if not texts:
        return False, "No model output text found"
    try:
        extracted = json.loads("".join(texts))
    except (ValueError, TypeError) as exc:
        return False, f"Invalid extracted JSON: {exc}"
    if not isinstance(extracted, dict) or not extracted:
        return False, "Extracted JSON must be a nonempty object"
    return True, None


def is_valid_saved_output(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            obj = json.load(f)
        return validate_batch_response(obj)[0]
    except (OSError, ValueError, TypeError):
        return False


def get_reserved_custom_ids(existing_batches, c, outputs_dir):
    """Reserve jobs in active/undownloaded batches; release after processed download.

    Incomplete previous bookkeeping is an error, NOT a reason to resubmit
    blindly. A completed batch is released only if its reconciliation file
    exists; that file is written after all available output and errors have
    been fetched and parsed. Publications with valid saved outputs still skip.
    """
    reserved = set()
    for rec in existing_batches:
        input_jsonl = rec["input_jsonl"]
        if not os.path.isfile(input_jsonl):
            raise FileNotFoundError(f"Previous batch input missing: {input_jsonl}")
        batch_id = rec["batch_id"]
        ok, batch_or_exc = do_with_retries(
            lambda bid=batch_id: c.batches.retrieve(bid),
            what=f"status {batch_id}",
        )
        if not ok:
            raise RuntimeError(f"Cannot determine status of {batch_id}: {batch_or_exc}")
        status = batch_or_exc.status
        released = status in {"failed", "cancelled", "expired"}
        if status == "completed":
            report = os.path.join(outputs_dir, f"reconciliation_{batch_id}.json")
            released = os.path.isfile(report)
        if not released:
            for line in read_jsonl(input_jsonl):
                reserved.add(line["custom_id"])
    return reserved


# =========================
# -------- SUBMIT ---------
# =========================
def submit_batches(
    pdf_paths: List[str], prompt_text: str, shard_size: int, model: str,
    reasoning: str, verbosity: str, max_output_tokens: int,
    completion_window: str, out_dir: str, cache_dir: str,
    manifest_path: str, inputs_dir: str, batches_list_path: str,
    force_resubmit: bool = False, overwrite_pdf: bool = False,
) -> List[dict]:
    outputs_dir = os.path.join(cache_dir, "outputs")
    ensure_dirs([cache_dir, inputs_dir, out_dir, outputs_dir])
    if shard_size < 1:
        raise ValueError("shard_size must be positive")

    failed_uploads_log = os.path.join(cache_dir, "failed_uploads.jsonl")
    failed_batches_log = os.path.join(cache_dir, "failed_batches.jsonl")
    c = client()
    manifest: Dict[str, str] = load_json(manifest_path, {})
    existing_batches: List[dict] = load_json(batches_list_path, [])

    reserved_ids = (set() if force_resubmit else
                    get_reserved_custom_ids(existing_batches, c, outputs_dir))
    # Account for orphaned input JSONLs from earlier failed submissions too.
    used_indices = [int(b["shard_index"]) for b in existing_batches]
    used_indices += [int(p.stem.split("_")[-1])
                     for p in pathlib.Path(inputs_dir).glob("input_*.jsonl")
                     if p.stem.split("_")[-1].isdigit()]
    next_shard_idx = max(used_indices, default=-1) + 1
    # Deduplicate the current input list by stable per-path custom_id.
    eligible = []
    seen_ids = set()
    for pdf_fp in pdf_paths:
        cid = custom_id_for(pdf_fp)
        if cid in seen_ids:
            print(f"[skip duplicate input] {pdf_fp}")
            continue
        seen_ids.add(cid)
        out_fp = out_path_from_custom_id(cid, out_dir)
        if not overwrite_pdf and is_valid_saved_output(out_fp):
            print(f"[skip valid output] {pdf_fp}")
            continue
        if not force_resubmit and cid in reserved_ids:
            print(f"[skip pending batch] {pdf_fp}")
            continue
        if os.path.isfile(out_fp):
            print(f"[warning] Existing invalid output for {pdf_fp}; keeping it until a validated replacement is available")
        eligible.append(pdf_fp)

    def ensure_file(pdf_fp: str) -> Optional[str]:
        if pdf_fp in manifest:
            return manifest[pdf_fp]
        if not os.path.exists(pdf_fp):
            print(f"[skip missing input PDF] {pdf_fp}")
            return None
        name = pathlib.Path(pdf_fp).name
        size_mb = os.path.getsize(pdf_fp) / 1e6
        print(f"[upload] starting {name} ({size_mb:.1f} MB)...")

        def _do_upload():
            with open(pdf_fp, "rb") as f:
                return c.files.create(file=f, purpose="assistants")

        t0 = time.time()
        ok, res = do_with_retries(_do_upload, what=f"upload {name}")
        if not ok:
            append_jsonl(failed_uploads_log, {
                "pdf_path": pdf_fp, "error": str(res),
                "when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            })
            print(f"[upload] FAILED {name}: {res}")
            return None
        print(f"[upload] done {name} -> {res.id} in {time.time() - t0:.1f}s")
        manifest[pdf_fp] = res.id
        save_json(manifest_path, manifest)
        return res.id

    submitted = []
    idx = next_shard_idx
    for shard in chunked(eligible, shard_size):
        lines = []
        for pdf_fp in shard:
            file_id = ensure_file(pdf_fp)
            if file_id is None:
                continue
            line = build_line(model, reasoning, verbosity, prompt_text,
                              file_id, max_output_tokens)
            line["custom_id"] = custom_id_for(pdf_fp)
            lines.append(line)
        if not lines:
            idx += 1
            continue

        input_jsonl = os.path.join(inputs_dir, f"input_{idx:04d}.jsonl")
        if os.path.exists(input_jsonl):
            raise FileExistsError(f"Refusing to overwrite previous input: {input_jsonl}")
        write_jsonl(lines, input_jsonl)

        def _upload_jsonl():
            with open(input_jsonl, "rb") as f:
                return c.files.create(file=f, purpose="batch")

        ok, uploaded = do_with_retries(_upload_jsonl, what=f"upload shard {idx} jsonl")
        if not ok:
            append_jsonl(failed_batches_log, {
                "shard_index": idx, "stage": "input_jsonl_upload",
                "error": str(uploaded), "input_jsonl": input_jsonl,
            })
            idx += 1
            continue

        # Azure Foundry's documented batch create endpoint is /chat/completions;
        # Azure reads the actual /v1/responses request URLs from the JSONL.
        # Do not change this to /v1/responses without checking your deployment.
        def _create_batch():
            return c.batches.create(
                input_file_id=uploaded.id,
                endpoint="/chat/completions",
                completion_window=completion_window,
                metadata={"shard_index": str(idx), "count": str(len(lines))},
            )

        # Batch creation is not automatically retried: after a network timeout
        # the server might have created it, causing duplicate paid jobs.
        try:
            batch = _create_batch()
        except Exception as exc:
            append_jsonl(failed_batches_log, {
                "shard_index": idx, "stage": "batches.create",
                "error": str(exc), "input_file_id": uploaded.id,
                "input_jsonl": input_jsonl,
                "note": "Check Azure portal before resubmitting; creation may have succeeded",
            })
            print(f"[submit] UNKNOWN/FAILED shard {idx}: {exc}")
            raise RuntimeError(
                "Batch creation failed or timed out. Check Azure portal for a "
                "created batch before trying again. Input JSONL preserved."
            ) from exc

        rec = {
            "batch_id": batch.id, "shard_index": idx, "items": len(lines),
            "input_file_id": uploaded.id, "input_jsonl": input_jsonl,
            "prompt_sha256": hashlib.sha256(prompt_text.encode()).hexdigest(),
            "model": model, "reasoning": reasoning, "verbosity": verbosity,
            "max_output_tokens": max_output_tokens,
        }
        existing_batches.append(rec)
        save_json(batches_list_path, existing_batches)
        submitted.append(rec)
        print(f"[submitted] shard={idx} batch_id={batch.id} items={len(lines)}")
        idx += 1
    return submitted

# =========================
# -------- STATUS ---------
# =========================
def status_all(batch_ids):
    c = client()

    for batch_id in batch_ids:
        try:
            b = c.batches.retrieve(batch_id)
        except Exception as e:
            print(f"[status] ERROR retrieving {batch_id}: {e}")
            continue

        total = getattr(b.request_counts, "total", 0) if getattr(b, "request_counts", None) else 0
        completed = getattr(b.request_counts, "completed", 0) if getattr(b, "request_counts", None) else 0
        failed = getattr(b.request_counts, "failed", 0) if getattr(b, "request_counts", None) else 0

        print(
            f"[status] {batch_id}: {b.status} "
            f"(total={total}, completed={completed}, failed={failed}, "
            f"output_file_id={getattr(b, 'output_file_id', None)}, "
            f"error_file_id={getattr(b, 'error_file_id', None)})"
        )

# =========================
# -------- DOWNLOAD -------
# =========================
def error_to_text(value: Any) -> str:
    """Convert any Azure/OpenAI error representation into readable text."""
    if value is None:
        return "Unknown error"

    if isinstance(value, str):
        return value

    if isinstance(value, dict):
        # Prefer the human-readable message while retaining useful metadata.
        message = value.get("message")
        code = value.get("code")
        param = value.get("param")

        parts = []
        if code:
            parts.append(f"code={code}")
        if message:
            if isinstance(message, str):
                parts.append(message)
            else:
                parts.append(
                    json.dumps(message, sort_keys=True, ensure_ascii=False)
                )
        if param:
            parts.append(f"param={param}")

        if parts:
            return " | ".join(parts)

        return json.dumps(value, sort_keys=True, ensure_ascii=False)

    if isinstance(value, list):
        return json.dumps(value, sort_keys=True, ensure_ascii=False)

    return str(value)


def summarize_error_jsonl(path: str | Path) -> None:
    messages: Counter[str] = Counter()
    malformed_lines = 0

    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                malformed_lines += 1
                print(
                    f"[warning] Invalid JSON in error file at line "
                    f"{line_number}: {exc}"
                )
                continue

            # Common Batch API shape:
            # {"custom_id": ..., "response": {...}, "error": {...}}
            error = record.get("error")

            # Some errors may instead be inside response.body.error.
            if error is None:
                response = record.get("response") or {}
                body = response.get("body") or {}
                error = body.get("error")

            messages[error_to_text(error)] += 1

    print("[error summary]")
    for message, count in messages.most_common():
        print(f"  {count} × {message}")

    if malformed_lines:
        print(f"  {malformed_lines} malformed JSONL line(s)")


def download_one(batch_id: str, out_dir: str, outputs_dir: str,
                 input_jsonl: str):
    ensure_dirs([outputs_dir, out_dir])
    c = client()
    ok, b = do_with_retries(lambda: c.batches.retrieve(batch_id),
                            what=f"status {batch_id}")
    if not ok:
        print(f"[status] ERROR retrieving {batch_id}: {b}")
        return
    print(f"[status] {batch_id}: {b.status}")
    if b.status != "completed":
        print(f"[skip] batch {batch_id} not completed yet.")
        return

    # Do not mark this batch reconciled unless *all available* remote files
    # were retrieved, parsed and written successfully.
    output_path = os.path.join(outputs_dir, f"output_{batch_id}.jsonl")
    error_path = os.path.join(outputs_dir, f"errors_{batch_id}.jsonl")
    report_path = os.path.join(outputs_dir, f"reconciliation_{batch_id}.json")
    if os.path.exists(report_path):
        os.remove(report_path)  # invalidate prior report until fresh audit succeeds

    for kind, file_id, local_path in (
        ("output", getattr(b, "output_file_id", None), output_path),
        ("error", getattr(b, "error_file_id", None), error_path),
    ):
        if file_id:
            ok, result = do_with_retries(
                lambda fid=file_id: c.files.content(fid),
                what=f"download {kind} for {batch_id}",
            )
            if not ok:
                print(f"[download] FAILED {kind} for {batch_id}: {result}")
                return
            data = result.read() if hasattr(result, "read") else result
            tmp = local_path + ".tmp"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, local_path)
        elif os.path.exists(local_path):
            # Never reuse stale output from an earlier download attempt.
            os.remove(local_path)

    if os.path.exists(error_path):
        summarize_error_jsonl(error_path)
    if not os.path.exists(input_jsonl):
        print(f"[reconcile] Missing original input: {input_jsonl}")
        return

    try:
        submitted = [row["custom_id"] for row in read_jsonl(input_jsonl)]
    except (ValueError, KeyError) as exc:
        print(f"[reconcile] Bad input JSONL: {exc}")
        return
    expected = set(submitted)
    if len(expected) != len(submitted):
        print("[reconcile] WARNING duplicate IDs in original input file")
        return

    successes = set()
    failures = {}
    malformed = 0
    unknown = set()
    duplicates = set()
    seen = set()
    invalid_records = []

    # Parse BOTH JSONL files: API-level errors often appear only in errors_*.jsonl.
    for path in (output_path, error_path):
        if not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            for lineno, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                except ValueError as exc:
                    malformed += 1
                    print(f"[parse] bad JSON {path}:{lineno}: {exc}")
                    continue
                if not isinstance(obj, dict):
                    malformed += 1
                    continue
                cid = obj.get("custom_id")
                if not isinstance(cid, str) or cid not in expected:
                    unknown.add(str(cid))
                    continue
                if cid in seen:
                    duplicates.add(cid)
                    failures[cid] = "Duplicate batch response"
                    continue
                seen.add(cid)
                valid, reason = validate_batch_response(obj)
                if not valid:
                    failures[cid] = reason
                    invalid_records.append({"custom_id": cid, "batch_id": batch_id,
                                            "reason": reason, "response": obj})
                    print(f"[INVALID] {cid}: {reason}")
                    continue
                out_path = out_path_from_custom_id(cid, out_dir)
                if is_valid_saved_output(out_path):
                    print(f"[keep existing valid output] {out_path}")
                else:
                    # Invalid historical outputs are overwritten only by validated ones.
                    save_json(out_path, obj)
                successes.add(cid)

    for cid in duplicates:
        successes.discard(cid)
    missing = expected - seen
    # Generate invalid report from scratch rather than append on repeated downloads.
    invalid_path = os.path.join(outputs_dir, f"invalid_{batch_id}.jsonl")
    write_jsonl(invalid_records, invalid_path)
    report = {
        "batch_id": batch_id,
        "submitted": len(expected),
        "valid": len(successes),
        "invalid": len(failures),
        "missing": len(missing),
        "malformed_lines": malformed,
        "unknown_ids": sorted(unknown),
        "duplicate_ids": sorted(duplicates),
        "failed_or_invalid": failures,
        "missing_ids": sorted(missing),
        "valid_ids": sorted(successes),
    }
    print(f"[reconcile] submitted={len(expected)} valid={len(successes)} "
          f"invalid={len(failures)} missing={len(missing)} "
          f"malformed_lines={malformed} unknown_ids={len(unknown)}")

    # If some output records cannot be matched or parsed, do not release jobs
    # automatically: a human should review before resubmission.
    if malformed or unknown or duplicates:
        print("[reconcile] WARNING: unresolved record irregularities; "
              "batch stays reserved until reviewed")
        save_json(report_path + ".needs_review", report)
        return
    save_json(report_path, report)
    if failures or missing:
        print("[reconcile] ATTENTION: failed/missing publications can be retried "
              "on a later submit run; valid ones will be skipped")

# =========================
# -------- MAIN -----------
# =========================
def main():
    parser = argparse.ArgumentParser(
        description="Submit, check or download PrOCaRe Azure OpenAI batch jobs."
    )
    parser.add_argument(
        "mode",
        choices=("submit", "status", "download"),
        help="Batch operation to perform",
    )
    args = parser.parse_args()
    MODE = args.mode
    FORCE_RESUBMIT = False
    OVERWRITE_PDF = False

    PROMPT_FILE = "./prompts/procare_prompt_v2.4.txt"

    MODEL = "gpt-5-batch" #"gpt-5"
    MAX_OUTPUT_TOKENS = 25000
    VERBOSITY = "low"
    REASONING_EFFORT = "medium"
    COMPLETION_WINDOW: Literal["24h"] = "24h"

    SHARD_SIZE = 250  # jobs per batch

    MAIN_DIR = "."   # master folder
    PDF_LIST_FILE = f"{MAIN_DIR}/pdf_list.txt" # txt containing the to-analyse-PDF file paths
    OUT_DIR = f"{MAIN_DIR}/responses"
    CACHE_DIR = f"{MAIN_DIR}/.batch_cache"
    MANIFEST_PATH = f"{CACHE_DIR}/file_manifest.json"
    INPUTS_DIR = f"{CACHE_DIR}/inputs"
    OUTPUTS_DIR = f"{CACHE_DIR}/outputs"
    BATCHES_LIST = f"{MAIN_DIR}/batches.json"

    if not utils.confirm("This will run the API batch call in <<'{0}'>> mode. Continue?".format(MODE), default=False):
        print("Cancelled.")
        sys.exit(1)
    print("Ok, proceeding...")

    # load env vars from .env
    load_dotenv()

    if MODE == "submit":
        ensure_dirs([CACHE_DIR, INPUTS_DIR, OUTPUTS_DIR, OUT_DIR])
        pdf_paths = [ln.strip() for ln in open(PDF_LIST_FILE, "r", encoding="utf-8") if ln.strip()]
        prompt_text = open(PROMPT_FILE, "r", encoding="utf-8").read()

        submitted = submit_batches(
            pdf_paths=pdf_paths,
            prompt_text=prompt_text,
            shard_size=SHARD_SIZE,
            model=MODEL,
            reasoning=REASONING_EFFORT,
            verbosity=VERBOSITY,
            max_output_tokens=MAX_OUTPUT_TOKENS,
            completion_window=COMPLETION_WINDOW,
            out_dir=OUT_DIR,
            cache_dir=CACHE_DIR,
            manifest_path=MANIFEST_PATH,
            inputs_dir=INPUTS_DIR,
            batches_list_path=BATCHES_LIST,
            force_resubmit=FORCE_RESUBMIT,
            overwrite_pdf=OVERWRITE_PDF
        )
        print("\n== Submitted batches ==")
        for b in submitted:
            print(f"batch_id={b['batch_id']} shard={b['shard_index']} items={b['items']}")
        print(f"\nSaved batch list to {BATCHES_LIST}")

    elif MODE == "status":
        batches = load_json(BATCHES_LIST, [])
        if not batches:
            raise SystemExit("No batches recorded yet. Run 'python batch_main_azure.py submit' first.")
        batch_ids = [rec["batch_id"] for rec in batches]
        status_all(batch_ids)

    elif MODE == "download":
        batches = load_json(BATCHES_LIST, [])
        if not batches:
            raise SystemExit("No batches recorded yet. Run 'python batch_main_azure.py submit' first.")
        for rec in batches:
            download_one(rec["batch_id"], OUT_DIR, OUTPUTS_DIR, rec["input_jsonl"])


if __name__ == "__main__":

    main()

