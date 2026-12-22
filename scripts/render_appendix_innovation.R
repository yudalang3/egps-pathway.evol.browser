#!/usr/bin/env Rscript
# Run from the repository root with the eGPS selfTest directory as the first argument.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1L)
suppressPackageStartupMessages(pkgload::load_all("rPackage"))
work <- "temp/appendix-innovation"
out <- "manuscripts/workthrough/p_innovation_points/preview/appendix/innovation"
for (dir in c(work, out)) dir.create(dir, recursive = TRUE, showWarnings = FALSE)
path <- function(file) file.path("data/case_study/human_cyp57", paste0("human_cyp57_", file))
tree <- ape::read.tree(path("bionj.nwk"))
genes <- tree$tip.label
read_table <- function(file) {
  tab <- read.delim(path(file), row.names = 1, check.names = FALSE)
  stopifnot(setequal(rownames(tab), genes), !anyNA(tab))
  tab[genes, , drop = FALSE]
}
meta <- read_table("categorical.tsv")
tpm <- as.matrix(read_table("expression_tpm.tsv"))
values <- as.matrix(read_table("expression_log2tpm.tsv"))
tissues <- c("Liver", "Intestine", "Kidney", "Adrenal", "Lung", "Brain", "Heart", "Testis")
stopifnot(length(genes) == 57L, !anyDuplicated(genes), identical(colnames(values), tissues),
          identical(dimnames(values), dimnames(tpm)), min(tpm) >= 0,
          max(abs(log2(1 + tpm) - values)) <= 0.00013, max(values) == 12.2845)
blues <- c("#F2F5FA", "#93B4D5", "#496DAF", "#222653")
limits <- c(0, 12.2845)
ink <- "#20344E"
teal <- "#0D817B"
orange <- "#C75426"

# This seven-tip subtree and its canvas positions are fixed for the illustrated example.
subtree <- ape::extract.clade(tree, ape::getMRCA(tree, c("CYP24A1", "CYP11B1")))
leaves <- subtree$tip.label
stopifnot(setequal(leaves, genes[meta$clan == "Mitochondrial"]),
          identical(leaves, c("CYP24A1", "CYP27B1", "CYP27C1", "CYP27A1", "CYP11A1", "CYP11B2", "CYP11B1")))
mat <- values[leaves, ]
label <- function(x, y, text, size = 24, color = ink, align = "left") {
  free_text(x, y, text, mode = "pixel", locator = align, gap = 0, color = color, size = size)
}
line <- function(x1, y1, x2, y2, color, width = 2) {
  free_line(x1, y1, x2, y2, mode = "pixel", line_color = color, line_thickness = width)
}
points_xy <- function(...) matrix(c(...), ncol = 2, byrow = TRUE)
x0 <- 750
y0 <- 176
cw <- 112
ch <- 100
x <- x0 + (seq_along(tissues) - 0.5) * cw
y <- y0 + (seq_along(leaves) - 0.5) * ch
plot <- yytree(subtree, width = 1700, height = 1020, blank_left = 52, blank_right = 1045,
               blank_top = y[1], blank_bottom = 1020 - tail(y, 1) - 35) +
  yytree::layout(name = "rect_align") +
  leaf_render(size = 6, fill = teal) +
  leaf_labels(font_family = "Arial", font_size = 29, align = "left", gap_length = 14) +
  inner_node_render(name1 = "CYP11A1", name2 = "CYP11B1", size = 7, fill = orange) +
  label(50, 71, "Mitochondrial CYP genes", 42) +
  label(x0, 68, "GTEx v10", 33) +
  label(x0 + 178, 68, "log2(median TPM + 1)", 26, "#506078") +
  line(51, 102, 1645, 102, "#B4C6D5") +
  free_heatmap(x0, y0, 8 * cw, 7 * ch, mat, mode = "pixel", colors = blues, limits = limits) +
  free_heatmap(1330, 48, 228, 20, matrix(seq(0, limits[2], length.out = 114), nrow = 1),
               mode = "pixel", colors = blues, limits = limits) +
  label(1314, 67, "0", 24, ink, "right") + label(1572, 67, "12.28", 24)
