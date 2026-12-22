from matrix import *
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as REL
from zipfile import ZipFile
from lxml import etree as E
from copy import deepcopy
import shutil
orig=Path('orig_matrials/MTV_benchmark_20261221_v10')
orig.mkdir(exist_ok=True,parents=True)
for f in [*src.glob('*.docx'),*(src/'figures').glob('figure_3.*')]:
    if not (orig/f.name).exists():shutil.copy2(f,orig/f.name)
def style(r,size=11,bold=False,color='172D3D'):
    r.bold=bold
    r.font.size=Pt(size)
    r.font.color.rgb=RGBColor.from_string(color)
    r.font.name='Times New Roman'
    fonts=r._element.get_or_add_rPr().rFonts
    fonts.set(qn('w:eastAsia'),'宋体')
    return r
def formatp(p,after=4):
    p.alignment=A.JUSTIFY
    q=p.paragraph_format
    q.space_before=Pt(0);q.space_after=Pt(after);q.line_spacing=1.5
    return p
def para(s,size=11,bold=False,heading=False,new=False):
    p=formatp(doc.add_paragraph())
    if new:p.paragraph_format.page_break_before=True
    if heading:
        p.alignment=A.LEFT
        p.paragraph_format.keep_with_next=True
    style(p.add_run(s),size,bold,'155E60' if heading else '192E40')
    return p
def title(s,new=False):para(s,15,True,True,new)
def sub(s):para(s,11.5,True,True)
def link(p,name,target):
    assert (dst/target).exists()
    h=OxmlElement('w:hyperlink')
    h.set(qn('r:id'),p.part.relate_to(target,REL.HYPERLINK,is_external=True))
    r=style(p.add_run(name),10.5,False,'075D76')
    r.underline=True; h.append(r._r);p._p.append(h)
def table(headers,data,widths,sz=10,center=()):
    t=doc.add_table(rows=0,cols=len(headers))
    t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for column,w in zip(t.columns,widths):column.width=Cm(w)
    for i,row in enumerate([headers,*data]):
        tr=t.add_row()
        prop=tr._tr.get_or_add_trPr()
        prop.append(OxmlElement('w:cantSplit'))
        if not i:prop.append(OxmlElement('w:tblHeader'))
        for j,(cell,v,w) in enumerate(zip(tr.cells,row,widths,strict=True)):
            cell.width=Cm(w)
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            fill='18495A' if not i else ('EBF2F4' if i%2 else 'F7F9FA')
            sh=OxmlElement('w:shd');sh.set(qn('w:fill'),fill);cell._tc.get_or_add_tcPr().append(sh)
            p=formatp(cell.paragraphs[0],1.7)
            p.paragraph_format.space_before=Pt(1.7)
            p.alignment=A.CENTER if j in center else A.LEFT
            style(p.add_run(str(v)),sz,not i or j==0,'FFFFFF' if not i else '163B49')
    return t
def matrix_table(zh):
    table(['编号' if zh else 'ID','工具与版本' if zh else 'Workflow and version','T1','T2','T3','T4'],
        [[f'R{i}',f'{name}  {ver}',*v] for i,(name,ver,v,_) in enumerate(tools,1)],
        [1.15,7.7,1.65,1.55,2.35,1.6],9.5,[0,2,3,4,5])
