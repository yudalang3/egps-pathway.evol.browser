#!/usr/bin/env Rscript
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3)
stage <- args[1]
work <- args[2]
logs <- args[3]

for (file in c("tree.R", "layers.R", "runtime.R"))
  source(file.path("rPackage/R", file), encoding = "UTF-8")

base <- yytree("((A:1,B:1.2):1,(C:2,D:5):2);", width = 1000, height = 800,
               blank_top = 30, blank_left = 70, blank_right = 45, blank_bottom = 40) +
  layout(name = "rect") + leaf_labels(font_family = "Arial", font_size = 12)

if (stage == "prepare") {
  writeLines(.scene_json(base), file.path(work, "base.json"), useBytes = TRUE)
  writeLines(c(capture.output(sessionInfo()),
               paste("ape", as.character(utils::packageVersion("ape"))),
               paste("jsonlite", as.character(utils::packageVersion("jsonlite")))),
             file.path(logs, "r-environment.txt"))
} else if (stage == "replay") {
  trials <- jsonlite::fromJSON(file.path(logs, "events.json"), simplifyVector = FALSE)
  base_scene <- jsonlite::fromJSON(file.path(work, "base.json"), simplifyVector = FALSE)
  base_bytes <- serialize(base, NULL)
  stopifnot(length(trials) == 9, identical(.scene_json(base), .scene_json(unserialize(base_bytes))))
  modes <- list(percent = c(10, 8), relative = c(1000, 800), pixel = c(1, 1))
  keys <- c("x1", "y1", "x2", "y2")
  styles <- c("type", "fill_color", "line_color", "line_thickness", "line_type",
              "head_style", "head_length", "head_width")
  same <- function(actual, expected) {
    isTRUE(all.equal(actual, expected, tolerance = 0, check.attributes = TRUE))
  }
  rows <- list()
  codes <- list()
  for (trial in trials) {
    id <- trial$id
    snapshot <- jsonlite::fromJSON(file.path(work, paste0(id, "-snapshot.json")), simplifyVector = FALSE)
    expected <- tail(snapshot$layers, 1)[[1]]
    # The Java snapshot omits an absent node-label field that R writes as JSON null.
    base_tree <- base_scene$tree
    snapshot_tree <- snapshot$tree
    stopifnot(identical(snapshot_tree$node_labels, base_tree$node_labels))
    base_tree$node_labels <- snapshot_tree$node_labels <- NULL
    stopifnot(length(snapshot$layers) == length(base_scene$layers) + 1L,
              identical(snapshot_tree, base_tree), identical(snapshot$canvas, base_scene$canvas),
              identical(head(snapshot$layers, -1L), base_scene$layers))
    target_points <- unlist(c(trial$mrca_reference, trial$leaf_reference))
    for (mode in names(modes)) {
      name <- paste(id, mode, sep = "-")
      code <- paste(readLines(file.path(logs, paste0(name, ".R")), encoding = "UTF-8"), collapse = "\n")
      if (is.null(codes[[mode]])) codes[[mode]] <- code
      if (!identical(code, codes[[mode]])) stop(name, ": generated code varied with view state")
      plot <- eval(parse(text = paste0("(base\n", code, "\n)")))
      stopifnot(inherits(plot, "yytree"), identical(serialize(base, NULL), base_bytes))
      rds <- file.path(work, paste0(name, ".rds"))
      saveRDS(plot, rds)
      restored <- readRDS(rds)
      stopifnot(identical(serialize(plot, NULL), serialize(restored, NULL)))
      scene <- .scene_json(restored)
      object <- jsonlite::fromJSON(scene, simplifyVector = FALSE)
      stopifnot(identical(object$tree, base_scene$tree), identical(object$canvas, base_scene$canvas),
                identical(head(object$layers, -1L), base_scene$layers),
                length(object$layers) == length(snapshot$layers))
      arrow <- tail(object$layers, 1)[[1]]
      stopifnot(identical(arrow$mode, mode),
                all(vapply(styles, function(key) same(arrow[[key]], expected[[key]]), logical(1))))
      xy <- unlist(arrow[keys], use.names = FALSE) * rep(modes[[mode]], 2)
      snapshot_xy <- unlist(expected[keys], use.names = FALSE) * rep(modes$percent, 2)
      geometry_error <- max(abs(xy - snapshot_xy))
      snap_error <- max(sqrt(colSums(matrix(xy - target_points, nrow = 2)^2)))
      stopifnot(geometry_error <= 1e-12, snap_error <= 1e-9)
      writeLines(scene, file.path(work, paste0(name, ".json")), useBytes = TRUE)
      rows[[name]] <- data.frame(scenario = id, mode = mode,
                                 geometry_error_px = geometry_error, snap_error_px = snap_error,
                                 rds_equal = TRUE, base_equal = TRUE, style_equal = TRUE)
    }
  }
  write.table(do.call(rbind, rows), file.path(logs, "r-replay.tsv"), sep = "\t", row.names = FALSE, quote = FALSE)
  cat(length(rows), "R fragments executed and verified across view and RDS state\n")
} else {
  stop("Unknown stage: ", stage)
}
