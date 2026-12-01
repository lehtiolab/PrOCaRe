# Run from the project folder, or use run_all.R.
source(file.path(project_dir, 'R', 'common.R'), local = TRUE)
# Two-sided Wilson score 95% confidence intervals without continuity correction.
# Sensitivity denominator: adjudicated eligible publications (TP + FN).
# Specificity denominator: adjudicated ineligible publications (TN + FP).
# Each publication is one independent observation; no item-level bootstrap.
metric <- function(name, successes, total) {
  if (total == 0) stop('Zero denominator for ', name)
  # Wilson score interval, evaluated directly with base R.
  p_hat <- successes / total
  z <- stats::qnorm(0.975)
  denominator <- 1 + z^2 / total
  centre <- (p_hat + z^2 / (2 * total)) / denominator
  half_width <- z * sqrt(p_hat * (1 - p_hat) / total +
                         z^2 / (4 * total^2)) / denominator
  ci <- c(max(0, centre - half_width), min(1, centre + half_width))
  data.frame(metric = name, numerator = successes, denominator = total,
             estimate = successes / total, lower_95 = ci[1], upper_95 = ci[2],
             method = 'Wilson score (no continuity correction)', row.names = NULL)
}
results <- rbind(
  metric('Sensitivity', unname(counts['TRUE POS']), unname(counts['TRUE POS'] + counts['FALSE NEG'])),
  metric('Specificity', unname(counts['TRUE NEG']), unname(counts['TRUE NEG'] + counts['FALSE POS']))
)
results$formatted <- sprintf('%.1f%% (95%% CI %.1f-%.1f%%)', 100 * results$estimate, 100 * results$lower_95, 100 * results$upper_95)
print(results, row.names = FALSE)
write.csv(results, file.path(output_dir, 'sensitivity_specificity_95CI.csv'), row.names = FALSE)
writeLines(c('Sensitivity and specificity were calculated against the adjudicated publication-level classifications, with two-sided 95% Wilson score confidence intervals without continuity correction.', paste(results$metric, results$formatted)), file.path(output_dir, 'sensitivity_specificity_95CI.txt'))
