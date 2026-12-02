# PrOCaRe - manuscript analyses and LLM extraction workflow

This repository accompanies *Transforming the Precision Oncology Case Report Literature into Structured Clinical Evidence using Large Language Models*.

There are two distinct reproducibility tasks:

| Directory | Purpose | Instructions |
| --- | --- | --- |
| [`manuscript/`](manuscript/) | Reproduce figures and supplementary tables from the curated data using Jupyter notebooks and R scripts | [Windows / overview](manuscript/README.md) · [Linux (Debian 12)](manuscript/README_Linux.md) |
| [`workflow/`](workflow/) | Demonstrate the PDF-to-structured-JSON extraction workflow using Azure OpenAI and then normalize extracted terms | [Workflow instructions](workflow/README.md) |

**Scope:** Running the example workflow on a few PDFs is not equivalent to regenerating the entire PrOCaRe knowledge base. The manuscript analyses require their own curated input data files, and the extraction workflow needs a compatible Azure OpenAI deployment, credentials and potentially billable API usage.
