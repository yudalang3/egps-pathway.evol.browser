# MBE Methods：证据与论文组织计划

更新日期：2026-12-09。当前阶段：研究设计与资料整理。本文档只记录设计与验收口径，不新增实验；已执行的历史验收与待执行实验在表中分别标注，预期优势仍为待验证主张；代码侧前置缺陷与版本核查统一由 [audit_checklist_zh.md](audit_checklist_zh.md) 跟踪。

## 1. 核心问题与证据安排

| 编号 | 问题 → 可核验主张 | 证据层级 | 最小证据与通过标准 | 已知边界（确定存在） | 证伪条件 → 收窄动作 | 当前状态（截至 2026-12-09） |
|---|---|---|---|---|---|---|
| C1 | 直接编辑能否进入可重放脚本？→ 九类 `free_*` 图元的交互编辑可生成可执行 R 片段，并在全新 R 会话中重建等价的图层属性与渲染结果 | 机制正确性 | 18 组夹具（含 14 组热图边界场景，并覆盖九类图元、三种坐标、节点吸附、Z 序重排前后、空列表与多行文本）三层对照：语法可直接执行；属性等价（几何 ≤1e-12、吸附 ≤1e-9）；同条件离屏 PNG 与生产快照的平均差 ≤1e-4、单通道 ≤2（实测 MD5 全等）；另：`BLK-05` 附加多行文本导出 PDF 平均像素误差 <0.03 | 仅覆盖 `free_*`，不回写 R 对象或脚本；未复制编辑在重新 `print()` 或关窗后丢失；`free_*` 固定绘制在树与轨道之上；缺 `source` 的旧热图拒绝生成代码并禁用复制 | 若新会话出现属性或渲染差异 → 收窄为“可重放子集”并列出不支持项；若生成代码依赖窗口状态 → 降级为“会话内导出”，不再称代码回传 | 机制已闭环（`BLK-03` 18/18，含 `BLK-05` 多行文本场景；Win11 + WSL2，PNG 像素差为 0）；用户任务 T2 待执行 |
| C2 | 同一环境能否完成复杂图稿？→ 单个 `yytree` 对象可组合树、多轨分类、热图、MRCA 标注与九类自由图元，完成原本需外部矢量软件后处理的复合图稿 | 任务可用性 | 固定输入与目标图下完成 T1 的完整记录（手工步骤、脚本、耗时、外部软件依赖）；四向 slant 与 PDF/SVG/PPTX 三格式导出检查；与 `ggtree` + `ggtreeExtra` 同任务对照 | 组合语法与多轨注释已有 `ggtree`/`ggtreeExtra`、iTOL、Evolview、tvBOT 等先例；圆形/拱形不显示轨道列标题；自由图元是坐标快照，不随节点迁移 | 若关键排版仍须外部矢量软件完成 → 收窄为“注释组合与自由图元预处理环境”；若重复执行丢失手工编辑 → 改为“一次性排版”，不主张可复现 | 实现层面已核实（29 对双语示例、10+1 组三格式导出检查通过）；T1 跨工具对照待执行 |
| C3 | 桌面创作模式能否可靠编辑并重建树？→ MTV-GUI Creative mode 可在矩形 phylogram 下增删/合并分支、多选拖拽枝长，并可从剪贴板参考图描摹重建，导出精确 Newick 交 `yytree` 出图 | 机制正确性 + 任务可用性 | `CreativeModeRegressionTest`、`TreeContextMenuRegressionTest`、`NewickIntegrityRegressionTest` 通过；T4 端到端记录（描摹重建 → Newick 拓扑与枝长逐项核对 → 下游 `yytree` 衔接） | 需已有初始树；仅 `RECT_PHYLO_LEFT` / `RECT_PHYLO_ALIGN2TIP`；无 Undo/Redo；无 reroot/midpoint/rotate；不解析 NEXUS/BEAST；`Align all leaves to right side` 与 `Set all branches to equal length` 即使关闭模式也改写 `realBranchLength` | 若拖拽引入负枝长或枝长计算失真 → 限定可编辑树形并增加校验；若无撤销导致真实任务返工成本过高 → 将 C3 定位为“演示与轻量修订”，不作效率主张 | 实现已核实（回归测试通过）；T4 端到端待执行 |
| C4 | 拱形布局何时更有用？→ 把累计显示枝长与叶序映射到“左直边—顶半圆—右直边”开放轮廓的拱形布局，在特定树形与画布比例下可改善空间利用或阅读表现 | 几何正确性 + 优势 | 分段映射公式与中轴退化语义；六种轮廓区间、窄画布、对称/非对称树、全零枝长回归；与 `rect`/`rect_align`、`circ`/`circ_align`、开放扇形同条件几何比较（重叠率、边界裁切、最小面积、旋转标签比例）；如实施阅读任务则报正确率与时间 | 优势未量化；MTV-GUI 拱顶标签沿外法线旋转而 `yytree` 保持水平；22 种布局变体不等于 22 个新算法；无根布局沿用 PHYLIP/`ggtree` 已知算法 | 若拥挤或阅读错误增加 → 报告收益仅限部分树形/画布比例；若几何指标无差异 → 正文只保留方法定义与正确性，不主张空间优势 | `BLK-01` 已通过 MTV-GUI 回归；`BLK-04` 在 Windows/WSL2 复跑；对照实验与阅读任务待执行 |
| C5 | 逻辑绘图定义能否独立于浏览状态？→ 树、画布与图层以普通 R 值保存，缩放/平移不改变定义与导出尺寸；`relative`/`percent`/`pixel` 三种坐标可几何等价互转 | 机制正确性 | 多缩放/平移下同一逻辑位置的坐标与导出尺寸一致；`saveRDS`/`readRDS` 后新会话重渲染；`serialize`/`unserialize` 相等；三坐标互转等价；MTV-GUI 57 项 VOICE / 51 项 JSONC 参数复用核查 | 无跨端统一工程文件；字体、Java、依赖与软件版本仍影响重现；画布坐标不等于节点语义锚定 | 若屏幕倍率改变代码坐标 → 修正坐标系并缩小主张范围；若窗口状态影响导出尺寸 → 明确“定义与渲染分离”仅限 `yytree` 侧 | 数据结构、`serialize`/`RDS` 往返、三坐标像素等价及 MTV-GUI VOICE/JSONC 回归已通过；多缩放/平移交互编辑矩阵与归档版本复跑待执行 |
| C6 | 架构与跨平台分发是否可靠可用？→ R 声明式定义 + `processx` 管理的独立 Java 25 渲染进程可离线安装、稳定运行，并输出三种可编辑矢量格式 | 工程可靠性 | Windows/Linux/macOS 独立安装与生命周期（重复配置、关窗重开、崩溃恢复、退出清理）；`R CMD check`；三格式结构与文字验证；JVM 冷/热启动、首次布局、缩放/悬停、`ViewCache` 期间底层零重绘；100/1,000/5,000 叶的耗时与内存 | 强依赖 eGPS 2.0 + Java 25；`yytree` 仍用 `grDevices` 与 `ape`，不能称完全不依赖 R 图形基础函数；Swing 成熟度本身不是新方法；跨平台字体回退可能改变输出 | 若安装门槛过高或交互阻塞 → 明确最低环境与适用规模；若跨平台字体导致输出严重偏离 → 限定“已验证平台/字体组合”，并给出替代字体指引 | Windows/WSL2 历史运行验收已通过（`R CMD check`、10+1 组导出、PDF 像素误差 <0.03），最新批次三包静态检查通过、完整 R 复验待记录；ARM64 macOS 原生与性能基准待完成 |

