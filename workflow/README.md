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
- A **batch-enabled model deployment** supporting file input/PDFs, the Responses API and the requested model parameters, plus a compatible synchronous model deployment for normalization. The batch deployment name configured in `batch_main_azure.py` is `gpt-5-batch`; normalization uses the model configured in the shared API helper (defaulting to `gpt-5`, with an optional `OPENAI_MODEL` override).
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

In `workflow/`, create `.env` (for example by copying `.env.example`) and enter the **two required** Azure settings:

```dotenv
AZURE_OPENAI_API_KEY=your-azure-api-key
AZURE_OPENAI_BASE_URL=https://your-resource.services.ai.azure.com/openai/v1
```

On Windows (`cmd.exe`), copy the example using `copy .env.example .env`; on Linux use `cp .env.example .env`. The URL above illustrates the shape of an endpoint, not a universal endpoint; use the URL supplied by your own Azure resource. Keep `.env` out of Git (it contains credentials). Two settings suffice for the user's tested configuration; other settings are optional because code defaults exist.

### Environment variables and defaults

The table reflects `batch_main_azure.py` supplied with this update and the normalization/helper code from the earlier repository snapshot. **The latest `utils.py` and `config.py` were not provided with this update:** confirm the helper names/defaults against your current copies before publishing, especially because the older helper used `OPENAI_API_KEY` and `OPENAI_BASE_URL`, whereas your working version has been updated to use their `AZURE_OPENAI_` equivalents.

| Variable | Used by | Purpose | Default when unset |
| --- | --- | --- | --- |
| `AZURE_OPENAI_API_KEY` | Extraction; updated normalization helper | Azure API authentication | **Required; no default** |
| `AZURE_OPENAI_BASE_URL` | Extraction; updated normalization helper | Azure OpenAI API base URL | **Required for extraction; no default** |
| `OPENAI_MODEL` | Normalization API helper (earlier snapshot) | Synchronous model/deployment name | `gpt-5` |
| `OPENAI_TIMEOUT_S` | Normalization API helper (earlier snapshot) | API timeout in seconds | `1200` |
| `OPENAI_MAX_ATTEMPTS` | Normalization API helper (earlier snapshot) | Maximum API retry attempts | `8` |
| `OPENAI_MAX_OUTPUT_TOKENS` | Normalization API helper (earlier snapshot) | Maximum model output tokens | `100000` |
| `PROCARE_BATCH_SIZE` | `normalization_llm.py` | Terms requested per normalization batch | `config.BATCH_SIZE` (from `config.py`, value not verified here) |
| `PROCARE_SAFE_MAX_BATCH_SIZE` | `normalization_llm.py` | Upper cap applied to requested normalization batch size | `150` |

**Other execution parameters are constants, not environment variables.** In `batch_main_azure.py`, the default Azure batch deployment is `MODEL = "gpt-5-batch"`, `SHARD_SIZE = 250` PDFs per batch, `REASONING_EFFORT = "medium"`, `VERBOSITY = "low"`, `MAX_OUTPUT_TOKENS = 25000`, and `COMPLETION_WINDOW = "24h"`. The number of PDFs actually submitted is determined by `pdf_list.txt`, not `SHARD_SIZE`.

The `OPENAI_*` names above (apart from the two required `AZURE_OPENAI_*` settings) refer to optional model and retry controls in the older normalization helper. If your latest `utils.py` also renamed those optional controls, update this table to match before releasing the repository.

## 3. Submit, check status, and download extracted JSON

From `workflow/`, use the three command-line subcommands

```bash
python batch_main_azure.py submit
python batch_main_azure.py status
python batch_main_azure.py download
```

- Run `submit` first. The script asks for confirmation before contacting Azure; answer `y` only when ready for billable API requests. It reads paths from `pdf_list.txt`, uploads the listed PDFs, creates asynchronous batches, and saves their IDs and request JSONLs in `batches.json` and `.batch_cache/`.
- Use `status` to check progress. This is an asynchronous service: completion may not be immediate, and repeating `status` does not itself rerun extraction.
- After a batch reports completion, use `download` to retrieve and validate its responses. Per-PDF JSON output is saved in `responses/`. The batch reconciliation files in `.batch_cache/outputs/` record valid, invalid, missing, and malformed responses.

**Do not remove `batches.json` or `.batch_cache/` while batches are active**, because the saved bookkeeping helps avoid duplicate billable submissions.


## 4. Normalize extracted data

After successfully downloading responses, run from `workflow/`:

```bash
python normalization_llm.py
```

The script reads per-publication JSON results from `responses/`, selects eligible PrOCaRe cases, collects terms from the extracted clinical data and creates **harmonization dictionaries** in `other_results/gpt_harm_tmp/`. It uses prompts from `prompts/` and controlled vocabularies from `target_taxonomies/` (including OncoTree, HemOnc and CTCAE) to map free-text expressions into standardized terms. Normalization uses synchronous API calls and may incur charges.

Expected final dictionary filenames for the supplied code are:

| Output file in `other_results/gpt_harm_tmp/` | What it maps |
| --- | --- |
| `gpt_cancer_harmonization.tsv` | Original cancer descriptions to OncoTree-standardized terms |
| `gpt_drug_harmonization.tsv` | Drug names to standardized HemOnc drug terms |
| `gpt_drug_class_harmonization.tsv` | Drugs to treatment categories |
| `gpt_ae_harmonization.tsv` | Adverse-event descriptions to CTCAE terms |
| `gpt_biom_harmonization.tsv` | Biomarker measurement descriptions to harmonized descriptions |

The organ-harmonization step is commented out in the supplied code, so `gpt_organ_harmonization.tsv` is **not** expected from this run. Some dictionary files may contain only a header if no new terms require mapping. Companion `.log` files and temporary `.partial.tsv` checkpoints may also be created. The TSV columns are `original_term` and `standarized_term` (the spelling is preserved from the code because downstream scripts may depend on it).

**To verify the effect:** open one of the TSVs and compare its two columns side by side. Each row represents an original extracted expression and its standardized mapping; rows where the two values differ show explicit harmonization. For example, in Excel you can filter rows for which `original_term` differs from `standarized_term`. A command-line check using pandas is shown below:

```bash
python -c "import pandas as pd; p='other_results/gpt_harm_tmp/gpt_cancer_harmonization.tsv'; df=pd.read_csv(p,sep='	',dtype=str).fillna(''); print(df[df['original_term'] != df['standarized_term']].head(20).to_string(index=False))"
```

This step **creates mapping dictionaries**; it does not, by itself, replace values inside the downloaded `responses/*.json` files or produce a fully normalized patient-level dataset. Later workflow stages can apply the mappings. The console logs report processed term counts and mapping status; this confirms execution but not the clinical correctness of every mapping.

In the supplied code, `APPEND = True`: if a dictionary exists, previously mapped terms are reused and only new terms are submitted for normalization. Reusing the same output directory can therefore change which terms receive new API calls. Keep the output folders and logs for traceability; use a clean, separate directory only when intentionally performing an independent fresh run.
