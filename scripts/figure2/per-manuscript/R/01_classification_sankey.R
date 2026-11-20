source(file.path(project_dir, 'R', 'common.R'), local = TRUE)
require_packages(c('ggplot2', 'ggalluvial'))
library(ggplot2)
library(ggalluvial)
flow_df <- aggregate(list(n = rep(1L, nrow(main))), by = list(initial_raw = main[['initial classification']], final_raw = main[['adjudicated classification']]), FUN = sum)
write.csv(flow_df, file.path(output_dir, 'classification_flows.csv'), row.names = FALSE)
flow_df$initial <- factor(paste0('Initial: ', flow_df$initial_raw), levels = paste0('Initial: ', initial_levels))
flow_df$final <- factor(paste0('Final: ', flow_df$final_raw), levels = paste0('Final: ', final_levels))
total_n <- sum(flow_df$n)
p_base <- ggplot(flow_df, aes(axis1 = initial, axis2 = final, y = n)) +
  geom_alluvium(aes(fill = initial_raw), width = 0.055, alpha = 0.78, color = 'white', linewidth = 0.3, curve_type = 'quintic') +
  geom_stratum(width = 0.055, fill = 'grey93', color = 'grey45', linewidth = 0.4) +
  scale_fill_manual(values = c('TRUE POS' = '#168FDB', 'TRUE NEG' = '#5E3C99', 'CONFLICTING' = '#5C8A67')) +
  scale_x_discrete(limits = c('Initial classification', 'Final adjudicated classification'), expand = c(0.42, 0.42)) +
  labs(x = NULL, y = NULL, fill = NULL) + theme_void(base_size = 12) +
  theme(legend.position = 'none', plot.margin = margin(20, 170, 20, 170))
s <- ggplot_build(p_base)$data[[2]]
s$label <- sprintf('%s  %d (%.1f%%)', sub('^(Initial|Final): ', '', as.character(s$stratum)), round(s$ymax - s$ymin), 100 * (s$ymax - s$ymin) / total_n)
s$label_x <- ifelse(as.numeric(s$x) == 1, 0.84, 2.16)
s$hjust_val <- ifelse(as.numeric(s$x) == 1, 1, 0)
s$y_mid <- (s$ymin + s$ymax) / 2
p <- p_base + geom_text(data = s, aes(x = label_x, y = y_mid, label = label, hjust = hjust_val), inherit.aes = FALSE, size = 3.3) + coord_cartesian(clip = 'off')
save_plot(p, 'manuscript_classification_sankey', 10.5, 5.8)
