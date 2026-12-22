"""Check the actual submission files and generate a line-by-line map for the authors."""
import re
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree

import fitz
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "manuscripts/whole_manuscripts_20261214"
LOG = ROOT / "logs/mtv_mbe_20261214"
MAIN = "MTV_manuscript_MBE_20261214"
SUPP = "MTV_manuscript_supplement_20261214"
LETTER = "MTV_cover_letter_MBE_20261214"
DATA = "MTV_source_data_20261214.zip"
doc, si, letter = [Document(DIR/(name+".docx")) for name in (MAIN, SUPP, LETTER)]
main = fitz.open(DIR/(MAIN+".pdf"))
sup = fitz.open(DIR/(SUPP+".pdf"))
prev = fitz.open(ROOT/"temp/mtv_supplement_20261214/proof.pdf")
letter_proof = fitz.open(ROOT/"temp/mtv_mbe_20261214"/(LETTER+".pdf"))
paras = [p.text.replace("\xa0", " ") for p in doc.paragraphs]
title = paras[1]
abstract = paras[paras.index("Abstract") + 1]
nwords = len(abstract.split())
assert nwords <= 250 and len(letter_proof) == 1
for d in (si, letter):
    assert title in "\n".join(p.text for p in d.paragraphs)
for pdf in (main, sup, letter_proof):
    assert title in " ".join(pdf[0].get_text().split())
    assert all(len(p.get_text().strip()) > 45 for p in pdf)
    assert not any("file:" in str(link) for p in pdf for link in p.get_links())
for d in (doc, letter):
    assert any("OpenAI Codex" in p.text for p in d.paragraphs)
    assert any("no conflicts of interest" in p.text for p in d.paragraphs)
assert len(doc.inline_shapes) == 4 and len(doc.tables) == 1 and len(si.inline_shapes) == 57
assert len(doc.tables[0].rows) == 7
assert len(sup) == len(prev) == 36
assert len(sup[0].get_links()) == 8
assert all(sup[i].get_pixmap().digest == prev[i].get_pixmap().digest for i in range(1,36))
for number, p in enumerate(list(main)[-4:], 1):
    assert f"Figure {number}." in p.get_text() and "Alt text:" in p.get_text()
    assert len(p.get_xobjects()) >= 1
assert "Table 1." in main[-5].get_text()
with ZipFile(DIR/DATA) as z:
    assert z.testzip() is None
    for entry in z.read("SHA256SUMS.txt").decode().splitlines():
        digest, key = entry.split("  ")
        assert sha256(z.read(key)).hexdigest() == digest
with ZipFile(DIR/(SUPP+".docx")) as z:
    assert z.read("word/document.xml").count(b"SEQ SuppFig") == 57
    with ZipFile(ROOT/"manuscripts"/(SUPP+".docx")) as base:
        assert all(base.read(n) == z.read(n) for n in z.namelist() if n.startswith("word/media/"))
for name in (MAIN, SUPP, LETTER):
    with ZipFile(DIR/(name+".docx")) as z:
        assert z.testzip() is None
        for n in z.namelist():
            if n.endswith(".rels"):
                for link in ElementTree.fromstring(z.read(n)):
                    if link.get("TargetMode") == "External":
                        assert link.get("Target").startswith("https://"), link.attrib

pages = {}
for i, page in enumerate(sup, 1):
    nums = [int(n) for n in re.findall(r"Supp\. Fig\. S(\d+)\.", page.get_text())]
    assert len(nums) == len(page.get_images()) and nums
    for n in nums:
        assert n not in pages
        pages[n] = i
assert list(pages) == list(range(1, 58))
assert [link["page"]+1 for link in sup[0].get_links()] == [pages[n] for n in (1,8,29,39,44,48,52,55)]

labels = {1:"桌面树图与控制区",2:"树操作与样式",3:"五种布局面板",8:"256 叶三圈螺旋",
          9:"四种螺旋对照",10:"64 叶圆形标签",11:"矩形对齐、内部轴与斜枝",17:"圆形、向内与拱形",
          23:"三种无根算法的两类枝长表示",29:"三种布局各含对齐和原始端点",35:"倾斜布局四方向",
          39:"CYP57 全景与拱肩位置",40:"同一拱肩对齐前后",42:"矩形、圆形多轨注释",
          44:"Creative mode 节点操作",45:"四叶树拖拽对照",46:"鸟目补枝与重新注释",
          48:"三轨鸟目树和节点吸附",50:"生成 R 调用与重放",52:"线粒体支系的九类图元",
          53:"CYP11B1 肾上腺读数",54:"CYP46A1 脑组织读数",55:"默认设置、重载结果和 JSONC 参数"}
