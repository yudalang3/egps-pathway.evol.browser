# 在苹果电脑上安装和使用 yytree

[English](INSTALL_macos.md)

本教程从安装 R 开始，带你在 Mac 上安装 `yytree`、打开进化树预览，并导出 PDF、SVG 和 PowerPoint 文件。正文使用普通 R，已有 Conda 的用户可以使用文末附录。

`yytree` 是本项目 `rPackage` 目录中的 R 包。运行时需要 R 和配套的 eGPS2 发行包。eGPS2 提供树布局、导出功能及 Java 运行环境，不需要先打开 eGPS2 主界面。

## 1. 确认电脑型号和准备文件

点击屏幕左上角的苹果菜单，打开“关于本机”，查看“芯片”或“处理器”。

| 电脑类型 | R 安装包架构 | eGPS2 发行包 |
| --- | --- | --- |
| Apple Silicon，例如 M1、M2、M3、M4 系列 | `arm64` | `macOS_AArch64` |
| Intel Mac | `x86_64` | 需要配套的 Intel 版本，本教程未实测 |

**本教程的实际出图验证使用 Apple Silicon Mac。Intel 用户应先确认能获得配套发行包，再继续安装。**

需要准备两个文件，建议保留原始压缩包，便于以后重新安装。

- 与 `yytree 0.1.0` 配套的 eGPS2 macOS 完整发行包，包含 Java 25 或更高版本。Apple Silicon 发行文件通常名为 `eGPS_v2_macOS_AArch64.zip`。
- R 包文件 `yytree_0.1.0.tar.gz`，项目仓库中位于 `rPackage/dist/`，也可以使用作者提供的同版本文件。

下载入口可复制到浏览器打开。

| 用途 | 官方入口或项目位置 |
| --- | --- |
| R 的 macOS 安装页 | `https://cran.r-project.org/bin/macosx/` |
| eGPS2 整合发行包 | `https://github.com/EvolGenLab/eGPS_2.0/releases` |
| yytree 项目及 `rPackage/dist/` 文件 | `https://github.com/yudalang3/egps-pathway.evol.browser` |

在 GitHub 发行页展开 **Assets**，选择 macOS 完整发行包。R 包可以在仓库中打开 `rPackage/dist/yytree_0.1.0.tar.gz` 后使用文件下载按钮保存。文件名中的版本号随发行更新，以作者提供的配套说明为准。

本教程没有把公开发行页上的任意版本视为已验证配套版本。如果页面没有说明与 `yytree` 的配套关系，请向作者获取本次教程对应的完整发行包。仅下载 Java 或项目源码不能补齐 eGPS2 运行依赖。

## 2. 安装 R

1. 打开上面的 R macOS 安装页，根据芯片选择 `arm64.pkg` 或 `x86_64.pkg`，并查看该安装包要求的最低 macOS 版本。
2. 双击下载的 `.pkg`，按安装向导完成安装。
3. 在“应用程序”中打开 **R**。你会看到带有 `>` 提示符的 R 控制台。
4. 在 R 控制台执行下面的检查。复制代码时不需要输入提示符 `>`。

```r
R.version.string
R.version$arch
stopifnot(getRversion() >= "4.2")
```

`yytree` 要求 R 4.2 或更高版本。Apple Silicon 的原生 R 架构可能显示 `aarch64` 或 `arm64`。

后面的正文代码都在 **R 控制台**执行，只有明确标注“终端”的代码才在 macOS 的“终端”应用中执行。已经使用 RStudio 的用户也可以在其 R 控制台执行，先运行 `R.home()` 确认使用的是预期的 R。

## 3. 放置 eGPS2 应用

1. 在 Finder 中双击解压 eGPS2 的 ZIP 文件。
2. 在解压目录中找到 `eGPS_v2_macOS.app`。Finder 可能隐藏 `.app` 扩展名。
3. 将它拖到“应用程序”目录。本教程后续使用 `/Applications/eGPS_v2_macOS.app`。

