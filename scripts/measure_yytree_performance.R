#!/usr/bin/env Rscript
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 4L)
work <- normalizePath(args[1], winslash = "/")
logs <- normalizePath(args[2], winslash = "/")
java <- args[3]
classpath <- args[4]

for (file in c("tree.R", "layers.R", "runtime.R"))
  source(file.path("rPackage/R", file), encoding = "UTF-8")

packages <- c("ape", "jsonlite", "processx", "ps", "microbenchmark")
stopifnot(all(vapply(packages, requireNamespace, logical(1), quietly = TRUE)))
now <- microbenchmark::get_nanotime
ms <- function(start) (now() - start) / 1e6
table_file <- function(data, name) {
  write.table(data, file.path(logs, name), sep = "\t", quote = FALSE, row.names = FALSE)
}
scales <- c(100L, 1000L, 5000L)
sizes <- function() {
  for (n in scales) {
    set.seed(20261210L + n, kind = "Mersenne-Twister", normal.kind = "Inversion", sample.kind = "Rejection")
    tree <- ape::rtree(n)
    heat <- matrix(rnorm(n * 20L), n, dimnames = list(tree$tip.label, sprintf("V%02d", 1:20)))
    hover <- data.frame(name = tree$tip.label, benchmark_group = rep(LETTERS[1:4], length.out = n))
    plot <- yytree(tree, width = 1600, height = 1000, blank_top = 20, blank_bottom = 85,
                   blank_left = 40, blank_right = 35) +
      layout(name = "rect_align") + leaf_labels(font_family = "Arial", font_size = 11) +
      leaf_annotation_heatmap(heat, legend = "none", limits = c(-3, 3), width = 12) + interact(hover)
    writeLines(ape::write.tree(tree, digits = 17), file.path(work, paste0("tree-", n, ".nwk")))
    writeLines(.scene_json(plot), file.path(work, paste0("scene-", n, ".json")), useBytes = TRUE)
  }
}

jvm_args <- c("-Xmx4g", "-Xss8m", "-Dfile.encoding=UTF-8", "-Djava.awt.headless=true",
              "@eGPS.args", "-cp", classpath)
probe_config <- list(root = normalizePath(".", winslash = "/"), java = dirname(dirname(java)),
                     max_memory_heap = "4g", max_memory_stack = "8m")

start_trial <- function(id) {
  started <- now()
  config <- .runtime_start(probe_config, list(command = java,
    args = c(jvm_args, "api.rpython.yytree.YyTreeProcess")))
  cold_ms <- ms(started)
  on.exit({
    suppressMessages(quit_yytree())
    file.copy(config$log, file.path(logs, paste0(id, "-startup-java.log")))
  })
  first <- jsonlite::fromJSON(config$probe)
  stopifnot(first$pid == config$pid, !first$desktopLaunched)
  warm_ms <- vapply(seq_len(5L), function(index) {
    started <- now()
    response <- .runtime_request("probeRuntime")
    elapsed <- ms(started)
    stopifnot(jsonlite::fromJSON(response)$pid == first$pid)
    elapsed
  }, numeric(1))
  writeLines(config$probe, file.path(logs, paste0(id, "-startup-probe.json")))
  data.frame(phase = c("jvm_cold_probe", rep("jvm_warm_probe", length(warm_ms))),
             sample = c(1L, seq_along(warm_ms)), ms = c(cold_ms, warm_ms), base_draws = NA_integer_,
             pid = first$pid)
}

workload_trial <- function(id, n) {
  output <- file.path(logs, paste0(id, "-workload.json"))
  stdout <- file.path(logs, paste0(id, "-workload-stdout.log"))
  stderr <- file.path(logs, paste0(id, "-workload-stderr.log"))
  process <- processx::process$new(java, c(jvm_args, "api.rpython.yytree.MeasureYyTreePerformance",
    file.path(work, paste0("scene-", n, ".json")), output, n),
    stdout = stdout, stderr = stderr, cleanup = TRUE, windows_hide_window = TRUE)
  on.exit(if (process$is_alive()) process$kill())
  handle <- ps::ps_handle(process$get_pid())
  started <- now()
  samples <- list()
  while (process$is_alive()) {
    timestamp <- ms(started)
    if (timestamp > 180000) stop(id, ": benchmark worker timed out")
    sample <- tryCatch(ps::ps_memory_info(handle), no_such_process = function(error) NULL)
    if (!is.null(sample) && sample[["rss"]] > 0) {
      peak <- if ("peak_wset" %in% names(sample)) sample[["peak_wset"]] else NA_real_
      samples[[length(samples) + 1L]] <- data.frame(ms = timestamp, rss_bytes = sample[["rss"]],
                                                   os_peak_working_set_bytes = peak)
    }
    process$wait(40L)
  }
  if (process$get_exit_status() != 0L || !file.exists(output))
    stop(id, ": benchmark worker failed. ", paste(readLines(stderr, warn = FALSE), collapse = "\n"))
  result <- jsonlite::fromJSON(output)
  stopifnot(result$pid == process$get_pid(), result$leaves == n, length(samples) > 0L)
  result$working_set <- do.call(rbind, samples)
  result
}

