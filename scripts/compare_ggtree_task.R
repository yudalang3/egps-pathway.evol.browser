# This file is sourced by compare_tool_tasks.R after it validates the shared input.
suppressPackageStartupMessages(library(ggplot2))
suppressPackageStartupMessages(library(ggtree))
suppressPackageStartupMessages(library(ggtreeExtra))

render_ggtree <- function(plot, name, dims) {
  file <- file.path(logdir, paste0(name, ".png"))
  png(file, width = dims[1], height = dims[2], res = 96, type = "cairo")
  tryCatch(print(plot), finally = dev.off())
  svg(file.path(logdir, paste0(name, ".svg")), width = dims[1] / 96, height = dims[2] / 96,
      family = "Arial")
  tryCatch(print(plot), finally = dev.off())
}

build_ggtree <- function(variant) {
  plot <- ggtree(tree, ladderize = FALSE, layout = if (variant == "circle") "circular" else "rectangular")
  stopifnot(setequal(plot$data$label[plot$data$isTip], tree$tip.label))
  positions <- plot$data[match(groups$node, plot$data$node), ]
  for (index in seq_len(nrow(groups))) {
    color <- clade_colors[index]
    plot <- plot + geom_hilight(node = groups$node[index], fill = substr(color, 1, 7),
                                alpha = strtoi(substr(color, 8, 9), base = 16) / 255)
  }
  plot <- plot + geom_tiplab(align = TRUE, size = 11 * 72 / (96 * .pt), family = "Arial", linetype = "dashed") +
    geom_point(data = positions, aes(x, y), inherit.aes = FALSE, size = 2) +
    geom_text(data = transform(positions, task_label = groups$name), aes(x, y, label = task_label),
              inherit.aes = FALSE, hjust = 1, nudge_x = -.015, size = 3, family = "Arial") +
    theme(legend.position = "right", text = element_text(family = "Arial"),
          plot.margin = margin(32, 12, 40, 12))
  for (field in names(category)[-1]) {
    track <- data.frame(gene = category$name, column = field, group = category[[field]])
    plot <- plot + ggnewscale::new_scale_fill() +
      geom_fruit(data = track, geom = geom_tile, mapping = aes(y = gene, x = column, fill = group),
                 offset = if (field == "Clan") .2 else .015, pwidth = .055) +
      scale_fill_manual(values = track_colors[[field]], name = field, drop = FALSE)
  }
  original <- matrix_for(variant)
  long <- data.frame(gene = rep(rownames(original), ncol(original)),
                     tissue = factor(rep(colnames(original), each = nrow(original)), levels = colnames(original)),
                     value = as.vector(original))
  plot <- plot + ggnewscale::new_scale_fill() +
    geom_fruit(data = long, geom = geom_tile, mapping = aes(y = gene, x = tissue, fill = value),
               offset = .02, pwidth = .4,
               axis.params = list(axis = "x", text.angle = 45, text.size = 2.3, hjust = 1)) +
    scale_fill_gradient2(low = heat_colors[1], mid = heat_colors[2], high = heat_colors[3],
                         midpoint = mean(limits), limits = limits, name = "log2(TPM+1)")
  track_layers <- which(vapply(plot$layers, function(layer) inherits(layer$geom, "GeomTile"), FALSE))
  built <- ggplot_build(plot)
  cells <- vapply(track_layers, function(index) nrow(built$data[[index]]), integer(1))
  if (!identical(as.integer(cells), c(57L, 57L, 57L, 456L))) stop("Track counts: ", paste(cells, collapse = ","))
  y <- built$plot$data$y[match(tree$tip.label, built$plot$data$label)]
  stopifnot(!anyNA(y), !anyDuplicated(y))
  for (index in seq_along(track_layers)) {
    layer <- built$data[[track_layers[index]]]
    fill <- grep("^fill", names(layer), value = TRUE)
    stopifnot(length(fill) == 1, !anyNA(layer[[fill]]))
    if (index <= 3) {
      expected <- unname(track_colors[[index]][as.character(category[[index + 1]])])
      stopifnot(identical(tolower(layer[[fill]][match(y, layer$y)]), tolower(expected)))
    } else {
      stopifnot(identical(as.integer(table(layer$y)), rep(8L, 57)))
      scale <- built$plot$scales$get_scales(fill)
      for (tissue in seq_len(ncol(original))) {
        sorted_x <- sort(unique(layer$x))
        by_tissue <- layer[layer$x == sorted_x[tissue], ]
        stopifnot(identical(tolower(by_tissue[[fill]][match(y, by_tissue$y)]),
                            tolower(scale$map(original[, tissue]))))
      }
    }
  }
  if (variant == "circle") plot else plot + scale_y_reverse()
}

add_ggtree_marks <- function(plot) {
  layout <- plot$data
  target <- layout[which(layout$label == "CYP46A1"), ]
  mrca <- layout[match(groups$node[1], layout$node), ]
  scale <- max(layout$x, na.rm = TRUE)
  t <- seq(0, 1, length.out = 41)
  mark_curve <- data.frame(
    x = (1 - t)^2 * (mrca$x - .13 * scale) + 2 * t * (1 - t) * (mrca$x - .05 * scale) + t^2 * mrca$x,
    y = (1 - t)^2 * (mrca$y + 3) + 2 * t * (1 - t) * (mrca$y + 1) + t^2 * mrca$y
  )
  marks <- data.frame(x = c(target$x, mrca$x), y = c(target$y, mrca$y), label = c("CYP46A1", "Clan 2 MRCA"))
  stopifnot(nrow(target) == 1, tail(mark_curve$x, 1) == mrca$x, tail(mark_curve$y, 1) == mrca$y)
  title_y <- if (plot$coordinates$is_linear()) min(layout$y) - 1 else max(layout$y) + 1
  result <- plot + annotate("text", x = .12 * scale, y = title_y, label = "CYP57 review",
                            hjust = 0, family = "Arial", size = 18 * 72 / (96 * .pt)) +
    annotate("segment", x = target$x - .15 * scale, y = target$y + 2, xend = target$x, yend = target$y,
             arrow = grid::arrow(length = grid::unit(2, "mm"), type = "closed")) +
    geom_path(data = mark_curve, aes(x, y), inherit.aes = FALSE)
  list(plot = result, marks = marks)
}

