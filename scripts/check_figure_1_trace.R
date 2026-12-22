#!/usr/bin/env Rscript
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1L)
logs <- args[1]
read_tree <- function(stage) ape::read.tree(file.path(logs, paste0("trace-", stage, ".nwk")))
initial <- read_tree("before")
target <- read_tree("target")
edited <- read_tree("after")
trace <- read.delim(file.path(logs, "trace.tsv"))
stopifnot(identical(initial$tip.label, edited$tip.label),
          identical(target$tip.label, edited$tip.label),
          identical(initial$edge, edited$edge), identical(target$edge, edited$edge),
          length(edited$tip.label) == 4L)
edge <- which(edited$edge[, 2] == match(trace$leaf, edited$tip.label))
stopifnot(length(edge) == 1L, identical(initial$edge.length[-edge], edited$edge.length[-edge]),
          identical(target$edge.length[-edge], edited$edge.length[-edge]),
          abs(edited$edge.length[edge] - trace$length) < 1e-12,
          target$edge.length[edge] == trace$target_length)
jsonlite::write_json(list(tips = length(edited$tip.label), topology_equal = TRUE,
                          unchanged_branches = length(edited$edge.length) - 1L,
                          initial_length = initial$edge.length[edge],
                          edited_length = edited$edge.length[edge],
                          target_length = target$edge.length[edge],
                          branch_error = abs(edited$edge.length[edge] - target$edge.length[edge]),
                          r_version = R.version.string, ape_version = as.character(packageVersion("ape"))),
                     file.path(logs, "trace-newick-check.json"), auto_unbox = TRUE, pretty = TRUE, digits = NA)
