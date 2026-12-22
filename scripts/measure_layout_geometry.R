#!/usr/bin/env Rscript
# Run through measure_layout_geometry.ps1 from the repository checkout.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3L)
stage <- args[[1]]
work <- args[[2]]
logs <- args[[3]]
layouts <- c("arch", "arch_align", "rect", "rect_align", "circ", "circ_align", "fan180")
tree_paths <- c(
  "23" = "src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk",
  "57" = "data/case_study/human_cyp57/human_cyp57_bionj.nwk",
  "193" = "src/module/evolview/moderntreeviewer/examples/05-hiv-sequences.nwk"
)

if (stage == "prepare") {
  invisible(loadNamespace("ape"))
  invisible(loadNamespace("jsonlite"))
  for (path in c("tree.R", "layers.R", "runtime.R")) {
    source(file.path("rPackage", "R", path), encoding = "UTF-8")
  }
  writeLines(capture.output(sessionInfo(), Sys.getlocale(),
                            print(packageVersion("ape")), print(packageVersion("jsonlite"))),
             file.path(logs, "r-environment.txt"))
  write.table(data.frame(leaves = names(tree_paths), path = unname(tree_paths)),
              file.path(logs, "tree-inputs.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)
  for (size in names(tree_paths)) {
    input <- paste(readLines(tree_paths[[size]], encoding = "UTF-8"), collapse = "\n")
    tree <- .read_newick(input)
    original <- ape::read.tree(text = input)
    stopifnot(ape::Ntip(tree) == as.integer(size), ape::is.rooted(tree),
              identical(original$edge, tree$edge), identical(original$edge.length, tree$edge.length),
              all(is.finite(tree$edge.length)), all(tree$edge.length >= 0))
    tree <- ape::reorder.phylo(tree, "cladewise")
    tip_ids <- tree$edge[tree$edge[, 2] <= length(tree$tip.label), 2]
    labels <- tree$tip.label[tip_ids]
    stopifnot(!anyDuplicated(labels), !any(grepl("[\t\r\n]", labels)))
    index <- seq_along(labels)
    categories <- data.frame(name = labels, Group = c("A", "B", "C", "D")[(index - 1L) %% 4L + 1L])
    values <- matrix(((index - 1L) %% 16L) / 15, ncol = 1, dimnames = list(labels, "Value"))
    write.table(data.frame(categories, Value = values[, 1]),
                file.path(logs, paste0("annotations-", size, ".tsv")),
                sep = "\t", quote = FALSE, row.names = FALSE)
    plot <- yytree(tree, blank_top = 24, blank_left = 24, blank_bottom = 24, blank_right = 24) +
      leaf_labels(show = TRUE, align = "left", font_family = "Arial", font_size = 12, gap_length = 6) +
      leaf_annotation_rect(categories, legend = "none", width = 16,
                           colors = c(A = "#4E79A7", B = "#F28E2B", C = "#59A14F", D = "#B07AA1")) +
      leaf_annotation_gap(4) +
      leaf_annotation_heatmap(values, legend = "none", width = 16, limits = c(0, 1),
                              colors = c("#2166AC", "#FFFFFF", "#B2182B"))
    for (name in layouts) {
      layer <- switch(name, fan180 = layout(name = "circ", start_angle = 0, angle_extent = 180),
                      circ = layout(name = name, start_angle = 0, angle_extent = 360),
                      circ_align = layout(name = name, start_angle = 0, angle_extent = 360),
                      layout(name = name))
      writeLines(.scene_json(plot + layer), file.path(work, paste0(size, "_", name, ".json")), useBytes = TRUE)
    }
  }
} else if (stage == "verify") {
  fixed <- read.delim(file.path(logs, "fixed.tsv"), check.names = FALSE)
  search <- read.delim(file.path(logs, "area-search.tsv"), check.names = FALSE)
  minima <- read.delim(file.path(logs, "minima.tsv"), check.names = FALSE)
  ratios <- c("wide", "square", "tall")
  expected <- expand.grid(size = as.integer(names(tree_paths)), layout = layouts, ratio = ratios)
  keys <- function(table) with(table, paste(size, layout, ratio, sep = "/"))
  stopifnot(nrow(fixed) == 63L, nrow(minima) == 63L,
            setequal(keys(fixed), keys(expected)), setequal(keys(minima), keys(expected)),
            all(fixed$width * fixed$height == 1440000L))
  measured <- fixed[fixed$status == "pass" | fixed$status == "conflict", ]
  stopifnot(all(measured$labels_n == measured$size), all(measured$tracks_n == 2L * measured$size))
  for (index in seq_len(nrow(minima))) {
    row <- minima[index, ]
    trials <- search[keys(search) == keys(row), ]
    stopifnot(nrow(trials) > 0L, identical(trials$s, seq.int(16L, max(trials$s), by = 4L)),
              all(trials$width * trials$height == 144 * trials$s^2))
    if (row$status == "minimum") {
      stopifnot(tail(trials$status, 1) == "pass", row$s == tail(trials$s, 1),
                !any(head(trials$status, -1) %in% c("pass", "error")), row$area == 144 * row$s^2)
    } else if (row$status == "above_grid") {
      stopifnot(tail(trials$s, 1) == 384L, !any(trials$status %in% c("pass", "error")))
    } else {
      stopifnot(row$status == "unconfirmed", any(trials$status == "error"))
    }
  }
  at_fixed_size <- search[search$s == 100L, ]
  matching <- match(keys(at_fixed_size), keys(fixed))
  stopifnot(isTRUE(all.equal(at_fixed_size, fixed[matching, ], check.attributes = FALSE)))
  for (prefix in c("ll", "lt", "lb", "ld")) measured[[paste0(prefix, "_label_rate")]] <-
    measured[[paste0(prefix, "_affected")]] / measured$labels_n
  for (prefix in c("tt", "tb", "td")) measured[[paste0(prefix, "_track_rate")]] <-
    measured[[paste0(prefix, "_affected")]] / measured$tracks_n
  for (prefix in c("labels", "tracks", "branches", "dashes")) {
    total <- measured[[paste0(prefix, "_n")]]
    measured[[paste0(prefix, "_clip_rate")]] <- ifelse(total > 0,
      measured[[paste0(prefix, "_clip_n")]] / total, NA_real_)
  }
  measured$nonhorizontal_rate <- measured$nonhorizontal_n / measured$labels_n
  write.table(measured, file.path(logs, "fixed-with-rates.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)
  cat("Checked", nrow(fixed), "fixed cases,", nrow(search), "search trials and", nrow(minima), "endpoints.\n")
  print(with(fixed, table(layout, status)))
  print(with(minima, table(layout, status)))
} else {
  stop("Expected prepare or verify")
}
