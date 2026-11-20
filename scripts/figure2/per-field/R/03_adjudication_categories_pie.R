plot_categories <- function(d) {
  if (!sum(d$count)) return(ggplot2::ggplot() + ggplot2::annotate('text', x = 0, y = 0, label = 'No initial disagreements') + ggplot2::theme_void())
  d$category <- factor(d$category, levels = category_labels)
  labels <- sprintf('%s\n%d (%.1f%%)', category_labels, d$count, d$percent)
  ggplot2::ggplot(d, ggplot2::aes(x = '', y = count, fill = category)) +
    ggplot2::geom_col(width = 1, colour = 'white', linewidth = .8) +
    ggplot2::coord_polar(theta = 'y', direction = -1, start = 0) +
    ggplot2::scale_fill_manual(values = setNames(c('#168FDB','#4DA6E8','#5C8A67','#7DAA85','#8A6BBE'), category_labels),
      breaks = category_labels, labels = labels, drop = FALSE) +
    ggplot2::labs(fill = NULL, caption = sprintf('Initial disagreements: %d assessed items', sum(d$count))) +
    ggplot2::theme_void(base_size = 12) + ggplot2::theme(legend.position = 'right',
      legend.text = ggplot2::element_text(size = 10), legend.key.height = grid::unit(1.1, 'cm'),
      plot.caption = ggplot2::element_text(hjust = 0, size = 10), plot.margin = ggplot2::margin(20,20,20,20))
}
