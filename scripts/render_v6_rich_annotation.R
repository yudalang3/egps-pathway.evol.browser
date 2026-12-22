# Render the v6 rich-annotation ggplot-style '+' showcase directly via yytree
# Combines rPackage/examples/example28_complete_biological_figure.R and rPackage/human_test/run4_add_annotation_in_tree.R
args <- commandArgs(trailingOnly = TRUE)
out_dir <- if (length(args) >= 1L) args[1] else "temp/v6_assets"
egps_home <- if (length(args) >= 2L) args[2] else "c:/Users/yudal/Documents/project/eGPS2/eGPS_v2_windows_x64"
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

lib <- file.path(getwd(), "rPackage", "library")
library(yytree, lib.loc = lib)
config_yytree(egps_home, max_memory_heap = "4g", restart = TRUE)

tree <- "(((Arabidopsis:1,Rice:1):1,Yeast:2):1,((Worm:1,Fly:1):1,(Zebrafish:2,(Frog:1,(Human:1,Mouse:1):1):1):1):1);"
leaf_names <- yytree(tree)$tree$labels

categories <- data.frame(
  name = leaf_names,
  group = factor(c("plant", "plant", "fungus", rep("animal", 6)), levels = c("plant", "fungus", "animal")),
  habitat = factor(c("land", "land", "land", "land", "land", "water", "water", "land", "land"), levels = c("land", "water"))
)
cat_palette <- list(
  group = c(plant = "#2CA25F", fungus = "#E6AB02", animal = "#4C6FA5"),
  habitat = c(land = "#D95F02", water = "#1B9E77")
)

set.seed(42)
measurements <- matrix(
  rnorm(length(leaf_names) * 4),
  nrow = length(leaf_names),
  ncol = 4,
  dimnames = list(leaf_names, c("control", "treated", "score", "expression"))
)
label_colors <- data.frame(name = c("Human", "Mouse"), color = "#B7EFC5")

p_rich <- yytree(tree, width = 1040, height = 720, blank_top = 30, blank_bottom = 86, blank_left = 20, blank_right = 145) +
  yytree::layout(name = "slant") +
  leaf_labels(show = TRUE, font_size = 17, gap_length = 8) +
  leaf_label_render(label_colors) +
  leaf_render(size = 4.5, fill = "#2E6B8A") +
  inner_node_render(name1 = "Human", name2 = "Mouse", size = 5.5, fill = "#1B9E77") +
  inner2leaf_highlight("Zebrafish", "Mouse", fill = "#66BB6638") +
  inner2leaf_highlight("Worm", "Fly", fill = "#756BB12E") +
  inner_node_annotation("Arabidopsis", "Rice", text = "Plants", shape = "rect", fill = "#2CA25F88", text_position = "topleft") +
  inner_node_annotation("Frog", "Mouse", text = "Tetrapods", shape = "triangle", fill = "#E6AB02AA", text_position = "bottomleft") +
  inner_node_annotation("Human", "Mouse", text = "Mammals", shape = "ellipse", fill = "#D95F5F99", text_position = "bottomleft") +
  leaf_annotation_rect(categories, colors = cat_palette, width = 26, text_rotation = 55,
                       title = c(group = "Group", habitat = "Habitat"), legend = "top_right") +
  leaf_annotation_gap(width = 12) +
  leaf_annotation_heatmap(measurements, colors = c("#2166AC", "#F7F7F7", "#B2182B"), limits = c(-2, 2),
                          width = 26, text_rotation = 55, title = "Assay z-score", legend = "bottom_right")

scene_json <- yytree:::.scene_json(p_rich)
writeLines(scene_json, file.path(out_dir, "rich_annotation_example28_run4.json"), useBytes = TRUE)
export(p_rich, file.path(out_dir, "rich_annotation_example28_run4.svg"))
export(p_rich, file.path(out_dir, "rich_annotation_example28_run4.pdf"))

cat("Rendered rich annotation showcase SVG & PDF into:", out_dir, "\n")
quit_yytree()
