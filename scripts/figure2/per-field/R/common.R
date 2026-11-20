# Shared input schema, validation and figure export.
# Input/output paths are set by ../run_all.R relative to the repository root.
field_labels <- c(overall = 'All variables', country = 'Country', sex = 'Sex', age = 'Age',
  cancer_type_normalized = 'Cancer type', metastatic_pattern = 'Metastatic pattern',
  predictive_biomarker = 'Biomarker "yes"', molecular_markers_normalized = 'All molecular markers',
  treatment_details = 'Treatment details', best_clinical_response_normalized = 'Best clinical response',
  time_on_treatment = 'Time on treatment', treatment_status = 'Treatment status',
  reason_for_discontinuing_treatment = 'Reason for discontinuation', AEs_normalized = 'Adverse events')
category_labels <- c('Information missed by LLM', 'Information missed by expert',
  'Incorrect value or interpretation by LLM', 'Incorrect value or interpretation by expert',
  'Acceptable interpretation difference')
clean_text <- function(x) { x[is.na(x)] <- ''; trimws(gsub('[[:space:]]+', ' ', x)) }
read_assessments <- function(input, sheet) {
  x <- as.data.frame(readxl::read_excel(input, sheet = sheet, col_types = 'text', .name_repair = 'minimal'))
  names(x) <- clean_text(names(x))
  needed <- c('field', 'value', 'Assessment', 'Comments', 'Adjudication classification',
    'molecular_markers_normalized (biomarker "yes")', 'Biomarker "yes" comments', 'Biomarker "yes" classification')
  if (any(!needed %in% names(x))) stop('Missing headers: ', paste(setdiff(needed, names(x)), collapse = ', '))
  if (anyDuplicated(names(x)[names(x) %in% needed])) stop('Duplicate assessment headers.')
  x[] <- lapply(x, clean_text)
  result <- list(); doi <- patient <- treatment <- ''
  add <- function(i, field, assessment, category, comment) {
    status <- toupper(assessment)
    if (!status %in% c('TRUE', 'FALSE', 'TRUE AFTER REVIEW'))
      stop('Unresolved assessment at Excel row ', i + 1, ': ', assessment)
    if (!nzchar(doi)) stop('Missing DOI at Excel row ', i + 1)
    if (status == 'TRUE' && nzchar(category)) stop('Review category with initial TRUE at Excel row ', i + 1)
    if (status != 'TRUE' && !category %in% category_labels)
      stop('Missing or unrecognized adjudication category at Excel row ', i + 1)
    llm_error <- category %in% category_labels[c(1, 3)]
    if ((status == 'FALSE' && !llm_error) || (status == 'TRUE AFTER REVIEW' && llm_error))
      stop('Assessment and adjudication category disagree at Excel row ', i + 1)
    level <- if (field == 'country') 'publication' else if (field %in% c('sex','age','cancer_type_normalized','metastatic_pattern')) 'patient' else 'treatment'
    if (level != 'publication' && !nzchar(patient)) stop('Missing patient heading at Excel row ', i + 1)
    if (level == 'treatment' && !nzchar(treatment)) stop('Missing treatment heading at Excel row ', i + 1)
    result[[length(result) + 1L]] <<- data.frame(doi = doi,
      patient = if (level == 'publication') '' else patient,
      treatment = if (level == 'treatment') treatment else '',
      field = field, status = status, category = category, comment = comment, excel_row = i + 1L,
      initial_agreement = status == 'TRUE', adjudicated_correct = status != 'FALSE', stringsAsFactors = FALSE)
  }
  for (i in seq_len(nrow(x))) {
    f <- x$field[i]
    if (f == 'doi') {
      doi <- tolower(sub('^https?://(dx\\.)?doi\\.org/', '', x$value[i], ignore.case = TRUE))
      if (!grepl('^10\\.[0-9]{4,9}/.+', doi)) stop('Invalid DOI at Excel row ', i + 1)
      patient <- treatment <- ''
    }
    if (grepl('^## patient ', f)) { patient <- f; treatment <- '' }
    if (grepl('^## treatment ', f)) treatment <- f
    # Only the explicitly defined benchmark fields enter any analysis or output.
    if (f %in% setdiff(names(field_labels), c('overall', 'predictive_biomarker')) && nzchar(x$Assessment[i]))
      add(i, f, x$Assessment[i], x[['Adjudication classification']][i], x$Comments[i])
    if (f == 'molecular_markers_normalized' && nzchar(x[[needed[6]]][i]))
      add(i, 'predictive_biomarker', x[[needed[6]]][i], x[[needed[8]]][i], x[[needed[7]]][i])
  }
  if (!length(result)) stop('No benchmark assessments found.')
  d <- do.call(rbind, result)
  key <- paste(d$doi, d$patient, d$treatment, d$field, sep = '|')
  if (anyDuplicated(key)) stop('Duplicate benchmark item at Excel row ', d$excel_row[which(duplicated(key))[1]])
  absent <- setdiff(setdiff(names(field_labels), 'overall'), unique(d$field))
  if (length(absent)) stop('No assessments found for: ', paste(absent, collapse = ', '))
  d
}
export_plot <- function(p, out, suffix, width, height) {
  stem <- file.path(out, paste0('PrOCaRe_per-field_assessment_', suffix))
  ggplot2::ggsave(paste0(stem, '.pdf'), p, width = width, height = height, device = grDevices::pdf, useDingbats = FALSE, bg = 'white')
  ggplot2::ggsave(paste0(stem, '.png'), p, width = width, height = height, dpi = 300, bg = 'white')
  ggplot2::ggsave(paste0(stem, '.svg'), p, width = width, height = height, device = svglite::svglite, bg = 'transparent')
}
