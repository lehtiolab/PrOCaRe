# PrOCaRe LLM extraction and normalization workflow

This directory contains a **small demonstration** of the workflow used to extract structured clinical data from published case-report PDFs and subsequently normalize selected fields. It is separate from the figure/table analyses in [`manuscript/`](../manuscript/README.md).

The processing order is:

1. `batch_main_azure.py`: submit PDFs to **Azure OpenAI Batch**, check their status, and download raw JSON responses.
2. `normalization_llm.py`: read the extracted JSON responses, collect eligible terms, and use **synchronous Azure OpenAI Responses API calls** to harmonize cancer types, drugs, drug classes, adverse events and biomarker measurements.
3. A further workflow script is expected from the author and is **not included yet**.

**Scope and cost:** These steps demonstrate execution of the extraction/normalization pipeline on sample PDFs; they do not rebuild the full PrOCaRe knowledge base, regenerate the historical analysis cohort, or guarantee identical outputs. Both scripts may incur Azure API charges. The Batch API is asynchronous; status checks and downloads happen after submission.

## Requirements and API compatibility

- Python **3.10 or later**.
- An **Azure OpenAI** resource, API key, resource endpoint, and appropriate permissions and quotas.
- A **batch-enabled model deployment** supporting file input/PDFs, the Responses API and the requested model parameters, plus a compatible synchronous model deployment for normalization. The batch deployment name configured in `batch_main_azure.py` is `gpt-5-batch`; the normalization model is read from `OPENAI_MODEL`.
- Network access to the Azure resource. Processing PDFs may have costs and permissions/licensing implications; use sample PDFs only where processing is permitted.

The code was developed for an institutional Azure OpenAI deployment. The bundled `batch_main_azure.py` is **Azure-specific**, even though it uses the standard OpenAI Python SDK. Within each JSONL batch it sends requests to `/v1/responses`, but creates the batch using `endpoint="/chat/completions"`. This is intentional and follows Microsoft's [Azure Batch API documentation](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/batch), which says the input file determines the API for each request. The script also uploads PDFs as files, and uses Azure file and batch retrieval endpoints.

**Other providers, including the standard OpenAI API, have not been tested or validated with this implementation.** They may have different model names, file handling, batch creation requirements and response formats. Provider support would require implementation changes and independent testing; a compatible-looking base URL alone is insufficient.

## Files

| Path | Description |
| --- | --- |
| `batch_main_azure.py` | PDF uploads, JSONL batch submission, status checking, result retrieval and validation |
| `normalization_llm.py` | Term extraction and LLM-assisted terminology normalization |
| `utils.py` | Shared helpers, including JSON parsing, taxonomy loaders and synchronous Azure API calls |
| `config.py` | Required for normalization and `utils.py` |
| `requirements.txt` | Python dependencies for both workflow scripts and `utils.py` |
| `.env.example` | Credential and model configuration template; do not commit real credentials |
| `pdf_list.txt` | Relative paths to the pdf-files in `sample_pdfs/`|
| `sample_pdfs/` | Randomly selected publications with Creative Commons Attribution licenses |
| `prompts/` | Extraction and normalization prompt templates |
| `target_taxonomies/` | OncoTree, HemOnc and CTCAE source vocabularies |
| `responses/` | Created by extraction download: raw validated JSON responses |
| `.batch_cache/`, `batches.json` | Batch input JSONLs, server IDs, status/reconciliation records |
| `other_results/gpt_harm_tmp/` | Outputs written by normalization; generated locally |

## 1. Set up Python

Clone the repository if you have not already:

```bash
git clone https://github.com/lehtiolab/PrOCaRe.git
```

Run all commands below with **`workflow/` as the working directory**. After cloning, on Windows `cmd.exe`:

```cmd
cd PrOCaRe\workflow
py -3.10 -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

On Linux (bash), from the directory containing the cloned repository:

```bash
cd PrOCaRe/workflow
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

The two sets of instructions are alternatives; do not mix the Windows and Linux activation commands.

## 2. Configure access

Copy `.env.example` to `.env` inside `workflow/`, then replace all placeholders with your own **Azure OpenAI** resource URL, API key, and deployment name(s).

Windows:

```cmd
copy .env.example .env
```

Linux:

```bash
cp .env.example .env
```

The batch script reads `AZURE_OPENAI_API_KEY` and `AZURE_OPENAI_BASE_URL`. The normalization helper reads the **different** names `OPENAI_API_KEY`, `OPENAI_BASE_URL` and `OPENAI_MODEL`, so both sets are needed unless the code is refactored. `.env` is ignored by Git; **never commit real credentials**.

The Azure Batch deployment is selected by the `MODEL` constant near the bottom of `batch_main_azure.py` (`gpt-5-batch` by default). Set it to your *own deployment's name*, which may differ from the model's public name.

## 3. Submit, check status, and download extracted JSON

The `MODE` setting near the end of `batch_main_azure.py` is **edited in the script**, not supplied as a command-line argument:

```python
MODE = "submit"  # change to "status" or "download" for later steps
SHARD_SIZE = 250   # upper bound on PDFs per batch; not a number of required PDFs
```

With `MODE = "submit"` and the working directory set to `workflow/`:

```bash
python batch_main_azure.py
```

Answer `y` to the confirmation prompt only when ready for billable API submissions. The script uploads the listed PDFs, creates a batch and saves its IDs and input JSONLs in `batches.json` and `.batch_cache/`.

After submission, set `MODE = "status"` and rerun the same command to inspect progress. Once the service reports completion, set `MODE = "download"` and rerun it to fetch and validate JSON responses. Outputs are saved under `responses/`. The script saves reconciliation records to detect failed, missing and malformed results; inspect these before rerunning or retrying failed jobs. **Do not delete `batches.json` or `.batch_cache/` while batches are active**, as these records help avoid duplicate submissions and charges.

On the first run, cancellation at the confirmation prompt is a safe way to verify that the script starts without submitting jobs.

## 4. Normalize extracted data

`normalization_llm.py` reads JSON responses from `workflow/responses/` (patched from historical absolute directories) and creates harmonization dictionaries under `other_results/gpt_harm_tmp/`. It uses the supplied `prompts/` templates and the vocabularies in `target_taxonomies/`.

Run from `workflow/`:

```bash
python normalization_llm.py
```

`APPEND = True` means existing normalization dictionaries may be loaded and extended. Start with a clean output directory when independently testing, or preserve existing results and state intentionally.
