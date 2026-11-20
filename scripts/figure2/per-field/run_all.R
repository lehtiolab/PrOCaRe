# Run with source(file.choose()) or Rscript /path/to/run_all.R.
local({
  paths <- unlist(lapply(sys.frames(), function(x) x$ofile))
  if (length(paths)) script <- tail(paths, 1) else {
    args <- grep('^--file=', commandArgs(), value = TRUE)
    if (!length(args)) stop('Use source(file.choose()) and select run_all.R.')
    script <- sub('^--file=', '', args[1])
  }
  root <- dirname(normalizePath(script, mustWork = TRUE))
  for (f in c('common.R', 'statistics.R', '01_field_assessment_sankey.R',
              '02_field_accuracy_horizontal_bars.R', '03_adjudication_categories_pie.R'))
    source(file.path(root, 'R', f), local = TRUE)
  required <- c('readxl', 'ggplot2', 'ggalluvial', 'svglite')
  missing <- required[!vapply(required, requireNamespace, logical(1), quietly = TRUE)]
  if (length(missing)) stop('Install required packages: ', paste(missing, collapse = ', '))
  input <- Sys.getenv('PROCARE_INPUT_FILE')
  if (!nzchar(input)) stop('Set PROCARE_INPUT_FILE to the Excel workbook path.')
  input <- normalizePath(input, mustWork = TRUE)
  out <- Sys.getenv('PROCARE_OUTPUT_DIR', file.path(dirname(input), 'per_field_assessment'))
  reps <- as.integer(Sys.getenv('PROCARE_BOOTSTRAP_REPS', '10000'))
  seed <- as.integer(Sys.getenv('PROCARE_SEED', '20261118'))
  if (is.na(reps) || reps < 1000L || is.na(seed)) stop('Use at least 1000 bootstrap replicates and an integer seed.')
  records <- read_assessments(input, Sys.getenv('PROCARE_MAIN_SHEET', 'LLM extraction and assessment'))
  # Validate before writing or replacing results.
  results <- calculate_statistics(records, reps, seed)
  dir.create(out, recursive = TRUE, showWarnings = FALSE)
  write.csv(records, file.path(out, 'PrOCaRe_per-field_assessment_records.csv'), row.names = FALSE, na = '')
  write.csv(results$statistics, file.path(out, 'PrOCaRe_per-field_assessment_statistics.csv'), row.names = FALSE, na = '')
  write.csv(results$categories, file.path(out, 'PrOCaRe_per-field_assessment_categories.csv'), row.names = FALSE)
  saveRDS(results$bootstrap, file.path(out, 'PrOCaRe_per-field_assessment_bootstrap.rds'))
  export_plot(plot_sankey(records), out, 'sankey', 10.5, 5.8)
  export_plot(plot_accuracy(results$statistics), out, 'field_accuracy', 6.3, 8)
  export_plot(plot_categories(results$categories), out, 'adjudication_categories', 10, 5)
  capture.output(sessionInfo(), file = file.path(out, 'session_info.txt'))
  writeLines(c(paste('Input:', basename(input)), paste('MD5:', tools::md5sum(input)),
    paste('Sheet:', Sys.getenv('PROCARE_MAIN_SHEET', 'LLM extraction and assessment')),
    paste('Publications:', length(unique(records$doi))), paste('Assessed items:', nrow(records)),
    paste('Bootstrap replicates:', reps), paste('Seed:', seed),
    'Method: publication-cluster percentile bootstrap; 95% CI; quantile type 7.',
    'At 0%/100%: conservative exact boundary interval based on contributing publications.',
    'Boundary assumption: common marginal item accuracy conditional on publication size; independent publications; arbitrary within-publication dependence.'),
    file.path(out, 'analysis_details.txt'))
  print(results$statistics[results$statistics$field == 'overall', ])
  message('Analysis complete. Results: ', normalizePath(out))
})
