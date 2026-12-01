calculate_statistics <- function(d, reps = 10000L, seed = 20261118L) {
  publications <- unique(d$doi); g <- length(publications)
  if (g < 2L) stop('At least two publications are required for cluster bootstrap.')
  set.seed(seed)
  weights <- rmultinom(reps, size = g, prob = rep(1 / g, g))
  sum_cluster <- function(v, ids) vapply(publications, function(p) sum(v[ids == p]), numeric(1))
  stats <- list(); draws <- list()
  for (field in names(field_labels)) {
    z <- if (field == 'overall') d else d[d$field == field, ]
    n <- sum_cluster(rep(1, nrow(z)), z$doi)
    for (stage in c('Initial', 'Adjudicated')) {
      ok <- if (stage == 'Initial') z$initial_agreement else z$adjudicated_correct
      s <- sum_cluster(as.integer(ok), z$doi)
      values <- as.vector(crossprod(weights, s) / crossprod(weights, n))
      valid <- is.finite(values); estimate <- sum(s) / sum(n)
      boundary <- estimate %in% c(0, 1)
      contributing <- sum(n > 0)
      method <- 'Publication-cluster percentile bootstrap'
      if (boundary) {
        # Conservative boundary bound for common marginal item accuracy p.
        # Independent publications; arbitrary dependence within publications.
        # For G publications, P(all items correct) <= p^G. Inverting this
        # at alpha/2 gives L = (alpha/2)^(1/G); the 0% case is symmetric.
        # Equal to the Clopper-Pearson boundary with G trials, not N items.
        # Requires common marginal accuracy conditional on cluster size;
        # does not establish an assumption-free bound with informative sizes.
        ci <- as.numeric(stats::binom.test(if (estimate == 1) contributing else 0,
          contributing, conf.level = .95)$conf.int)
        method <- 'Conservative publication-based exact boundary interval'
        status <- 'Estimated with boundary fallback'
      } else if (contributing >= 2 && mean(valid) >= .95) {
        ci <- quantile(values[valid], c(.025, .975), names = FALSE, type = 7)
        status <- 'Estimated'
      } else {
        ci <- c(NA_real_, NA_real_)
        status <- 'Not estimable: insufficient clusters or valid resamples'
        warning('CI unavailable for ', field, ' / ', stage)
      }
      stats[[length(stats) + 1L]] <- data.frame(field = field, label = unname(field_labels[field]),
        stage = stage, correct = sum(s), assessed = sum(n), estimate = estimate,
        lower_95 = ci[1], upper_95 = ci[2], publications = sum(n > 0),
        publications_with_errors = sum(n > s), valid_resamples = sum(valid), ci_status = status, ci_method = method, boundary_fallback = boundary,
        sparse_error_clusters = sum(n > s) < 5, stringsAsFactors = FALSE)
      draws[[paste(field, stage, sep = '/')]] <- values
    }
  }
  categories <- data.frame(category = category_labels,
    main_fields = vapply(category_labels, function(c) sum(d$category == c & d$field != 'predictive_biomarker'), integer(1)),
    biomarker_yes = vapply(category_labels, function(c) sum(d$category == c & d$field == 'predictive_biomarker'), integer(1)), row.names = NULL)
  categories$count <- categories$main_fields + categories$biomarker_yes
  categories$percent <- if (sum(categories$count)) 100 * categories$count / sum(categories$count) else 0
  list(statistics = do.call(rbind, stats), categories = categories,
    bootstrap = list(seed = seed, replicates = reps, publications = publications, estimates = draws))
}
