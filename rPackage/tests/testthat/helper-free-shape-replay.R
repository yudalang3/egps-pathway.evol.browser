replay_names <- c(
  "nine_shapes_modes_snap_zorder", "zorder_before_reorder", "empty_list",
  "heatmap_all_na", "heatmap_equal_limits", "heatmap_extreme_limits",
  paste0("heatmap_stops_", c(2, 3, 4, 6, 7, 8, 9, 16, 256)),
  "heatmap_rgba_ramp", "heatmap_single_na",
  "multiline_free_text"
)
replay_geometry_tol <- 1e-12
replay_snap_tol <- 1e-9

verify_replay_manifest <- function(fixtures) {
  names <- vapply(fixtures, function(fx) fx$name, "")
  if (length(names) != length(replay_names) || anyDuplicated(names) || !setequal(names, replay_names))
    stop("Expected exactly the 18 unique replay scenarios", call. = FALSE)
  names
}

verify_replay_evidence <- function(fixtures, audit_path) {
  names <- verify_replay_manifest(fixtures)
  if (!file.exists(audit_path)) stop("Missing Java replay audit", call. = FALSE)
  audit <- jsonlite::fromJSON(audit_path)
  if (!isTRUE(audit$fixture_count == length(replay_names)) ||
      !isTRUE(audit$legacy_heatmap_rejected) || !isTRUE(audit$unsaved_edit_isolated_from_scene) ||
      !isTRUE(audit$blk05_multiline_verified) || !isTRUE(audit$blk05_control_chars_rejected) ||
      !identical(audit$empty_list_code, "# No free shapes"))
    stop("Java replay audit did not pass", call. = FALSE)
  for (fx in fixtures) {
    if (!is.character(fx$java_snapshot_png) || length(fx$java_snapshot_png) != 1L ||
        !file.exists(fx$java_snapshot_png))
      stop(fx$name, ": missing Java reference PNG", call. = FALSE)
  }
  by_name <- setNames(fixtures, names)
  expected_colors <- list(nine_shapes_modes_snap_zorder = c(224L, 32L, 32L),
                          zorder_before_reorder = c(32L, 64L, 224L))
  for (name in names(expected_colors)) {
    probe <- by_name[[name]]$checks$zorder_probe
    if (!isTRUE(probe$x == 580) || !isTRUE(probe$y == 465) ||
        !identical(as.integer(unlist(probe$expected_rgb)), expected_colors[[name]]))
      stop(name, ": missing or invalid Z-order probe", call. = FALSE)
  }
  stopifnot(!is.null(by_name$nine_shapes_modes_snap_zorder$checks$snap_check),
            isTRUE(by_name$empty_list$checks$empty_list))
  audit
}

replay_equal <- function(actual, expected, tolerance = 0) {
  if (is.list(actual) && is.list(expected))
    return(length(actual) == length(expected) && identical(names(actual), names(expected)) &&
             all(vapply(seq_along(expected), function(i) replay_equal(actual[[i]], expected[[i]], tolerance), TRUE)))
  if (is.numeric(actual) && is.numeric(expected))
    return(length(actual) == length(expected) && isTRUE(all(abs(actual - expected) <= tolerance)))
  identical(actual, expected)
}

normalize_replay_source <- function(source) {
  if (!is.list(source) || is.null(names(source))) return(source)
  if (is.null(source[["limits"]])) source[["limits"]] <- NULL
  source[sort(names(source))]
}

verify_replay_layers <- function(actual, fixture) {
  expected <- fixture$layers
  name <- fixture$name
  if (length(actual) != length(expected)) stop(name, ": layer count mismatch", call. = FALSE)
  for (i in seq_along(expected)) {
    for (key in names(expected[[i]])) {
      tolerance <- if (key %in% c("source", "cells")) 0 else replay_geometry_tol
      value <- actual[[i]][[key]]
      reference <- expected[[i]][[key]]
      if (key == "source") {
        value <- normalize_replay_source(value)
        reference <- normalize_replay_source(reference)
      }
      if (!replay_equal(value, reference, tolerance)) {
        if (key == "cells" && identical(lengths(value), lengths(reference))) {
          for (row in seq_along(reference)) {
            cols <- which(!vapply(seq_along(reference[[row]]), function(col)
              identical(value[[row]][[col]], reference[[row]][[col]]), logical(1)))
            if (!length(cols)) next
            details <- vapply(utils::head(cols), function(col) paste0(
              "[", row, ",", col, "] input=", expected[[i]]$source$matrix[[row]][[col]],
              " expected=", reference[[row]][[col]], " actual=", value[[row]][[col]]), "")
            stop(name, ": layer ", i, " field cells differs: ", paste(details, collapse = "; "), call. = FALSE)
          }
        }
        stop(name, ": layer ", i, " field ", key, " differs", call. = FALSE)
      }
    }
    extra_keys <- setdiff(names(actual[[i]]), names(expected[[i]]))
    extra_non_null <- extra_keys[!vapply(extra_keys, function(k) is.null(actual[[i]][[k]]), logical(1L))]
    # R's .free()/.scene_json() emit inert carrier fields (fill via partial match of fill_color,
    # and zero-width default stroke on text/free_heatmap) that Java fixtures omit; validate their values
    # and reject any other unexpected non-null field.
    unexpected <- character()
    for (k in extra_non_null) {
      val <- actual[[i]][[k]]
      allowed <- (k == "fill" && !is.null(expected[[i]]$fill_color) && identical(val, expected[[i]]$fill_color)) ||
        (k == "line_thickness" && expected[[i]]$type %in% c("text", "free_heatmap") && replay_equal(val, 0)) ||
        (k == "line_type" && expected[[i]]$type %in% c("text", "free_heatmap") && identical(val, "solid"))
      if (!allowed) unexpected <- c(unexpected, k)
    }
    if (length(unexpected) > 0L)
      stop(name, ": layer ", i, " has unexpected extra field(s): ",
           paste(unexpected, collapse = ", "), call. = FALSE)
  }
  if (name == replay_names[1L]) {
    stopifnot(all(c("relative", "percent", "pixel") %in% vapply(actual, function(layer) layer$mode, "")),
              all(c("rectangle", "ellipse", "line", "arrow", "bezier", "bezier_ring",
                    "polygon", "text", "free_heatmap") %in% vapply(actual, function(layer) layer$type, "")))
    snap <- fixture$checks$snap_check
    layer <- actual[[snap$layer_index]]
    scale <- switch(layer$mode, relative = c(1000, 800), percent = c(10, 8), pixel = c(1, 1))
    error <- abs(c(layer[[snap$x_field]], layer[[snap$y_field]]) * scale -
                   c(snap$expected_x, snap$expected_y))
    stopifnot(layer$type == "arrow", length(error) == 2L, all(error <= replay_snap_tol))
    return(list(dx = error[1L], dy = error[2L]))
  }
  if (name == "empty_list")
    stopifnot(length(actual) == 0L, identical(trimws(fixture$code), "# No free shapes"))
  NULL
}