def package(typ):
    source=next(orig.glob('MTV*'+typ+'*docx'))
    dest=dst/f'MTV_manuscript_{typ}_20261221_v10.docx'
    with ZipFile(source) as z,ZipFile(dest,'w') as out:
        from docx.oxml import parse_xml
        r=parse_xml(z.read('word/document.xml'))
        body=r.find(qn('w:body'))
        ps=body.findall(qn('w:p'))
        if typ=='main':
            def edit(i,start,s):
                parts=list(ps[i].iter(qn('w:t')))[start:]
                parts[0].text=s
                for x in parts[1:]:x.text=''
                for x in parts:
                    from docx.text.run import Run
                    run=Run(x.getparent(),None)
                    run.font.name='Times New Roman'
                    run._r.rPr.rFonts.set(qn('w:eastAsia'),'宋体')
                if i in [35,82]:
                    from docx.text.paragraph import Paragraph
                    formatp(Paragraph(ps[i],None),0)
            def extend(i,fragment):
                from docx.text.run import Run
                run=Run(E.SubElement(ps[i],qn('w:r')),None)
                run.text=' '+fragment
                run.font.name='Times New Roman'
                run._r.rPr.rFonts.set(qn('w:eastAsia'),'宋体')
            extend(29,'With “Follow snapped nodes” enabled, the endpoints of lines, arrows and cubic Bézier curves can follow a tip or a branching node across layouts. Other points retain their specified canvas coordinates.')
            extend(37,'The “Set branch length” command also accepts a numeric value for the incoming edge of a non-root node and leaves its child branches unchanged.')
            extend(66,'The optional start_anchor and end_anchor arguments of free_line, free_arrow and free_bezier store one tip label or two labels that identify a common ancestor. The renderer resolves these names after computing the layout. Moving a whole object detaches both endpoints. Earlier scripts without selectors retain their original coordinate behaviour.')
            extend(70,'The numeric dialog accepts finite nonnegative lengths and writes the stored edge value before recalculating the layout. We checked the exported length independently of display scaling.')
            edit(35,0,'Six workflows matched all 11 tracks on the 57-tip CYP tree (Fig. 3d). Four used colour and two used aligned text. MTV and an R workflow combining ggtree, ggtreeExtra and ggforce reproduced the marked scene in three fresh sessions and retained all three marks after each revision. The result depended on how the R plot was specified. Using a plot tag and replacing the ggplot2 curve with a Bézier layer increased circular retention from one to three marks (Supplementary Table S4). MTV, TreeViewer, ETE 4 and the R workflow with ape exported the target branch length of 20.8 and matched all 22 remaining tips to metadata. FigTree selection and iTOL pruning exports retained 21.8.')
            edit(82,0,'We tested nine workflows on fixed inputs (Supplementary Tables S1–S4). The main comparison includes named public packages and native modules. We report alternative routes separately. We optimized routes after inspecting initial results, including adding two features to MTV. T1 required all 57 assignments in each track to match. T2 compared each of three fresh sessions with its own reference rendering. T3 independently changed three expression values, selected a circular layout or resized the canvas from 1,600 × 1,400 to 1,400 × 1,600 pixels. We checked canvas-relative text and the arrow and curve endpoints within one logical pixel. MTV records a snapped endpoint as a tip name or a pair of descendant names and resolves the tip or most recent common ancestor after layout. T4 tested removal of Ciconiiformes from bird.orders, a change in Tinamiformes terminal length from 21.8 to 20.8, Newick readback and a 22-tip metadata join. We used numeric entry for MTV and assessed all exports at a tolerance of 10⁻⁸. We retained the earlier drag and coordinate-only tests as controls. Reference-image restoration was evaluated separately.')
            edit(147,-1,' Results by workflow. T1 counts tracks matched at all 57 tips (†, text columns). T2 counts full replays. T3 counts marks retained after a data update, circular layout and portrait resize. T4 counts checks on one export. All four 4/4 workflows exported 20.8. The ggtree workflow (*) used ggtreeExtra, ggforce for T2–T3 and ape for T4. P denotes partial evidence, NE an unresolved outcome and B blocked access (Supplementary Tables S1–S4).')
            edit(148,-1,' A nine-species tree with aligned tracks, nine drawing primitives on a CYP subtree, hover cards for CYP11B1 and Mammals, and a nine-row task matrix. MTV and the ggtree combination retained all marks after each revision. Four workflows exported the exact target length and passed all four transfer checks.')
            next(x for x in r.iter(qn('wp:docPr')) if x.get('name')=='Picture 3').set('descr',list(ps[148].iter(qn('w:t')))[-1].text.strip())
        else:
            for el in doc._element.body:
                if el.tag!=qn('w:sectPr'):body.insert(len(body)-1,deepcopy(el))
        for item in z.infolist():
            value=z.read(item)
            if item.filename=='word/document.xml':value=E.tostring(r,encoding='UTF-8',xml_declaration=True,standalone=True)
            if typ=='main' and item.filename=='word/media/image3.jpg':value=(dst/'figure_3.jpg').read_bytes()
            out.writestr(item,value)
    with ZipFile(source) as a,ZipFile(dest) as c:
        old,new=[E.fromstring(z.read('word/document.xml')) for z in [a,c]]
        for tag in ['instrText','fldChar','ins','del','fldData']:
            assert [(x.text,x.attrib) for x in old.iter(qn('w:'+tag))]==[(x.text,x.attrib) for x in new.iter(qn('w:'+tag))]
        print(dest.name, len(list(new.iter(qn('w:instrText')))),len(list(new.iter(qn('w:ins')))))
