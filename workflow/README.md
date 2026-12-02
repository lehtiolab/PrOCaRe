The `workflow/` directory contains files necessary to run the workflow on a small subset of the pdf-manuscripts.

> [!NOTE]
> Reproducing the workflow execution using the instructions below is not the same as reproducing the entire PrOCaRe knowledge base. The sample PDFs demonstrate the extraction procedure, while the manuscript's reported results were derived from the much larger curated dataset.

## Requirements

Python 3.10+

## Description of files under `workflow/`

| File/Directory name | Description |
| --- | --- |
| `batch_main_azure.py` | This script manages the  processing of case-report PDFs using the Azure OpenAI Batch API, including document uploads, batch submission, status of the jobs, and retrieval of LLM-generated data. |
| `sample_pdfs/ ` | Randomly selected publications with Creative Commons Attribution  licenses |
