#!/usr/bin/env Rscript
args <- commandArgs(TRUE)
stopifnot(length(args) == 3)
stage <- args[1]
work <- args[2]
logdir <- args[3]
vendor <- file.path(dirname(work), "vendor", "Rlib")
.libPaths(c(vendor, .libPaths()))
for (source_file in c("tree.R", "layers.R", "runtime.R")) {
  source(file.path("rPackage/R", source_file), encoding = "UTF-8")
}

canvases <- list(base = c(1600, 1400), data = c(1600, 1400),
                 circle = c(1600, 1400), portrait = c(1400, 1600))
input_dir <- "data/case_study/human_cyp57"
bird_path <- "src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk"
tree <- ape::read.tree(file.path(input_dir, "human_cyp57_bionj.nwk"))
category <- read.delim(file.path(input_dir, "human_cyp57_categorical.tsv"))
category <- category[match(tree$tip.label, category$gene), ]
category <- data.frame(name = category$gene, Clan = factor(category$clan),
                       Location = factor(category$location), Substrate = factor(category$substrate))
raw_values <- read.delim(file.path(input_dir, "human_cyp57_expression_log2tpm.tsv"), check.names = FALSE)
values <- as.matrix(raw_values[match(tree$tip.label, raw_values$gene), -1])
rownames(values) <- tree$tip.label
stopifnot(ape::Ntip(tree) == 57, identical(category$name, tree$tip.label),
          !anyNA(category), !anyNA(values), !anyDuplicated(raw_values$gene),
          nrow(raw_values) == 57, nrow(values) == 57, ncol(values) == 8)
revised <- values
revised["CYP1A1", "Liver"] <- revised["CYP1A1", "Liver"] + 1
revised["CYP2E1", "Liver"] <- revised["CYP2E1", "Liver"] - 1
revised["CYP46A1", "Brain"] <- revised["CYP46A1", "Brain"] + 1
stopifnot(sum(revised != values) == 3, all(revised >= min(values)), all(revised <= max(values)))
limits <- range(values)
heat_colors <- c("#2166AC", "#FFFFFF", "#B2182B")
track_colors <- lapply(category[-1], function(column) {
  setNames(grDevices::hcl.colors(nlevels(column), "Dark 3"), levels(column))
})
groups <- lapply(c("Clan 2", "Mitochondrial"), function(group) {
  tips <- tree$tip.label[category$Clan == group]
  stopifnot(ape::is.monophyletic(tree, tips))
  data.frame(first = tips[1], last = tail(tips, 1), name = paste0(group, " (n=", length(tips), ")"),
             node = ape::getMRCA(tree, tips), count = length(tips))
})
groups <- do.call(rbind, groups)
stopifnot(identical(groups$count, c(21L, 7L)))
clade_colors <- c("#3B82F626", "#F59E0B30")

write_tsv <- function(data, name) {
  write.table(data, file.path(logdir, name), sep = "\t", quote = FALSE, row.names = FALSE)
}
save_scene <- function(plot, name) {
  writeLines(.scene_json(plot), file.path(work, paste0(name, ".json")), useBytes = TRUE)
}
compare_edges <- function(a, b) {
  names_of <- function(groups, t) vapply(groups, function(ids) paste(sort(t$tip.label[ids]), collapse = "|"), "")
  akeys <- c(a$tip.label, names_of(ape::prop.part(a), a))
  bkeys <- c(b$tip.label, names_of(ape::prop.part(b), b))
  at <- akeys[a$edge[, 2]]
  bt <- bkeys[b$edge[, 2]]
  stopifnot(ape::is.rooted(a), ape::is.rooted(b), !anyDuplicated(at), !anyDuplicated(bt), setequal(at, bt))
  setNames(b$edge.length[match(at, bt)] - a$edge.length, at)
}
annotate_bird <- function(untouched, edited, tag) {
  notes <- data.frame(name = untouched$tip.label, Group = rep(c("A", "B"), length.out = 23))
  notes <- notes[match(edited$tip.label, notes$name), ]
  stopifnot(identical(notes$name, edited$tip.label))
  numeric_track <- matrix(match(edited$tip.label, untouched$tip.label), ncol = 1,
                          dimnames = list(edited$tip.label, "Index"))
  p <- yytree(edited, width = 1600, height = 1400) + layout(name = "rect_align") +
    leaf_labels(font_family = "Arial", font_size = 11) +
    leaf_annotation_rect(notes, legend = "none") + leaf_annotation_heatmap(numeric_track, legend = "none", limits = c(1, 23))
  save_scene(p, paste0(tag, "-annotated"))
  nrow(notes)
}
matrix_for <- function(variant) if (variant == "data") revised else values
annotation_data <- function(matrix) data.frame(category, matrix, check.names = FALSE)

