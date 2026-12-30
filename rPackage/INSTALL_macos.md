# Installing and using yytree on macOS

[中文版](INSTALL_macos_zh.md)

This tutorial takes you from installing R to installing `yytree`, opening a phylogenetic tree preview, and exporting PDF, SVG, and PowerPoint files on a Mac. The main instructions use a standard R installation. Users who already have Conda can follow the appendix.

`yytree` is the R package in this project's `rPackage` directory. It requires R and a compatible eGPS2 distribution. eGPS2 provides tree layouts, export functionality, and the Java runtime. You can use it without opening the main eGPS2 interface.

## 1. Check your Mac and prepare the files

Click the Apple menu in the upper-left corner of the screen, open **About This Mac**, and check **Chip** or **Processor**.

| Mac type | R installer architecture | eGPS2 distribution |
| --- | --- | --- |
| Apple Silicon, such as the M1, M2, M3, or M4 family | `arm64` | `macOS_AArch64` |
| Intel Mac | `x86_64` | Requires a compatible Intel distribution, which was not tested for this tutorial |

**The plotting workflow in this tutorial was verified on an Apple Silicon Mac. Intel users should confirm that a compatible distribution is available before continuing.**

Prepare the following two files. Keep the original archives in case you need to reinstall later.

- A complete eGPS2 macOS distribution compatible with `yytree 0.1.0`, including Java 25 or later. The Apple Silicon archive is typically named `eGPS_v2_macOS_AArch64.zip`.
- The R package archive `yytree_0.1.0.tar.gz`, available under `rPackage/dist/` in the project repository. You can also use the same version supplied by the author.

Copy the following addresses into your browser to access the downloads.

| Purpose | Official page or project location |
| --- | --- |
| R installers for macOS | `https://cran.r-project.org/bin/macosx/` |
| Integrated eGPS2 distributions | `https://github.com/EvolGenLab/eGPS_2.0/releases` |
| yytree project and the files in `rPackage/dist/` | `https://github.com/yudalang3/egps-pathway.evol.browser` |

On the GitHub release page, expand **Assets** and select the complete macOS distribution. For the R package, open `rPackage/dist/yytree_0.1.0.tar.gz` in the repository and use the file download button. Version numbers in filenames change between releases. Follow the author's compatibility instructions.

Compatibility with arbitrary versions on the public release page has not been verified for this tutorial. If the page does not specify compatibility with `yytree`, obtain the matching complete distribution from the author. The eGPS2 runtime dependencies require the complete distribution. Downloading Java or the project source alone will leave those dependencies missing.

## 2. Install R

1. Open the R macOS download page listed above. Select `arm64.pkg` or `x86_64.pkg` for your processor and check the installer's minimum macOS requirement.
2. Double-click the downloaded `.pkg` and complete the installation wizard.
3. Open **R** from **Applications**. The R console displays a `>` prompt.
4. Run the following checks in the R console. When copying code, leave out the `>` prompt.

```r
R.version.string
R.version$arch
stopifnot(getRversion() >= "4.2")
```

`yytree` requires R 4.2 or later. Native R on Apple Silicon may report its architecture as `aarch64` or `arm64`.

Run the code in the main instructions in the **R console**, except for blocks explicitly marked for the **macOS Terminal** app. If you already use RStudio, you can use its R console. Run `R.home()` first to confirm that it is using your intended R installation.

## 3. Place the eGPS2 application

1. In Finder, double-click the eGPS2 ZIP archive to extract it.
2. Find `eGPS_v2_macOS.app` in the extracted directory. Finder may hide the `.app` extension.
3. Drag the application into **Applications**. The remaining examples use `/Applications/eGPS_v2_macOS.app`.

You can also keep it in a personal directory such as `~/Applications/`. If the application name or location differs, change `egps_home` below to the actual `.app` path.

**Run in the R console**

```r
egps_home <- "/Applications/eGPS_v2_macOS.app"
stopifnot(dir.exists(egps_home))
resources <- file.path(egps_home, "Contents", "Resources")
stopifnot(dir.exists(file.path(resources, "dependency-egps")))
java_bin <- file.path(resources, "jre", "Contents", "Home", "bin", "java")
stopifnot(file.exists(java_bin))
```

These checks complete without errors when the files are present. `dependency-egps` is the eGPS2 dependency directory, and `java_bin` points to the bundled Java executable.

You can plot from R without launching the main eGPS2 application. With a complete distribution that includes Java, you can also proceed without separately installing a JDK or `rJava`, or configuring a system `JAVA_HOME`.

## 4. Install the dependencies and yytree