if (stage == "ggtree-geometry") {
  measure <- function(variant) {
    dims <- canvases[[variant]]
    fixture <- add_ggtree_marks(build_ggtree(variant))
    plot <- fixture$plot + geom_blank(data = fixture$marks, aes(x, y), inherit.aes = FALSE)
    built <- ggplot_build(plot)
    layers <- tail(built$data, 4)
    device_file <- file.path(work, paste0("ggtree-anchor-", variant, ".png"))
    png(device_file, width = dims[1], height = dims[2], res = 96, type = "cairo")
    on.exit(dev.off())
    grid::grid.newpage()
    grid::grid.draw(ggplot_gtable(built))
    grid::grid.force()
    viewports <- grid::grid.ls(viewports = TRUE, grobs = FALSE, print = FALSE)$name
    panel <- unique(grep("^panel[.][0-9]+-[0-9]+-[0-9]+-[0-9]+$", viewports, value = TRUE))
    stopifnot(length(panel) == 1)
    grid::seekViewport(panel)
    to_pixels <- function(x, y) {
      mapped <- built$layout$coord$transform(data.frame(x = x, y = y), built$layout$panel_params[[1]])
      xy <- grid::deviceLoc(grid::unit(mapped$x, "npc"), grid::unit(mapped$y, "npc"), valueOnly = TRUE)
      cbind(x = xy$x * 96, y = dims[2] - xy$y * 96)
    }
    text <- to_pixels(layers[[1]]$x, layers[[1]]$y)
    arrow <- to_pixels(layers[[2]]$xend, layers[[2]]$yend)
    curve <- to_pixels(tail(layers[[3]]$x, 1), tail(layers[[3]]$y, 1))
    expected <- to_pixels(layers[[4]]$x, layers[[4]]$y)
    points <- rbind(text, arrow, curve)
    anchors <- rbind(text, expected)
    data.frame(variant = variant, object = c("text", "arrow", "curve"),
               x = points[, 1], y = points[, 2], expected_x = anchors[, 1], expected_y = anchors[, 2],
               width = dims[1], height = dims[2])
  }
  results <- do.call(rbind, lapply(names(canvases), measure))
  title <- results[results$variant == "base" & results$object == "text", ]
  independent_text <- results$object == "text"
  results$expected_x[independent_text] <- title$x / title$width * results$width[independent_text]
  results$expected_y[independent_text] <- title$y / title$height * results$height[independent_text]
  results$error_px <- sqrt((results$x - results$expected_x)^2 + (results$y - results$expected_y)^2)
  results$retained <- results$error_px <= 1
  stopifnot(nrow(results) == 12, all(is.finite(results$error_px)))
  write_tsv(results, "ggtree-device-anchors.tsv")
} else if (stage == "ggtree-reopen") {
  original <- readRDS(file.path(logdir, "ggtree-marks.rds"))
  render_ggtree(original, "ggtree-reopened", canvases$base)
  before <- png::readPNG(file.path(logdir, "ggtree-marks.png"))
  after <- png::readPNG(file.path(logdir, "ggtree-reopened.png"))
  delta <- abs(before - after)
  write_tsv(data.frame(route = "ggtree-rds", mean_pixel_error = mean(delta), max_pixel_error = max(delta)),
            "ggtree-replay.tsv")
} else {
  environment <- c("ggtree", "ggtreeExtra", "ggplot2", "treeio", "ggnewscale", "ape")
  writeLines(c(capture.output(sessionInfo()), vapply(environment, function(p) {
    paste(p, as.character(getNamespaceVersion(p)))
  }, "")), file.path(logdir, "ggtree-session.txt"))
  metrics <- list()
  for (variant in names(canvases)) {
    for (trial in seq_len(3)) {
      start <- proc.time()[["elapsed"]]
      row <- tryCatch({
        plot <- build_ggtree(variant)
        marked <- add_ggtree_marks(plot)
        checked <- proc.time()[["elapsed"]]
        name <- paste0("ggtree-", variant, "-", trial)
        render_ggtree(if (variant == "base") plot else marked$plot, name, canvases[[variant]])
        if (variant == "base" && trial == 1) {
          saveRDS(marked$plot, file.path(logdir, "ggtree-marks.rds"))
          render_ggtree(marked$plot, "ggtree-marks", canvases$base)
        }
        if (trial == 1) write_tsv(marked$marks, paste0("ggtree-anchors-", variant, ".tsv"))
        data.frame(variant = variant, trial = trial, status = "verified", detail = "",
                   build_seconds = checked - start, total_seconds = proc.time()[["elapsed"]] - start)
      }, error = function(error) data.frame(variant = variant, trial = trial, status = "failed",
                                           detail = conditionMessage(error), build_seconds = NA,
                                           total_seconds = proc.time()[["elapsed"]] - start))
      metrics[[length(metrics) + 1L]] <- row
      print(row)
    }
  }
  write_tsv(do.call(rbind, metrics), "ggtree-trials.tsv")
}
