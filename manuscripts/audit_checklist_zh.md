# 投稿前核查清单：代码阻塞、eGPS 2.x 版本审计与竞品矩阵

更新日期：2026-11-30。用途：集中追踪 MBE Methods 投稿前必须闭环的代码修复项、eGPS 2.x 增量版本差异、竞品能力对照模板与最小可复现归档清单，避免将待处理工程事项混写进正文论点。

---

## 1. 投稿前代码与运行时阻塞清单

以下各项均经 2026-11-26/27 源码审查确认。正文应按各项验收结果陈述对应端的能力与平台覆盖范围。

| 编号 | 级别 | 涉及源码/模块 | 源码核实的现状与风险 | 关闭条件（验收标准） | 当前状态 |
|---|---|---|---|---|---|
| `BLK-01` | **P0** | [RectHalfCircleLayout.java](../src/module/evolview/phylotree/visualization/layout/RectHalfCircleLayout.java)（MTV-GUI） | 原实现的跨拱分支为空，窄画布可能裁切，文字、节点样式、标注及比例尺存在渲染缺陷。 | 在平衡树、不平衡且根到叶累计枝长不等的树、窄画布上验证六种轮廓区间、文字朝向、样式与折叠、正根枝长、普通及分类标注、画布净空和缩放。通过 MTV-GUI 的 SVG 导出，并用仓内既有 bridge JAR 验证 `yytree` 兼容性。 | 已通过 [MTV-GUI 拱形回归](../src/test/module/evolview/phylotree/visualization/layout/ArchLayoutRegressionTest.java) 和 `YyTreeGeometryTest`。 |
| `BLK-02` | **P0** | [PDF 导出](../rPackage/java/src/main/java/api/rpython/yytree/PdfExport.java)、[安装说明](../rPackage/README.md)、[跨平台工作流](../.github/workflows/yytree-cross-platform.yml) | 需兼容的 eGPS2 发行包和 Java 25。审核发现 PDF 混排丢字、同名字体优先级错误、验证脚本依赖本机路径或缓存。 | 在 Windows、Linux 和 ARM64 macOS 独立安装，核验 JVM 启停、Unicode/CJK、三格式结构与文字，以及 PDF 像素。审查分发包内容。 | **Windows/Linux 已复验，macOS 原生验收待完成**。两平台 `R CMD check` 均为 `Status: OK`，独立安装、生命周期、双语示例及 10 组导出检查通过。逐字形测试覆盖缺字回退和整段回退的粗体、斜体及粗斜体，公开 R 导出验证了字体缺失时图例标题仍为粗体。`Aא中B` 提取完整，PDF 平均像素误差最高分别为 `0.00255` 和 `0.00298`，均低于 `0.03`。源码包、Windows ZIP 与源码树桥接 JAR 的 SHA-256 一致。工作流在手动触发并提供 eGPS2 ZIP 时执行原生集成，并按提交上传结果。 |
| `BLK-03` | **P0** | [Java 夹具](../rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java)、[R 重放](../scripts/test_yytree_free_shapes_replay.R) | 原参照图绕过生产导出快照，缺失场景可能误报通过。 | 捕获真实编辑快照，严格验证 17 个场景、Java 审计、两处 Z 序探针和三层重放。 | **已关闭**。Windows 与 WSL2 各通过 17/17，所有参照与重放 PNG 的 MD5 一致，平均及最大像素差均为 0。Windows GUI 的剪贴板及空列表按钮通过。空夹具和临时反转生产快照的负例均失败。17 组语法、RDS 和属性检查已纳入 `R CMD check`。热图 `source` 双向核对字段和值，仅将缺省 `limits` 与 `null` 视为等价，并拒绝错误类型的零线宽。 |
| `BLK-04` | **P1** | [YyTreeBridge.java](../rPackage/java/src/main/java/api/rpython/yytree/YyTreeBridge.java)（第 486–491 行） | 原 `arch_align` 在全零枝长树上取叶半径最大值 `0.0`，导致对齐延长线缩回中轴。 | 明确并测试全零枝长树在 `arch` 与 `arch_align` 下的预期行为（报错、回退单位长度或固定 `outer = archRadius`），并写入 3.2 节回归测试。 | **已关闭**。已确认并实现：`arch`（`code = 5`）保留中轴（$r = 0$），`arch_align`（`code = 6`）在全零树上固定 `outer = archRadius` 并将虚线沿外法向延至外轮廓，真实枝长保持 `0.0`（与 `rect`/`rect_align` 对称）。已通过 [YyTreeGeometryTest.java](../rPackage/java/src/test/java/api/rpython/yytree/YyTreeGeometryTest.java)（`testZeroBranchArchLayouts` 覆盖 2/3/7 叶与三纵横比及装饰轨道）、[test_yytree_audit.R](../scripts/test_yytree_audit.R) 与 [layout.Rd](../rPackage/man/layout.Rd)。 |
| `BLK-05` | **P1** | [FreeShapes.java](../rPackage/java/src/main/java/api/rpython/yytree/FreeShapes.java)、[FreeShapeEditor.java](../rPackage/java/src/main/java/api/rpython/yytree/FreeShapeEditor.java)、[layers.R](../rPackage/R/layers.R) | 原 `quote()` 会转义 `\n` 与 `\t`，但 `draw()` 单行绘制且 GUI 使用 `JTextField`。 | 二选一闭环：要么在 `FreeShapes.draw()`/`textBounds()` 支持多行渲染并在 PDF/SVG/PPTX 同步验收，要么在 R/GUI 输入校验与文档中明确限定 `free_text` 为单行字符串。 | **已关闭**。已选择并完整实现多行 `\n` 支持：R 与 Java 端规范化 `\r\n`/`\r` 为 `\n` 并拒绝 `\t` 及其他控制字符；`FreeShapes.textBounds()`/`draw()` 按行计算包围盒与逐行绘制（空行保留行高、每行按 `locator` 对齐）；GUI 创建与属性编辑改为 `JTextArea`。已通过 [FreeShapeEditorTest.java](../rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java)、[PdfExportTest.java](../rPackage/java/src/test/java/api/rpython/yytree/PdfExportTest.java)、[PptxExportTest.java](../rPackage/java/src/test/java/api/rpython/yytree/PptxExportTest.java)、18/18 三层重放（MD5 全等、像素差 `0`）、`multiline-text.{pdf,svg,pptx}` 结构与像素检查（PDF `px_err = 0.00377`）及 `R CMD check`（`Status: OK`）。 |
| `BLK-06` | **P1** | [NOTICE](../NOTICE)、[DESCRIPTION](../rPackage/DESCRIPTION)、[SOURCES.txt](../src/module/evolview/moderntreeviewer/examples/SOURCES.txt) | 工程与 `yytree` 采用 Apache-2.0，而 MTV 原将 `ape::bird.orders` 与 `ape::hivtree.newick` 标为 GPL-2。 | 核对投稿复现包与软件分发包的许可证声明与文件隔离，确保不发生许可证污染且上游署名完整。 | **已关闭**。已将 MTV 内置示例 `04-bird-orders.nwk` 与 `05-hiv-sequences.nwk` 从上游 `ape 5.8-1`（`GPL-2 | GPL-3`）升级为与 Apache-2.0 兼容的 **GPL-3**（随附 [APE-DATA-GPL-3.txt](../src/module/evolview/moderntreeviewer/examples/APE-DATA-GPL-3.txt)，旧 `APE-DATA-GPL-2.txt` 已移至 `to_be_deleted/`）；新增根 [NOTICE](../NOTICE) 并在双语 `README` 与 [rPackage/README.md](../rPackage/README.md) 披露第三方数据及复现包隔离规范。已通过 [ModernTreeExamplesTest.java](../src/test/module/evolview/moderntreeviewer/ModernTreeExamplesTest.java)、[check_yytree_archives.py](../scripts/check_yytree_archives.py)、[test_yytree_archives.py](../scripts/test_yytree_archives.py) 与 [check_license_compliance.py](../scripts/check_license_compliance.py)（含 JAR `META-INF/` 校验）。 |