quantiles <- function(table, metric) {
  groups <- split(table, list(table$leaves, table$phase), drop = TRUE)
  do.call(rbind, lapply(groups, function(rows) {
    values <- rows[[metric]]
    data.frame(leaves = rows$leaves[1], phase = rows$phase[1], runs = length(unique(rows$trial)),
               samples = length(values), median = median(values), min = min(values),
               max = max(values), p95 = unname(quantile(values, .95)),
               base_draws = if (metric == "ms" && !all(is.na(rows$base_draws))) sum(rows$base_draws) else NA_integer_)
  }))
}

sizes()
writeLines(c(capture.output(sessionInfo()), capture.output(ps::ps_system_memory()),
             paste("CPU logical:", ps::ps_cpu_count()), paste("CPU physical:", ps::ps_cpu_count(logical = FALSE)),
             vapply(packages, function(name) paste(name, as.character(getNamespaceVersion(name))), "")),
           file.path(logs, "r-environment.txt"))

timings <- list()
memory <- list()
working_set <- list()
for (trial in 0:5) {
  order <- ((seq_along(scales) - 1L + trial) %% length(scales)) + 1L
  for (n in scales[order]) {
    id <- sprintf("n%04d-t%02d", n, trial)
    startup <- start_trial(id)
    result <- workload_trial(id, n)
    timings[[id]] <- rbind(startup, transform(result$timings, pid = result$pid))
    timings[[id]] <- transform(timings[[id]], leaves = n, trial = trial)
    memory[[id]] <- transform(result$memory, leaves = n, trial = trial, pid = result$pid,
                              max_heap_bytes = result$max_heap_bytes)
    working_set[[id]] <- transform(result$working_set, leaves = n, trial = trial, pid = result$pid)
    table_file(do.call(rbind, timings), "timings.tsv")
    table_file(do.call(rbind, memory), "jvm-memory.tsv")
    table_file(do.call(rbind, working_set), "working-set-samples.tsv")
    cat(id, "completed", if (trial == 0) "(rehearsal)" else "", "\n")
  }
}

recorded <- subset(do.call(rbind, timings), trial > 0)
mem <- subset(do.call(rbind, memory), trial > 0)
working <- subset(do.call(rbind, working_set), trial > 0)
expected_counts <- c(jvm_cold_probe = 5L, jvm_warm_probe = 25L, first_theme_setup = 5L, first_prepare_layout = 5L,
                     first_cache_ready = 5L, first_cached_paint = 5L, zoom_handler = 20L,
                     zoom_immediate_paint = 20L, zoom_cache_ready = 20L, hover_handler = 100L,
                     hover_to_paint = 100L, stable_cache_paint = 100L)
for (n in scales) {
  counts <- table(recorded$phase[recorded$leaves == n])
  stopifnot(all(counts[names(expected_counts)] == expected_counts))
}
stopifnot(all(recorded$base_draws[recorded$phase %in% c("hover_to_paint", "stable_cache_paint")] == 0),
          all(recorded$base_draws[recorded$phase == "zoom_cache_ready"] >= 1))
table_file(quantiles(recorded, "ms"), "timing-summary-ms.tsv")

by_process <- split(working, list(working$leaves, working$trial), drop = TRUE)
peaks <- do.call(rbind, lapply(by_process, function(rows) {
  data.frame(leaves = rows$leaves[1], trial = rows$trial[1], memory_samples = nrow(rows),
             sampled_peak_working_set_bytes = max(rows$rss_bytes),
             reported_peak_working_set_bytes = if (all(is.na(rows$os_peak_working_set_bytes))) NA_real_
                                               else max(rows$os_peak_working_set_bytes, na.rm = TRUE))
}))
table_file(peaks, "working-set-peaks.tsv")
heap <- transform(mem, value_mib = heap_used_bytes / 1024^2, phase = paste0("heap_", phase))
nonheap <- transform(mem, value_mib = nonheap_used_bytes / 1024^2, phase = paste0("nonheap_", phase))
peak <- transform(peaks, value_mib = sampled_peak_working_set_bytes / 1024^2, phase = "sampled_peak_working_set")
common <- c("leaves", "trial", "phase", "value_mib")
table_file(quantiles(rbind(heap[common], nonheap[common], peak[common]), "value_mib"), "memory-summary-mib.tsv")
