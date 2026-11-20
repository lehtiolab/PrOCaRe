# source('run_all.R') in RStudio, or Rscript run_all.R in a terminal.
# Set PROCARE_INPUT_FILE before running. See README.md.
run_analysis <- function() {
  source_file <- tryCatch(sys.frame(1)$ofile, error = function(e) NULL)
  if (is.null(source_file)) {
    arg <- grep('^--file=', commandArgs(FALSE), value = TRUE)
    if (length(arg)) source_file <- sub('^--file=', '', arg[1])
  }
  project_dir <- if (!is.null(source_file)) dirname(normalizePath(source_file)) else getwd()
  old_wd <- getwd()
  on.exit(setwd(old_wd), add = TRUE)
  setwd(project_dir)
  source('R/common.R')
  require_packages(c('ggplot2', 'ggalluvial', 'svglite'))
  source('R/03_sensitivity_specificity_ci.R')
  source('R/01_classification_sankey.R')
  source('R/02_disagreement_categories_pie.R')
  capture.output(sessionInfo(), file = file.path(output_dir, 'sessionInfo.txt'))
  message('Analysis complete. Results: ', normalizePath(output_dir))
}
run_analysis()