后续工程事项包括统一 MTV-GUI 与 `yytree` 的轮廓计算。两端目前共享枝段节点坐标计算，并各自负责绘制。合并轮廓计算时需同时验证 R bridge 与已安装 eGPS2 的版本兼容性。

---

## 2. eGPS 2.x 版本增量审计表（模板）

> 说明：按作者确认，本表聚焦于 **eGPS 2.x 既有发布版本（如公开 eGPS 2.0 / 2.1 发布包与 2025 年《遗传》综述 [L9]）与本稿新增/实质升级能力的区分**；eGPS 1.0（2019，NSR [L8]）在正文中作为前代平台背景单独交代，不逐行混入下表。审计必须以历史发布包、Git 提交记录或已发表文献为据，不能仅凭当前仓库存在即判定为首次新增。

| 能力条目 | eGPS 2.x 既有发布 / 《遗传》2025 状态 | 本稿新增或实质升级范围 | 核验依据（历史发布包 / Git 提交 / 文献页码） | 审计状态 |
|---|---|---|---|---|
| MTV-GUI 基础树查看与常规布局（矩形、圆形、斜树） | 待核查（大概率已有基础实现） | 补齐初始化一致性、47 项规范 VOICE 参数与 JSONC `Advanced parameters` | 待填入历史发布包与提交哈希 | 待审计 |
| 无根树优化布局（Equal-angle / Equal-daylight / N-body） | 待核查 | 后台异步可取消计算、标签翻正与参数规范化 | 待填入提交哈希与 [unrooted_layouts_zh.md](../docs/current/unrooted_layouts_zh.md) | 待审计 |
| 拱形布局（`arch` / `arch_align`）与外轮廓多轨注释 | 待核查（核实 `RectHalfCircleLayout` 首次出现时间） | 完整数学定义、`yytree` 画布适配、外法线标签、外轮廓轨道与 `arch_align`（及 MTV-GUI 修复） | 待核查首次提交与历史发布包 | 待审计 |
| 螺旋布局（Alpha / Beta 螺线） | 待核查 | 比例尺规则界定（Beta 禁用单一比例尺）与文档化 | 待填入历史提交 | 待审计 |
| MTV-GUI Creative mode（增删节点、拖拽枝长、剪贴板背景图描摹） | 待核查（核实 2025《遗传》是否已介绍） | `GroupDragSession` 多选防负枝长拖拽、安全删除确认、Newick 与叶信息 TSV 导出 | 待核查《遗传》2025 原文与历史发布包 | 待审计 |
| `yytree` R 包与 `processx` 独立 Java 25 进程架构 | 预期为本稿新增（需核查是否曾随 eGPS 2.1 公开） | 完整 R 声明式对象、独立 JVM 生命周期管理、无工作台 Swing 预览 | 待核查 Git 首次引入提交与公开仓库 | 待审计 |
| `yytree` 多轨注释、四向倾斜树与 `interact(df)` 悬停检查 | 预期为本稿新增 | `leaf_annotation_rect`/`heatmap`/`gap`、八方向 MRCA 标注、四向旋转、`ViewCache` 缓存与元数据卡片 | 待核查 Git 提交 | 待审计 |
| 九类自由图元直接编辑、`Snap To Point` 吸附与 R 代码回传 | 预期为本稿新增 | `FreeShapeEditor` 交互编辑、100 步撤销、节点吸附与可重放 R 片段生成 | 待核查 Git 提交 | 待审计 |
| `yytree` 全矢量导出（Unicode PDF / Batik 1.20 SVG / 原生文本框 PPTX） | 预期为本稿新增/实质升级 | 区别于旧宿主导出器的本地矢量与字体适配 | 待核查 Git 提交（如 `6d22e44`、`07f7bb8`、`986f7e8`、`6a07dac`） | 待审计 |