package('main')
doc=Document()
title('Supplementary Table S1. Fixed tasks across nine workflows',True)
para('On 21 December 2026 we reran the nine workflows or retried access where blocked. MTV was a development build revised after the first test. We also sought better public routes for the other tools. Each row and task pair identifies an evidence record, for example R2T3.',10.5)
matrix_table(False)
sub('Reading the matrix')
para('T1 counts complete tracks. All 57 leaves must match within each track. T2 counts fresh sessions restoring the baseline and all three marks. T3 lists retained marks after a data update, a circular layout and a portrait canvas, in that order. T4 counts four checks on the same exported tree. Both 3/4 results failed the target-length check.',10.5)
para('P denotes a verified subtask with an incomplete baseline. NE indicates that the available output could not establish the endpoint. B indicates that access prevented testing. No unavailable result was scored as zero. No product-wide absence was inferred. These technical repeats do not estimate user effort or success rates.',10.5)
sub('Scope and audit trail')
para('* R2 combines ggtree 4.0.1, ggtreeExtra 1.20.1, ggplot2 4.0.1, ggforce 0.6.0 for the curve and ape 5.8-1 for tree editing. † R4 and R8 use text columns for T1. The main table reports workflows with named dependencies. Custom C# modules and externally pre-edited inputs are separate controls. See Table S4 for alternatives and the evidence index for the 36 test records.',10.5)
title('Supplementary Table S2. Annotation and replay checks',True)
para('T1 used 171 categorical and 456 expression values. We matched colours to each scale (iTOL tolerance of three 8-bit levels per channel) or read aligned text values by leaf and column. MTV, ggtree, iTOL and ETE also displayed two clade highlights, two MRCA labels and legends. These decorations were assessed separately from the track count.',10.5)
table(['ID','Observed output and limitations'],[
('R1','The editor received a text object and simulated arrow and Bézier gestures. Generated R commands reproduced the original 1,600 × 1,400 raster in all three sessions.'),
('R2','The RDS object combined a centred plot tag, a segment with an arrowhead and a ggforce curve. Three fresh processes reproduced the reference raster exactly.'),
('R3–R4','FigTree reproduced the colour and label view three times. TreeViewer matched 627 values using native Labels and separately restored a text element three times.'),
('R5','The iTOL SVG matched all 627 cells. The update changed three. A guest export contained review text and two paths. We did not verify a saved three-mark project.'),
('R6–R8','Heat-tree reproduced tip colours. Evolview guest access showed abnormal recovery messages. tvBOT recovered all 627 text values from JSON in three fresh contexts.'),
('R9','Three ETE 4 script runs reproduced the annotated SVG exactly, without free marks. TreeProfiler separately annotated 113 nodes including all 57 leaves.')],[1.8,14.5],9.5)
sub('Position error in logical pixels')
table(['Workflow','Change','Text','Arrow','Curve','Retained'],[
('MTV','Circular','<0.01','<0.01','<0.01','3/3'),('MTV','Portrait','<0.01','<0.01','<0.01','3/3'),
('MTV fixed','Circular','<0.01','566.40','517.71','1/3'),('MTV fixed','Portrait','<0.01','78.08','4.85','1/3'),
('ggtree stack','Circular','0','<0.01','<0.01','3/3'),('ggtree stack','Portrait','0','<0.01','<0.01','3/3')],[3.5,3,2.25,2.25,2.25,3.05],9.5,[2,3,4,5])
para('MTV fixed denotes the prior build with canvas coordinates alone. All three marks survived the data update. The new MTV SVGs had a maximum error below 0.0001 px. The changed cells were Liver for CYP1A1 and CYP2E1 and Brain for CYP46A1. The remaining 453 cells were unchanged. The one-pixel criterion used relative canvas text, an arrow at CYP46A1 and the curve at the Clan 2 MRCA. For R2 we checked the first tag glyph and the two endpoints in SVG, including the circular view.',10)
title('Supplementary Table S3. Tree editing and extensions',True)
para('The reference excluded Ciconiiformes from 23 tips. An independent Biopython parser checked the rooted descendant sets and non-target branch lengths, the Tinamiformes length, Newick readability and a one-to-one join to group labels. Consecutive edges with identical descendant sets were summed to handle unary nodes. All routes used the same numerical tolerance of 10⁻⁸. The prior drag met the original one-pixel criterion (0.017722 units) but failed this numerical criterion.',10.5)
table(['Route','Tips','Length','Absolute error','Joined','Passed'],[
('MTV numeric','22','20.8','0','22','4/4'),('MTV drag control','22','20.807595','0.007595','22','3/4'),('FigTree selection','22','21.8','1.0','22','3/4'),('TreeViewer CLI','22','20.8','0','22','4/4'),('iTOL PRUNE','22','21.8','1.0','22','3/4'),('ETE 4 prune','22','20.8','0','22','4/4'),('ape with ggtree¹','22','20.8','0','22','4/4')],[4.4,1.35,2.75,3.45,2.15,2.15],9.5,[1,2,3,4,5])
para('The MTV driver supplied 20.8 to the creative menu action in three trials. A separate Swing test exercised the real dialog. FigTree exported selected taxa after the Length annotation. The full tree still had 23 tips. iTOL exported a pruned tree with an unchanged terminal length. Neither observation establishes a general editing limit. Heat-tree and tvBOT rendered 23 tips but provided no qualifying edited Newick in these tests. Both also displayed all 22 expected names from an externally edited control. Heat-tree correctly mapped the two groups to distinct colours. The Evolview guest workspace blocked all four tasks.',10.5)
sub('Workflows with additional code')
para('¹ ape 5.8-1 pruned and wrote the tree for R2T4. ggtree rendered the result. We could not establish the same operation with ggtree alone. The branch-length criterion applied equally to GUI edits and script assignments.',10.5)
sub('Restoring a missing tip')
para('A separate 22-tip input kept Tinamiformes at 21.8. A simulated MTV edit restored the 23-tip topology and all 23 joins with a maximum length error of 0.006329. A calibrated TreeViewer script recovered the same topology and joins exactly. Neither procedure measured unaided visual tracing. No comparable restoration was verified for the other routes.',10.5)
title('Supplementary Table S4. Alternative routes and partial tests',True)
para('These analyses followed the initial comparison. The same targets and one-pixel threshold applied throughout. The matrix describes the tested workflows. It cannot establish an intrinsic ranking of the tools.',10.5)
table(['R implementation','T2','T3','T4'],[
('ggplot2 annotate','3/3','3·1·2','NE'),
('Plot tag at 12% of width','0/3¹','3·1·3','NE'),
('Plot tag at 50% of width','3/3','3·2·3','NE'),
('Centred tag, ggforce and ape','3/3','3·3·3','4/4')],[8.6,2.2,3.1,2.4],10,[1,2,3])
para('¹ All three off-centre tag replays differed from the reference in 311 of 2,240,000 pixels. This is a strict raster result. The circular ggplot2 curve gave a warning and missed its target by 41.35 pixels with the centred tag. The ggforce curve used four control points and missed by less than 0.01 pixel. Without ape, the standalone T4 endpoint remains unresolved.',10)
sub('What the partial tests established')
table(['Workflow','Verified result and remaining gap'],[
('FigTree and Heat-tree','Each reproduced 627 values across 11 single-field views by vertical leaf order. Concurrent tracks were unverified. Heat-tree used LF line endings after a final-column mismatch with CRLF.'),
('TreeViewer','Native Labels mapped all 627 text cells. A separate C# module produced colour tracks and restored the marked SVG in three trials after ID normalization.'),
('iTOL','Three new guest contexts lacked the unsaved Review layer. Account-based saving and calibrated endpoint retention remain untested.'),
('tvBOT','Three JSON restores, the three-cell update and a portrait rendering preserved the expected values. Free marks remained unverified.'),
('ETE and Heat-tree','Three ETE SVGs matched byte for byte. Heat-tree reproduced all 57 tip names and colours three times. These checks did not include the free marks.')],[4,12.3],9.5)
para('The evidence archive contains route-sensitivity.tsv, single-fields.tsv, limited-replays.tsv and the underlying outputs. Technical repetition does not estimate usability or between-user variation.',10)
package('supplement')