评价围绕能力是否可靠、何时有用以及适用边界。若某项未显示优势，如实报告失败场景与适用条件并收窄主张。

**稿件落点**：C1 → Figure 1、Figure 4 与 T2；C2 → Figure 1、Figure 3 与 T1；C3 → Figure 1 与 T4；C4 → Figure 2 与 §3.3；C5 → Figure 1 与 §2.2；C6 → Figure 4 与 §5。

**读法**：“已知边界”是当前已确认的限制，写进正文 Limitations；“证伪条件”（falsification criteria）是实验前预设的收窄规则，实验结果出来后才生效。两者不得混写，也不得在结果未知时把证伪条件当作已发生的缺陷。

## 2. 软件正确性与代码重放

### 2.1 自由图元回传

覆盖九类自由图元：`free_text`、`free_ellipse`、`free_rectangle`、`free_line`、`free_arrow`、`free_polygon`、`free_bezier`、`free_bezier_ring` 和 `free_heatmap`。操作覆盖创建、移动、调整几何/属性、改变 Z 序（`Forward`/`Backward`）、删除、撤销/重做，以及在 `Snap To Point` 开启状态下吸附树节点/叶端定位锚点、端点或控制点。数据覆盖 `relative`/`percent`/`pixel` 三种坐标、Unicode、透明色、`NA` 与热图源矩阵。

