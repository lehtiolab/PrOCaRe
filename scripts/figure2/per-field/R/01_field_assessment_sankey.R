# Curved ribbons with separated nodes; ribbon widths are proportional to counts.
plot_sankey <- function(d) {
  total <- nrow(d)
  agreed <- sum(d$status == 'TRUE')
  resolved <- sum(d$status == 'TRUE AFTER REVIEW')
  incorrect <- sum(d$status == 'FALSE')
  discordant <- resolved + incorrect
  gap <- .014 * total
  blue <- '#6BA5D7'; green <- '#8DBB9A'; grey <- '#8D99A6'
  # Route resolved disagreements to the top of the final correct node,
  # making their movement distinct from the initially concordant items.
  correct_bottom <- incorrect + if (incorrect > 0) gap else 0
  agreement_bottom <- discordant + if (discordant > 0) gap else 0
  ribbon <- function(id, n, from, to, colour) {
    if (n == 0) return(NULL)
    t <- seq(0, 1, length.out = 180)
    smooth <- 6 * t^5 - 15 * t^4 + 10 * t^3
    lower <- from + (to - from) * smooth
    data.frame(id = id, x = c(t, rev(t)),
      y = c(lower, rev(lower + n)) / total, colour = colour)
  }
  flows <- do.call(rbind, list(
    ribbon('agreed', agreed, agreement_bottom, correct_bottom, blue),
    ribbon('resolved', resolved, incorrect, correct_bottom + agreed, green),
    ribbon('incorrect', incorrect, 0, 0, green)))
  nodes <- data.frame(x = c(0,0,1,1),
    bottom = c(agreement_bottom, 0, correct_bottom, 0),
    n = c(agreed, discordant, agreed + resolved, incorrect),
    colour = c(blue, green, grey, grey),
    label = c('Concordant', 'Discordant', 'Correct', 'Incorrect'))
  nodes <- nodes[nodes$n > 0, ]
  nodes$y <- (nodes$bottom + nodes$n / 2) / total
  nodes$text <- sprintf('%s\n%s (%.1f%%)', nodes$label,
    format(nodes$n, big.mark = ',', trim = TRUE, scientific = FALSE), 100 * nodes$n / total)
  nodes$lx <- ifelse(nodes$x == 0, -.045, 1.045)
  nodes$just <- ifelse(nodes$x == 0, 1, 0)
  top <- max(nodes$bottom + nodes$n) / total
  ggplot2::ggplot() +
    ggplot2::geom_polygon(data = flows, ggplot2::aes(x = x, y = y, group = id, fill = colour),
      alpha = .65, colour = NA) +
    ggplot2::geom_rect(data = nodes, ggplot2::aes(xmin = x - .012, xmax = x + .012,
      ymin = bottom / total, ymax = (bottom + n) / total, fill = colour), colour = NA) +
    ggplot2::geom_text(data = nodes, ggplot2::aes(x = lx, y = y, label = text, hjust = just),
      size = 3.6, lineheight = 1.15, colour = '#263440') +
    ggplot2::annotate('text', x = c(0,1), y = top + .075,
      label = c('Initial\nassessment', 'Adjudicated\nassessment'),
      fontface = 'bold', size = 3.7, colour = '#526171', lineheight = 1.1) +
    ggplot2::scale_fill_identity() +
    ggplot2::scale_x_continuous(limits = c(-.43, 1.43), expand = c(0,0)) +
    ggplot2::scale_y_continuous(limits = c(-.035, top + .13), expand = c(0,0)) +
    ggplot2::coord_cartesian(clip = 'off') +
    ggplot2::theme_void(base_size = 12) +
    ggplot2::theme(plot.margin = ggplot2::margin(12,18,12,18))
}
