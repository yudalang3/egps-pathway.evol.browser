from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from collections import Counter
from PIL import Image
import fitz,csv
dst=Path('manuscripts/MTV_benchmark_20261221')
p=dst/'figure_3.svg'
svg=E.parse(str(p))
ids=[x.get('id') for x in svg.iter() if x.get('id')]
assert len(ids)==len(set(ids))
text=[e.text for e in svg.find(".//*[@id='axes_5']").iter('{*}text')]
matrix=list(csv.reader((dst/'evidence/matrix.tsv').open(encoding='utf-8-sig'),delimiter='\t'))[1:]
assert all(Counter(text)[s]>=n for s,n in Counter(s for row in matrix for s in row).items())
assert Image.open(dst/'figure_3.jpg').info['dpi']==(300,300)
for doc in dst.glob('*.docx'):
    with ZipFile(doc) as z:
        r=E.fromstring(z.read('word/document.xml'))
        if 'main' in doc.name:
            body=''.join(r.itertext())
            for token in ('All three 4/4 exports contained the target length of 20.8','Follow snapped nodes','Set branch length','start_anchor','end_anchor'):
                assert token in body,token
        else:
            tables=r.findall('.//{*}tbl')
            assert any([[ ''.join(t.text or '' for t in cell.iter('{*}t')) for cell in row.findall('{*}tc')][2:] for row in t.findall('{*}tr')[1:]]==[row[1:] for row in matrix] for t in tables)
print('Matrix in both Word tables and SVG matches 36 results')
(dst/'software/使用说明.md').write_text("""# MTV 开发构建，2026 年 12 月 21 日

本次保留原软件版本号。请用本目录 SHA256.csv 确认构建。桌面模块需要兼容的 eGPS2 和 JDK 25，R 源码包已内含对应的 yytree-bridge.jar。本次在独立目录安装测试，未替换系统 R 库或其他 eGPS 安装。

## 节点锚定

在 yytree 预览的 Add free shapes 中同时启用 Snap To Point 和 Follow snapped nodes。将直线、箭头或三次 Bézier 曲线的端点拖到叶或分叉节点，再用 Copy code 把生成的图层写回 R 脚本。已有图层如果只保存了坐标，需重新吸附端点才能绑定。关闭 Follow snapped nodes 只影响后续吸附。拖动整个对象解除两个绑定，Detach start 或 Detach end 解除一端。

单个叶名绑定叶节点，两个不同叶名绑定其最近共同祖先。树拓扑变化时共同祖先可能改变。叶名必须唯一且存在。控制点和文字仍按画布坐标解释，修改布局后仍应检查重叠。

```r
p <- yytree("((A:1,B:2):1,C:3);") +
  free_arrow(0.1, 0.1, 0.6, 0.6, end_anchor = "A") +
  free_line(0, 0, 1, 1, start_anchor = "C", end_anchor = c("A", "B"))
```

## 数值枝长

在 MTV-GUI 的矩形系统发育树上打开 Creative mode，右键单击非根节点，选择 Set branch length…，键入以小数点为分隔符的有限非负数并确认。只修改该节点的入枝，支持零和科学计数法。数值按 Java double 保存。若取消或输入非法值，原枝长不变。可通过导出 Newick 复核。

## 复现

Figure_3d_source.zip 内含方法、36 格证据、输入、脚本及本次改动的源码。查看其 README.md 可离线核验。主稿和补充材料对应 v9。
""",encoding='utf8')
entry=dst/'MTV_v9_Figure3_package.zip'
with ZipFile(entry,'w',ZIP_DEFLATED,compresslevel=4) as z:
    for f in sorted(dst.rglob('*')):
        if f.is_file() and f!=entry and not f.name.startswith('~$'):
            z.write(f,f.relative_to(dst).as_posix())
with ZipFile(entry) as z:
    assert z.testzip() is None
    print(entry,len(z.namelist()),entry.stat().st_size)
print(Counter(s for row in matrix for s in row[1:]))
