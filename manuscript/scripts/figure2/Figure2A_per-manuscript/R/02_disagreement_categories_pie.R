source(file.path(project_dir, 'R', 'common.R'), local = TRUE)
require_packages('ggplot2')
library(ggplot2)
category_sheet <- Sys.getenv('PROCARE_CATEGORY_SHEET', unset = 'Adjudication classification')
categories <- read_records(category_sheet)
if (!'category' %in% names(categories)) stop('Missing Category column.')
conflicts <- main$doi[main[['initial classification']] == 'CONFLICTING']
if (!setequal(categories$doi, conflicts)) stop('Category sheet DOI set does not match all initially conflicting publications.')
idx <- match(categories$doi, main$doi)
for (nm in needed) {
  if (!nm %in% names(categories) || any(toupper(clean(categories[[nm]])) != main[[nm]][idx])) stop('Category sheet and main sheet disagree in: ', nm)
}
levels_category <- c('Eligible treatment missed by LLM', 'Eligible treatment missed by expert', 'Biomarker role misunderstood by LLM', 'Biomarker role misunderstood by expert', 'Other eligibility criteria mistake by LLM', 'Other eligibility criteria mistake by expert', 'Unmapped')
categories$category <- clean(categories$category)
unknown <- !categories$category %in% levels_category
if (any(unknown)) {
  write.csv(categories[unknown, ], file.path(output_dir, 'unmapped_category_rows.csv'), row.names = FALSE)
  warning('Blank/unrecognized categories counted as Unmapped; inspect unmapped_category_rows.csv.')
  categories$category[unknown] <- 'Unmapped'
}
if (any(categories$category == 'Unmapped')) warning('Unmapped cases remain in the pie-chart denominator.')
x <- table(factor(categories$category, levels = levels_category))
df <- data.frame(category = names(x), n = as.integer(x))
df$percentage <- 100 * df$n / sum(df$n)
write.csv(df, file.path(output_dir, 'disagreement_category_counts.csv'), row.names = FALSE)
df <- df[df$n > 0, ]
df$category <- factor(df$category, levels = levels_category)
pal <- setNames(c('#168FDB', '#4DA6E8', '#5E3C99', '#9B85BE', '#5C8A67', '#7DAA85', '#D9D9D9'), levels_category)
labels <- setNames(sprintf('%s: %d (%.1f%%)', df$category, df$n, df$percentage), as.character(df$category))
p <- ggplot(df, aes(x = '', y = n, fill = category)) +
  geom_col(width = 1, color = 'white', linewidth = 0.8) +
  coord_polar(theta = 'y') +
  scale_fill_manual(values = pal, breaks = as.character(df$category), labels = unname(labels)) +
  labs(fill = NULL, subtitle = paste('Initially conflicting publications: n =', sum(df$n))) +
  theme_void(base_size = 12) +
  theme(legend.position = 'right', legend.text = element_text(size = 10), plot.margin = margin(20, 20, 20, 20))
save_plot(p, 'manuscript_disagreement_piechart', 10, 5)