也可以放在个人目录，例如 `~/Applications/`。如果应用名称或存放位置不同，修改下面的 `egps_home`，使其指向实际的 `.app`。

**在 R 控制台执行**

```r
egps_home <- "/Applications/eGPS_v2_macOS.app"
stopifnot(dir.exists(egps_home))
resources <- file.path(egps_home, "Contents", "Resources")
stopifnot(dir.exists(file.path(resources, "dependency-egps")))
java_bin <- file.path(resources, "jre", "Contents", "Home", "bin", "java")
stopifnot(file.exists(java_bin))
```

成功时没有报错。`dependency-egps` 是 eGPS2 的依赖目录，`java_bin` 指向随应用分发的 Java。

只使用 R 绘图时，无需双击启动 eGPS2 主程序。使用完整的内置 Java 发行包时，也无需单独安装 JDK、`rJava` 或配置系统 `JAVA_HOME`。

## 4. 安装依赖和 yytree

### 4.1 准备可写的个人包库

下面使用个人目录下的 `R/yytree-library`，避免向系统目录安装。以后更换 R 的主要版本或 CPU 架构时，应为新环境重新安装依赖，不要复制旧环境的包目录。

**在 R 控制台执行**

```r
user_lib <- path.expand("~/R/yytree-library")
dir.create(user_lib, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(user_lib, .libPaths()))
stopifnot(file.access(user_lib, 2) == 0)
```

### 4.2 安装三个运行依赖

这一步需要联网。普通 CRAN 版 R 使用 macOS 二进制依赖包，可以避免本地编译。

```r
install.packages(
  c("jsonlite", "processx", "ape"),
  repos = "https://cloud.r-project.org",
  lib = user_lib,
  type = "binary"
)
stopifnot(packageVersion("processx") >= "3.8.6")
```

如果没有与你的 R 版本相匹配的二进制依赖包，先参考第 7 节排查。Conda 用户使用附录中的安装命令。

### 4.3 安装本地 yytree 文件

运行后，在文件选择窗口中选中下载的 **`yytree_0.1.0.tar.gz`**。保留该文件的压缩格式即可。

```r
package_file <- file.choose()
install.packages(package_file, repos = NULL, type = "source", lib = user_lib)
library(yytree, lib.loc = user_lib)
packageVersion("yytree")
find.package("yytree")
```

安装输出应出现 `DONE (yytree)`，随后能够查询到版本和安装路径。这个包附带 Java 桥接 JAR，本地源码安装不要求重新编译 Java。

`yytree_0.1.0.zip` 是 Windows 二进制包，macOS 请使用 `.tar.gz`。

## 5. 第一次出图和导出

下面是一份完整示例。在新 R 会话中也可以直接使用，前提是已完成上面的安装。请先确认 `egps_home` 是你自己的实际应用路径。

**在 R 控制台执行**

```r
user_lib <- path.expand("~/R/yytree-library")
.libPaths(c(user_lib, .libPaths()))
library(yytree, lib.loc = user_lib)

egps_home <- "/Applications/eGPS_v2_macOS.app"
runtime_info <- config_yytree(path2egps = egps_home)
print(runtime_info)

# 使用 R 自带数据构建聚类树，无需下载示例数据。
p <- yytree(hclust(dist(USArrests)), width = 1000, height = 800)

# 先保存文件，再打开交互窗口。
out_dir <- path.expand("~/yytree-output")
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)
for (ext in c("pdf", "svg", "pptx")) {
  yytree::export(plot = p, file = file.path(out_dir, paste0("first-tree.", ext)))
}
print(file.info(file.path(out_dir, paste0("first-tree.", c("pdf", "svg", "pptx"))))[, "size", drop = FALSE])
print(p)
```

成功后应有以下结果。

