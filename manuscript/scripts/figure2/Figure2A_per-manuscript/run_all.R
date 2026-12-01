# Run from the repository root:
#   Rscript scripts/figure2/per-manuscript/run_all.R
# Does not change the R working directory.
run_analysis <- function() {
  source_file <- tryCatch(sys.frame(1)$ofile, error = function(e) NULL)
  if (is.null(source_file)) {
    arg <- grep('^--file=', commandArgs(FALSE), value = TRUE)
    if (length(arg)) source_file <- sub('^--file=', '', arg[1])
  }
  if (is.null(source_file)) stop('Cannot determine the location of run_all.R.')
  project_dir <- dirname(normalizePath(source_file, mustWork = TRUE))
  repo_root <- normalizePath(file.path(project_dir, '..', '..', '..'), mustWork = TRUE)
  source(file.path(project_dir, 'R', 'common.R'), local = TRUE)
  require_packages(c('ggplot2', 'ggalluvial', 'svglite'))
  source(file.path(project_dir, 'R', '03_sensitivity_specificity_ci.R'), local = TRUE)
  source(file.path(project_dir, 'R', '01_classification_sankey.R'), local = TRUE)
  source(file.path(project_dir, 'R', '02_disagreement_categories_pie.R'), local = TRUE)
  capture.output(sessionInfo(), file = file.path(output_dir, 'sessionInfo.txt'))
  message('Analysis complete. Results: ', normalizePath(output_dir))
}
run_analysis()