对每个 fixture 保存输入 R 定义、编辑后的图层属性、生成的 R 片段及预览截图。将片段按说明手工替换原 `free_*` 代码段，在干净的新 R 会话重新加载并渲染。

比较分三层：
1. **语法与执行层**：生成代码能否直接解析并在干净 R 会话中无错执行；
2. **对象属性层**：重建后的几何坐标（记录容差，覆盖双精度十进制往返尾差）、颜色、文字、自由图元彼此顺序及热图源数据是否等价；
3. **渲染输出层**：相同软件/字体/设备条件下离屏渲染与导出图形是否一致。忽略 JSON 键顺序等非语义差异，但严格检查自由图元顺序及“所有 `free_*` 始终绘制在树与轨道之上”的固定分层语义。浮点与像素容差须在正式实验前根据重复渲染噪声确定并记录，禁止事后放宽。

同时必须覆盖的边界用例：
- 旧热图缺失 `source` 矩阵时直接拒绝生成代码并禁用 `Copy code`；
- 删除全部自由图元时 `FreeShapes.code()` 返回 `"# No free shapes"` 且禁用 `Copy code`，记录脚本清空流程；
- `free_text` 含多行换行符 `\n` 与控制字符的边界（已由 `BLK-05` 闭环）：R 与 Java 端将 `\r\n`/`\r` 规范化为 `\n`，拒绝 `\t` 及其他 ISO 控制字符；`FreeShapes.textBounds()`/`draw()` 按行计算包围盒与逐行绘制，`FreeShapeEditor` 使用 `JTextArea` 创建与编辑多行文本，并已纳入 18 组重放夹具与 PDF/SVG/PPTX 结构验证及 PDF 像素验证；
- 未复制的 GUI 编辑不会进入 R 对象；重新 `print()` 后未保存编辑丢失；窗口 `Export` 与 R 端 `export()` 在对象尚未同步时输出对应各自状态。

**重放参照与验收状态**。[Java 夹具](../rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java) 从生产 `exportSnapshot()` 生成参照图，并独立保留编辑器的 R 代码。夹具覆盖九类图元、三种坐标模式、吸附、重排前后、空列表、热图边界及多行 `free_text`（`multiline_free_text`）。[包内检查](../rPackage/tests/testthat/test-free-shape-editor.R) 对全部 18 组执行语法、RDS 和属性检查。热图 `source` 双向比较完整字段和数值，缺省范围与显式 `null` 等价。Windows 11 和 WSL2 Ubuntu 22.04 的[完整重放](../scripts/test_yytree_free_shapes_replay.R)通过 18/18，几何逐值绝对差在 `1e-12` 以内，吸附绝对差在 `1e-9` 以内，PNG 的 MD5 全等且像素差为 0；多行 `free_text` 在 Windows 和 WSL2 的[统一导出检查](../scripts/check_yytree_exports_structural.py)中通过。两平台的 PDF 平均像素误差分别为 `0.00377` 和 `0.00610`。SVG 和 PPTX 验证逐行对齐和空行行距。

