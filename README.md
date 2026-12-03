# PrOCaRe - manuscript analyses and LLM extraction workflow

This repository accompanies *Transforming the Precision Oncology Case Report Literature into Structured Clinical Evidence using Large Language Models*.

There are two distinct reproducibility tasks:

| Directory | Purpose | Instructions |
| --- | --- | --- |
| [`manuscript/`](manuscript/) | Reproduce figures and supplementary tables from the curated data using Jupyter notebooks and R scripts, and access the Supplementary Files cited in the manuscript. | [Windows / overview](manuscript/README.md) · [Linux (Debian 12)](manuscript/README_Linux.md) |
| [`workflow/`](workflow/) | Demonstrate the PDF-to-structured-JSON extraction workflow using Azure OpenAI and then normalize extracted terms | [Workflow instructions](workflow/README.md) |

**Scope:** The manuscript analyses can be reproduced independently of the LLM-based extraction workflow using the data files provided in this repository. The extraction workflow, developed to create the PrOCaRe knowledge base, requires access to a compatible OpenAI API deployment.