yy_plot <- function(variant) {
  canvas <- canvases[[variant]]
  data <- matrix_for(variant)
  yytree(tree, width = canvas[1], height = canvas[2], blank_top = 80,
         blank_left = 48, blank_right = 48, blank_bottom = 88) +
    layout(name = if (variant == "circle") "circ_align" else "rect_align") +
    leaf_labels(font_family = "Arial", font_size = 11) +
    inner2leaf_highlight(df = data.frame(name1 = groups$first, name2 = groups$last, fill = clade_colors)) +
    inner_node_annotation(df = data.frame(name1 = groups$first, name2 = groups$last,
                                          text = groups$name, shape = "ellipse", size = 10)) +
    leaf_annotation_rect(category, colors = track_colors, width = 14, legend = "top_left") +
    leaf_annotation_gap(width = 10) +
    leaf_annotation_heatmap(data, limits = limits, colors = heat_colors, width = 14, legend = "top_right")
}

if (stage == "prepare") {
  for (variant in names(canvases)) {
    p <- yy_plot(variant)
    stopifnot(length(p$tree$labels) == 57, identical(p$tree$labels, tree$tip.label),
              identical(p$tree$edges[, 3], tree$edge.length))
    save_scene(p, paste0("yy-", variant))
  }
  write_tsv(annotation_data(values), "cyp57-input.tsv")
  write_tsv(annotation_data(revised), "cyp57-updated.tsv")
  write_tsv(groups, "clades.tsv")
  write_tsv(data.frame(stage = c("T1", "T3-data"), labels = c(57, 57),
                       categories = c(171, 171), numeric = c(456, 456),
                       numeric_changed = c(0, 3), clades = c(2, 2)), "input-audit.tsv")
  bird <- ape::read.tree(bird_path)
  edited <- ape::drop.tip(bird, "Ciconiiformes")
  ape::write.tree(edited, file = file.path(work, "bird-template-22.nwk"), digits = 17)
  terminal_edge <- edited$edge[, 2] == match("Tinamiformes", edited$tip.label)
  stopifnot(edited$edge.length[terminal_edge] == 21.8)
  edited$edge.length[terminal_edge] <- 20.8
  ape::write.tree(edited, file = file.path(work, "bird-expected.nwk"), digits = 17)
  for (item in list(original = bird, template = ape::read.tree(file.path(work, "bird-template-22.nwk")))) {
    suffix <- if (ape::Ntip(item) == 23) "original" else "template"
    save_scene(yytree(item, width = 1600, height = 1400) + layout(name = "rect"), paste0("bird-", suffix))
  }
} else if (stage == "replay") {
  code <- paste(readLines(file.path(logdir, "yy-editor-code.R"), encoding = "UTF-8", warn = FALSE), collapse = "\n")
  parsed <- parse(text = paste0("(p\n", code, "\n)"))
  snapshot <- jsonlite::fromJSON(file.path(work, "yy-editor-snapshot.json"), simplifyVector = FALSE)
  free <- function(scene) {
    layers <- Filter(function(layer) !is.null(layer$mode), scene$layers)
    lapply(layers, function(layer) {
      layer$fill <- NULL
      layer <- Filter(Negate(is.null), layer)
      layer[sort(names(layer))]
    })
  }
  for (variant in names(canvases)) {
    p <- yy_plot(variant)
    replayed <- eval(parsed)
    stopifnot(identical(replayed$tree, p$tree),
              identical(head(replayed$layers, length(p$layers)), p$layers))
    save_scene(replayed, paste0("yy-replay-", variant))
    if (variant == "base") {
      rebuilt <- jsonlite::fromJSON(file.path(work, "yy-replay-base.json"), simplifyVector = FALSE)
      comparison <- all.equal(free(snapshot), free(rebuilt), tolerance = 1e-12)
      if (!isTRUE(comparison)) stop(paste(comparison, collapse = "\n"))
    }
  }
  p <- yy_plot("base")
  p <- p + free_text(x = 62, y = 30, mode = "pixel", text = "CYP57 review", size = 18) +
    free_arrow(x1 = 95, y1 = 65, x2 = 220, y2 = 95, mode = "pixel") +
    free_bezier(points = rbind(c(110, 50), c(145, 48), c(158, 85), c(184, 96)), mode = "pixel")
  save_scene(p, "yy-handwritten-example")
} else if (stage == "verify-bird") {
  endpoints <- read.delim(file.path(logdir, "mtv-edits.tsv"))
  if (!"numeric_tolerance" %in% names(endpoints)) endpoints$numeric_tolerance <- endpoints$one_pixel
  expected <- ape::read.tree(file.path(work, "bird-expected.nwk"))
  untouched <- ape::read.tree(bird_path)
  rows <- list()
  for (index in seq_len(nrow(endpoints))) {
    row <- endpoints[index, ]
    tag <- paste0("mtv-", row$trial)
    edited <- ape::read.tree(file.path(logdir, paste0(tag, ".nwk")))
    error <- compare_edges(expected, edited)
    stopifnot(abs(error[["Tinamiformes"]]) <= row$numeric_tolerance, max(abs(error[names(error) != "Tinamiformes"])) < 1e-10)
    snapshot <- ape::read.tree(file.path(work, paste0(tag, "-snapshot.nwk")))
    export_error <- max(abs(compare_edges(snapshot, edited)))
    stopifnot(export_error < 1e-10, ape::Ntip(edited) == 22, all(edited$edge.length >= 0))
    rows[[index]] <- data.frame(trial = row$trial, leaves = 22, target_error = error[["Tinamiformes"]],
                                other_max_error = max(abs(error[names(error) != "Tinamiformes"])),
                                export_max_error = export_error, allowed_error = row$numeric_tolerance,
                                matched = annotate_bird(untouched, edited, tag))
  }
  write_tsv(do.call(rbind, rows), "mtv-validation.tsv")
  for (tag in c("mtv-reference-edited", "treeviewer-edited")) {
    source <- file.path(logdir, paste0(tag, ".nwk"))
    if (!file.exists(source)) next
    reference <- tag == "mtv-reference-edited"
    edited <- .read_newick(paste(readLines(source, warn = FALSE, encoding = "UTF-8"), collapse = "\n"))
    delta <- compare_edges(if (reference) untouched else expected, edited)
    tolerance <- if (reference) read.delim(file.path(logdir, "mtv-reference.tsv"))$one_pixel else 1e-10
    changed <- if (reference) c("Ciconiiformes", "Gruiformes", "Ciconiiformes|Gruiformes") else "Tinamiformes"
    stopifnot(all(changed %in% names(delta)), max(abs(delta[changed])) <= tolerance,
              max(abs(delta[!names(delta) %in% changed])) < 1e-10)
    plot_name <- if (reference) "mtv-reference" else tag
    matched <- annotate_bird(untouched, edited, plot_name)
    write_tsv(data.frame(leaves = ape::Ntip(edited), max_error = max(abs(delta)), tolerance = tolerance,
                         other_max_error = max(abs(delta[!names(delta) %in% changed])), matched = matched),
              paste0(plot_name, "-validation.tsv"))
  }
  cyp_export <- file.path(logdir, "treeviewer-cyp57.nwk")
  if (file.exists(cyp_export)) {
    exported <- .read_newick(paste(readLines(cyp_export, warn = FALSE, encoding = "UTF-8"), collapse = "\n"))
    delta <- compare_edges(tree, exported)
    stopifnot(max(abs(delta)) < 1e-10)
    write_tsv(data.frame(leaves = ape::Ntip(exported), topology_equal = TRUE, max_edge_error = max(abs(delta))),
              "treeviewer-cyp57-validation.tsv")
  }
} else if (stage == "verify-treeviewer") {
  read_export <- function(relative_path) {
    .read_newick(paste(readLines(file.path(logdir, relative_path), warn = FALSE, encoding = "UTF-8"), collapse = "\n"))
  }
  cyp_results <- lapply(c("treeviewer-cyp57.nwk", "reopened.nwk"), function(path) {
    observed <- read_export(path)
    delta <- compare_edges(tree, observed)
    stopifnot(ape::Ntip(observed) == 57L, all(abs(delta) <= 1e-10))
    data.frame(artifact = path, leaves = ape::Ntip(observed), topology_equal = TRUE,
               max_error = max(abs(delta)))
  })
  write_tsv(do.call(rbind, cyp_results), "treeviewer-cyp57-validation.tsv")
  untouched <- ape::read.tree(bird_path)
  expected <- ape::drop.tip(untouched, "Ciconiiformes")
  expected_edge <- expected$edge[, 2] == match("Tinamiformes", expected$tip.label)
  stopifnot(sum(expected_edge) == 1L, expected$edge.length[expected_edge] == 21.8)
  expected$edge.length[expected_edge] <- 20.8
  bird_results <- lapply(seq_len(3L), function(trial) {
    observed <- read_export(file.path(paste0("t4-", trial), "treeviewer-edited.nwk"))
    delta <- compare_edges(expected, observed)
    observed_edge <- observed$edge[, 2] == match("Tinamiformes", observed$tip.label)
    stopifnot(ape::Ntip(observed) == 22L, all(abs(delta) <= 1e-10))
    matched <- annotate_bird(untouched, observed, paste0("treeviewer-", trial))
    data.frame(trial = trial, leaves = ape::Ntip(observed), topology_equal = TRUE,
               terminal_length = observed$edge.length[observed_edge],
               target_error = abs(delta[["Tinamiformes"]]), other_max_error = max(abs(delta[names(delta) != "Tinamiformes"])),
               matched = matched)
  })
  write_tsv(do.call(rbind, bird_results), "treeviewer-t4-validation.tsv")
} else if (stage == "verify-desktop-followup") {
  bird <- ape::read.tree(bird_path)
  pruned <- ape::drop.tip(bird, "Ciconiiformes")
  checks <- list(
    c("figtree/original-export.nwk", "original"),
    c("figtree/selected-exclusion.nwk", "pruned"),
    c("figtree/after-selection-full.nwk", "original"),
    c("figtree/after-length-annotation.nwk", "original"),
    c("treeviewer/bird-wrong.nwk", "wrong"),
    c("treeviewer/bird-recovered.nwk", "pruned"),
    c("treeviewer/bird-restored.nwk", "original")
  )
  expected_trees <- list(original = bird, pruned = pruned, wrong = ape::drop.tip(pruned, "Anseriformes"))
  comparisons <- lapply(checks, function(check) {
    text <- paste(readLines(file.path(logdir, check[1]), encoding = "UTF-8", warn = FALSE), collapse = "\n")
    observed <- .read_newick(text)
    delta <- compare_edges(expected_trees[[check[2]]], observed)
    stopifnot(all(abs(delta) <= 1e-10))
    index <- observed$edge[, 2] == match("Tinamiformes", observed$tip.label)
    matched <- NA_integer_
    if (check[1] == "treeviewer/bird-restored.nwk")
      matched <- annotate_bird(bird, observed, "treeviewer-reference-restored")
    data.frame(artifact = check[1], leaves = ape::Ntip(observed), target = check[2],
               topology_equal = TRUE, max_branch_error = max(abs(delta)),
               tinamiformes_length = observed$edge.length[index], matched = matched)
  })
  write_tsv(do.call(rbind, comparisons), "bird-validation.tsv")
} else if (stage == "treeviewer-tracks") {
  category_cells <- lapply(names(track_colors), function(field) unname(track_colors[[field]][as.character(category[[field]])]))
  category_cells <- setNames(as.data.frame(category_cells), names(track_colors))
  heat <- .heat_colors(values, heat_colors, limits)
  expression_cells <- setNames(as.data.frame(heat$cells), colnames(values))
  write_tsv(data.frame(gene = category$name, category_cells, expression_cells), "cyp57-tracks.tsv")
  legend <- do.call(rbind, lapply(names(track_colors), function(field) {
    data.frame(group = field, label = names(track_colors[[field]]), colour = unname(track_colors[[field]]))
  }))
  write_tsv(rbind(legend, data.frame(group = "Expression", label = seq_along(heat$palette), colour = heat$palette)),
            "cyp57-colours.tsv")
  write_tsv(data.frame(minimum = limits[1], maximum = limits[2]), "cyp57-scale.tsv")
} else if (stage == "web-fixtures") {
  web <- file.path(work, "web")
  dir.create(web, showWarnings = FALSE)
  lines <- function(name, content) writeLines(content, file.path(web, name), useBytes = TRUE)
  for (field in names(track_colors)) {
    colors <- track_colors[[field]]
    lines(paste0("itol-legend-", field, ".txt"), c(
      "DATASET_COLORSTRIP", "SEPARATOR TAB",
      paste("DATASET_LABEL", paste0(field, " (T1)"), sep = "\t"),
      "COLOR\t#888888", "STRIP_WIDTH\t14",
      paste("LEGEND_TITLE", field, sep = "\t"),
      paste(c("LEGEND_SHAPES", rep(1L, length(colors))), collapse = "\t"),
      paste(c("LEGEND_COLORS", colors), collapse = "\t"),
      paste(c("LEGEND_LABELS", names(colors)), collapse = "\t"), "DATA",
      paste(category$name, unname(colors[as.character(category[[field]])]), category[[field]], sep = "\t")
    ))
  }
  for (item in c("base", "data")) {
    matrix <- matrix_for(item)
    lines(paste0("itol-heatmap-", item, ".txt"), c(
      "DATASET_HEATMAP", "SEPARATOR TAB", paste("DATASET_LABEL", paste("GTEx", item), sep = "\t"),
      "COLOR\t#2166AC", "AUTO_LEGEND\t1", "SHOW_LABELS\t1", "USE_MID_COLOR\t1",
      paste(c("FIELD_LABELS", colnames(matrix)), collapse = "\t"),
      paste(c("COLOR_MIN", "COLOR_MID", "COLOR_MAX"), heat_colors, sep = "\t"),
      paste(c("USER_MIN_VALUE", "USER_MID_VALUE", "USER_MAX_VALUE"),
            c(limits[1], mean(limits), limits[2]), sep = "\t"),
      "DATA", paste(rownames(matrix), apply(matrix, 1, paste, collapse = "\t"), sep = "\t")
    ))
  }
  lca <- paste(groups$first, groups$last, sep = "|")
  lines("itol-clades.txt", c("TREE_COLORS", "SEPARATOR TAB", "DATA",
        paste(lca, "range", c("#DBE8FC", "#FCEFD6"), groups$name, sep = "\t")))
  lines("itol-mrca.txt", c("DATASET_TEXT", "SEPARATOR TAB", "DATASET_LABEL\tMRCA", "COLOR\t#000000",
        "DATA", paste(lca, groups$name, 1, "#000000", "normal", 1, 0, sep = "\t")))
} else if (stage == "figtree-fixtures") {
  for (variant in names(canvases)) {
    annotated <- tree
    annotated$node.label <- rep("", tree$Nnode)
    annotated$node.label[groups$node - ape::Ntip(tree)] <- paste0("TASK_CLADE_", seq_len(nrow(groups)))
    newick <- ape::write.tree(annotated, digits = 17)
    for (index in seq_len(nrow(groups))) {
      newick <- sub(paste0("TASK_CLADE_", index),
                    paste0('[&TaskLabel="', groups$name[index], '"]'), newick, fixed = TRUE)
    }
    sample <- matrix_for(variant)
    for (name in rownames(sample)) {
      newick <- sub(paste0(name, ":"), paste0(name, "[&Liver=", sample[name, "Liver"], "]:"), newick, fixed = TRUE)
    }
    layout_name <- if (variant == "circle") "POLAR" else "RECTILINEAR"
    path <- file.path(logdir, paste0("figtree-", variant, ".nex"))
    writeLines(c("#NEXUS", "begin trees;", paste0("tree CYP57 = [&R] ", newick), "end;", "begin figtree;",
                 paste0('set layout.layoutType="', layout_name, '";'),
                 "set rectilinearLayout.alignTipLabels=true;", "set polarLayout.alignTipLabels=true;",
                 'set tipLabels.displayAttribute="Names";', 'set tipLabels.fontName="Arial";',
                 "set tipLabels.fontSize=11;", "set tipLabels.isShown=true;",
                 'set appearance.branchColorAttribute="Liver";',
                 'set nodeLabels.displayAttribute="TaskLabel";', "set nodeLabels.isShown=true;",
                 'set legend.attribute="Liver";', "set legend.isShown=true;", "end;"), path)
    reread <- ape::read.nexus(path)
    stopifnot(identical(reread$tip.label, tree$tip.label), identical(reread$edge, tree$edge),
              identical(reread$edge.length, tree$edge.length))
  }
} else if (stage == "yy-data-audit") {
  heat <- function(variant) {
    plot <- yy_plot(variant)
    layers <- jsonlite::fromJSON(.scene_json(plot), simplifyVector = FALSE)$layers
    Filter(function(layer) identical(layer$type, "heatmap"), layers)[[1]]
  }
  base <- heat("base")
  changed <- heat("data")
  stopifnot(identical(base$names, changed$names), identical(base$titles, changed$titles),
            identical(base$palette, changed$palette), identical(base$limits, changed$limits))
  cells <- function(layer) do.call(rbind, layer$cells |> lapply(unlist))
  a <- cells(base)
  b <- cells(changed)
  expected <- values[unlist(base$names), unlist(base$titles)] != revised[unlist(base$names), unlist(base$titles)]
  stopifnot(identical(unname(a != b), unname(expected)))
  index <- which(a != b, arr.ind = TRUE)
  write_tsv(data.frame(gene = unlist(base$names)[index[, 1]], tissue = unlist(base$titles)[index[, 2]],
                       before = a[index], after = b[index]), "yy-exact-cell-changes.tsv")
} else if (stage %in% c("ggtree", "ggtree-reopen", "ggtree-geometry")) {
  source("scripts/compare_ggtree_task.R", encoding = "UTF-8")
} else {
  stop("Unknown stage: ", stage)
}
