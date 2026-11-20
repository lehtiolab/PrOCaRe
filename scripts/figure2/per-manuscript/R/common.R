# Shared input validation. One row per publication; adjudication is the reference.
require_packages <- function(packages) {
  missing <- packages[!vapply(packages, requireNamespace, logical(1), quietly = TRUE)]
  if (length(missing)) stop('Install required packages first: ', paste(missing, collapse = ', '))
}
require_packages('readxl')
input_file <- Sys.getenv('PROCARE_INPUT_FILE')
if (!nzchar(input_file)) stop('Set PROCARE_INPUT_FILE to the full .xlsx path (see README).')
if (!file.exists(input_file)) stop('Input file does not exist: ', input_file)
input_file <- normalizePath(input_file, mustWork = TRUE)
output_dir <- Sys.getenv('PROCARE_OUTPUT_DIR', unset = file.path(dirname(input_file), 'per_manuscript_assessment'))
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
if (!dir.exists(output_dir)) stop('Could not create output directory: ', output_dir)
clean <- function(x) { x[is.na(x)] <- ''; trimws(gsub('[[:space:]]+', ' ', as.character(x))) }
read_records <- function(sheet) {
  available_sheets <- readxl::excel_sheets(input_file)
  if (!sheet %in% available_sheets) stop('Sheet not found: ', sheet, '. Available sheets: ', paste(available_sheets, collapse = ', '))
  d <- as.data.frame(readxl::read_excel(input_file, sheet = sheet, col_types = 'text'))
  names(d) <- tolower(clean(names(d)))
  if (!'doi' %in% names(d)) stop('Missing DOI column in sheet: ', sheet)
  # Ignore blank rows and the statistics/definitions boxes below the data table.
  d$doi <- tolower(sub('^https?://(dx\\.)?doi\\.org/', '', clean(d$doi), ignore.case = TRUE))
  records <- grepl('^10\\.[0-9]{4,9}/\\S+$', d$doi)
  # Do not silently drop malformed identifiers on rows with actual assessments.
  if ('llm assessment' %in% names(d)) {
    bad <- !records & toupper(clean(d[['llm assessment']])) %in% c('YES', 'NO')
    if (any(bad)) stop('Invalid DOI on assessed row(s) in ', sheet, ': ', paste(which(bad) + 1L, collapse = ', '))
  }
  d <- d[records, , drop = FALSE]
  if (!nrow(d)) stop('No publication rows in sheet: ', sheet)
  if (anyDuplicated(d$doi)) stop('Duplicate DOI in sheet: ', sheet)
  d
}
main_sheet <- Sys.getenv('PROCARE_MAIN_SHEET', unset = 'Random sample')
main <- read_records(main_sheet)
needed <- c('llm assessment', 'human assessment', 'initial classification', 'adjudicated classification')
if (!all(needed %in% names(main))) stop('Missing required columns: ', paste(setdiff(needed, names(main)), collapse = ', '))
for (nm in needed) main[[nm]] <- toupper(clean(main[[nm]]))
final_levels <- c('TRUE POS', 'TRUE NEG', 'FALSE POS', 'FALSE NEG')
initial_levels <- c('TRUE POS', 'TRUE NEG', 'CONFLICTING')
if (any(!main[['adjudicated classification']] %in% final_levels)) stop('Missing or unrecognized final classification. Resolve every publication before analysis.')
if (any(!main[['initial classification']] %in% initial_levels)) stop('Unrecognized initial classification.')
if (any(!main[['llm assessment']] %in% c('YES', 'NO')) || any(!main[['human assessment']] %in% c('YES', 'NO'))) stop('Assessments must be YES or NO.')
expected_initial <- ifelse(main[['llm assessment']] != main[['human assessment']], 'CONFLICTING', ifelse(main[['llm assessment']] == 'YES', 'TRUE POS', 'TRUE NEG'))
if (any(expected_initial != main[['initial classification']])) stop('Initial classifications disagree with the LLM/human assessments.')
expected_llm <- ifelse(main[['adjudicated classification']] %in% c('TRUE POS', 'FALSE POS'), 'YES', 'NO')
if (any(expected_llm != main[['llm assessment']])) stop('Final classifications are inconsistent with LLM predictions.')
counts <- table(factor(main[['adjudicated classification']], levels = final_levels))
write.csv(data.frame(classification = names(counts), n = as.integer(counts)), file.path(output_dir, 'confusion_counts.csv'), row.names = FALSE)
writeLines(c(paste('Input filename:', basename(input_file)), paste('Input MD5:', unname(tools::md5sum(input_file))), paste('Main sheet:', main_sheet), paste('Publications:', nrow(main)), paste('Run time (UTC):', format(Sys.time(), tz = 'UTC', usetz = TRUE))), file.path(output_dir, 'analysis_provenance.txt'))
save_plot <- function(p, stem, width, height) {
  require_packages('svglite')
  print(p)
  ggplot2::ggsave(file.path(output_dir, paste0(stem, '.pdf')), plot = p, width = width, height = height)
  ggplot2::ggsave(file.path(output_dir, paste0(stem, '.png')), plot = p, width = width, height = height, dpi = 300)
  ggplot2::ggsave(file.path(output_dir, paste0(stem, '.svg')), plot = p,
                  device = svglite::svglite, width = width, height = height)
}