### 2.2 坐标、序列化与树数据

- 在多个缩放倍率和平移位置将相同图元置于相同逻辑画布位置（含开启 `Snap To Point` 吸附同一节点），核对生成坐标及导出尺寸；验证 `relative`/`percent`/`pixel` 互转的几何与像素等价性。
- `saveRDS`/`readRDS` 后在全新 R 会话重新渲染，记录软件版本、字体和画布参数，验证不依赖旧 JVM 或旧窗口。
- 在布局切换（含 `slant` 四方向）、缩放、平移、悬停和自由注释前后比较拓扑、叶名及真实枝长；确认 R 端经 `ape`/`treeio` 读入 NEXUS 转为 `phylo` 后传入 `yytree` 的兼容性与信息保留范围。
- Creative mode 单列检查预期的数据修改：验证 `GroupDragSession` 多选水平拖拽不产生负枝长且根节点位置不变，`Add sibling and merge` 保持既有叶到根距离不变，`Delete clade` 正确累加被压缩枝长，并单独说明 `Align all leaves to right side` 与 `Set all branches to equal length` 即使关闭模式开关也会改写 `realBranchLength`（禁止将其混入“树数据不变”断言）。
- 更换布局、画布比例或输入树时单独评价自由图元的行为：画布锚定（含曾经吸附节点得到的坐标快照）不会自动跟随节点迁移，作为明确的使用限制报告。

已有入口：[test-specification.R](../rPackage/tests/testthat/test-specification.R)、[test_yytree_audit.R](../scripts/test_yytree_audit.R)。

## 3. 拱形布局的方法说明与评价

### 3.1 数学与语义说明

设扣除边距及各端预留空间后的工作区高为 $H_{\mathrm{available}}$、宽为 $W$。两端取有效高 $H = \min(H_{\mathrm{available}},\lfloor W / 0.6\rfloor)$，拱半径 $R = \lfloor 0.3 H \rfloor$，单侧直边高 $h = H - R$，外轮廓总长 $L = 2h + \pi R$。半圆圆心位于 $(x_c,\; y_{\text{top}} + R)$，底边位于 $y_{\text{bot}} = y_{\text{top}} + H$。 [RectHalfCircleLayout.java](../src/module/evolview/phylotree/visualization/layout/RectHalfCircleLayout.java) · [YyTreeBridge.java](../rPackage/java/src/main/java/api/rpython/yytree/YyTreeBridge.java)

对每个节点 $v$，定义累计显示枝长 $d(v)$ 与径向坐标 $r(v)$。当 $d_{\max}>0$ 时取 $k=R/d_{\max}$，当 $d_{\max}=0$ 时取 $k=0$。

$$
d(v)=\sum_{e\in\mathrm{path}(\mathrm{root},v)}\ell_{\mathrm{display}}(e),\qquad
r(v)=k\cdot d(v)\in[0,R].
$$

叶节点按叶序 $i\in\{0,\dots,n-1\}$ 均分轮廓坐标 $s(v_i)=i\cdot L/\max(1,n-1)$，内部节点取其直接子节点 $s$ 的算术均值。映射函数 $F(r,s)$ 按三段连续轮廓定义：

$$
F(r,s)=
\begin{cases}
(x_c - r,\; y_{\text{bot}} - s), & 0 \le s < h \quad (\text{左直边，水平向左延伸}) \\[4pt]
(x_c - r\cos\theta,\; y_{\text{top}} + R - r\sin\theta), & h \le s < h + \pi R,\;\theta=\dfrac{s-h}{R} \quad (\text{顶半圆，径向向外}) \\[6pt]
(x_c + r,\; y_{\text{bot}} - (L - s)), & h + \pi R \le s \le L \quad (\text{右直边，水平向右延伸})
\end{cases}
$$