- `runtime_info` 显示 Java 运行信息、进程号和日志路径。
- 个人目录下的 `yytree-output` 中生成 `first-tree.pdf`、`first-tree.svg` 和 `first-tree.pptx`，文件大小大于零。
- `print(p)` 打开独立树预览窗口。它可能出现在 R 窗口后面，可在 Dock 或 Mission Control 中查找。

在 Finder 中使用“前往 → 前往文件夹”，输入 `~/yytree-output` 即可找到导出文件。PDF 可用“预览”打开，PPTX 可用 PowerPoint 或兼容软件打开。

**重复运行导出命令会覆盖同名文件。** 窗口中的缩放和平移不会改变 R 对象，也不会改变 R 端导出的画布尺寸。需要改变导出内容时，应修改 `p` 后重新导出。

查看完毕后，在 R 中执行下面的命令，关闭 yytree 的预览窗口和 Java 进程。

```r
quit_yytree()
```

## 6. 下次打开 R 时怎么用

R、依赖包和 `yytree` 安装一次即可。每次启动新的 R 会话，重新设置包库、加载包并配置 eGPS2。

```r
user_lib <- path.expand("~/R/yytree-library")
.libPaths(c(user_lib, .libPaths()))
library(yytree, lib.loc = user_lib)
config_yytree(path2egps = "/Applications/eGPS_v2_macOS.app")

p <- yytree("((A:1,B:2):1,(C:1,D:1):1);")
print(p)
```

用完后执行 `quit_yytree()`。主动退出后，下一次显示或导出前需要再次调用 `config_yytree()`。

更新包时，先退出旧 Java 进程，重启 R 后重新安装，以免继续使用已加载的旧代码。更多用法见 [包使用说明](README.md) 和 [中文示例目录](examples/README.md)。

```r
help("yytree-package", package = "yytree")
help("config_yytree", package = "yytree")
help("print.yytree", package = "yytree")
```

## 7. 碰到问题怎么办

### 7.1 找不到包，或提示缺少依赖

在报错的同一个 R 控制台检查环境。

```r
R.home()
.libPaths()
find.package("yytree", quiet = TRUE)
vapply(c("jsonlite", "processx", "ape"), requireNamespace, logical(1), quietly = TRUE)
```

依赖检查应全部为 `TRUE`。包找不到时，重新运行第 4.1 节和相应安装步骤。终端 R、R.app 和 RStudio 可能使用不同的 R，需在实际运行绘图的环境中安装。

出现 `library is not writable` 或 `Permission denied` 时，使用第 4.1 节的个人包库，并在安装时传入 `lib = user_lib`。

### 7.2 依赖下载失败，或提示需要编译器

先检查浏览器能否访问所选 CRAN 镜像，再检查代理或机构网络设置。更换可访问的正规 CRAN 镜像后重试第 4.2 节。

如果提示没有可用二进制包，核对当前 R 版本、芯片和镜像支持范围，优先使用受支持的正式版 R 及匹配的二进制包。需要自行编译依赖时，按 CRAN 的 macOS 工具说明安装所需的 Command Line Tools 和编译器。`ape` 等依赖的源码编译可能还需要 Fortran 工具链，仅安装 Xcode 并不一定足够。工具说明见 `https://mac.r-project.org/tools/`。

### 7.3 找不到 eGPS2、dependency-egps 或 Java

常见提示包括 `No dependency-egps JARs found` 和 `No bundled Java or JAVA_HOME found`。

重新执行第 3 节的路径检查。在 Finder 中可右键点击 `.app`，选择“显示包内容”，确认存在 `Contents/Resources/dependency-egps` 和 `Contents/Resources/jre`。

- `path2egps` 指向解压后的 `.app`，不要指向 ZIP、下载网页或应用内部的启动器文件。
- 下载的是配套完整发行包时，保留整个应用内容，不要只拷贝单个 JAR。
- 路径中有空格时，将完整路径放在 R 字符串引号内。
- 提示桥接 JAR 缺失时，重启 R 并重新安装完整的 `yytree` 源码包。

### 7.4 Java 版本、架构或执行权限不正确

