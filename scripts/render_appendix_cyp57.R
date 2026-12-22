#!/usr/bin/env Rscript
# Reflow the audited Figure 3 scene into two arch variants for the appendix.
# Rscript scripts/render_appendix_cyp57.R <egps-home> <rect_align.rds> <output-dir>
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3L)
suppressPackageStartupMessages(pkgload::load_all("rPackage"))

base <- readRDS(args[2])
input_tree <- ape::read.tree("data/case_study/human_cyp57/human_cyp57_bionj.nwk")
track_index <- which(vapply(base$layers, function(layer) layer$type == "track", logical(1)))
heatmap_index <- which(vapply(base$layers, function(layer) layer$type == "heatmap", logical(1)))
label_index <- which(vapply(base$layers, function(layer) layer$type == "leaf_labels", logical(1)))
layout_index <- which(vapply(base$layers, function(layer) layer$type == "layout", logical(1)))

stopifnot(length(base$tree$labels) == 57L, !anyDuplicated(base$tree$labels),
          identical(input_tree$tip.label, base$tree$labels),
          identical(base$layers[[heatmap_index]]$limits, c(0, 12.2845)),
          identical(dim(base$layers[[heatmap_index]]$cells), c(57L, 8L)),
          length(base$layers[[track_index]]$columns) == 3L)

dir.create(args[3], recursive = TRUE, showWarnings = FALSE)
output <- normalizePath(args[3], winslash = "/", mustWork = TRUE)
config_yytree(args[1])

for (name in c("arch", "arch_align")) {
  plot <- base
  plot$canvas <- list(width = 1440L, height = 1210L, margins = c(107, 22, 34, 22))
  plot$layers[[layout_index]] <- yytree::layout(name = name)
  plot$layers[[label_index]]$font_size <- 15
  plot$layers[[track_index]]$width <- 12
  plot$layers[[track_index]]$legend <- "top_left"
  plot$layers[[heatmap_index]]$width <- 12
  plot$layers[[heatmap_index]]$legend <- "top_right"
  plot$layers[[heatmap_index]]$legend_title <- "GTEx v10 expression"

  plot <- plot + free_text(x = 720, y = 40, text = "Human CYP57", mode = "pixel",
                           locator = "center", color = "#243147", size = 31) +
    free_text(x = 720, y = 75, text = "57 genes  |  Three category tracks  |  Eight tissue expression tracks",
              mode = "pixel", locator = "center", color = "#536273", size = 17)

  stem <- file.path(output, paste0("cyp57_", name))
  export(plot, paste0(stem, ".svg"))
  yytree:::.runtime_request("renderPng", yytree:::.scene_json(plot), paste0(stem, ".png"))
  stopifnot(all(file.info(paste0(stem, c(".png", ".svg")))$size > 1000))
  # Use one viewport for both exports to compare the same arch shoulder at the same scale.
  pixels <- png::readPNG(paste0(stem, ".png"))
  png::writePNG(pixels[318:699, 801:1220, , drop = FALSE], paste0(stem, "_detail.png"))
  cat(sprintf("%s: 57 tips, 171 category cells, 456 expression cells\n", name))
}

quit_yytree()
