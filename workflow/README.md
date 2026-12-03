# PrOCaRe LLM extraction and normalization workflow

This directory contains a **small demonstration** of the workflow used to extract structured clinical data from published case-report PDFs and subsequently normalize selected fields. It is separate from the figure/table analyses in [`manuscript/`](../manuscript/README.md).

The processing order is:

1. `batch_main_azure.py`: submit PDFs to **Azure OpenAI Batch**, check their status, and download raw JSON responses.
2. `normalization_llm.py`: read the extracted JSON responses, collect eligible terms, and use **synchronous Azure OpenAI Responses API calls** to harmonize cancer types, drugs, drug classes, adverse events and biomarker measurements.
3. `normalization.py`: apply the harmonization dictionaries and deterministic rules to the raw extracted JSONs, producing **final normalized JSON records**.

**Scope and cost:** These steps demonstrate execution of the extraction/normalization pipeline on sample PDFs; they do not rebuild the full PrOCaRe knowledge base, nor guarantee identical outputs. Steps 1 and 2 may incur Azure API charges. The Batch API is asynchronous; status checks and downloads happen after submission.

## Requirements and API compatibility

- Python **3.10 or later**.
- An **Azure OpenAI** resource, API key, resource endpoint, and appropriate permissions and quotas.
- A **batch-enabled model deployment** supporting file input/PDFs, the Responses API and the requested model parameters, plus a compatible synchronous model deployment for normalization. The batch deployment name configured in `batch_main_azure.py` is `gpt-5-batch`; normalization uses the model configured in the shared API helper (defaulting to `gpt-5`, with an optional `OPENAI_MODEL` override).
- Network access to the Azure resource. Processing PDFs may have costs and permissions/licensing implications.

The code is developed for an institutional Azure OpenAI deployment. The bundled `batch_main_azure.py` is **Azure-specific**, even though it uses the standard OpenAI Python SDK. Within each JSONL batch it sends requests to `/v1/responses`, but creates the batch using `endpoint="/chat/completions"`. This is intentional and follows Microsoft's [Azure Batch API documentation](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/batch), which says the input file determines the API for each request. The script also uploads PDFs as files, and uses Azure file and batch retrieval endpoints.

**Other providers, including the standard OpenAI API, have not been tested or validated with this implementation.** They may have different model names, file handling, batch creation requirements and response formats. Provider support would require implementation changes and independent testing; a compatible-looking base URL alone is insufficient.

## Directory structure

```text
workflow/
├── README.md
├── requirements.txt
├── .env.example
├── batch_main_azure.py          # Step 1: extraction via Azure Batch
├── normalization_llm.py         # Step 2: generate harmonization dictionaries
├── normalization.py             # Step 3: apply mappings and write final JSONs
├── utils.py                     # Shared utilities
├── config.py                    # Shared schema and configuration constants
├── pdf_list.txt                 # Paths to input PDFs
├── sample_pdfs/                 # Sample case-report PDFs
├── prompts/                    # Extraction and normalization prompts
├── target_taxonomies/          # OncoTree, HemOnc and CTCAE vocabularies
├── responses/                  # Generated raw JSON responses (ignored by Git)
├── other_results/
│   └── gpt_harm_tmp/            # Generated harmonization TSVs and logs
├── normalized_responses/       # Generated final normalized JSONs
│   └── _noMPO/                 # Noneligible original JSON responses
├── .batch_cache/               # Generated batch requests and records
└── batches.json                # Generated batch bookkeeping
```

The generated directories and `batches.json` are local run artifacts and are excluded by `.gitignore`. Their absence in a fresh clone is normal; the scripts create them as needed.

## 1. Set up Python

Clone the repository:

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

## 2. Configure access

In `workflow/`, create `.env` (for example by copying `.env.example`) and enter the **two required** Azure settings:

```dotenv
AZURE_OPENAI_API_KEY=your-azure-api-key
AZURE_OPENAI_BASE_URL=https://your-resource.services.ai.azure.com/openai/v1
```