下面的命令在 **macOS 终端**执行，路径按实际位置修改。

```bash
"/Applications/eGPS_v2_macOS.app/Contents/Resources/jre/Contents/Home/bin/java" -version
file "/Applications/eGPS_v2_macOS.app/Contents/Resources/jre/Contents/Home/bin/java"
```

版本应为 Java 25 或更高，Apple Silicon 发行包的 Java 应支持 `arm64`。`Bad CPU type in executable` 等提示出现时，重新检查芯片与下载包架构。`UnsupportedClassVersionError` 出现时，换回配套的内置 Java 25+ 发行包。

普通终端的 `java -version` 可能显示系统 Java，检查时应使用上面完整的应用内路径。`yytree` 优先使用 eGPS2 自带 Java。

只有在明确提示 `Java executable is not executable`、且已经确认文件来源可信时，才在终端恢复这个文件的执行权限，然后重试。

```bash
chmod u+x "/Applications/eGPS_v2_macOS.app/Contents/Resources/jre/Contents/Home/bin/java"
```

### 7.5 macOS 提示无法验证开发者或阻止打开

先确认文件来自项目官方或作者提供的可信发行包，并核对发行方提供的校验值。对于系统允许手动授权的提示，在尝试运行后进入“系统设置 → 隐私与安全性”，找到对应应用的提示，按系统说明选择“仍要打开”。

仅为确认可信的应用授权。如果提示应用含有恶意软件、文件已损坏，或没有可用的授权入口，先停止运行并重新获取可信发行包或联系作者。不要关闭系统全局安全检查，也不要递归清除整个应用的安全属性。

Apple 官方说明见 `https://support.apple.com/en-us/102445`。

### 7.6 Java 提前退出、超时或没有预览窗口

出现 `Java process exited before replying` 或 `Java request timed out` 时，先查看错误信息中 **Java log** 后面的文件路径。在当前 R 会话结束前读取或保存日志。

```r
log_dir <- file.path(tempdir(), "yytree", "logs")
log_files <- list.files(log_dir, pattern = "\\.log$", full.names = TRUE)
if (length(log_files)) {
  newest <- log_files[which.max(file.info(log_files)$mtime)]
  cat(tail(readLines(newest, warn = FALSE), 40), sep = "\n")
}
```

按日志内容检查 Java、架构、配套依赖和系统安全提示。超时也应先查看日志和机器资源占用，当前 `config_yytree()` 没有公开的超时参数。

预览需要可用的 macOS 图形桌面。请先在本机登录后的 R.app、RStudio 或终端中运行第 5 节，检查其他窗口后方及 Dock。远程登录、自动化任务或受限环境中的进程可能无法访问桌面，需由该环境按自身权限规则允许图形进程运行。

排除原因后，可以显式退出并重新配置，再运行原来的导出或预览命令。

```r
quit_yytree()
runtime_info <- config_yytree(path2egps = egps_home)
print(p)
```

上述恢复代码中的 `egps_home` 和 `p` 来自第 5 节。如果已经重启 R，请重新运行第 5 节。通信错误导致的请求不会自动重发。

### 7.7 内存不足或深树调用栈不足

只有日志明确提示堆内存不足时，才根据机器可用内存调整 `max_memory_heap`。深树出现 `StackOverflowError` 时，调整 `max_memory_stack`。例如在可用内存足够时使用下面的设置。

```r
config_yytree(
  path2egps = egps_home,
  max_memory_heap = "4g",
  max_memory_stack = "16m",
  restart = TRUE
)
```

`restart = TRUE` 会关闭已有 yytree 窗口。更改堆或栈设置后需重新打印图形。

### 7.8 导出失败或找不到文件

确认导出目录已经创建且可写，扩展名为 `.pdf`、`.svg` 或 `.pptx`。

```r
out_dir <- path.expand("~/yytree-output")
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)
dir.exists(out_dir)
file.access(out_dir, 2) == 0
list.files(out_dir, full.names = TRUE)
```