正文必须显式交代以下三项几何与语义特征：

1. **中轴退化。** 累计显示枝长为零的节点满足 $r(v)=0$。$F(0,s)$ 将左右直边映射到同一条竖直中轴 $x=x_c,\; y\in[y_{\text{top}}+R,y_{\text{bot}}]$，将顶半圆映射到 $(x_c,y_{\text{top}}+R)$。
2. **分段间距。** 当 $n>1$ 时，$F(R,s_i)$ 的相邻叶序采样点沿外轮廓相隔 $\Delta s=L/(n-1)$。实际叶端位于各自的 $F(r(v_i),s_i)$，累计显示枝长不等时，叶端间距可随之变化。在固定的内轮廓 $r<R$ 上，两侧直边的对应区间保持等长，顶半圆的对应弧长变为外轮廓的 $r/R$。两端的直边标签均水平朝外，MTV-GUI 的拱顶标签沿外法线旋转，`yytree` 的拱顶文字保持水平。
3. **路径语义与对齐。** 父子枝段编码 $d(v)$ 的变化，兄弟连接轮廓表达拓扑归属。`yytree` 的 `arch_align`（`code = 6`）以虚线将叶端沿法向延至外轮廓 $r_{\text{outer}}$，实际枝长仍由真实叶端位置表示。

### 3.2 正确性与边界

测试单叶/少叶、多分叉、平衡树、不平衡树、不同根到叶距离与全零枝长树，重点验证：
- **跨拱连续性与窄画布。** 对称和非对称树已用于验证六种轮廓区间、斜弧文字、标注净空、隐藏标签时的装饰边界、等比缩放和 MTV-GUI SVG 导出。`yytree` 的 `arch` 和 `arch_align` 已用仓内既有 bridge JAR 通过不同纵横比下的枝端衔接与对齐坐标检查。
- **全零枝长与根入枝。** 直接调用共享拱形布局时，全零树绘于中轴。单节点或折叠根的正入枝不计入比例尺。MTV-GUI 入口在可见距离为零时切换到矩形 cladogram。在 `yytree` 侧（已由 `BLK-04` 闭环），`arch`（`code = 5`）保留真实零枝长并将全树绘于竖直中轴（`outer = 0`）；`arch_align`（`code = 6`）同样保留真实零枝长与中轴节点位置，同时以 `outer = archRadius` 将虚线对齐线沿外法向延至完整拱形外轮廓（与 `rect`/`rect_align` 对称），已写入 `YyTreeGeometryTest` 与 `test_yytree_audit.R` 回归验证。
- **长标签与密集轨道。** 布局比较中检查外法线标签和注释轨道之间的重叠，以及 clade 高亮区域的贴合度。

### 3.3 对照与任务

先在相同渲染环境（固定输入树、叶序、枝长设置、字体、标签、轨道与画布面积）下比较 `arch` / `arch_align`、矩形（`rect` / `rect_align`）与圆形（`circ` / `circ_align`），并补充开放扇形（如 `ggtree` fan `open.angle = 180` 或 `yytree` 圆形展开角 180°）对照；随后再报告各布局合理调参后的结果，避免只为拱形选择有利画布比例。

几何评价指标：标签/轨道/树枝重叠率、边界裁切、容纳相同字号标签所需最小面积、非水平旋转标签比例，以及不同画布纵横比（宽幅、方形、竖幅）下的表现。占用面积减少仅在信息保持可读时具有意义。

阅读任务包括：识别给定 clade、比较指定节点的根到节点距离、匹配叶标签与外侧注释值。记录正确率与完成时间，按任务分析收益与代价。几何指标不能替代阅读任务证据；若未实施用户实验，正文仅报告几何评价结论。

