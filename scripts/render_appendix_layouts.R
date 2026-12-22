#!/usr/bin/env Rscript
# Rscript scripts/render_appendix_layouts.R <egps-home> <output-directory>
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2L)
suppressPackageStartupMessages(pkgload::load_all("rPackage"))

source_tree <- ape::read.tree("src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk")
stopifnot(length(source_tree$tip.label) == 23L, !anyDuplicated(source_tree$tip.label),
          ape::is.ultrametric(source_tree))
tree <- source_tree
terminal_rows <- tree$edge[, 2] <= length(tree$tip.label)
terminal_ends <- tree$edge[terminal_rows, 2]
# Keep the topology and internal branch lengths. Vary only the terminal edges so that
# the aligned and unaligned versions are distinguishable in the layout atlas.
multiplier <- 0.82 + ((7L * seq_along(tree$tip.label)) %% 23L) * 0.34 / 22
stopifnot(isTRUE(all.equal(range(multiplier), c(0.82, 1.16))))
tree$edge.length[terminal_rows] <- source_tree$edge.length[terminal_rows] * multiplier[terminal_ends]
stopifnot(identical(tree$edge, source_tree$edge), identical(tree$tip.label, source_tree$tip.label),
          !ape::is.ultrametric(tree))

dir.create(args[2], recursive = TRUE, showWarnings = FALSE)
output <- normalizePath(args[2], winslash = "/", mustWork = TRUE)
ape::write.tree(tree, file = file.path(output, "bird_orders_layout_demo.nwk"), digits = 15)

anchors <- rbind(c("Struthioniformes", "Anseriformes"), c("Galbuliformes", "Coraciiformes"),
                 c("Apodiformes", "Strigiformes"), c("Columbiformes", "Passeriformes"))
palette <- c(I = "#2476A6", II = "#248573", III = "#BC713C", IV = "#89558A", Other = "#C9D1DB")
membership <- stats::setNames(rep("Other", 23L), tree$tip.label)
for (index in seq_len(nrow(anchors))) {
  node <- ape::getMRCA(tree, anchors[index, ])
  members <- ape::extract.clade(tree, node)$tip.label
  stopifnot(all(membership[members] == "Other"))
  membership[members] <- names(palette)[index]
}
stops <- data.frame(name = tree$tip.label, Clade = unname(membership[tree$tip.label]))
terminal <- stats::setNames(tree$edge.length[terminal_rows], tree$tip.label[terminal_ends])
heat <- matrix(terminal[tree$tip.label], ncol = 1L,
               dimnames = list(tree$tip.label, "Terminal edge"))
stopifnot(!anyNA(heat), setequal(stops$name, rownames(heat)))

config_yytree(args[1])
base <- yytree(tree, width = 1080, height = 1000, blank_top = 28, blank_right = 26,
               blank_bottom = 40, blank_left = 26) +
  leaf_labels(font_family = "Arial", font_size = 18, align = "left", gap_length = 7) +
  leaf_annotation_rect(stops, colors = palette, width = 15, legend = "none") +
  leaf_annotation_gap(width = 5) +
  leaf_annotation_heatmap(heat, colors = c("#EFF4F7", "#97B7CB", "#316985"),
                          limits = c(0, ceiling(max(heat))), width = 20, legend = "top_right",
                          title = "Terminal edge")

variants <- c("rect", "rect_align", "circ", "circ_align", "arch", "arch_align")
directions <- c("right", "down", "left", "up")
outnames <- c(variants, paste0("slant_", directions))
layers <- c(lapply(variants, function(name) yytree::layout(name = name)),
            lapply(directions, function(direction) yytree::layout(name = "slant", direction = direction)))

for (index in seq_along(outnames)) {
  plot <- base + layers[[index]]
  stopifnot(identical(plot$tree, base$tree))
  stem <- file.path(output, outnames[index])
  export(plot, paste0(stem, ".svg"))
  yytree:::.runtime_request("renderPng", yytree:::.scene_json(plot), paste0(stem, ".png"))
  svg <- readLines(paste0(stem, ".svg"), warn = FALSE)
  stopifnot(all(file.info(paste0(stem, c(".png", ".svg")))$size > 1000),
            all(vapply(tree$tip.label, function(label) {
              any(grepl(paste0(">", label, "</text"), svg, fixed = TRUE))
            }, logical(1))))
  cat(sprintf("%s: 23 tip labels, 23 clade cells, 23 terminal-length cells\n", outnames[index]))
}
quit_yytree()