### 4.1 Prepare a writable personal package library

The following code uses `R/yytree-library` under your home directory so that installation writes to your own library. After changing the major R version or CPU architecture, reinstall dependencies for the new environment. Keep package libraries from the old environment separate.

**Run in the R console**

```r
user_lib <- path.expand("~/R/yytree-library")
dir.create(user_lib, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(user_lib, .libPaths()))
stopifnot(file.access(user_lib, 2) == 0)
```

### 4.2 Install the three runtime dependencies

This step requires internet access. For a standard CRAN R installation, use macOS binary dependency packages to avoid local compilation.

```r
install.packages(
  c("jsonlite", "processx", "ape"),
  repos = "https://cloud.r-project.org",
  lib = user_lib,
  type = "binary"
)
stopifnot(packageVersion("processx") >= "3.8.6")
```

If binary dependencies are unavailable for your R version, see Section 7 before continuing. Conda users should use the installation command in the appendix.

### 4.3 Install the local yytree archive

Run the following code and select the downloaded **`yytree_0.1.0.tar.gz`** in the file dialog. Keep the file compressed.

```r
package_file <- file.choose()
install.packages(package_file, repos = NULL, type = "source", lib = user_lib)
library(yytree, lib.loc = user_lib)
packageVersion("yytree")
find.package("yytree")
```

The installation output should include `DONE (yytree)`. You should then be able to retrieve the version and installation path. The package includes its Java bridge JAR, so local source installation requires no Java recompilation.

Use `.tar.gz` on macOS. The `yytree_0.1.0.zip` archive is a Windows binary package.

## 5. Create your first plot and export files

The following complete example also works in a new R session after installation. First confirm that `egps_home` points to your actual application location.

**Run in the R console**

```r
user_lib <- path.expand("~/R/yytree-library")
.libPaths(c(user_lib, .libPaths()))
library(yytree, lib.loc = user_lib)

egps_home <- "/Applications/eGPS_v2_macOS.app"
runtime_info <- config_yytree(path2egps = egps_home)
print(runtime_info)

# Build a clustering tree from data included with R, with no data download.
p <- yytree(hclust(dist(USArrests)), width = 1000, height = 800)

# Save the files before opening the interactive window.
out_dir <- path.expand("~/yytree-output")
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)
for (ext in c("pdf", "svg", "pptx")) {
  yytree::export(plot = p, file = file.path(out_dir, paste0("first-tree.", ext)))
}
print(file.info(file.path(out_dir, paste0("first-tree.", c("pdf", "svg", "pptx"))))[, "size", drop = FALSE])
print(p)
```

A successful run produces the following results.

- `runtime_info` shows Java runtime information, the process ID, and the log path.
- `first-tree.pdf`, `first-tree.svg`, and `first-tree.pptx` appear in `yytree-output` under your home directory, each with a size greater than zero.
- `print(p)` opens a separate tree preview window. It may appear behind the R window. Check the Dock or Mission Control if necessary.

In Finder, choose **Go → Go to Folder** and enter `~/yytree-output` to find the exported files. Open the PDF with Preview and the PPTX with PowerPoint or compatible software.

**Running the export commands again overwrites files with the same names.** Zooming and panning in the window leave the R object and the dimensions of R-side exports unchanged. To change exported content, modify `p` and export again.

When finished, run the following in R to close the yytree preview windows and Java process.

```r
quit_yytree()
```

## 6. Use yytree in a later R session

R, the dependencies, and `yytree` only need to be installed once. In each new R session, set the package library, load the package, and configure eGPS2 again.

```r
user_lib <- path.expand("~/R/yytree-library")
.libPaths(c(user_lib, .libPaths()))
library(yytree, lib.loc = user_lib)
config_yytree(path2egps = "/Applications/eGPS_v2_macOS.app")

p <- yytree("((A:1,B:2):1,(C:1,D:1):1);")
print(p)
```

Run `quit_yytree()` when finished. After an explicit shutdown, call `config_yytree()` again before displaying or exporting another plot.

When updating the package, stop the old Java process, restart R, and reinstall so that the updated code is loaded. For more examples, see the [package guide](README.md) and the [example directory with Chinese-language scripts](examples/README.md).

```r
help("yytree-package", package = "yytree")
help("config_yytree", package = "yytree")
help("print.yytree", package = "yytree")
```

## 7. Troubleshooting

### 7.1 The package or a dependency cannot be found

Check the environment in the same R console that reported the error.

```r
R.home()
.libPaths()
find.package("yytree", quiet = TRUE)
vapply(c("jsonlite", "processx", "ape"), requireNamespace, logical(1), quietly = TRUE)
```

