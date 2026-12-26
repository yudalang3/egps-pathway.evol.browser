# eGPS 通路进化浏览器

> [English](README.md) | **简体中文**

一个综合性的**通路进化浏览器**模块套件，用于进化分析、多序列比对（MSA）、系统树构建和通路进化可视化。

![通路进化浏览器 截图](https://github.com/yudalang3/egps-pathway.evol.browser/blob/main/snapshot/ScreenShot_PEBrowser.png?raw=true)

如果您想要一个egps-base, egps-shell和egps-pathway.evol.browser 捆绑在一起的版本，请访问：https://github.com/EvolGenLab/eGPS_2.0

> [!IMPORTANT]
> **面向不想深入了解 eGPS2 的终端用户**：请跳转 https://github.com/yudalang3/egps-pathway.evol.browser/releases/tag/Transfer-Notification

## 概述

**eGPS 通路进化浏览器**是 eGPS2 平台的插件模块，提供 23 个模块加载入口，包括核心生物信息学工作流工具，以及额外的系统树/进化可视化工具。该模块套件支持完整的工作流程，从基因序列获取到系统树构建和进化距离分析。

### 主要功能

- **通路进化浏览器**：具有系统发育上下文的生物通路交互式可视化
- **系统发育工作流**：从MSA/MAF/距离矩阵构建系统树
- **MSA工具箱**：MAFFT比对、裁剪与多格式查看
- **进化距离分析**：距离矩阵计算与热力图展示

## 系统要求

- **Java**：JDK 25 或更高版本
- **内存**：最小4GB堆内存（推荐：`-Xmx8g`）
- **平台**：Windows、macOS、Linux

### 可选依赖

- **MAFFT**：多序列比对操作所需（外部依赖）
  - 系统可自动检测MAFFT安装路径
  - 支持自定义MAFFT配置

## 项目结构

```
egps-pathway.evol.browser/
├── src/module/                    # 源代码模块
│   ├── ambigbse/                 # 歧义碱基工具
│   ├── evoldist/                 # 进化距离（3个模块）
│   ├── evolview/                 # 进化可视化模块
│   ├── multiseq/                 # 多序列比对（6个模块）
│   ├── pill/                     # 通路照亮器
│   ├── treebuilder/              # 树构建（4个模块）
│   ├── evoltrepipline/          # 共享管道组件
│   └── [其他工具]/
├── dependency-egps/              # 外部JAR依赖
├── docs/                         # 文档（current）
├── src/api/rpython/             # 面向 R/Python 工作流的外部语言桥接 API
├── out/                          # 编译输出
├── CLAUDE.md                    # 开发指南
├── compile.sh                   # Linux/macOS bash 编译脚本
└── compile.bat                  # Windows cmd.exe 编译脚本
```

## 构建与编译

### 自动编译

**Windows（cmd.exe 或 PowerShell）：**

```bat
compile.bat
```

**Linux/macOS/Git Bash/WSL：**

```bash
bash compile.sh
```

### 手动编译

**Windows PowerShell：**

```powershell
Get-ChildItem -Path src/api, src/module -Recurse -File -Filter *.java |
  ForEach-Object { $_.FullName } |
  Set-Content -Path "$env:TEMP\egps_pathway_sources.txt" -Encoding ASCII

javac -encoding UTF-8 `
  -d out\production\egps-pathway.evol.browser `
  -cp "dependency-egps/*" `
  "@$env:TEMP\egps_pathway_sources.txt"
```

**Linux/macOS/Git Bash/WSL：**

```bash
javac -encoding UTF-8 \
  -d ./out/production/egps-pathway.evol.browser \
  -cp "dependency-egps/*" \
  $(find src/api src/module -type f -name "*.java")
```

### 编译输出

编译的类文件：`./out/production/egps-pathway.evol.browser`

## 运行应用程序

### 开发模式

**Windows：**

```powershell
java -cp "out\production\egps-pathway.evol.browser;dependency-egps/*" `
  -Xmx12g @eGPS.args `
  egps2.Launcher4Dev
```

**Linux/macOS/Git Bash/WSL：**

```bash
java -cp "out/production/egps-pathway.evol.browser:dependency-egps/*" \
  -Xmx12g @eGPS.args \
  egps2.Launcher4Dev
```

### 生产模式

**Windows：**

```powershell
java -cp "out\production\egps-pathway.evol.browser;dependency-egps/*" `
  -Xmx12g @eGPS.args `
  egps2.Launcher
```

**Linux/macOS/Git Bash/WSL：**

```bash
java -cp "out/production/egps-pathway.evol.browser:dependency-egps/*" \
  -Xmx12g @eGPS.args \
  egps2.Launcher
```

### 启动特定模块

**Windows：**

```powershell
java -cp "out\production\egps-pathway.evol.browser;dependency-egps/*" `
  -Xmx12g @eGPS.args `
  egps2.Launcher com.package.ModuleClassName
```

**Linux/macOS/Git Bash/WSL：**

```bash
java -cp "out/production/egps-pathway.evol.browser:dependency-egps/*" \
  -Xmx12g @eGPS.args \
  egps2.Launcher com.package.ModuleClassName
```

### 模块启动脚本

`launchers/` 为全部 23 个模块提供成对的 `launch_module_<模块名>.bat` / `.sh`，启动 eGPS2 后自动打开并选中目标模块。可从其他目录调用，脚本会自动定位项目根目录。

Windows 可双击 `.bat`，或在 PowerShell 中运行：

```powershell
.\launchers\launch_module_modern_tree_view.bat
.\launchers\launch_module_pathway_family_browser.bat
```

WSL 使用 Linux JDK 25 或更高版本，并需要 WSLg 或已配置的 X Server。在项目根目录运行：

```bash
bash launchers/launch_module_modern_tree_view.sh
bash launchers/launch_module_pathway_family_browser.sh
```

脚本优先使用 `JAVA_HOME`，否则从 `PATH` 查找 Java；WSL 入口不使用 Windows Java。请先完成对应平台的编译和资源复制（Windows：`compile.bat`；WSL：`bash compile.sh`），并准备 `dependency-egps/` 中的依赖。脚本不会自动编译，默认内存上限为 `12g`；额外参数不会传给 Launcher，数据通过模块界面导入。Windows 启动失败时暂停显示错误并保留退出码。WSL 脚本未做运行验证，由使用者自行验证。

可用的文件名后缀：`ambiguous_nucleotide`, `evolutionary_distance_view`, `gene_to_distance`, `msa_to_distance`, `gene_browser`, `gene_family_browser`, `modern_tree_view`, `pathway_family_browser`, `tree_barplot`, `mafft_aligner`, `reference_aligner`, `alignment_trimmer`, `alignment_view`, `alignment_diversity`, `gene_to_msa`, `pathway_illuminator`, `tree_from_distance`, `tree_from_maf`, `tree_from_msa`, `gene_to_tree`, `tree_operator`, `tree_node_collector`, `tree_tanglegram`。

## 模块组成

该套件当前包含 23 个模块加载入口。核心文档化工作流模块如下：

### 序列工具
- **ambigbse**：将IUPAC歧义碱基代码（R、Y、M、K、S、W、H、B、V、D、N）转换为具体序列并生成反向互补序列

### 进化距离分析（3个模块）
- **evoldist/gene2dist**：从Ensembl/eGPS云序列获取MSA并计算进化距离
- **evoldist/msa2distview**：从MSA文件计算距离矩阵（JC69、K2P、Tamura-Nei）
- **evoldist/view**：进化距离矩阵的热力图可视化

### 进化可视化（3个模块）
- **evolview/gfamily**：具有系统发育树与序列结构的交互式基因家族浏览器
- **evolview/moderntreeviewer**：支持多种布局的现代系统树查看器
- **evolview/pathwaybrowser**：具有系统发育上下文的生物通路可视化

### 多序列比对（6个模块）
- **multiseq/aligner**：MAFFT多序列比对封装
- **multiseq/alignerwithref**：基于参考序列的MSA（使用MAFFT）
- **multiseq/alignment/trimmer**：基于参考序列裁剪MSA
- **multiseq/alignment/view**：交互式MSA查看器（支持ClustalW、FASTA、PHYLIP、NEXUS等）
- **multiseq/deversitydescriptor**：文本化比对多样性指标
- **multiseq/gene2msa**：从Ensembl/eGPS云序列获取基因并生成MSA

### 通路工具
- **pill**：通路图绘制和编辑工具（通路照亮器）

### 树构建（4个模块）
- **treebuilder/gene2tree**：从Ensembl/UCSC序列获取MSA并构建系统树
- **treebuilder/frommsa**：从多序列比对构建系统树
- **treebuilder/frommaf**：从MAF（多序列比对格式）文件构建系统树
- **treebuilder/fromdist**：从进化距离矩阵构建系统树

### 额外系统树与进化工具
- **treeconveop**：系统树转换与节点信息操作
- **treenodecoll**：系统树节点集合工具
- **treetanglegram**：Tanglegram 可视化工具
- **evolview/genebrowser**：基因浏览器可视化
- **evolview/treebarplot**：系统树关联柱状图可视化

## 架构

### 模块系统

应用程序遵循基于`IModuleLoader`接口的模块化架构：

- 每个模块实现`IModuleLoader`接口
- UI面板扩展`ModuleFace`抽象类
- 动态模块加载和发现

### 模块版本控制

所有模块实现语义化版本控制（主版本.次版本.补丁版本）：

```java
@Override
public ModuleVersion getVersion() {
    return new ModuleVersion(1, 0, 0);
}
```

### 依赖管理

代码库维护**有向无环图（DAG）**架构——模块之间没有循环依赖。

## 配置

用户配置由 eGPS shell/mainframe 依赖通过 `EGPSProperties.PROPERTIES_DIR` 管理：
- **首次启动**：创建配置目录结构
- **模块发现**：自动类路径扫描和插件加载
- **MAFFT集成**：自动检测MAFFT安装路径

## 外部语言集成

Java 侧的 R 和 Python 桥接入口统一集中在 `src/api/rpython/`。

当前示例包括：

- `API4R`
- `RlangInterfaceEGPS`
- `ModernTreeViewPyLauncher`
- `PathwayFamilyBrowserPyLauncher`
- `EvolTreeManipulator`

## 开发指南

### 日志记录

**重要**：始终使用SLF4J Logger而不是`System.out.println()`：

```java
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

private static final Logger log = LoggerFactory.getLogger(MyClass.class);
log.info("消息：{}", value);
log.error("错误：{}", exception.getMessage());
```

### UTF-8编码

系统强制使用UTF-8编码：
```
System.setProperty("file.encoding", "UTF-8")
```

### HTML文档

对于Swing `JEditorPane`支持，使用**HTML 3.2**和CSS 1.0：
- 不使用HTML5语义标签
- 不使用CSS3功能（flexbox、grid等）
- 使用内联样式或`<style>`标签
- 使用HTML表格进行布局

## 依赖库

**关键库：**
- Swing/SwingX - GUI框架
- Apache Commons（IO、Math3、Collections4等）
- iText - PDF生成
- MigLayout - UI布局
- HTSJdk - 基因组学文件格式
- FastJSON - JSON处理
- SLF4J - 日志框架
- POI - Office文件处理

查看`dependency-egps/`获得完整的JAR列表。

## 许可证

本仓库软件源码及 `yytree` R 包使用 Apache License 2.0 许可，详见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。

- **内置第三方示例数据**：Modern Tree View 示例 `04-bird-orders.nwk` 与 `05-hiv-sequences.nwk`（源自 CRAN `ape` 5.8-1，Emmanuel Paradis 等；原始文献 Sibley & Ahlquist 1990、Strimmer & Pybus 2001）作为独立聚合数据资源，从上游 `GPL-2 | GPL-3` 中选择与 Apache-2.0 兼容的 **GPL-3** 再分发，详见 [SOURCES.txt](src/module/evolview/moderntreeviewer/examples/SOURCES.txt) 与 [APE-DATA-GPL-3.txt](src/module/evolview/moderntreeviewer/examples/APE-DATA-GPL-3.txt)。
- **分发隔离与整合发行包许可**：上述 `ape` GPL-3 示例数据文件不打包进 `yytree` 分发包（`yytree_*.tar.gz`、`yytree_*.zip` 与 `yytree-bridge.jar`）；`dependency-egps/` 下的第三方 Java 依赖保留各自 JAR 内的许可与声明。因整合后的 eGPS2 桌面发行包捆绑了 `itextpdf-5.1.3.jar`（GNU AGPLv3），eGPS2 整包作为开源软件整体按 **GNU AGPLv3** 分发，各单仓源码继续保持 **Apache-2.0**（单向兼容 AGPLv3），对应公开源码仓库为：
  - `egps-base`、`egps-shell`、`egps-SeqTools`、`egps-chorddiagram`、`egps-heatmap`、`egps-sanky-venn`：`https://github.com/EvolGenLab/eGPS_2.0`
  - `egps-pathway.evol.browser` 与 `yytree`：`https://github.com/yudalang3/egps-pathway.evol.browser`
  - `egps-mutationPre`：`https://github.com/yudalang3/egps-mutationPre`

## 平台支持

- **Windows**：完全支持
- **macOS**：完全支持
- **Linux**：完全支持

## 文档

详细的开发者信息，请参阅：
- [docs/current/README_zh.md](docs/current/README_zh.md) - 当前文档索引（本地 AI 开发规范见未纳入版本追踪的 `CLAUDE.md` / `AGENTS.md`）
- [modules_we_have_zh.md](docs/current/modules_we_have_zh.md) - 详细的模块规范（全部 23 个模块）
- [launchers/README.md](launchers/README.md) 与 [standalone_launch_roadmap.md](standalone_launch_roadmap.md) - 模块启动脚本与独立窗口启动机制评估
- [rPackage/README.md](rPackage/README.md) - `yytree` R 语言包使用与开发指南
- [src/api/rpython/README_zh.md](src/api/rpython/README_zh.md) - R/Python 桥接入口说明

## 贡献指南

在开发或扩展模块时：

1. 实现`IModuleLoader`接口
2. 为UI扩展`ModuleFace`
3. 在`getVersion()`中遵循语义化版本控制
4. 维持DAG架构（无循环依赖）
5. 为日志记录使用SLF4J
6. 添加HTML 3.2兼容的文档

## 贡献者

- codex
- Claude

## 支持

如有问题、疑问或贡献，请参考[docs/current/](docs/current/)中的项目文档。

---

**项目**：eGPS2 通路进化浏览器
**版本**：2.2.0
**最后更新**：2026-12-26
