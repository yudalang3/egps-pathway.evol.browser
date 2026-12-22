mode <- commandArgs(trailingOnly = TRUE)[1]
input <- file("stdin", "r")
request <- jsonlite::fromJSON(readLines(input, n = 1, warn = FALSE, encoding = "UTF-8"))
if (mode == "exit") quit(status = 7)
if (mode == "timeout") Sys.sleep(60)
if (mode == "mismatch") request$id <- request$id + 1
result <- if (mode == "large") {
  list(echo = request$args[[1L]], message = paste(rep("Unicode \u6811 \u53f6 ", 30000), collapse = ""))
} else {
  "ok"
}
response <- enc2utf8(paste0(jsonlite::toJSON(list(id = request$id, ok = TRUE, result = result),
                                            auto_unbox = TRUE), "\n"))
# Write UTF-8 bytes just as the Java server does, including in a C locale.
# Force an incomplete line before the rest of the response arrives.
writeLines(substr(response, 1L, 10L), stdout(), sep = "", useBytes = TRUE)
flush(stdout())
Sys.sleep(.05)
writeLines(substring(response, 11L), stdout(), sep = "", useBytes = TRUE)
flush(stdout())
Sys.sleep(60)