All dependency checks should return `TRUE`. If a package cannot be found, repeat Section 4.1 and the relevant installation steps. Terminal R, R.app, and RStudio may use different R installations. Install packages in the environment where you will run the plotting code.

For `library is not writable` or `Permission denied`, use the personal package library in Section 4.1 and pass `lib = user_lib` during installation.

### 7.2 Dependency downloads fail or a compiler is requested

First check whether your browser can access the selected CRAN mirror, then check your proxy or institutional network settings. After selecting an accessible official CRAN mirror, retry Section 4.2.

If binary packages are unavailable, check your R version, processor architecture, and the versions supported by the mirror. Prefer a supported stable R release with matching binary packages. If you need to compile dependencies, follow CRAN's macOS tools instructions to install the required Command Line Tools and compilers. Source builds of dependencies such as `ape` may also need a Fortran toolchain, so Xcode alone may be insufficient. See `https://mac.r-project.org/tools/`.

### 7.3 eGPS2, dependency-egps, or Java cannot be found

Common messages include `No dependency-egps JARs found` and `No bundled Java or JAVA_HOME found`.

Repeat the path checks in Section 3. In Finder, right-click the `.app`, choose **Show Package Contents**, and check for `Contents/Resources/dependency-egps` and `Contents/Resources/jre`.

- Set `path2egps` to the extracted `.app` directory. A ZIP file, download page, or launcher executable inside the application is not a valid application directory.
- Keep the complete compatible application distribution intact, including all of its JARs.
- Enclose the full path in an R string, including any spaces.
- If the bridge JAR is missing, restart R and reinstall the complete `yytree` source package.

### 7.4 The Java version, architecture, or execution permissions are incorrect

Run the following in the **macOS Terminal**. Adjust the paths to your actual application location.

```bash
"/Applications/eGPS_v2_macOS.app/Contents/Resources/jre/Contents/Home/bin/java" -version
file "/Applications/eGPS_v2_macOS.app/Contents/Resources/jre/Contents/Home/bin/java"
```

The version should be Java 25 or later, and Java in the Apple Silicon distribution should support `arm64`. For messages such as `Bad CPU type in executable`, check your processor and the archive architecture again. For `UnsupportedClassVersionError`, use the compatible distribution with bundled Java 25 or later.

Running `java -version` without a full path may report the system Java. Use the complete application path above for this check. `yytree` gives priority to Java bundled with eGPS2.

If the error explicitly states `Java executable is not executable`, and you have confirmed that the file is from a trusted source, restore execution permission for that file in Terminal and retry.

```bash
chmod u+x "/Applications/eGPS_v2_macOS.app/Contents/Resources/jre/Contents/Home/bin/java"
```

### 7.5 macOS cannot verify the developer or blocks the application

Confirm that the files came from the official project or a trusted distribution supplied by the author. Verify any checksums provided by the distributor. For warnings that macOS allows you to authorize manually, attempt to run the application, then open **System Settings → Privacy & Security**, find its warning, and follow the system instructions to select **Open Anyway**.

Only authorize applications you have verified and trust. If macOS reports malware, says the application is damaged, or provides no authorization option, stop and obtain a fresh trusted distribution or contact the author. Keep global system security checks enabled and avoid recursively removing application security attributes.

See Apple's official guidance at `https://support.apple.com/en-us/102445`.

### 7.6 Java exits early, a request times out, or no preview appears

For `Java process exited before replying` or `Java request timed out`, first check the path shown after **Java log** in the error. Read or save the log before ending the current R session.

```r
log_dir <- file.path(tempdir(), "yytree", "logs")
log_files <- list.files(log_dir, pattern = "\\.log$", full.names = TRUE)
if (length(log_files)) {
  newest <- log_files[which.max(file.info(log_files)$mtime)]
  cat(tail(readLines(newest, warn = FALSE), 40), sep = "\n")
}
```

Use the log to check Java, architecture, compatible dependencies, and system security warnings. For timeouts, also inspect system resource usage. The current `config_yytree()` interface has no public timeout parameter.

Previews require access to a macOS graphical desktop. First run Section 5 in R.app, RStudio, or Terminal while logged into your local Mac. Check behind other windows and in the Dock. Processes started through remote login, automation, or restricted environments may lack desktop access. Such environments must permit graphical processes according to their own permission rules.

After resolving the cause, explicitly stop and reconfigure the runtime, then repeat the original export or preview command.

```r
quit_yytree()
runtime_info <- config_yytree(path2egps = egps_home)
print(p)
```

