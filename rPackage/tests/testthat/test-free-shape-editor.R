test_that("endpoint selectors persist and reject invalid names", {
  tree <- yytree("((A:1,B:1):1,C:2);")
  plain <- free_line(0, 0, 1, 1)
  expect_false("start_anchor" %in% names(plain))
  line <- free_line(0, 0, 1, 1, start_anchor = "C", end_anchor = c("B","A"))
  expect_equal((tree + line)$layers[[1]]$end_anchor, c("B","A"))
  expect_error(tree + free_arrow(0,0,1,1,end_anchor="unknown"), "uniquely named")
  for (invalid in list("", NA_character_, 3, c("A","A"), c("A","B","C")))
    expect_error(free_bezier(matrix(1:8,4), start_anchor=invalid), "start_anchor")
})

test_that("arrow heads have validated independent dimensions", {
  arrow <- free_arrow(.1, .2, .3, .4, line_thickness = 5, head_style = "filled", head_length = 20, head_width = 14)
  expect_equal(arrow$head_style, "filled")
  expect_equal(arrow$head_length, 20)
  expect_equal(arrow$head_width, 14)
  expect_equal(free_arrow(0, 0, 1, 1)$head_style, "open")
  expect_null(free_arrow(0, 0, 1, 1)$head_length)
  for (value in list(0, -1, Inf, NA_real_, c(1, 2), "10", 1+1i)) {
    expect_error(free_arrow(0, 0, 1, 1, head_length = value), "head_length")
    expect_error(free_arrow(0, 0, 1, 1, head_width = value), "head_width")
  }
  expect_error(free_arrow(0, 0, 1, 1, head_style = "round"))
})

test_that("free heatmap retains reproducible source data", {
  values <- matrix(c(-1, NA, 2, 5), 2)
  layer <- free_heatmap(.1, .2, .3, .4, values, colors = c("#12345680", "white"), limits = c(-1, 5))
  expect_identical(layer$source$matrix, values)
  expect_equal(layer$source$colors, c("#12345680", "#FFFFFFFF"))
  expect_equal(layer$source$limits, c(-1, 5))
  expect_identical(layer$cells, .heat_colors(values, c("#12345680", "white"), c(-1, 5))$cells)
  expect_null(free_heatmap(0, 0, 1, 1, values)$source$limits)
  scene <- yytree("(A:1,B:1);") + layer
  decoded <- jsonlite::fromJSON(.scene_json(scene), simplifyVector = FALSE)$layers[[1]]$source
  expect_length(decoded$matrix, 2)
  expect_length(decoded$colors, 2)
  expect_silent(.scene_json(yytree("(A:1,B:1);") + free_heatmap(0, 0, 1, 1, values)))
})

test_that("free_text normalizes line breaks and rejects tabs and other control characters", {
  multi <- free_text(.1, .2, "Line 1\r\nLine 2\rLine 3", locator = "center")
  expect_identical(multi$text, "Line 1\nLine 2\nLine 3")
  for (bad in c("a\tb", "a\x01b", "a\x7fb", "a\u0085b")) {
    expect_error(free_text(.1, .2, bad), "control characters|tabs")
  }
})

