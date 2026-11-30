# `BLK-04`、`BLK-05`、`BLK-06` 闭环实现与验证总结

已完成 [audit_checklist_zh.md](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/manuscripts/audit_checklist_zh.md) 中全部三项 P1 投稿前阻塞项（`BLK-04`、`BLK-05`、`BLK-06`）的代码修复、测试扩展、分发包重建、许可证合规审计与论文工作区同步。

---

## 1. 主要变更

### `BLK-04`：全零枝长树在 `arch` 与 `arch_align` 下的几何与延长语义
- [YyTreeBridge.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/java/src/main/java/api/rpython/yytree/YyTreeBridge.java#L486-L491)：在 `YyTreePanel.prepare()` 中计算 `maxRadius`；当 `code == 6`（`arch_align`）且 `maxRadius <= 0` 时固定 `outer = archRadius`，而 `code == 5`（`arch`）保持 `outer = maxRadius`（`0.0`），真实枝长均保持 `0.0` 不变。
- [YyTreeGeometryTest.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/java/src/test/java/api/rpython/yytree/YyTreeGeometryTest.java#L345-L433)：新增 `testZeroBranchArchLayouts()`，在 2/3/7 叶（覆盖左直边、顶半圆、右直边）、三纵横比画布及标签/高亮/轨道装饰下验证 `arch` 中轴与 `arch_align` 沿外法向延伸至 `archRadius`。
- [test_yytree_audit.R](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/test_yytree_audit.R#L29-L51)：增强 `zero-5` 与 `zero-6` 几何及等距延长线断言。
- [generate_yytree_help.R](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/generate_yytree_help.R)（重新生成 [layout.Rd](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/man/layout.Rd)）与 [rPackage/README.md](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/README.md)：补齐全零枝长说明。

### `BLK-05`：`free_text` 多行 `\n` 渲染、GUI 多行编辑与三格式导出
- [layers.R](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/R/layers.R#L86-L94)：`free_text()` 将 `\r\n`/`\r` 规范化为 `\n`，并用 `utf8ToInt(enc2utf8(text))` 拒绝除 `\n` 外的制表符与控制字符。
- [FreeShapes.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/java/src/main/java/api/rpython/yytree/FreeShapes.java#L42-L67) & [YyTreeBridge.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/java/src/main/java/api/rpython/yytree/YyTreeBridge.java#L346-L351)：新增 `normalizeAndValidateText()`、`textLines()` 与 `alignedX()`；`textBounds()` 计算多行最大宽与总行高，`draw()` 对非空行按各自 `locator` 逐行调用 `g.drawString()`，从而在 PNG、Swing 预览、PDF（Unicode 回退）、Batik SVG 与 POI PPTX 中保持一致排版与矢量可编辑性。
- [FreeShapeEditor.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/java/src/main/java/api/rpython/yytree/FreeShapeEditor.java)：新建 `free_text` 弹窗与属性区 `text` 字段升级为 `JTextArea`（避免 `JTextField` 剥离 `\n`），并在输入/应用阶段执行控制字符校验。
- 测试与导出验证升级：
  - [FreeShapeEditorTest.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java)、[PdfExportTest.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/java/src/test/java/api/rpython/yytree/PdfExportTest.java)、[PptxExportTest.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/java/src/test/java/api/rpython/yytree/PptxExportTest.java) 分别覆盖多行包围盒、空行、三对齐、点击命中、缩放、GUI `JTextArea`、PDF 字体/行高及 PPTX 独立文本框；
  - 新增第 18 组重放场景 `multiline_free_text`，同步更新 [free-shape-roundtrip.json](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/tests/testthat/fixtures/free-shape-roundtrip.json)（已清理本机路径）、[helper-free-shape-replay.R](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/tests/testthat/helper-free-shape-replay.R) 与 [test-free-shape-editor.R](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/tests/testthat/test-free-shape-editor.R)；
  - [test_yytree_pdf_vector.R](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/test_yytree_pdf_vector.R)、[check_yytree_exports_structural.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/check_yytree_exports_structural.py) 与 [check_yytree_pdf_vector.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/check_yytree_pdf_vector.py) 新增 `multiline-text.{pdf,svg,pptx,png}` 端到端校验，并修复 `check_yytree_pdf_vector.py` 的文件枚举逻辑；
  - 重新生成 [free_text.Rd](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/man/free_text.Rd)（修正 Rd 反斜杠转义，消除所有 Rd 警告）。

### `BLK-06`：Apache-2.0 与 `ape` 数据集许可证隔离及署名审计
- 将 MTV 内置示例 `04-bird-orders.nwk` 与 `05-hiv-sequences.nwk` 的许可从上游 `ape 5.8-1`（`GPL-2 | GPL-3`）升级为与 Apache-2.0 兼容的 **GPL-3**：新增 [APE-DATA-GPL-3.txt](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/src/module/evolview/moderntreeviewer/examples/APE-DATA-GPL-3.txt)，并将旧 `APE-DATA-GPL-2.txt` 移入 `to_be_deleted/src/module/evolview/moderntreeviewer/examples/APE-DATA-GPL-2.txt`（未直接删除）。
- 同步更新 [SOURCES.txt](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/src/module/evolview/moderntreeviewer/examples/SOURCES.txt)、[ModernTreeExamples.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/src/module/evolview/moderntreeviewer/ModernTreeExamples.java)、[manual_en.html](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/src/module/evolview/moderntreeviewer/manual_en.html)、[manual_zh.html](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/src/module/evolview/moderntreeviewer/manual_zh.html)、[generate_modern_tree_examples.R](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/generate_modern_tree_examples.R) 与 [ModernTreeExamplesTest.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/src/test/module/evolview/moderntreeviewer/ModernTreeExamplesTest.java)。
- 新增根 [NOTICE](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/NOTICE) 并更新 [README.md](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/README.md)、[README_zh.md](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/README_zh.md) 与 [rPackage/README.md](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/README.md)；更新 [compile.bat](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/compile.bat)、[compile.sh](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/compile.sh) 与 [verify_modern_tree_examples.ps1](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/verify_modern_tree_examples.ps1)（打包 `META-INF/LICENSE` 与 `META-INF/NOTICE`，并移除后者对 `rg`/PS7 API 的隐式依赖）。
- 扩展 [check_yytree_archives.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/check_yytree_archives.py) 与 [test_yytree_archives.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/test_yytree_archives.py)，新建 [check_license_compliance.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/check_license_compliance.py) 并接入 [yytree-cross-platform.yml](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/.github/workflows/yytree-cross-platform.yml)。

---

## 2. 实测验证结果

| 验证项目 | 命令/脚本 | 实测结果 |
|---|---|---|
| `yytree` 完整流水线（Java 10 套 + Rd + `testthat` + 18/18 重放 + 生命周期/大树/集成/审计/示例 + 1x/2x GUI + `R CMD check` + 二进制/源码安装 + PDF 检查 + 隐藏标签/标签参数/环形标签/预览） | `scripts/validate_yytree.ps1 -Gui`（使用 JDK 25、R 4.5.2、`eGPS_v2_windows_x64`、带 `pypdf` 的 Python） | **全部通过**（退出码 0） |
| `R CMD check` | [yytree-check.log](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/logs/yytree-check.log) | **`Status: OK`**（0 errors, 0 warnings, 0 notes） |
| 自由图元三层干净会话重放 | [yytree-free-shapes-replay.log](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/logs/yytree-free-shapes-replay.log) | **18/18 通过**（含 `multiline_free_text`，全部 `md5_equal=TRUE`、`mean_diff=0`、`max_diff=0`） |
| PDF/SVG/PPTX 结构与像素校验 | `scripts/check_yytree_exports_structural.py --require-pdf-pixels` | Cases 1–10 全部通过；`multiline-text.{pdf,svg,pptx}` 通过（PDF `px_err = 0.003766 < 0.03`，SVG/PPTX 各行独立且 Y 严格递增） |
| MTV-GUI 编译与示例 JAR 回归 | `compile.bat`、`scripts/verify_modern_tree_examples.ps1` | 通过（`ModernTreeExamplesTest` 源码与 JAR、`TreeSettingsRegressionTest`、`FormatAwareNewickParserTest` 53/53、`NodeUtilsTableTreeTest`、`TreeTipLayoutRegressionTest`、`TreeViewStateRegressionTest`） |
| MTV-GUI 拱形与注释回归 | `ArchLayoutRegressionTest`、`AnnotationLayoutRegressionTest` | 通过（含 22 种布局 × 4 类注释矩阵） |
| 分发归档与许可证隔离合规检查 | `test_yytree_archives.py`、`check_yytree_archives.py`、`check_license_compliance.py --jar temp/modern-tree-examples-verification.jar` | 全部通过；`.tar.gz` 与 `.zip` 内嵌 `yytree-bridge.jar` SHA-256 一致（`090154f3...8025f`），无本机路径或 GPL 数据泄漏 |

---

## 3. 续期闭环：`BLK-06` 全开源策略落地、UI 声明更新与 4 份平台 ZIP 重打包验证

在基线提交 `8207fa8` 及工作区后续审计强化基础上，按“单仓源码 Apache-2.0 + 整合发行包 GNU AGPLv3”全开源路线完成本地闭环（暂缓 `git push` 与远端 CI）：

1. **`yytree` NOTICE 补齐与毛刺清理**：
   - 恢复 `rPackage/README.md` 空 diff 脏状态，修复 [build_jar_and_move.sh](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/build_jar_and_move.sh#L8-L11) `--build-only` 目标父目录创建；
   - 新增 [rPackage/inst/licenses/NOTICE](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/rPackage/inst/licenses/NOTICE)，同步更新 [build_yytree_bridge.ps1](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/build_yytree_bridge.ps1)、[check_yytree_archives.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/check_yytree_archives.py) 与 [test_yytree_archives.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/test_yytree_archives.py)；
   - 重建 `yytree-bridge.jar`、`yytree_0.1.0.tar.gz` 与 `yytree_0.1.0.zip`（三者内嵌桥接 JAR SHA-256 一致：`673944d5536a429ff93d5a71ee1bf6b0afe57e80c9a174900073e7c432ea0985`）。
2. **`NOTICE` / `README` 与整合发行包许可模板**：
   - 更新根 [NOTICE](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/NOTICE)、[README.md](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/README.md) 与 [README_zh.md](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/README_zh.md)，明确单仓保持 Apache-2.0、整合发行包按 GNU AGPLv3 分发并给出 3 个公开源码仓库 URL（`EvolGenLab/eGPS_2.0`、`yudalang3/egps-pathway.evol.browser`、`yudalang3/egps-mutationPre`）；
   - 新建 [packaging/egps-release-licenses/](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/packaging/egps-release-licenses/NOTICE.txt)（含完整 `AGPL-3.0.txt`、`NOTICE.txt`、`eGPS_licenseTerms.txt`）。
3. **`egps-shell` UI 合规改造与 CDDL/邮件依赖移除**：
   - 迁移退役 `MailUtil.java` 及 3 个邮件测试至 `../egps-shell/to_be_deleted/bugreporter/`，更新 [ReflectDialogContorller.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-shell/src/egps2/panels/bugreporter/ReflectDialogContorller.java) 与 [ReflectDialog.java](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-shell/src/egps2/panels/ReflectDialog.java) 为剪贴板复制 + GitHub Issues 引导；
   - 更新 [about.html](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-shell/src/egps2/frame/html/about.html)（HTML 3.2 新增 AGPLv3/Apache-2.0 声明与 3 个仓库链接）及 [eGPS_licenseTerms.txt](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-shell/src/egps2/panels/eGPS_licenseTerms.txt)（移除旧版闭源限制条款）；
   - 从本地开发与运行 `dependency-egps/` 移出 CDDL-1.0 `activation-1.1.jar` 与 `javax.mail-1.6.2.jar` 至各 `to_be_deleted/removed-jars/`，并注释 [egps-base/pom.xml](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-base/pom.xml) 的 `javax.mail` 依赖；
   - 全量 JDK 25 编译 498 个 `egps-shell` 主源码文件（0 errors，738 classes），重建 `egps-shell-0.0.1.jar`（SHA-256 `cc8a0fef...`）与 `egps-pathway.browser-0.0.1.jar`（SHA-256 `c90d45c3...`）。
4. **4 份平台发行 ZIP 重打包与全量验证**：
   - 新增 [repackage_egps_release_zips.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/repackage_egps_release_zips.py)，备份原 4 份 ZIP 后完成流式重打包（完整保留 Linux/macOS 可执行权限位与时间戳），哈希记录见 [blk06-repackaged-sha256.txt](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/logs/blk06-repackaged-sha256.txt)；
   - 升级 [check_license_compliance.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/check_license_compliance.py) 与 [test_license_compliance.py](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/scripts/test_license_compliance.py) 覆盖全部新规并 2/2（含 8 项负例）通过；
   - 4 份重打包 ZIP 全部通过 `--egps-zip` 校验；解压新版 `eGPS_v2_windows_x64.zip` 实测通过 `ModernTreeExamplesTest`、`R CMD check`（`Status: OK`，[blk06-rcheck.log](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/logs/blk06-rcheck.log)）与 `validate_yytree_runtime.R`（18/18 重放像素差 0、10+1 导出结构与像素校验通过、8 个负例被拒绝，[blk06-windows-repackaged-native.log](file:///c:/Users/yudal/Documents/project/eGPS2/jars/egps2_collections/egps-pathway.evol.browser/logs/blk06-windows-repackaged-native.log)）。

---

## 4. 待用户核对的退役/备份文件

按“不直接删除文件”规则，以下旧文件均已移入备份目录，确认无需保留后可自行清理：
- `to_be_deleted/src/module/evolview/moderntreeviewer/examples/APE-DATA-GPL-2.txt`
- `to_be_deleted/removed-jars/{activation-1.1.jar, javax.mail-1.6.2.jar, egps-shell-0.0.1.jar.bak}`
- `../egps-shell/to_be_deleted/bugreporter/{MailUtil.java, SendEmailAttachment.java, SendEmailSMTP.java, SendEmail_text.java}`
- `../egps-shell/to_be_deleted/removed-jars/{activation-1.1.jar, javax.mail-1.6.2.jar, egps-shell-0.0.1.jar.bak}`
- `C:\Users\yudal\Documents\project\eGPS2\eGPS_v2_windows_x64\to_be_deleted\removed-jars\{activation-1.1.jar, javax.mail-1.6.2.jar}`
- `C:\Users\yudal\Documents\project\eGPS2\asserts\backup_pre_blk06\{eGPS_v2_windows_x64.zip, eGPS_v2_windows_x64_noJRE.zip, eGPS_v2_ubuntu_x64.zip, eGPS_v2_macOS_AArch64.zip}`