The recovery code uses `egps_home` and `p` from Section 5. If you restarted R, run Section 5 again. Requests interrupted by communication errors are not automatically resent.

### 7.7 Heap memory or the call stack is insufficient

Adjust `max_memory_heap` according to available memory only when the log specifically reports insufficient heap memory. For `StackOverflowError` on a deep tree, adjust `max_memory_stack`. For example, use the following settings if sufficient memory is available.

```r
config_yytree(
  path2egps = egps_home,
  max_memory_heap = "4g",
  max_memory_stack = "16m",
  restart = TRUE
)
```

`restart = TRUE` closes existing yytree windows. Print the plot again after changing heap or stack settings.

### 7.8 Export fails or the files cannot be found

Check that the output directory exists and is writable, and that the file extension is `.pdf`, `.svg`, or `.pptx`.

```r
out_dir <- path.expand("~/yytree-output")
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)
dir.exists(out_dir)
file.access(out_dir, 2) == 0
list.files(out_dir, full.names = TRUE)
```

The first two checks should return `TRUE`. Complete `config_yytree()` before calling `yytree::export(plot = p, file = ...)`. If the error reports a missing Java class, obtain the complete compatible distribution. Avoid assembling JARs from untrusted sources.

### 7.9 Loading the package displays a layout masking message

`The following object is masked from 'package:graphics': layout` indicates a shared function name, and the package has loaded successfully. Use `yytree::layout()` for tree layouts and `graphics::layout()` for base graphics layouts.

### 7.10 Information to include when requesting help

Save the complete error, the end of the Java log, and the following output for the maintainer. Before sharing, review and remove usernames, private paths, or data you do not want to disclose.

```r
sessionInfo()
Sys.info()[c("sysname", "release", "machine")]
find.package("yytree")
packageVersion("yytree")
```

If `config_yytree()` succeeded, you can also include `runtime_info`. Provide a minimal reproducible example without private data, such as the example in Section 5.

## Appendix A. Installation with an existing Conda environment

Users who already have Miniconda or a Conda environment can follow this route without installing the CRAN R distribution described above. These instructions assume that an environment named `r_env` already exists and contains R 4.2 or later.

**Run in the macOS Terminal**

```bash
conda activate r_env
which R
R --version
conda install -n r_env --override-channels -c conda-forge --freeze-installed r-ape r-jsonlite 'r-processx>=3.8.6'
R
```

`which R` should point to `r_env/bin/R`. If environment activation fails, initialize your shell according to your Conda installation instructions, reopen Terminal, and retry.

Once in R, follow Sections 4.1 and 4.3 to install `yytree` into a personal library, then follow Section 5. Conda supplies the three runtime dependencies, so you can skip Section 4.2. Use a personal library dedicated to this route. For example, consistently replace `~/R/yytree-library` with `~/R/yytree-conda-library` in every example to keep standard R binary dependencies separate.

If you use the project's existing `rPackage/library`, load it in R from the repository root as follows. This directory requires a prior local installation. Cloning the repository alone does not create it.

```r
project_lib <- file.path(getwd(), "rPackage", "library")
library(yytree, lib.loc = project_lib)
```

## Appendix B. Environment and results from this run

On December 30, 2026, an Apple Silicon Mac running R 4.6.2 in the Conda `r_env` environment, `yytree 0.1.0`, and Java 25 bundled with eGPS2 successfully completed package installation and loading, Java communication, a preview call, and PDF, SVG, and PPTX export.

The following local paths were used for that run. Replace them with your own installation locations on another computer.

| Item | Local path |
| --- | --- |
| Conda environment | `/Users/dalang/miniconda3/envs/r_env` |
| eGPS2 application | `/Users/dalang/The_eGPS2/asserts/eGPS_v2_macOS_AArch64/eGPS_v2_macOS.app/` |
| Project package library | `/Users/dalang/The_eGPS2/egps-pathway.evol.browser/rPackage/library` |

The standard R instructions in the main tutorial follow the current package interface and official R macOS installation guidance. They have not been fully retested in a separate CRAN R environment. Intel Macs were not verified during this run.

## References

- Official R macOS installation and architecture guidance, `https://cran.r-project.org/bin/macosx/`.
- Official R for macOS FAQ, `https://cran.r-project.org/bin/macosx/RMacOSX-FAQ.html`.
- Official R compilation tools guidance, `https://mac.r-project.org/tools/`.
- Official Apple application security guidance, `https://support.apple.com/en-us/102445`.
- This project's `rPackage/DESCRIPTION`, R runtime implementation, and [package guide](README.md).