螺旋布局作为补充评价，需先完成与 `spiralize` [L4] 的坐标映射对照。无根布局按已有算法实现说明，不计入原创算法数。

## 4. 混合工作流与生物学案例

### 4.1 比较对象与公平条件

候选比较对象扩展为：`ggtree` + `ggtreeExtra`（R 脚本多轨注释标准基线）、`FigTree`（桌面交互基线）、`TreeViewer`（GUI + 模块化脚本）、`iTOL`、`Evolview v3` / `tvBOT`（Web 多轨注释与交互）、`Heat-tree`（多语言交互编辑）以及 `ETE 4` / `TreeProfiler`（Python 生态与大规模元数据探索）。实测版本与能力对照矩阵见 [audit_checklist_zh.md](audit_checklist_zh.md)；`Phylo-Movies` 聚焦滑窗拓扑动画，不作为静态图稿制作等价基线。

记录各工具版本/提交、访问日期、操作系统、R/Java/Python 版本、字体、画布设置、安装依赖与在线服务限制。不具备某项能力的工具标记为“不适用”，不赋无穷耗时或强行对照。脚本行数不单独作为易用性指标；承认 `ggtree` 现有交互能力 [L11]，细化比较交互对象与代码回传范围。

先在 `yytree` 内对照“纯脚本 vs 脚本+自由图元交互回传”，再开展跨工具完整任务对比，以区分交互方式本身的帮助与软件功能集合差异。

### 4.2 四个固定目标任务

| 任务 | 输入与目标 | 记录指标 |
|---|---|---|
| T1 多重注释树 | 固定树、分类表和数值矩阵，生成含 clade 高亮、MRCA 标注与图例的目标图 | 结果完整性、手工步骤、脚本、总耗时、是否依赖外部矢量软件 |
| T2 精细图形调整与重放 | 在基础图上借助节点吸附添加文字、箭头和曲线并调优位置，关闭会话后用回传代码重建 | 几何/像素误差、重放成功率、需手工重复的操作数 |
| T3 数据更新与布局修订 | 更新部分注释矩阵值，再分别测试更换树布局或画布比例 | 可直接保留的定义、必须返工的自由图元比例、修订时间、误配或遗漏 |
| T4 桌面树编辑与两阶段衔接（C3） | 在 MTV-GUI Creative mode 下交互增删节点/拖拽枝长或基于文献参考图背景描摹重建树，导出 Newick 并交由 `yytree` 叠加注释出图 | 导出 Newick 拓扑与枝长精确性、无撤销条件下的操作纠错成本、下游衔接顺畅度 |

开发者演示仅用于打磨实验协议，不作为普通用户易用性结论。若开展正式用户评价，须在试点后确定样本量、经验分层、练习阶段与拉丁方/平衡任务顺序及统计检验方案；确定前不宣称用户效率提升。自动性能测试需独立重复多次，区分冷/热启动并报告中位数与变异范围。

### 4.3 生物学案例候选（当前尚未锁定）

案例选型须同时满足：**树与多维注释来源公开可追溯、许可明确、叶名可严格校验、具有清晰的进化阅读问题（如特定 clade 与功能/分类特征的对应）**，且尽量以中等规模（约 50–200 叶）兼顾展示 C1、C2 与 C4。下表列出 3 个优先评估的候选方案，待正式实验前择一或组合锁定：

