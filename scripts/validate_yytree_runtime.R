# Native installation and export checks against a freshly built package archive.
args <- commandArgs(trailingOnly = TRUE)
if (!length(args) %in% c(5L, 6L))
  stop("Usage: Rscript --vanilla scripts/validate_yytree_runtime.R EGPS_HOME ARCHIVE PYTHON PDFTOPPM REPORT_DIR")
egps <- normalizePath(args[1], winslash = "/", mustWork = TRUE)
archive <- normalizePath(args[2], winslash = "/", mustWork = TRUE)
python <- args[3]
pdftoppm <- args[4]
dir.create(args[5], recursive = TRUE, showWarnings = FALSE)
reports <- normalizePath(args[5], winslash = "/", mustWork = TRUE)
project <- getwd()
dir.create("temp", showWarnings = FALSE)
work <- tempfile("yytree-native-", tmpdir = normalizePath("temp", winslash = "/"))
dir.create(work)
lib <- file.path(work, "library")
classes <- file.path(work, "tests")
dir.create(lib)
dir.create(classes)
windows <- .Platform$OS.type == "windows"
rscript <- file.path(R.home("bin"), if (windows) "Rscript.exe" else "Rscript")
r <- file.path(R.home("bin"), if (windows) "R.exe" else "R")
javac <- if (nzchar(Sys.getenv("JAVA_HOME"))) {
  file.path(Sys.getenv("JAVA_HOME"), "bin", if (windows) "javac.exe" else "javac")
} else "javac"
jdk_java <- if (file.exists(javac)) file.path(dirname(javac), if (windows) "java.exe" else "java") else "java"

run <- function(command, args, wd = project) {
  invisible(processx::run(command, args, wd = wd, echo = TRUE, timeout = 300000))
}
run(javac, "-version")
run(python, c("-c", "import PIL, lxml, pypdf"))
run(pdftoppm, "-v")
if (windows && endsWith(archive, ".zip")) {
  utils::install.packages(archive, lib = lib, repos = NULL, type = "win.binary")
} else {
  run(r, c("CMD", "INSTALL", paste0("--library=", lib), archive))
}
.libPaths(c(lib, .libPaths()))
library(yytree, lib.loc = lib)
root <- yytree:::.resolve_egps_root(egps)
bundled <- yytree:::.resolve_java_runtime(root, java_home = if (length(args) == 6L && args[6] == "--allow-system-java") Sys.getenv("JAVA_HOME") else "")
config <- config_yytree(egps)
probe <- jsonlite::fromJSON(config$probe)
stopifnot(identical(config$java, bundled$java))
if (Sys.info()[["sysname"]] == "Darwin") {
  stopifnot(Sys.info()[["machine"]] == "arm64", probe$architecture == "aarch64",
            grepl("/Contents/Resources/jre/Contents/Home$", config$java))
}
quit_yytree()

bridge <- system.file("java", "yytree-bridge.jar", package = "yytree")
jars <- list.files(file.path(root, "dependency-egps"), "\\.jar$", full.names = TRUE)
classpath <- paste(c(bridge, jars), collapse = .Platform$path.sep)
suites <- c("YyTreeGeometryTest", "PdfExportTest", "FreeShapeEditorTest")
test_sources <- file.path("rPackage/java/src/test/java/api/rpython/yytree", paste0(suites, ".java"))
run(javac, c("--release", "25", "-encoding", "UTF-8", "-cp", classpath, "-d", classes, test_sources))
for (suite in suites) {
  # PDFBox's independent text reader needs Unsafe, which can be absent from the bundled runtime.
  executable <- if (suite == "PdfExportTest") jdk_java else bundled$executable
  result <- run(executable,
                c(yytree:::.read_egps_jvm_args(root), "-Djava.awt.headless=true",
                  "-cp", paste(classes, classpath, sep = .Platform$path.sep),
                  paste0("api.rpython.yytree.", suite)), wd = work)
  writeLines(c(result$stdout, result$stderr), file.path(reports, paste0(suite, ".log")))
}

Sys.setenv(YYTREE_VALIDATION_LIBRARY = lib, YYTREE_VALIDATION_WORK = work, YYTREE_VALIDATION_REPORTS = reports)
run(rscript, c("--vanilla", "scripts/test_yytree_binary.R", archive, egps))
run(rscript, c("--vanilla", "scripts/test_yytree_lifecycle.R", egps))
run(rscript, c("--vanilla", "scripts/test_yytree_audit.R", egps))
run(rscript, c("--vanilla", "scripts/test_yytree_examples.R", egps))
out <- file.path(work, "exports")
run(rscript, c("--vanilla", "scripts/test_yytree_pdf_vector.R", egps, out, lib))
run(python, c("scripts/check_yytree_exports_structural.py", "--dir", out, "--pdftoppm", pdftoppm,
              "--require-pdf-pixels", "--report", file.path(reports, "exports.json")))
run(python, c("scripts/test_yytree_exports_structural.py", out))
fixture <- file.path(work, "temp/yytree-free-shapes/roundtrip.json")
run(rscript, c("--vanilla", "scripts/test_yytree_free_shapes_replay.R",
               egps, lib, python, fixture, file.path(reports, "replay")))

sha256 <- function(path) {
  if (!nzchar(path)) return(NULL)
  code <- "import hashlib,sys,pathlib; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())"
  trimws(processx::run(python, c("-c", code, path))$stdout)
}
jsonlite::write_json(list(
  commit = trimws(processx::run("git", c("rev-parse", "HEAD"))$stdout),
  working_tree_dirty = nzchar(processx::run("git", c("status", "--porcelain"))$stdout),
  system = as.list(Sys.info()[c("sysname", "release", "machine")]), r = R.version.string,
  java = probe$java, java_arch = probe$architecture, java_executable = bundled$executable,
  archive_sha256 = sha256(archive), bridge_sha256 = sha256(bridge),
  egps_zip_sha256 = sha256(Sys.getenv("YYTREE_EGPS_ARCHIVE")), passed = TRUE
), file.path(reports, "runtime.json"), auto_unbox = TRUE, pretty = TRUE, null = "null")
