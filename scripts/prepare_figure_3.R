#!/usr/bin/env Rscript
# Build the three CYP57 source scenes and execute the editor's R fragment.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3L, args[1] %in% c("prepare", "replay"))
stage <- args[1]
work <- args[2]
logs <- args[3]
for (file in c("tree.R", "layers.R", "runtime.R")) {
  source(file.path("rPackage/R", file), encoding = "UTF-8")
}
read_json <- function(dir, name) jsonlite::fromJSON(file.path(dir, name), simplifyVector = FALSE)
write_scene <- function(scene, name) {
  writeLines(.scene_json(scene), file.path(work, name), useBytes = TRUE)
}

if (stage == "prepare") {
  data_path <- function(suffix) {
    file.path("data/case_study/human_cyp57", paste0("human_cyp57_", suffix))
  }
  tree <- ape::read.tree(data_path("bionj.nwk"))
  annotations <- read.delim(data_path("categorical.tsv"), check.names = FALSE)
  expression <- read.delim(data_path("expression_log2tpm.tsv"), check.names = FALSE)
  tpm <- read.delim(data_path("expression_tpm.tsv"), check.names = FALSE)
  check_names <- function(df) {
    stopifnot(nrow(df) == 57L, !anyDuplicated(df$gene), setequal(df$gene, tree$tip.label))
    df[match(tree$tip.label, df$gene), , drop = FALSE]
  }
  stopifnot(length(tree$tip.label) == 57L, !anyDuplicated(tree$tip.label),
            ape::is.rooted(tree), tree$edge[tree$edge[, 2] == match("CYP51A1", tree$tip.label), 1] == 58L)
  annotations <- check_names(annotations)
  expression <- check_names(expression)
  tpm <- check_names(tpm)
  tissues <- c("Liver", "Intestine", "Kidney", "Adrenal", "Lung", "Brain", "Heart", "Testis")
  stopifnot(identical(names(expression), c("gene", tissues)), identical(names(expression), names(tpm)))
  values <- as.matrix(expression[tissues])
  rownames(values) <- expression$gene
  tpm_values <- as.matrix(tpm[tissues])
  error <- max(abs(values - log2(1 + tpm_values)))
  stopifnot(all(is.finite(values)), all(is.finite(tpm_values)), min(tpm_values) >= 0, error <= 0.00013)
  tracks <- data.frame(name = annotations$gene, Clan = annotations$clan,
                       Location = annotations$location, Substrate = annotations$substrate)
  stopifnot(!anyNA(tracks), all(lengths(lapply(tracks[-1], unique)) == c(10, 4, 6)))
  palette <- list(
    Clan = c("Clan 2" = "#3377A9", "Clan 3" = "#BD7040", "Clan 4" = "#36866E",
             Mitochondrial = "#B98B26", "Clan 7" = "#8467A9", "Clan 19" = "#577B80",
             "Clan 20" = "#A54D6A", "Clan 26" = "#759344", "Clan 46" = "#626D82",
             "Clan 51" = "#AF9390"),
    Location = c("ER/Microsome" = "#699AA3", Mitochondrion = "#BC9552",
                 "ER + Mitochondrion" = "#AF81A0", "Membrane (other)" = "#7B8795"),
    Substrate = c(Xenobiotics = "#608DB5", "Eicosanoids/Fatty acids" = "#59967E",
                  Steroids = "#D08345", "Bile acids/Sterols" = "#BF9F49",
                  Vitamins = "#9E79AA", Orphan = "#7C838C")
  )
  expr_colors <- c("#F2F5FA", "#93B4D5", "#496DAF", "#222653")
  clades <- do.call(rbind, lapply(names(palette$Clan), function(clan) {
    tips <- annotations$gene[annotations$clan == clan]
    if (length(tips) < 2L) return(NULL)
    pair <- tips[c(1L, length(tips))]
    node <- ape::getMRCA(tree, pair)
    stopifnot(setequal(ape::extract.clade(tree, node)$tip.label, tips))
    data.frame(clan = clan, count = length(tips), name1 = pair[1], name2 = pair[2], node = node)
  }))
  stopifnot(nrow(clades) == 6)
  chosen <- head(clades, 5)
  shades <- unname(palette$Clan[chosen$clan])
  regions <- transform(chosen[c("name1", "name2")], fill = paste0(shades, "28"))
  dots <- transform(chosen[c("name1", "name2")], shape = "ellipse", size = 14,
                    fill = shades, text = as.character(seq_len(nrow(chosen))), text_position = "top")

  dimensions <- list(rect_align = c(1000L, 1660L), arch_align = c(950L, 815L), circ_align = c(950L, 950L))
  for (name in names(dimensions)) {
    dims <- dimensions[[name]]
    # Radial layouts need more room between tip anchors at this print width.
    track_width <- if (name == "rect_align") 18 else 8
    plot <- yytree(tree, width = dims[1], height = dims[2], blank_top = 11,
                   blank_bottom = 9, blank_left = 10, blank_right = 9) +
      layout(name = name) + leaf_labels(font_family = "Arial", font_size = 24, gap_length = 8) +
      inner2leaf_highlight(df = regions) + inner_node_annotation(df = dots) +
      leaf_annotation_rect(tracks, legend = "none", colors = palette, width = track_width, text_rotation = 0) +
      leaf_annotation_gap(width = 8) +
      leaf_annotation_heatmap(values, legend = "none", colors = expr_colors, limits = c(0, 12.2845),
                              width = track_width, text_rotation = 0)
    write_scene(plot, paste0(name, ".json"))
    if (name == "rect_align") saveRDS(plot, file.path(work, "rect_align.rds"))
  }
  audit <- list(genes = tree$tip.label, tissues = tissues, dimensions = dimensions,
                expression_cells = length(values), missing_cells = sum(is.na(values)),
                max_log2_error = error, expr_range = range(values), palette = lapply(palette, as.list),
                heat_palette = .heat_colors(values, expr_colors, c(0, 12.2845))$palette,
                highlighted = chosen$clan, cyp46a1_log2 = unname(values["CYP46A1", ]))
  stopifnot(identical(audit$expr_range, c(0, 12.2845)))
  jsonlite::write_json(audit, file.path(logs, "inputs.json"), auto_unbox = TRUE,
                       pretty = TRUE, digits = NA)
  write.table(clades, file.path(logs, "clades.tsv"), row.names = FALSE, quote = FALSE, sep = "\t")
  writeLines(c(capture.output(sessionInfo()), paste("ape", packageVersion("ape")),
               paste("jsonlite", packageVersion("jsonlite"))), file.path(logs, "r-environment.txt"))
  cat("Audited 57 tip matches, 456 expression values and six multi-gene monophyletic clans\n")
} else {
  base <- readRDS(file.path(work, "rect_align.rds"))
  before <- serialize(base, NULL)
  fragment <- readLines(file.path(logs, "editor-code.R"), encoding = "UTF-8")
  plot <- eval(parse(text = paste0("(base\n", paste(fragment, collapse = "\n"), "\n)")))
  stopifnot(identical(serialize(base, NULL), before))
  saveRDS(plot, file.path(work, "replayed.rds"))
  write_scene(readRDS(file.path(work, "replayed.rds")), "replayed.json")

  original <- read_json(work, "rect_align.json")
  snapshot <- read_json(work, "edited.json")
  replayed <- read_json(work, "replayed.json")
  stopifnot(identical(snapshot$tree$node_labels, original$tree$node_labels))
  original$tree$node_labels <- snapshot$tree$node_labels <- replayed$tree$node_labels <- NULL
  n <- length(original$layers)
  # Java omits null optional annotation text when writing the snapshot.
  comparable <- function(layers) lapply(layers, function(layer) {
    if (layer$type %in% c("inner2leaf_highlight", "inner_node_annotation") &&
        is.null(layer[["text"]])) layer["text"] <- NULL
    layer
  })
  stopifnot(identical(replayed$tree, original$tree), identical(snapshot$tree, original$tree),
            identical(replayed$canvas, original$canvas), identical(snapshot$canvas, original$canvas),
            identical(head(replayed$layers, n), original$layers),
            identical(comparable(head(snapshot$layers, n)), comparable(original$layers)),
            length(snapshot$layers) == n + 3L, length(replayed$layers) == n + 3L)
  max_difference <- 0
  for (index in seq.int(n + 1L, n + 3L)) {
    layer <- snapshot$layers[[index]]
    replay <- replayed$layers[[index]]
    if (layer$type == "text") {
      # free_text() writes both the color and its legacy fill alias.
      stopifnot(identical(replay[["fill"]], layer$fill_color), is.null(layer[["fill"]]))
      replay$fill <- NULL
    }
    fields <- union(names(layer), names(replay))
    for (field in fields) {
      a <- unlist(layer[[field]])
      b <- unlist(replay[[field]])
      if (is.numeric(a) && is.numeric(b)) {
        stopifnot(length(a) == length(b))
        max_difference <- max(max_difference, abs(a - b))
      } else {
        stopifnot(identical(a, b))
      }
    }
  }
  stopifnot(max_difference <= 1e-12)
  jsonlite::write_json(list(layers = vapply(tail(replayed$layers, 3), `[[`, "", "type"),
                            base_scene_equal = TRUE, max_numeric_field_error = max_difference),
                       file.path(logs, "r-replay.json"), auto_unbox = TRUE, digits = NA, pretty = TRUE)
  cat("Replayed all three editor layers in a fresh R process\n")
}