The URL above illustrates the shape of an endpoint, not a universal endpoint; use the URL supplied by your own Azure resource. These two environment variables suffice; see [Environment variables and defaults](#environment-variables-and-defaults) for other optional variables.

### Environment variables and defaults

| Variable | Used by | Purpose | Default when unset |
| --- | --- | --- | --- |
| `AZURE_OPENAI_API_KEY` | Extraction; updated normalization helper | Azure API authentication | **Required; no default** |
| `AZURE_OPENAI_BASE_URL` | Extraction; updated normalization helper | Azure OpenAI API base URL | **Required for extraction; no default** |
| `OPENAI_MODEL` | Normalization API helper (earlier snapshot) | Synchronous model/deployment name | `gpt-5` |
| `OPENAI_TIMEOUT_S` | Normalization API helper (earlier snapshot) | API timeout in seconds | `1200` |
| `OPENAI_MAX_ATTEMPTS` | Normalization API helper (earlier snapshot) | Maximum API retry attempts | `8` |
| `OPENAI_MAX_OUTPUT_TOKENS` | Normalization API helper (earlier snapshot) | Maximum model output tokens | `100000` |
| `PROCARE_BATCH_SIZE` | `normalization_llm.py` | Terms requested per normalization batch | `config.BATCH_SIZE` (from `config.py`) |
| `PROCARE_SAFE_MAX_BATCH_SIZE` | `normalization_llm.py` | Upper cap applied to requested normalization batch size | `150` |

**Other execution parameters are constants, not environment variables.** In `batch_main_azure.py`, the default Azure batch deployment is `MODEL = "gpt-5-batch"`, `SHARD_SIZE = 250` PDFs per batch, `REASONING_EFFORT = "medium"`, `VERBOSITY = "low"`, `MAX_OUTPUT_TOKENS = 25000`, and `COMPLETION_WINDOW = "24h"`. The number of PDFs actually submitted is determined by `pdf_list.txt`, not `SHARD_SIZE`.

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

Expected final filenames are:

| Output file in `other_results/gpt_harm_tmp/` | What it maps |
| --- | --- |
| `gpt_cancer_harmonization.tsv` | Original cancer descriptions to OncoTree-standardized terms |
| `gpt_drug_harmonization.tsv` | Drug names to standardized HemOnc drug terms |
| `gpt_drug_class_harmonization.tsv` | Drugs to treatment categories |
| `gpt_ae_harmonization.tsv` | Adverse-event descriptions to CTCAE terms |
| `gpt_biom_harmonization.tsv` | Biomarker measurement descriptions to harmonized descriptions |

The organ-harmonization step is commented out in the supplied code, so `gpt_organ_harmonization.tsv` is **not** expected from this run. Some dictionary files may contain only a header if no new terms require mapping. Companion `.log` files and temporary `.partial.tsv` checkpoints may also be created. The TSV columns are `original_term` and `standarized_term` (the spelling is preserved from the code because downstream scripts may depend on it).

This step **creates mapping dictionaries**; it does not, by itself, replace values inside the downloaded `responses/*.json` files or produce a fully normalized patient-level dataset.

The supplied `normalization_llm.py` uses `APPEND = True`: if a dictionary exists, previously mapped terms are reused and only new terms are submitted for normalization. Reusing the same output directory can therefore change which terms receive new API calls. Keep the output folders and logs for traceability; use a clean, separate directory only when intentionally performing an independent fresh run.

## 5. Apply mappings and produce final normalized JSONs

After Step 2 has produced the five TSV dictionaries, run from `workflow/`:

```bash
python normalization.py
```

This step **does not directly call the LLM**. It reads the **same original extracted JSONs** from `responses/` (not the TSV files as replacement inputs), applies the dictionaries from `other_results/gpt_harm_tmp/`, and performs additional deterministic postprocessing.

For eligible reports, the script writes final clinical-data JSON files to `normalized_responses/`, using the corresponding original filenames. Among other changes, it harmonizes cancer types, drugs, molecular markers and adverse events; derives cancer organ and treatment classes; standardizes selected response labels; and restructures fields into the final schema. The original `responses/` JSON files are not modified.

Reports without an eligible molecularly guided treatment are **not normalized**. Their original JSON batch responses are copied to `normalized_responses/_noMPO/`. This distinction is intentional.

For example, a test with 20 raw responses printed:

```text
20 JSON files to process from .../workflow/responses
Done: 12 eligible JSON files written to .../workflow/normalized_responses
Noneligible originals copied to .../workflow/normalized_responses/_noMPO: 8
```

The counts are **specific to this test**, not fixed expected values for other PDF sets or API runs. A successful run should account for all input JSON files across the two output locations, subject to valid responses and the eligibility logic.

### Inspecting the results

Compare a file with the same name under `responses/` and `normalized_responses/`. The input file is a nested Azure batch response, whereas the final output is a clinical-data JSON record; direct text diffs will therefore include structural differences. Look for changes such as `cancer_type_normalized`, standardized drug names, `treatment_class`, biomarker `Detail`, and the structured `AEs_normalized` list with AE grade and discontinuation status.

The final normalized JSONs are the **final output of the demonstration workflow**. They are generated locally and excluded from Git by `.gitignore`.

## Reproducibility and review notes

- Step 1 (`submit`, `status`, `download`) and Step 2 require compatible Azure OpenAI access; Step 3 applies previously produced mappings locally, subject to any external metadata lookups performed by helper functions.
- Outputs may vary between model executions; use the published code, prompts, model configuration and taxonomies to understand the method. The included sample PDF run does not reproduce the full original literature-scale analysis.
- Preserve `.batch_cache/`, `batches.json`, and harmonization logs for troubleshooting active processing. Do not commit credentials or generated PDF-derived content inadvertently.
- The manuscript's separate figure and table reproduction instructions are in [`manuscript/README.md`](../manuscript/README.md).
