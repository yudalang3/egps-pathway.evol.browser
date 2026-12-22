#!/usr/bin/env Rscript
# Rscript scripts/render_appendix_roundtrip.R <prepare|replay> <egps-home> <work-directory>
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3L, args[1] %in% c("prepare", "replay"))
suppressPackageStartupMessages(pkgload::load_all("rPackage"))

dir.create(args[3], showWarnings = FALSE, recursive = TRUE)
work <- normalizePath(args[3], winslash = "/", mustWork = TRUE)
scene_json <- function(plot) yytree:::.scene_json(plot)

if (args[1] == "prepare") {
  tree <- ape::read.tree(file.path("manuscripts/workthrough/p_innovation_points/preview/appendix",
                                  "layout_atlas/bird_orders_layout_demo.nwk"))
  tips <- tree$tip.label
  stopifnot(length(tips) == 23L, !anyDuplicated(tips), identical(tail(tips, 1), "Passeriformes"))
  anchors <- rbind(c("Struthioniformes", "Anseriformes"), c("Galbuliformes", "Coraciiformes"),
                   c("Apodiformes", "Strigiformes"), c("Columbiformes", "Passeriformes"))
  palette <- c(I = "#2476A6", II = "#248573", III = "#BC713C", IV = "#89558A", Other = "#C9D1DB")
  membership <- stats::setNames(rep("Other", length(tips)), tips)
  for (index in seq_len(nrow(anchors))) {
    node <- ape::getMRCA(tree, anchors[index, ])
    members <- ape::extract.clade(tree, node)$tip.label
    stopifnot(all(membership[members] == "Other"))
    membership[members] <- names(palette)[index]
  }
  terminal_rows <- tree$edge[, 2] <= length(tips)
  lengths <- stats::setNames(tree$edge.length[terminal_rows], tips[tree$edge[terminal_rows, 2]])
  distances <- cbind(`Terminal edge` = lengths[tips],
                     `Root to tip` = ape::node.depth.edgelength(tree)[seq_along(tips)])
  stopifnot(identical(rownames(distances), tips), all(is.finite(distances)))

  base <- yytree(tree, width = 1230, height = 1050, blank_top = 122, blank_left = 52,
                 blank_bottom = 145, blank_right = 32) +
    yytree::layout(name = "rect_align") +
    leaf_labels(font_family = "Arial", font_size = 18, align = "left", gap_length = 8) +
    leaf_annotation_rect(data.frame(name = tips, Clade = unname(membership[tips])),
                         colors = palette, width = 18, legend = "top_left") +
    leaf_annotation_gap(width = 7) +
    leaf_annotation_heatmap(distances, width = 24, legend = "top_right", title = "Illustrative length",
                            colors = c("#EFF4F7", "#97B7CB", "#316985"),
                            limits = c(0, ceiling(max(distances))))
  saveRDS(base, file.path(work, "base.rds"))
  writeLines(scene_json(base), file.path(work, "base.json"), useBytes = TRUE)
  writeLines(as.character(Sys.getpid()), file.path(work, "prepare.pid"))
  cat("Prepared 23 leaves, 23 clade cells and 46 length cells.\n")
} else {
  base <- readRDS(file.path(work, "base.rds"))
  prepared_pid <- as.integer(readLines(file.path(work, "prepare.pid")))
  stopifnot(Sys.getpid() != prepared_pid)
  fragment <- paste(readLines(file.path(work, "copied_free_shapes.R"), warn = FALSE), collapse = "\n")
  replay <- eval(parse(text = paste0("(base\n", fragment, "\n)")))
  edited <- readLines(file.path(work, "edited.json"), warn = FALSE, encoding = "UTF-8")
  scene <- jsonlite::fromJSON(edited, simplifyVector = FALSE)
  baseline <- jsonlite::fromJSON(scene_json(base), simplifyVector = FALSE)
  # Fastjson omits a null node_labels field in the snapshot.
  stopifnot(identical(scene$tree$node_labels, baseline$tree$node_labels))
  scene$tree$node_labels <- baseline$tree$node_labels <- NULL
  stopifnot(identical(replay$tree, base$tree), identical(replay$canvas, base$canvas),
            identical(head(replay$layers, length(base$layers)), base$layers),
            identical(scene$tree, baseline$tree), identical(scene$canvas, baseline$canvas),
            identical(head(scene$layers, length(baseline$layers)), baseline$layers),
            identical(vapply(tail(replay$layers, 2), function(layer) layer$type, ""), c("text", "arrow")))

  config_yytree(args[2])
  render_png <- function(json, filename) yytree:::.runtime_request("renderPng", json, file.path(work, filename))
  render_png(scene_json(base), "multitrack.png")
  render_png(edited, "edited.png")
  render_png(scene_json(replay), "replayed.png")
  export(base, file.path(work, "multitrack.svg"))
  export(replay, file.path(work, "replayed.svg"))
  quit_yytree()

  edited_pixels <- png::readPNG(file.path(work, "edited.png"))
  replayed_pixels <- png::readPNG(file.path(work, "replayed.png"))
  baseline_pixels <- png::readPNG(file.path(work, "multitrack.png"))
  stopifnot(identical(edited_pixels, replayed_pixels), !identical(edited_pixels, baseline_pixels))
  jsonlite::write_json(list(prepare_pid = prepared_pid, replay_pid = Sys.getpid(),
                           tree_leaves = 23L, annotation_tracks = 3L,
                           free_shapes = c("free_text", "free_arrow"),
                           pixel_dimensions = rev(dim(replayed_pixels)[1:2]), differing_pixels = 0L),
                       file.path(work, "replay-check.json"), auto_unbox = TRUE, pretty = TRUE)
  cat(sprintf("Fresh R process matched all %s output pixels.\n", format(prod(dim(edited_pixels)[1:2]), big.mark = ",")))
}