for (j in seq_along(tissues)) {
  plot <- plot + label(x[j], 152, tissues[j], 23, if (j == 4) orange else ink, "center")
  if (j > 1) plot <- plot + line(x0 + (j - 1) * cw, y0, x0 + (j - 1) * cw, y0 + 7 * ch, "white", 4)
}
for (i in seq_along(leaves)) {
  if (i > 1) plot <- plot + line(x0, y0 + (i - 1) * ch, x0 + 8 * cw, y0 + (i - 1) * ch, "white", 4)
  for (j in seq_along(tissues)) {
    plot <- plot + label(x[j], y[i] + 9, sprintf("%.2f", mat[i, j]), 25,
                         if (mat[i, j] >= 6.3) "white" else ink, "center")
  }
}
# Two distinct comparisons: a pair of kidney cells and the three CYP11 adrenal cells.
plot <- plot +
  free_polygon(points_xy(x[4] - 10, 158, x[4] + 10, 158, x[4], 171), mode = "pixel",
               fill_color = orange, line_color = NA) +
  free_ellipse(x[3], y[1] + ch / 2, 98, 180, mode = "pixel", line_color = teal, line_thickness = 4) +
  free_bezier(points_xy(656, y[1], 717, y[1], 717, y[2], 656, y[2]), mode = "pixel",
              line_color = teal, line_thickness = 5) +
  free_bezier_ring(points_xy(655, y[5], 728, y[5], 728, y[7], 655, y[7]),
                   points_xy(655, y[5] + 15, 693, y[5] + 15, 693, y[7] - 15, 655, y[7] - 15),
                   mode = "pixel", fill_color = "#DA8057") +
  free_rectangle(x[4] - 55, y[5] - 49, 110, 298, mode = "pixel", line_color = orange, line_thickness = 5) +
  free_arrow(1210, 943, x[4] + 13, 892, mode = "pixel", line_color = orange, line_thickness = 4,
             head_style = "filled", head_length = 20, head_width = 16) +
  label(1226, 953, "CYP11 adrenal expression", 30, orange) +
  label(51, 953, "CYP24A1 and CYP27B1 in kidney", 30, teal)
types <- vapply(plot$layers, function(l) l$type, "")
stopifnot(all(c("text", "line", "ellipse", "rectangle", "polygon", "arrow", "bezier",
                "bezier_ring", "free_heatmap") %in% types))
config_yytree(args[1])
stem <- file.path(normalizePath(out, winslash = "/"), "cyp_free_shapes")
export(plot, paste0(stem, ".svg"))
invisible(yytree:::.runtime_request("renderPng", yytree:::.scene_json(plot), paste0(stem, ".png")))
quit_yytree()

# Audit the rendered vector file because free heatmaps have no automatic leaf matching.
svg <- xml2::read_xml(paste0(stem, ".svg"), options = "NONET")
xml2::xml_ns_strip(svg)
text_nodes <- xml2::xml_find_all(svg, "//text")
words <- xml2::xml_text(text_nodes)
baselines <- as.numeric(xml2::xml_attr(text_nodes, "y"))
matrix_text <- as.numeric(xml2::xml_attr(text_nodes, "x")) >= x0 &
  baselines > y0 & baselines < y0 + 7 * ch
stopifnot(length(xml2::xml_find_all(svg, "//image")) == 0L,
          length(xml2::xml_find_all(svg, "//rect[@width='112' and @height='100']")) == length(mat),
          identical(words[words %in% leaves], leaves),
          max(abs(baselines[match(leaves, words)] - y - 9)) < 2,
          identical(words[matrix_text], sprintf("%.2f", as.vector(t(mat)))))

# Keep raw median TPM in the tooltip and log-transformed values in the aligned tracks.
metadata <- data.frame(name = genes, UniProt = meta$uniprot_acc, Clan = meta$clan,
                       Location = meta$location, Substrate = meta$substrate)
for (tissue in tissues) metadata[[paste(tissue, "TPM")]] <- sprintf("%.4f", tpm[, tissue])
hover <- yytree(tree, width = 930, height = 2340, blank_top = 26, blank_left = 18,
                blank_bottom = 75, blank_right = 20) +
  yytree::layout(name = "rect_align") +
  leaf_labels(font_family = "Arial", font_size = 20, align = "left", gap_length = 10) +
  leaf_render(size = 4, fill = "#247B84") +
  leaf_annotation_heatmap(values, legend = "none", width = 28, colors = blues, limits = limits) +
  interact(metadata)
writeLines(yytree:::.scene_json(hover), file.path(work, "hover.json"), useBytes = TRUE)
cat("Verified 57 genes and 456 expression values. Prepared nine free shape types and a hover scene.\n")
