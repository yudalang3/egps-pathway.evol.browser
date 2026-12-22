#!/usr/bin/env Rscript
# Smoke-render the locked Human CYP57 biological case study across rect_align,
# circ_align, and arch_align layouts using yytree, exporting PDF, SVG, and PNG
# previews into temp/case_study_preview/.

args <- commandArgs(trailingOnly = TRUE)

# Use the current checkout unless an installed validation build is selected.
validation_lib <- Sys.getenv("YYTREE_VALIDATION_LIBRARY")
if (nzchar(validation_lib)) {
  suppressPackageStartupMessages(library(yytree, lib.loc = validation_lib))
} else {
  suppressPackageStartupMessages(pkgload::load_all("rPackage"))
}
suppressPackageStartupMessages(library(ape))

egps_home <- if (length(args) >= 1L && nzchar(args[1])) {
  args[1]
} else if (nzchar(Sys.getenv("EGPS_HOME"))) {
  Sys.getenv("EGPS_HOME")
} else {
  "C:/Users/yudal/Documents/project/eGPS2/eGPS_v2_windows_x64"
}
if (!dir.exists(egps_home)) {
  stop("EGPS_HOME directory not found: ", egps_home, call. = FALSE)
}
config_yytree(egps_home)

data_dir <- "data/case_study/human_cyp57"
tree_path <- file.path(data_dir, "human_cyp57_bionj.nwk")
cat_path  <- file.path(data_dir, "human_cyp57_categorical.tsv")
expr_path <- file.path(data_dir, "human_cyp57_expression_log2tpm.tsv")

tr <- read.tree(tree_path)
cat_df <- read.delim(cat_path, stringsAsFactors = FALSE, check.names = FALSE)
expr_df <- read.delim(expr_path, stringsAsFactors = FALSE, check.names = FALSE)

# 1. Strict 1-to-1 tip alignment audit
stopifnot(
  length(tr$tip.label) == 57L,
  nrow(cat_df) == 57L,
  nrow(expr_df) == 57L,
  setequal(tr$tip.label, cat_df$gene),
  setequal(tr$tip.label, expr_df$gene),
  !any(is.na(cat_df$clan)),
  !any(is.na(cat_df$location)),
  !any(is.na(cat_df$substrate))
)

expr_mat <- as.matrix(expr_df[, setdiff(names(expr_df), "gene"), drop = FALSE])
rownames(expr_mat) <- expr_df$gene
na_count <- sum(is.na(expr_mat))
cat(sprintf(
  "Alignment audit PASSED: 57 tips matched 1:1 | expression matrix %dx%d (NA=%d, range=[%.2f, %.2f])\n",
  nrow(expr_mat), ncol(expr_mat), na_count,
  min(expr_mat, na.rm = TRUE), max(expr_mat, na.rm = TRUE)
))

# Prepare categorical data frame for leaf_annotation_rect
tracks_df <- data.frame(
  name = cat_df$gene,
  Clan = factor(cat_df$clan),
  Location = factor(cat_df$location),
  Substrate = factor(cat_df$substrate),
  stringsAsFactors = FALSE
)

# Helper to pick two extreme tips of a monophyletic clan in tree tip order
clan_pair <- function(clan_name) {
  tips <- cat_df$gene[cat_df$clan == clan_name]
  ord <- tr$tip.label[tr$tip.label %in% tips]
  c(ord[1], ord[length(ord)])
}

p_clan2 <- clan_pair("Clan 2")
p_clan3 <- clan_pair("Clan 3")
p_clan4 <- clan_pair("Clan 4")
p_mito  <- clan_pair("Mitochondrial")
p_clan7 <- clan_pair("Clan 7")

clade_regions <- data.frame(
  name1 = c(p_clan2[1], p_clan3[1], p_clan4[1], p_mito[1], p_clan7[1]),
  name2 = c(p_clan2[2], p_clan3[2], p_clan4[2], p_mito[2], p_clan7[2]),
  fill  = c("#3B82F626", "#EF444426", "#10B98126", "#F59E0B30", "#8B5CF626"),
  stringsAsFactors = FALSE
)

clade_notes <- data.frame(
  name1 = c(p_clan2[1], p_clan3[1], p_clan4[1], p_mito[1]),
  name2 = c(p_clan2[2], p_clan3[2], p_clan4[2], p_mito[2]),
  text  = c("Clan 2 (n=21)", "Clan 3 (n=5)", "Clan 4 (n=12)", "Mitochondrial (n=7)"),
  shape = c("ellipse", "ellipse", "ellipse", "ellipse"),
  fill  = c("#3B82F6CC", "#EF4444CC", "#10B981CC", "#F59E0BCC"),
  size  = c(10, 10, 10, 10),
  stringsAsFactors = FALSE
)

out_dir <- "temp/case_study_preview"
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

layouts <- list(
  rect_align = list(width = 1600, height = 1400),
  circ_align = list(width = 1500, height = 1500),
  arch_align = list(width = 1700, height = 1300)
)

for (lay in names(layouts)) {
  dims <- layouts[[lay]]
  p <- yytree(tr, width = dims$width, height = dims$height, blank_top = 64) +
    yytree::layout(name = lay) +
    inner2leaf_highlight(df = clade_regions) +
    inner_node_annotation(df = clade_notes) +
    leaf_labels(font_size = 11) +
    leaf_annotation_rect(tracks_df, width = 14, legend = "top_left") +
    leaf_annotation_gap(width = 10) +
    leaf_annotation_heatmap(expr_mat, width = 14, legend = "top_right") +
    free_text(
      x = dims$width / 2, y = 36,
      text = "Human CYP Superfamily (n = 57) | GTEx v10 log2(TPM+1)",
      mode = "pixel", locator = "center", size = 16
    )

  pdf_file <- file.path(out_dir, paste0("human_cyp57_", lay, ".pdf"))
  svg_file <- file.path(out_dir, paste0("human_cyp57_", lay, ".svg"))
  png_file <- file.path(out_dir, paste0("human_cyp57_", lay, ".png"))

  export(p, pdf_file)
  export(p, svg_file)
  yytree:::.runtime_request("renderPng", yytree:::.scene_json(p), png_file)

  stopifnot(
    file.exists(pdf_file) && file.info(pdf_file)$size > 1000,
    file.exists(svg_file) && file.info(svg_file)$size > 1000,
    file.exists(png_file) && file.info(png_file)$size > 1000
  )
  cat(sprintf(
    "Rendered %-10s -> PDF (%d B), SVG (%d B), PNG (%d B)\n",
    lay,
    file.info(pdf_file)$size,
    file.info(svg_file)$size,
    file.info(png_file)$size
  ))
}

quit_yytree()
cat("All 3 layout smoke renders completed cleanly.\n")
