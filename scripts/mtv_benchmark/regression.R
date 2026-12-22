library(yytree,lib.loc=commandArgs(TRUE)[1])
library(testthat)
.scene_json <- yytree:::.scene_json
.heat_colors <- yytree:::.heat_colors
source('rPackage/tests/testthat/helper-free-shape-replay.R')
test_file("rPackage/tests/testthat/test-free-shape-editor.R", reporter="summary", stop_on_failure=TRUE)