| 候选方案 | 规模与数据形态 | 可追溯来源方向 | 最适合验证的主张 | 需核查的风险与工作量 |
|---|---|---|---|---|
| 候选 A：公开基因家族进化与多维功能注释（优先推荐） | 50–150 叶基因树 + 物种分类轨道 + 结构域/拷贝数/表达谱数值矩阵 | 选取已发表且公开 Newick 与注释表的基因家族或信号通路数据集（契合 MBE 分子进化读者群与本仓库通路/基因家族背景） | 一鱼两吃：同时覆盖 C1（自由图元箭头/高亮回传）、C2（多轨分类+热图+MRCA 标注）、C4（中等规模长叶名在拱形 vs 矩形/圆形中的空间与可读性） | 需筛选原始数据与许可完全开放的已发表文章，确保叶名一一对齐 |
| 候选 B：基于仓内已溯源 HIV-1 group M 序列树（`ape::hivtree`）扩展元数据 | 193 叶真实序列树（Strimmer & Pybus 2001, *MBE*，已随 `ape` 溯源）+ 公开可核对亚型/采样注释 | 仓库内置 [05-hiv-sequences.nwk](../src/module/evolview/moderntreeviewer/examples/05-hiv-sequences.nwk) 及 [SOURCES.txt](../src/module/evolview/moderntreeviewer/examples/SOURCES.txt)（按 `ape` 的 `GPL-2 \| GPL-3` 选用 `GPL-3` 归属） | C4（193 叶极适合量化拱形 vs 矩形/圆形的拥挤度、标签旋转比例与页宽利用）+ C6（响应性与矢量体积） | 需核实 193 条序列 ID 能否从公开数据库（如 Los Alamos HIV DB / GenBank）回溯真实元数据；否则仅宜作布局几何评测树而非完整多轨生物学案例 |
| 候选 C：宏观物种/目级进化树 + 性状矩阵（兼测两阶段工作流） | 23–100 叶物种树（如公开脊椎动物/鸟类目级树）+ 生态/形态分类与连续性状矩阵 | 公开已发表树（如 `ape::bird.orders` 扩展或 VertLife / TimeTree 可溯源子集） | C3 + C1/C2：适合先演示 MTV-GUI Creative mode 从参考树图描摹或交互修树导出 Newick，再进入 `yytree` 多轨注释与自由图元排版 | 若叶数过少（如 23 叶），较难体现拱形布局在中大型树上的空间压缩优势 |

仓库其余教学树与合成数据仅用于软件正确性与边界测试，不替代正式生物学应用案例。对已发表结论的重现须明确标注；可视化模式本身不直接证明功能因果或新生物学发现。

## 5. 架构、跨平台分发、输出与归档

- **运行时与缓存响应性**：复用 [test_yytree_lifecycle.R](../scripts/test_yytree_lifecycle.R) 验证重复配置、关窗重开、主动退出、崩溃自动恢复、R 异常退出进程清理及 R 对象保留。响应性分开测量 JVM 冷/热启动、首次布局、绘制、缩放/悬停、`ViewCache` 命中期间底层树零重绘（校验交互延迟）及代码生成耗时；记录堆/栈内存与输入规模（如 100 / 1,000 / 5,000 叶），不预设独立 JVM 必然更快或更省内存。
- **跨平台安装与字体导出（`BLK-02`）**。[PDF 导出实现](../rPackage/java/src/main/java/api/rpython/yytree/PdfExport.java) 按缺字区段选择可嵌入字体，保留可绘制区段的原字体。显式字体目录优先于系统中的同名映射。找不到请求字体时，粗体与斜体仍由真实字面或合成样式呈现。样式回归直接读取目标中文字形的 PDF 字体、描边模式与文字矩阵。Windows 11 与 WSL2 Ubuntu 22.04 使用 R 4.5.2 和发行包内置 Java 25.0.4.1，均通过独立安装、`R CMD check`、生命周期、审计、29 对双语示例、10+1 组 PDF/SVG/PPTX 结构与文字验证（10 组全布局综合场景 + 1 组多行 `free_text`）及跨语种混排 PDF 提取验证（两平台均提取出完整的 `Aא中B`）。像素证据覆盖 PDF，10 组综合场景最高平均误差分别为 `0.00255` 和 `0.00298`，多行文本场景分别为 `0.00377` 和 `0.00610`（均 `< 0.03`）。macOS ZIP 路径解析已有单测，ARM64 原生测试等待 [跨平台工作流](../.github/workflows/yytree-cross-platform.yml) 核验。正文应区分 MTV-GUI 的宿主导出范围与 `yytree` 的三种导出格式。
- **归档与复现**：每次实验固定软件版本/提交哈希、eGPS 2.0 依赖构建、输入数据与许可、操作脚本、环境信息、输出与判定标准。原始材料放 `orig_matrials/`，脚本放 `scripts/`，日志放 `logs/`，临时产物放 `temp/`；投稿前整理包含 GitHub Release / Zenodo 归档包与一键复现指引的最小可复现材料包。