---

## 3. 竞品能力对照矩阵（模板）

> 说明：填写前须对每个外部工具核验**实测版本号 / 提交哈希 / 访问日期**，不凭二手博客或旧版本印象填“不支持”。

| 对比维度 | MTV-GUI（eGPS2） | `yytree` | `ggtree` + `ggtreeExtra` | `FigTree` | `TreeViewer` | `iTOL` | `Evolview v3` / `tvBOT` | `Heat-tree` | `ETE 4` / `TreeProfiler` |
|---|---|---|---|---|---|---|---|---|---|
| 实测版本与核查日期 | 待填（归档 commit） | 待填（0.1.0+归档 commit） | 待填 | 待填 | 待填 | 待填（注明免费/付费边界） | 待填 | 待填 | 待填 |
| 交互形态 | 本地 Swing GUI + VOICE/JSONC | R 脚本 + 独立 Swing 预览编辑 | R 脚本（含部分交互扩展 [L11]） | 本地 Java GUI | 本地 GUI + 模块化脚本 | Web GUI + 模板/API | Web GUI + 表格模板 | JS / R / Python + 交互编辑 | Python 脚本 + Web/本地交互 |
| 本地离线与核心依赖 | 离线；需 eGPS2 + JDK 25+ | 离线；需 R 4.2+ + eGPS2 + Java 25+ | 离线；R 生态 | 离线；Java | 离线；桌面安装包 | 在线服务为主 | 在线服务为主 | 待核实全文 | 离线；Python 生态 |
| 树输入格式 | Newick (0–9)、ITP 表格 | Newick、`phylo`、`hclust` | Newick、NEXUS、BEAST 等（经 `treeio`） | Newick、NEXUS、BEAST | 待核实 | 待核实 | 待核实 | 待核实 | 待核实 |
| 布局覆盖（含拱形/无根/螺旋） | 22 种（含已通过回归的拱形、螺旋和无根优化） | 7 种（含拱形及其对齐变体、四向斜树；无螺旋/无根） | 矩形、圆形、开放扇形、无根等（无双直边拱形） | 矩形、圆形、无根 | 待核实 | 待核实 | 待核实 | 待核实 | 待核实 |
| 多轨数据注释与图例 | 仅 clade 标注；无数据框驱动多轨热图 | 多列分类、共享色阶热图、间距与四角图例 | 极丰富（`ggplot2` 图层语法） | 节点属性着色/有限图例 | 待核实 | 丰富 Web 模板 | 丰富表格驱动轨道 | 待核实 | 大规模元数据汇总与注释 |
| 树拓扑/枝长直接编辑 | Creative mode（含背景图描摹；无撤销；无 Reroot/Rotate） | 否（交由 R 上游处理） | 脚本修改拓扑/枝长 | Reroot、Rotate、Collapse、Order | 待核实 | 待核实 | 待核实 | 待核实 | 待核实 |
| 自由图元直接编辑 | 否 | 九类自由图元 + 节点吸附 + 100 步撤销 | 有限/依赖外部插件 | 否 | 待核实 | 待核实 | 待核实 | 待核实 | 待核实 |
| 交互编辑转可执行代码回传 | 仅 VOICE/JSONC 配置复用，无图形代码回传 | **是**（自由图元生成可复制 R 片段，手工替换） | 需核实具体插件能力边界 | 否 | 核实模块/会话序列化方式 | 核实模板导出机制 | 否/核实配置导出 | 需核实具体回传与保存机制 | 核实 CLI/配置复用机制 |
| 矢量导出（PDF/SVG/PPTX） | 7 格式（宿主导出器） | PDF（Unicode 嵌入）、SVG（Batik）、PPTX（可编辑文本框） | PDF/SVG（经 R 设备）等 | PDF/SVG/NEXUS 等 | 待核实 | 待核实 | 待核实 | 待核实 | 待核实 |

---

## 4. 投稿最小可复现归档检查表

投稿前统一核验以下归档要素（存放于公开仓库 Release 与 Zenodo 永久 DOI）：

- [ ] 锁定仓库精确提交哈希与对应构建的 eGPS2 依赖包版本号（无本机硬编码路径）
- [ ] `yytree` 源码包（`.tar.gz`）与预编译桥接 JAR 在 Windows / Linux / macOS 三平台通过安装、单元测试与 `R CMD check`
- [ ] 全部论文图（Figure 1–4 及补充图）对应的输入树、注释表、原始数据来源/许可说明及可重放脚本完整归档
- [ ] 自由图元三层重放验收脚本、拱形布局定量评测脚本与跨工具任务（T1–T4）实验记录及原始输出日志归档
- [x] `BLK-01`、`BLK-03`、`BLK-04`、`BLK-05`、`BLK-06` 已全部关闭；`BLK-02` 已完成 Windows 与 Linux 复验，ARM64 macOS 原生运行待 CI 核验或如实披露