前两个检查应返回 `TRUE`。调用 `yytree::export(plot = p, file = ...)` 前需要完成 `config_yytree()`。如果错误包含缺失 Java 类，重新获取配套完整发行包，不要从不明来源拼装 JAR。

### 7.9 加载包时出现 layout 遮蔽提示

`The following object is masked from 'package:graphics': layout` 是同名函数提示，包已正常加载。调用树布局时写 `yytree::layout()`，调用基础绘图布局时写 `graphics::layout()` 即可。

### 7.10 仍需帮助时准备哪些信息

请保存完整报错、Java 日志末尾，以及下面的输出，交给维护者。发送前检查并删除不愿公开的用户名、私人路径或数据。

```r
sessionInfo()
Sys.info()[c("sysname", "release", "machine")]
find.package("yytree")
packageVersion("yytree")
```

如果 `config_yytree()` 成功过，也可以附上 `runtime_info`。再提供一段不包含私人数据的最小复现代码，例如第 5 节的示例。

## 附录 A. 已有 Conda 时的安装路线

已有 Miniconda 或 Conda 环境的用户可以使用这条路线。它不要求安装正文中的 CRAN 版 R。这里假设已经存在名为 `r_env` 的环境，环境中的 R 应为 4.2 或更高。

**在 macOS 终端执行**

```bash
conda activate r_env
which R
R --version
conda install -n r_env --override-channels -c conda-forge --freeze-installed r-ape r-jsonlite 'r-processx>=3.8.6'
R
```

`which R` 应指向 `r_env/bin/R`。如果终端提示无法激活环境，先按自己的 Conda 安装说明初始化 shell，重新打开终端后重试。

进入 R 后执行第 4.1 节和第 4.3 节，将 `yytree` 安装到个人包库，再执行第 5 节。Conda 已提供三个运行依赖，无需执行第 4.2 节。请使用只供这条路线使用的个人包库，例如把所有示例中的 `~/R/yytree-library` 统一替换成 `~/R/yytree-conda-library`，避免混用普通 R 的二进制依赖。

若使用项目已有的 `rPackage/library`，可以从仓库根目录在 R 中加载。该目录需要预先完成本地安装，克隆仓库本身不会生成它。

```r
project_lib <- file.path(getwd(), "rPackage", "library")
library(yytree, lib.loc = project_lib)
```

## 附录 B. 本次运行的环境与结果

2026 年 12 月 30 日，在 Apple Silicon Mac 上使用 Conda `r_env` 中的 R 4.6.2、`yytree 0.1.0` 和 eGPS2 自带 Java 25，完成了包安装与加载、Java 通信、预览调用，以及 PDF、SVG、PPTX 导出。

本次实测使用的本机路径如下，其他电脑需要替换为自己的安装位置。

| 内容 | 本机路径 |
| --- | --- |
| Conda 环境 | `/Users/dalang/miniconda3/envs/r_env` |
| eGPS2 应用 | `/Users/dalang/The_eGPS2/asserts/eGPS_v2_macOS_AArch64/eGPS_v2_macOS.app/` |
| 项目内包库 | `/Users/dalang/The_eGPS2/egps-pathway.evol.browser/rPackage/library` |

正文的普通 R 路线依据当前包接口及 R 官方 macOS 安装说明编写，尚未在独立的 CRAN R 环境中完整复测。Intel Mac 未在本次运行中验证。

## 参考资料

- R 官方 macOS 安装与架构说明，`https://cran.r-project.org/bin/macosx/`。
- R 官方 macOS 常见问题，`https://cran.r-project.org/bin/macosx/RMacOSX-FAQ.html`。
- R 官方编译工具说明，`https://mac.r-project.org/tools/`。
- Apple 官方应用安全说明，`https://support.apple.com/en-us/102445`。
- 本项目的 `rPackage/DESCRIPTION`、R 运行时代码及 [使用说明](README.md)。
