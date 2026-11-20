plot_accuracy <- function(s) {
  s$position <- length(field_labels) + 1 - match(s$field, names(field_labels))
  s$y <- s$position + ifelse(s$stage == 'Initial', .18, -.18)
  s$fill <- ifelse(s$field == 'overall', ifelse(s$stage == 'Initial', '#A9D8F5', '#168FDB'),
    ifelse(s$stage == 'Initial', '#D9D9D9', '#7A7A7A'))
  ci <- s[is.finite(s$lower_95), ]
  boundary_ci <- s[s$boundary_fallback, ]
  ggplot2::ggplot(s) +
    ggplot2::geom_vline(xintercept = c(90,95), linetype = 'dashed', linewidth = .25, colour = 'grey45') +
    ggplot2::geom_rect(ggplot2::aes(xmin = 0, xmax = 100 * estimate, ymin = y - .15, ymax = y + .15, fill = fill), colour = 'black', linewidth = .22) +
    ggplot2::geom_segment(data = ci, ggplot2::aes(x = 100 * lower_95, xend = 100 * upper_95, y = y, yend = y), linewidth = .5) +
    ggplot2::geom_segment(data = ci, ggplot2::aes(x = 100 * lower_95, xend = 100 * lower_95, y = y - .07, yend = y + .07), linewidth = .5) +
    ggplot2::geom_segment(data = ci, ggplot2::aes(x = 100 * upper_95, xend = 100 * upper_95, y = y - .07, yend = y + .07), linewidth = .5) +
    ggplot2::geom_text(data = boundary_ci, ggplot2::aes(x = pmin(100 * estimate + 1.1, 101.1), y = y, label = '*'), size = 3.3) +
    ggplot2::scale_fill_identity() +
    ggplot2::scale_x_continuous(limits = c(0, 102), breaks = seq(0,100,10), expand = c(0,0)) +
    ggplot2::scale_y_continuous(breaks = seq_along(field_labels), labels = rev(unname(field_labels)), expand = ggplot2::expansion(add = .65)) +
    ggplot2::labs(x = 'Agreement / accuracy (%)', y = NULL,
      subtitle = 'Upper, light bars: initial agreement\nLower, dark bars: adjudicated accuracy',
      caption = '95% CIs: publication-cluster bootstrap.\n* Conservative publication-based exact boundary interval.') +
    ggplot2::theme_classic(base_size = 12) +
    ggplot2::theme(axis.text.y = ggplot2::element_text(size = 10.5, colour = 'black'),
      axis.text.x = ggplot2::element_text(size = 9), plot.subtitle = ggplot2::element_text(size = 10),
      plot.caption = ggplot2::element_text(size = 8, hjust = 0), plot.margin = ggplot2::margin(10,15,10,10))
}