pattern = re.compile(r"Supp\. Figs?\. S(\d+)(?:–S(\d+))?")
def numbers(s):
    return [n for a,b in pattern.findall(s) for n in range(int(a),int(b or a)+1)]
body = "\n".join(paras[paras.index("Introduction"):paras.index("References")])
assert numbers(body) == list(pages)
assert list(dict.fromkeys(re.findall(r"(?<!Supp\. )Fig\. (\d)",body))) == ["1","2","3","4"]
assert "Table 1" in body
map_rows, actual = [], []
for i, p in enumerate(main, 1):
    for block in p.get_text("blocks"):
        line = block[4].strip().replace("\xa0"," ")
        for a,b in pattern.findall(line):
            n,m = int(a),int(b or a)
            actual.extend(range(n,m+1))
            entry = f"S{n}–S{m}" if b else f"S{n}"
            pg = f"{pages[n]}–{pages[m]}" if pages[n] != pages[m] else str(pages[n])
            line_no = int(line.split()[-1])
            map_rows.append(f"| {entry} | {i} | {line_no} | {pg} | {labels[n]} |")
assert actual == list(pages) and len(map_rows) == len(labels)
assert len(main) == 21
print(f"{len(main)} main pages, {nwords} abstract words, {len(sup)} supplementary pages, 1 letter page, {len(map_rows)} citations, {len(actual)} figures.")
report = f"""# MTV 文章的投稿前核对

此页供作者内部使用。校对日期为 2026 年 12 月 14 日，页码和行号以本目录的 PDF 为准。

## 需作者补齐或确认

1. 题名页暂沿用旧稿六位作者及顺序。核对 Jiayun Xv 拼写、Guangchuang Yu 的单位及通讯身份，确认是否有共同第一作者。旧稿的 † 没有指向具体作者，当前未替任何作者加注。两位有邮箱的联系人暂列为 Dalang Yu 和 Haipeng Li，投稿信暂由 Dalang Yu 署名。
2. 用基金英文全称和项目号替换 Funding 中的空线和 xxxxx。已按作者回复写明无利益冲突、没有重叠预印本、首次投稿。
3. 在 Data and Code Availability 中把 xxx 换为实际可访问的研究归档地址。核对公开版本、构建哈希、数据和第三方许可。软件参考文献中的 4da4b88 指向开发源，公开包的 Java 桥与实测构建有差异。随稿 ZIP 提供按图整理的测量结果及 R 片段，不包含研究构建、全部代码、蛋白序列或表达矩阵。
4. 全体作者阅读并同意最终版本后，才可将信末确认行替换为 “All authors have read and approved the final version of the manuscript.” 同时确认通讯署名、投稿日期、是否有 MBE 编辑身份或其他相关未发表文稿需申报、作者贡献及 AI 披露范围。投稿信和正文均说明了 Codex 的使用。
5. 修改后重新导出主稿，连同单独的补充 PDF、源数据 ZIP、投稿信使用。按 [MBE 作者指南](https://academic.oup.com/mbe/pages/author-guidelines) 核查系统中的相关论文及其他附件要求。不要上传此核对页。现有主稿 PDF 以矢量原图替换了 Word 的预览图，直接另存 PDF 时请核对清晰度。

## 文件与核查结果

| 内容 | 文件 | 核查 |
|---|---|---|
| 主稿 | [{MAIN}.pdf]({MAIN}.pdf) · [Word]({MAIN}.docx) | {len(main)} 页，摘要 {nwords} 词，正文连续行号，表 1 和图 1–4，每幅均有 Alt text |
| 附录 | [{SUPP}.pdf]({SUPP}.pdf) · [Word]({SUPP}.docx) | 36 页，57 幅图与原始媒体文件逐一相同，首页题名已同步 |
| 投稿信 | [Word]({LETTER}.docx) | 1 页，作者最终批准待确认 |
| 随稿测量记录 | [源数据包]({DATA}) | 包内含说明、校验和、实测表和编辑器生成的 R 片段 |

## 正文引用对照

正文共 {len(map_rows)} 处引用，按首次出现顺序展开后为 S1 至 S57。新表 1 直接取自两套位置误差记录。判定按未舍入值执行，阈值为 1 像素。几何评测中的第七个配置是 180° 扇形，附录的第七种 yytree 布局是 slant。

| 附图 | 主稿页 | 主稿行 | 附录页 | 对应内容 |
|---|---:|---:|---:|---|
""" + "\n".join(map_rows) + "\n"
(DIR/"投稿前核对_zh.md").write_text(report,encoding="utf-8")
original = Document(ROOT/"manuscripts/MTV_manuscript_public_sources_checked_20261211.docx")
audit = [
    "# 初投稿结构记录", "",
    "摘要和讨论以可重放的直接编辑为主线，保留几何改变后需要重定位这一限制。四幅主图的任务分别是解释操作、比较布局、演示有表达轨道的蛋白树和汇总任务及资源测量。新增表 1 给出图 4b 没有展示的端点误差。界面截图和单项实例保留在附录。标题页、资助、通讯作者和归档状态见作者核对页。", "",
    "| 术语 | 原稿或设计记录 | 本稿处理 |","|---|---|---|",
    "| Modern Tree View (MTV) | MTV、Modern Tree View | 总称 |",
    "| MTV-GUI | standalone GUI | eGPS2 内的桌面模块 |",
    "| yytree (MTV-yytree) | 两种拼写 | R 包在首次出现时标明全称 |",
    "| CYP57 | CYP tree | 57 个人源细胞色素 P450 蛋白构成的演示树 |",
    "| replay | round trip | 固定条件下重建图层与输出，不等同于跟随节点 |",
    "| arch | rectangular half circle | 拱形布局，区别于半圆扇形 |",
    "| logical pixel | canvas px | 用于绘图坐标，吸附阈值另用视口像素 |",
    "", "## Results 小节词数", "",
    "按空格分词，不含标题及原稿内部证据链接。旧稿五节与新稿七节按主题重新分配，不按行一一相减。",
    "", "| 版本 | 小节 | 词数 |", "|---|---|---:|"]