## 6. 论文结构与候选图

拟按“问题—两阶段工作流与核心机制—正确性与重放—布局与实际任务评价—适用范围与限制”展开，初稿结构为 *Introduction*、*Method overview and implementation*、*Evaluation and applications*、*Discussion*，最终依实验结果与 MBE 栏目要求调整。

| 候选图 | 需要传达的信息 | 证据状态 |
|---|---|---|
| Figure 1 | 两阶段互补架构（MTV-GUI 探索/Creative mode → Newick → `yytree` 声明式组合 → 预览吸附编辑 → 手工复制 R 代码 → 新会话重放），清晰标出自动步骤与手工边界 | 机制已有，需生成归档版本的端到端演示图 |
| Figure 2 | 拱形布局三段参数化公式、中轴脊柱与两侧水平标签特性、外轮廓注释几何，以及与矩形/圆形/开放扇形的同条件对比 | 公式已核实，MTV-GUI 绘制已通过回归，定量评价待执行 |
| Figure 3 | 生物学案例的完整输入（树 + 多维注释）与最终可编辑矢量注释树图（展示多轨、MRCA 与自由图元回传） | 候选方案已列（4.3 节），待锁定数据 |
| Figure 4 | 自由图元三层重放一致性、固定任务（T1–T4）对照表现、`ViewCache` 响应性及使用/平台边界 | 待实验，禁止用预期数值作图 |

九类图元全集、边界/失败用例（如空列表、多行文本、零枝长）、三平台安装与导出回归、全量性能基准与 eGPS 2.0 平台基线能力定位表可放入补充材料；改变核心结论的结果保留在主文。图号和数量为当前组织建议，非期刊配额。

`BLK-01`、`BLK-03`、`BLK-04`、`BLK-05` 已关闭并通过相应回归验收。`BLK-02` 在 Windows 和 WSL2 的历史运行验收及最新批次三包（Windows 两版与 Ubuntu）静态检查均已通过，最新产物完整 R 运行复验待单独记录，ARM64 macOS 原生运行待验收。`BLK-06` 按“单仓 Apache-2.0 + 整合 eGPS 2.0 发行包 GNU AGPLv3”推进：`yytree` 分发产物已附 `Apache-2.0.txt` 与 `NOTICE`（零 GPL 数据隔离），`egps-shell` UI（`about.html`、`eGPS_licenseTerms.txt`）已移除旧闭源条款并声明 AGPLv3/Apache-2.0 及 3 个源码仓库入口，已移除冲突的 `activation-1.1.jar`/`javax.mail-1.6.2.jar`；当前批次 Windows 两版与 Ubuntu 安装 ZIP 已通过 [check_license_compliance.py](../scripts/check_license_compliance.py) 全项校验（此前重打包版 Windows ZIP 已实跑通过 `ModernTreeExamplesTest`、`R CMD check` `Status: OK` 与 `validate_yytree_runtime.R`），macOS 当前包按作者确认仅更新 8 个自研模块 JAR，其整包许可证核验、源码公开核验与 ARM64 原生 CI 复验仍待完成；跨平台工作流将运行证据上传为按平台和提交命名的 `yytree-native-*` 产物。下一阶段优先锁定 4.3 节生物学案例，再开展跨工具任务比较与布局评价。[核查清单](audit_checklist_zh.md)
