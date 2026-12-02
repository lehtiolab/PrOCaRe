# Running the PrOCaRe analyses on Linux (Debian 12)

These commands were tested by a contributor on **Debian 12**. For the manuscript overview, figure/table mapping, data descriptions, and reproducibility notes, see the [main README](README.md). The commands here use a terminal (`bash`) and use the `manuscript/` directory as the working directory after cloning, unless otherwise stated.

## Step 1: Install Git and get the repository

```bash
sudo apt update
sudo apt install git

git clone https://github.com/lehtiolab/PrOCaRe.git
cd PrOCaRe/manuscript
```

Alternatively, download and extract the GitHub ZIP and change into its `PrOCaRe/manuscript` directory. There is no need to create a separate directory and then clone into an identically named directory.

## Step 2: Run Figures 1, 3, 4, 5B and supplementary analyses (Python/Jupyter)

Install Python, pip, and virtual-environment support:

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv
```

Create and activate a virtual environment in `manuscript/`:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install the Python dependencies:

```bash
python -m pip install -r requirements.txt
```

Start JupyterLab. The following command is the one tested by the contributor for a Linux system accessed remotely:

```bash
python -m jupyterlab --ip=0.0.0.0 --port=8888 --no-browser
```

**Network/security note:** `--ip=0.0.0.0` makes Jupyter listen on all network interfaces. Use it only on a trusted or appropriately firewalled host with Jupyter's token/password protection enabled. For a local Linux desktop, prefer `python -m jupyterlab` instead. For remote access, an SSH tunnel to a localhost-bound server is often safer. `--no-browser` means you must open the URL reported by JupyterLab yourself.

Open the JupyterLab URL in a browser, navigate to `scripts/`, open the notebook for the figure or table of interest, and choose **Kernel → Restart Kernel and Run All Cells** with the correct Python kernel selected.

The notebooks expect a working directory of `scripts/`: input files use paths such as `../data/aggreg_data_V6.tsv`, and generated output is written under `../output/` where configured. Saved notebook outputs can also be viewed directly on GitHub.

To stop JupyterLab, press **Ctrl+C** in its terminal. To exit the virtual environment, run `deactivate`.

**Version note:** The notebooks were developed using Python 3.10.12 and JupyterLab 4.3.5; package versions are in `requirements.txt`. Debian 12 normally provides Python 3.11 from `apt`, so this installation uses that system version. The contributor reported successful runs on Debian 12, but for closer version matching use a Python 3.10 interpreter if available.

## Step 3: Run Figure 2 (R)

Install R and its build dependencies:

```bash
sudo apt update
sudo apt install r-base r-base-dev
sudo apt install build-essential libfontconfig1-dev libfreetype-dev libpng-dev libharfbuzz-dev libfribidi-dev libtiff-dev libjpeg-dev
```

Install the R packages from CRAN to your personal R library (no root permissions needed for the packages):

```bash
Rscript -e "lib <- Sys.getenv('R_LIBS_USER'); dir.create(lib, recursive = TRUE, showWarnings = FALSE); install.packages(c('readxl','ggplot2','ggalluvial','svglite'), lib = lib, repos = 'https://cloud.r-project.org')"
```

Check that they load:

```bash
Rscript -e "library(readxl); library(ggplot2); library(ggalluvial); library(svglite)"
```

No output and no error indicate that the required packages loaded successfully.

Run the analyses from **`manuscript/`**:

**Figure 2A — manuscript classification**

```bash
Rscript ./scripts/figure2/Figure2A_per-manuscript/run_all.R
```

For validation, methods, and outputs, see the [Figure 2A project README](scripts/figure2/Figure2A_per-manuscript/README.md).

**Figures 2B–C — per-variable curation and accuracy**

```bash
Rscript ./scripts/figure2/Figure2BC_per-field/run_all.R
```

For the publication-clustered bootstrap, boundary intervals, and outputs, see the [Figures 2B–C project README](scripts/figure2/Figure2BC_per-field/README.md).

**Figure 2D — source support**

```bash
Rscript ./scripts/figure2/Figure2D_audit_cluster_bootstrap.R
```

Figure 2D prints numerical results rather than generating the final composite panel. Figure 2A and Figures 2B–C export their results under `output/`.