for i,j in [(42,46),(46,49),(49,52),(52,57),(57,60)]:
    n = sum(len("".join(r.text for r in p.runs).split()) for p in original.paragraphs[i+1:j])
    audit.append(f"| 原稿 | {original.paragraphs[i].text} | {n} |")
sections = [i for i,p in enumerate(doc.paragraphs) if paras.index("Results")<i<paras.index("Discussion") and p.style.name=="Heading 2"]
for i,j in zip(sections,sections[1:]+[paras.index("Discussion")]):
    audit.append(f"| 新稿 | {paras[i]} | {len(' '.join(paras[i+1:j]).split())} |")
audit += ["", "## 可复查的证据", "",
          "固定画布的重放以每个平台 18 组测试、27 组箭头重放和 CYP57 像素核对为依据。图 2 仅支持三个输入的几何结果，未计读图时间。表 1 的阈值是每个图元 1 px，两个脚本的定位规则不同。图 4 的缓存结果只覆盖 Windows 离屏环境。正文将未完成的跨工具步骤放到方法部分，删去内部追踪链接。原始精度和各次观测保留在随稿测量包。", "",
          "指南 https://academic.oup.com/mbe/pages/author-guidelines", "",
          "制稿顺序为先用系统 Python 运行 scripts/mtv_mbe_pdf.py prepare，再用文档运行时运行 scripts/build_mtv_mbe_20261214.py。Word 校样使用 scripts/render_methods_results_review.ps1。主稿和信件校样同名保存至 temp/mtv_mbe_20261214，附录单独导出至投稿目录。再用系统 Python 运行 scripts/mtv_mbe_pdf.py assemble 和 scripts/check_mtv_mbe_20261214.py。重建前请先另存手改版。"]
(LOG/"editorial.md").write_text("\n".join(audit)+"\n",encoding="utf-8")
(LOG/"checksums.txt").write_text("".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(DIR.iterdir()) if p.is_file()),encoding="utf-8")