test_that("all 18 editor scenarios replay their layers and round-trip through RDS", {
  fixtures <- jsonlite::fromJSON(test_path("fixtures", "free-shape-roundtrip.json"), simplifyVector = FALSE)
  expect_length(verify_replay_manifest(fixtures), 18L)
  base_plot <- yytree("(A:1,B:2);", width = 1000, height = 800)
  base_snapshot <- serialize(base_plot, NULL)
  rds <- tempfile(fileext = ".rds")
  on.exit(unlink(rds))

  for (fixture in fixtures) {
    code <- trimws(fixture$code)
    expr <- if (identical(code, "# No free shapes")) "base_plot" else paste("base_plot", code)
    replayed <- eval(parse(text = expr, encoding = "UTF-8"))
    expect_s3_class(replayed, "yytree")
    expect_identical(serialize(base_plot, NULL), base_snapshot)
    saveRDS(replayed, rds)
    scene <- .scene_json(replayed)
    expect_identical(scene, .scene_json(readRDS(rds)))
    actual <- jsonlite::fromJSON(scene, simplifyVector = FALSE)$layers
    expect_error(verify_replay_layers(actual, fixture), NA)
  }

  expect_error(verify_replay_manifest(list()), "18 unique")
  expect_error(verify_replay_manifest(fixtures[-1]), "18 unique")
  expect_error(verify_replay_manifest(c(fixtures[-1], fixtures[2])), "18 unique")
  expect_error(verify_replay_evidence(fixtures, tempfile()), "Missing Java replay audit")
  for (i in seq_along(fixtures)) fixtures[[i]]$java_snapshot_png <- rds
  audit <- tempfile(fileext = ".json")
  on.exit(unlink(audit), add = TRUE)
  jsonlite::write_json(list(fixture_count = 18L, legacy_heatmap_rejected = TRUE,
    unsaved_edit_isolated_from_scene = TRUE, blk05_multiline_verified = TRUE,
    blk05_control_chars_rejected = TRUE, empty_list_code = "# No free shapes"),
    audit, auto_unbox = TRUE)
  fixtures[[1]]$checks$zorder_probe <- NULL
  expect_error(verify_replay_evidence(fixtures, audit), "Z-order probe")
  expect_false(replay_equal(600 + 1e-10, 600, replay_geometry_tol))
  expect_true(replay_equal(600 + 5e-13, 600, replay_geometry_tol))
  first <- eval(parse(text = paste("base_plot", fixtures[[1]]$code), encoding = "UTF-8"))
  first_actual <- jsonlite::fromJSON(.scene_json(first),
                                     simplifyVector = FALSE)$layers
  first_with_null <- first_actual
  first_with_null[[1]]["extra_null"] <- list(NULL)
  expect_true("extra_null" %in% names(first_with_null[[1]]))
  expect_error(verify_replay_layers(first_with_null, fixtures[[1]]), NA)
  first_with_extra <- first_actual
  first_with_extra[[1]]$unexpected_field <- 1
  expect_error(verify_replay_layers(first_with_extra, fixtures[[1]]), "unexpected extra field")
})

test_that("replay reports a one-channel difference with the failing input and colors", {
  fixtures <- jsonlite::fromJSON(test_path("fixtures", "free-shape-roundtrip.json"), simplifyVector = FALSE)
  fixture <- fixtures[[match("heatmap_rgba_ramp", verify_replay_manifest(fixtures))]]
  layers <- fixture$layers
  layers[[1]]$cells[[1]][[16]] <- "#3537383B"
  expect_error(verify_replay_layers(layers, fixture),
               "input=15 expected=#3437383B actual=#3537383B", fixed = TRUE)
})

test_that("replay validates both sides of a heatmap source and preserves numeric stroke types", {
  fixtures <- jsonlite::fromJSON(test_path("fixtures", "free-shape-roundtrip.json"), simplifyVector = FALSE)
  fixture <- fixtures[[match("heatmap_all_na", replay_names)]]
  layers <- fixture$layers
  source <- layers[[1]]$source
  layers[[1]]$source <- rev(source)
  layers[[1]]$source["limits"] <- list(NULL)
  expect_error(verify_replay_layers(layers, fixture), NA)
  layers[[1]]$source$limits <- list(0, 10)
  expect_error(verify_replay_layers(layers, fixture), "field source differs")
  layers[[1]]$source <- source
  layers[[1]]$source["unexpected"] <- list(NULL)
  expect_error(verify_replay_layers(layers, fixture), "field source differs")
  layers[[1]]$source$unexpected <- 1
  expect_error(verify_replay_layers(layers, fixture), "field source differs")
  layers[[1]]$source <- source
  layers[[1]]$source$colors <- NULL
  expect_error(verify_replay_layers(layers, fixture), "field source differs")
  layers[[1]]$source <- source
  layers[[1]]$source$matrix[[1]][[1]] <- 1
  expect_error(verify_replay_layers(layers, fixture), "field source differs")
  layers[[1]]$source <- source
  fixture$layers[[1]]$line_thickness <- NULL
  for (invalid in list("0", FALSE, list(0))) {
    layers[[1]]$line_thickness <- invalid
    expect_error(verify_replay_layers(layers, fixture), "line_thickness")
  }
})
