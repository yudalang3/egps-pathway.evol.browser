"""Build the English MTV supplement from the embedded figures in the Markdown gallery."""
import re
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from lxml import etree
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "manuscripts"
GALLERY = ROOT / "workthrough/p_innovation_points/appendix_figures_zh.md"
OUTPUT = ROOT / "MTV_manuscript_supplement_20261214.docx"
PAPER = Document(ROOT / "MTV_manuscript_public_sources_checked_20261211.docx").paragraphs[0].text
IMAGES = [GALLERY.parent / p for p in re.findall(r"!\[.*?\]\(([^)]+)\)", GALLERY.read_text(encoding="utf-8"))]
assert len(IMAGES) == 57

# Page heading, short reading guide, and one caption per original image, in gallery order.
PAGES = [
    ("Supplementary figures", "",
     [("The MTV-GUI workspace", "The left panel shows the controls for the rectangular phylogram and the Creative mode switch. The five great apes appear on the right. The time scale in millions of years (MYA) is illustrative.")]),
    ("Tree operations and layout controls", "The five buttons at the top of Tree layout select rectangular, circular, spiral, slanted and unrooted views, from left to right.",
     [("Tree operations", "The panel groups selection and ordering tools, graphical settings and controls for displaying tree information."),
      ("Rectangular layout", "Options include tip alignment, two cladograms, an internal axis and a half circle. The slider adjusts branch curvature."),
      ("Circular layout", "The panel sets the inner radius, starting angle and angular extent. The selected phylogram spans 360°.")]),
    ("Spiral, slanted and unrooted trees", "The scale controls stay in place when the user changes layouts. The lower part of the panel shows the settings for the selected layout.",
     [("Spiral controls", "Alpha and Beta each support a phylogram and a cladogram. The selected Alpha phylogram spans two turns (720°)."),
      ("Slanted tree controls", "The user can adjust tree width and the left margin, then rotate the tree in 90° increments."),
      ("Unrooted tree controls", "Equal-angle, Equal-daylight and N-body algorithms each support a phylogram and a cladogram.")]),
    ("Three turns of a 256-tip spiral", "The four synthetic clades share a balanced branching pattern. The colours distinguish adjacent branches where successive turns run close together.",
     [("Alpha spiral phylogram", "The angular extent is 1,080°. Each coloured clade contains 64 tips. Dark grey branches connect the four clades. Tip labels are hidden so that the spacing between adjacent turns remains visible. Branch lengths are illustrative.")]),
    ("Four spiral layouts on one tree", "Columns compare Alpha (left) and Beta (right). Rows compare phylograms (top) and cladograms (bottom). All four views span 720°.",
     [("Spiral views of 23 bird orders", "The same colours identify corresponding clades across the four panels. The phylograms use the original branch lengths. The cladograms show branching order. The historical bird.orders tree comes from the R package ape (Sibley and Ahlquist, Phylogeny and Classification of Birds, Yale University Press, 1990, fig. 353). Its branch lengths measure DNA hybridization differences.")]),
    ("Tip labels on a circular tree", "",
     [("Circular phylogram of 64 synthetic samples", "Sample labels follow the circumference. The scale bar represents 0.2 units of illustrative branch length.")]),
    ("MTV-GUI   |   Rectangular phylograms", "S11–S38 use the 23 bird orders from S9. Multiplying terminal lengths by fixed factors of about 0.82–1.16 makes differences in tip position visible. The topology, tip order and internal branch lengths are unchanged.",
     [("Branch endpoints", "Each terminal branch ends at the distance specified by the demonstration tree. The four colours identify the same clades throughout the layout comparisons."),
      ("Aligned tips", "Dotted guides connect the ends of shorter branches to a common label column. The solid segments retain their original lengths in the demonstration tree.")]),
    ("MTV-GUI   |   Rectangular cladograms", "The same topology can be drawn with tips on one line or with equal lengths assigned to the branches.",
     [("Aligned cladogram", "Terminal segments extend to a common vertical line, so the labels form a single column."),
      ("Equal branch lengths", "Successive branching levels occupy equal horizontal intervals. Tips at different depths end in different columns.")]),
    ("MTV-GUI   |   Internal axis and slanted branches", "Follow the coloured groups from the uppermost bird order to the bottom of each tree.",
     [("Internal axis", "The Inner Y Axis option places internal nodes along a common axis and separates the terminal branches by tip order."),
      ("Slanted cladogram", "Oblique segments connect the internal nodes to the tips. All tip labels share a vertical baseline.")]),
    ("MTV-GUI   |   Circular phylograms", "Radial distance encodes branch length. The two drawings differ in how they connect the branch ends to the labels.",
     [("Circular phylogram", "The tips end at different radii according to their distance from the root."),
      ("Aligned circular phylogram", "Radial guides extend shorter branches to the common circle of labels.")]),
    ("MTV-GUI   |   Circular cladograms", "Both drawings show the same nesting of clades. The placement of the outer branches changes with the spacing rule.",
     [("Aligned cladogram", "All terminal branches reach the same outer circle, regardless of the number of nodes along each path."),
      ("Equal branch lengths", "Successive branching levels occupy equal radial intervals. Tips at different depths end on different circles.")]),
    ("MTV-GUI   |   Inward and arch layouts", "The inward layout reserves space for labels at the centre. The arch places the labels around the outer edge.",
     [("Inward circular cladogram", "The tips face the centre. An inner radius of 63% of the outer radius leaves space for all 23 names."),
      ("Arch layout", "The Rectangular half circle option joins a semicircular crown to two straight sides.")]),
    ("MTV-GUI   |   Equal-angle layout", "In each unrooted comparison, the phylogram uses branch lengths from the demonstration tree and the cladogram shows topology.",
     [("Equal-angle phylogram", "The angular arrangement separates neighbouring groups while the terminal segments retain their different lengths."),
      ("Equal-angle cladogram", "The same branching order is shown with the branch length information removed.")]),
    ("MTV-GUI   |   Equal-daylight layout", "The Equal-daylight algorithm redistributes angular space between neighbouring subtrees.",
     [("Equal-daylight phylogram", "The relative lengths of the branches are visible within each of the four coloured groups."),
      ("Equal-daylight cladogram", "The topology determines the branching pattern. Open sectors separate adjacent groups of tips.")]),
    ("MTV-GUI   |   N-body layout", "The N-body algorithm arranges the unrooted tree in the plane. The colours identify the same bird orders as in the preceding two comparisons.",
     [("N-body phylogram", "Branch lengths come from the 23-tip demonstration tree."),
      ("N-body cladogram", "The same topology is shown without encoding the input branch lengths.")]),
    ("MTV-yytree   |   Rectangular annotation tracks", "In S29–S38 the inner strip identifies clades. The outer blue-grey strip encodes terminal branch length on a common scale.",
     [("Rectangular layout (rect)", "The strips follow the tip order of the 23 bird orders. Each pair of cells corresponds to one tip."),
      ("Aligned layout (rect_align)", "Dashed guides join branch endpoints to the aligned labels. Both annotation strips retain the same row order.")]),
    ("MTV-yytree   |   Circular annotation tracks", "Each radial sector connects one bird order to its clade colour and terminal branch length.",
     [("Circular layout (circ)", "The clade strip and the quantitative strip form two concentric rings outside the tip labels."),
      ("Aligned layout (circ_align)", "Dashed extensions span the gaps between shorter branches and the common radius of the tips.")]),
    ("MTV-yytree   |   Annotation tracks along an arch", "Both tracks continue along the straight sides and around the curved crown of the tree.",
     [("Arch layout (arch)", "The tips retain the different endpoint positions of the demonstration tree."),
      ("Aligned layout (arch_align)", "Dashed extensions carry the tips to a common outline along both the straight and curved segments.")]),
    ("MTV-yytree   |   Rightward and downward slants", "The slant layout rotates the tree, labels and annotation strips together. The colour scale stays in the upper right corner.",
     [("Rightward slant", "The default orientation places both annotation strips to the right of the labels."),
      ("Downward slant", "The two strips run horizontally beneath the labels. Their positions still correspond to the same tips.")]),
    ("MTV-yytree   |   Leftward and upward slants", "These two orientations complete the four directions of the slant layout.",
     [("Leftward slant", "The branches point left. The quantitative strip runs along the left edge of the annotation block."),
      ("Upward slant", "The branches point up. Both strips extend horizontally above the labels.")]),
    ("Human cytochrome P450 proteins in an arch", "The BioNJ tree contains 57 human cytochrome P450 proteins and is rooted at CYP51A1. The three categorical tracks give clan, subcellular location and substrate class, from the tips outwards.",
     [("Eleven tracks on the aligned CYP57 arch", "Dots 1–5 mark the most recent common ancestors of Clan 2 (21 tips), Clan 3 (5), Clan 4 (12), the mitochondrial clan (7) and Clan 7 (5), respectively. The eight outer tracks show GTEx v10 expression for liver, small intestine (terminal ileum), kidney cortex, adrenal gland, lung, brain cortex, heart left ventricle and testis. All 456 values use a common log₂(median TPM + 1) scale from 0 to 12.2845. Darker blue indicates higher expression. TPM denotes transcripts per million.")]),
    ("Tip alignment at the shoulder of the arch", "The two details show the same genes where the right side of the CYP57 tree meets the curved crown.",
     [("Original endpoints (arch)", "The distances between the solid branch ends and the label positions vary along the bend."),
      ("Aligned endpoints (arch_align)", "Dashed guides connect each branch end to its label without changing the order of the annotation tracks.")]),
    ("Human cytochrome P450 proteins in rows", "The rectangular view arranges the same 57 proteins and eleven annotation tracks as the arch in S39. Each row links a protein to its classification and tissue expression profile.",
     [("Aligned rectangular CYP57 tree", "The shaded regions identify five clades by name. Read from each gene label across the three categorical strips to the eight expression columns. The tissue order and the log₂(median TPM + 1) scale follow S39. Here and in S43, the colour scale runs from blue at low expression through white to red at high expression.")]),
    ("Human cytochrome P450 proteins in rings", "Each sector corresponds to one of the 57 proteins. The same eleven tracks as in S39 and S42 now form concentric rings.",
     [("Aligned circular CYP57 tree", "The five shaded clades appear as sectors. Read from each gene label outwards through the clan, location and substrate rings, followed by the eight tissue expression rings. Red marks the highest expression values, as in S42.")]),
    ("Editing a tree in Creative mode", "",
     [("Operations on a selected node", "The blue switch enables Creative mode. The menu at the selected internal node offers commands to add a child or sibling, rename a node, change branch order or delete a clade. The great ape tree is the teaching example from S1.")]),
    ("Tracing the length of one branch", "A four-tip test tree appears in dark lines over a pale reference. The top and bottom panels show the same tree before and after a horizontal drag.",
     [("Adjustment of a terminal branch", "A simulated drag through the Swing mouse listener changed the first branch length from 1.10 to 2.7979, against a target of 2.80. The endpoint finished 0.36 canvas pixels from the reference. Exporting the tree in Newick format preserved the topology and the other five branch lengths.")]),
    ("Restoring a tip and transferring the tree to R", "The test removed Ciconiiformes, restored it as the sister of Gruiformes in MTV-GUI and passed the exported Newick tree to MTV-yytree.",
     [("Reference tree", "The 23-order tree retains the original branch lengths from bird.orders. The second and third tips from the bottom form the sister pair used to check the reconstruction."),
      ("Annotations after export", "All 23 names matched. The Group strip alternates between example groups A and B. The Index strip gives each tip’s original position. The largest branch length error was 0.006329, within the tolerance of 0.017722.")]),
    ("Matching three annotation tracks to tip names", "The next four figures follow one edit from the original plot to its reproduction in a new R session. Passeriformes occupies the bottom row throughout.",
     [("Annotated bird-order tree before editing", "The aligned rectangular view uses the demonstration tree from S11. The tracks give clade membership, terminal branch length and distance from the root to each tip. The two numerical tracks share one blue-grey colour scale. MTV-yytree matches all three tracks to the tree by tip name.")]),
    ("Positioning an arrow in the preview", "The annotation points to the aligned position of Passeriformes, immediately before its label in the bottom row.",
     [("Snapping an arrow to a tip", "The editor displays the text “Selected tip” and a free arrow. Snap To Point moves the arrow endpoint to the alignment guide. The red circle marks the target and the blue handles show the selected object. The preview was captured offscreen after the editor processed a drag event.")]),
    ("Copying the graphical edits as R code", "",
     [("R calls generated by the editor", "The object list on the left corresponds to the free_text and free_arrow calls on the right. Copy code transferred both calls, including their percentage coordinates, to an in-process clipboard for replay.")]),
    ("Reproducing the edited plot in R", "A fresh R session rebuilt the three-track plot from S48 and applied the two calls copied from the editor in S50.",
     [("Replayed text and arrow", "The arrow points to Passeriformes and the three annotation tracks remain aligned with the original rows. A pixel comparison of this rendering and the edited export found no differences across all 1,291,500 pixels (1,230 × 1,050). The comparison used the exported images without the selection handles.")]),
    ("Nine types of graphical annotation on a seven-gene subtree", "",
     [("Expression in the mitochondrial CYP clan", "The 7 × 8 heatmap follows the tip order and uses the scale in S39. The teal curve and ellipse mark two kidney values that round to 3.79. The orange ribbon, triangle, box and arrow highlight adrenal expression in three CYP11 genes. Text and lines identify the rows and columns.")]),
    ("Inspecting adrenal expression in CYP11B1", "The red crosshair identifies the selected tip. The heatmap shows log₂(median TPM + 1), whereas the information card lists median TPM.",
     [("CYP11B1 in the mitochondrial clan", "The card identifies CYP11B1 as UniProt P15538. The fourth expression column corresponds to the adrenal gland. Its median of 4,988.0500 TPM gives the transformed value 12.28 in S52. In S53 and S54, a mouse movement triggered the native preview tooltip during offscreen capture. The card is shown beside the viewport to keep the heatmap visible.")]),
    ("Inspecting brain expression in CYP46A1", "The interact(df) function matches the selected tip to the name column of the annotation table. Moving to another row updates the information card.",
     [("CYP46A1 in the brain cortex", "The crosshair now marks CYP46A1 (UniProt Q9Y6A2). The sixth expression column corresponds to the brain cortex. Its median of 32.0631 TPM is the highest of the eight tissues shown for this gene. The status bar records the pointer position in relative units, percentages and logical pixels.")]),
    ("Saving and reloading tree display settings", "Both views use the same 11-tip primate teaching tree. MTV-GUI reads the internal numbers in Newick format 0 as bootstrap support values.",
     [("Default display", "The default settings draw the tree in black. The title below the plot is the software default. The branch lengths are illustrative."),
      ("Restored display", "After the saved settings are loaded, teal branches, node markers and bootstrap values appear. Dashed lines extend the branch ends to a common column.")]),
    ("Editing the saved settings in MTV-GUI", "",
     [("Advanced parameters in JSON with comments (JSONC)", "The left pane lists the defaults and parameter names. The right pane contains the changes used in S56. Applying the settings directly and reloading them from a file produced identical images across all 1,343,680 pixels (1,360 × 988).")]),
]

CONTENTS = {
    1: ("S1–S7", "MTV-GUI workspace and controls"),
    8: ("S8–S28", "The 22 MTV-GUI layouts and two synthetic examples"),
    29: ("S29–S38", "Seven MTV-yytree layouts and four slant directions"),
    39: ("S39–S43", "Eleven annotation tracks on the human CYP57 tree"),
    44: ("S44–S47", "Creative mode, branch tracing and Newick export"),
    48: ("S48–S51", "Graphical editing and replay in R"),
    52: ("S52–S54", "Graphical annotations and gene expression on hover"),
    55: ("S55–S57", "Saving and restoring MTV-GUI settings"),
}


def element(tag, **attrs):
    node = OxmlElement("w:" + tag)
    for key, val in attrs.items():
        node.set(qn("w:" + key), str(val))
    return node


def field(p, command, value, bold=False):
    p.add_run()._r.append(element("fldChar", fldCharType="begin"))
    instr = element("instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {command} "
    p.add_run()._r.append(instr)
    p.add_run()._r.append(element("fldChar", fldCharType="separate"))
    p.add_run(str(value)).bold = bold
    p.add_run()._r.append(element("fldChar", fldCharType="end"))


def configure(doc):
    doc.core_properties.title = "Supplementary figures — Modern Tree View"
    doc.core_properties.subject = PAPER
    doc.core_properties.author = ""
    doc.core_properties.comments = ""
    doc.settings.element.append(element("doNotAutoCompressPictures"))
    for name, size in [("Normal", 12), ("Title", 20), ("Heading 1", 16), ("Caption", 11), ("Footer", 10)]:
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        fonts = style.element.rPr.rFonts
        for key in list(fonts.attrib):
            if key.lower().endswith("theme"):
                del fonts.attrib[key]
        fonts.set(qn("w:eastAsia"), "SimSun")
        style.font.size = Pt(size)
        style.font.bold = name in ("Title", "Heading 1")
        style.font.italic = False
        style.font.color.rgb = RGBColor.from_string("141E2A" if name != "Footer" else "495767")
        fmt = style.paragraph_format
        fmt.space_before, fmt.space_after = Pt(0), Pt(6)
        fmt.line_spacing = 1.5
        fmt.alignment = Align.LEFT if style.font.bold else Align.JUSTIFY
        fmt.keep_together = True
        for node in style.element.xpath("./w:pPr/w:pBdr | ./w:rPr/w:spacing"):
            node.getparent().remove(node)
    foot = doc.sections[0].footer.paragraphs[0]
    foot.alignment = Align.CENTER
    foot.paragraph_format.space_after = Pt(0)
    foot.add_run("Modern Tree View     ·     ")
    field(foot, "PAGE", 1)


def start_page(doc, number, heading, guide, landscape):
    section = doc.sections[-1]
    new_section = (section.orientation == WD_ORIENT.LANDSCAPE) != landscape
    if new_section:
        section = doc.add_section(WD_SECTION.NEW_PAGE)
        spacer = doc.paragraphs[-1].paragraph_format
        spacer.space_after, spacer.line_spacing = Pt(0), Pt(1)
    section.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    section.page_width, section.page_height = (Mm(297), Mm(210)) if landscape else (Mm(210), Mm(297))
    section.left_margin = section.right_margin = Mm(16)
    section.top_margin, section.bottom_margin = Mm(13), Mm(15)
    section.footer_distance = Mm(6)
    h = doc.add_paragraph(style="Title" if number == 1 else "Heading 1")
    h.paragraph_format.page_break_before = number > 1 and not new_section
    if number in CONTENTS:
        h._p.append(element("bookmarkStart", id=number, name=f"FiguresS{number}"))
    h.add_run(heading)
    if number in CONTENTS:
        h._p.append(element("bookmarkEnd", id=number))
    if number == 1:
        p = doc.add_paragraph()
        p.alignment = Align.LEFT
        p.add_run(PAPER).italic = True
        doc.add_paragraph("Modern Tree View (MTV) combines a desktop tree editor (MTV-GUI) with scripted annotation in the R package yytree (MTV-yytree).").paragraph_format.space_after = Pt(12)
        for target, (span, text) in CONTENTS.items():
            p = doc.add_paragraph()
            p.alignment = Align.LEFT
            p.paragraph_format.tab_stops.add_tab_stop(Pt(73))
            p.paragraph_format.space_after = Pt(1 if target != 55 else 15)
            link = element("hyperlink", anchor=f"FiguresS{target}")
            r = p.add_run(span)
            r.bold = True
            r.font.color.rgb = RGBColor.from_string("15556A")
            link.append(r._r)
            p._p.append(link)
            p.add_run("\t" + text)
    elif guide:
        doc.add_paragraph(guide).paragraph_format.space_after = Pt(10)
    return (section.page_width - section.left_margin - section.right_margin) / Pt(1)


def figure(pic, caption, number, title, detail, width, height):
    source = IMAGES[number - 1]
    with Image.open(source) as img:
        width = min(width, height * img.width / img.height)
    pic.alignment = Align.CENTER
    pic.paragraph_format.keep_with_next = True
    pic.paragraph_format.line_spacing = 1.0
    pic.paragraph_format.space_after = Pt(7)
    run = pic.add_run()
    run.font.size = Pt(1)
    shape = run.add_picture(str(source), width=Pt(width))
    shape._inline.docPr.set("descr", title + ". " + detail)
    shape._inline.docPr.set("name", f"Supp. Fig. S{number}")
    caption.style = "Caption"
    caption.paragraph_format.space_after = Pt(0)
    caption.add_run("Supp. Fig. S").bold = True
    field(caption, r"SEQ SuppFig \* ARABIC", number, True)
    caption.add_run(". " + title + ".").bold = True
    caption.add_run(" " + detail)


def build():
    doc = Document()
    configure(doc)
    number = 1
    for heading, guide, entries in PAGES:
        cols = len(entries)
        wide = cols > 1 or number in (10, 44, 50, 52, 53, 54, 57)
        width = start_page(doc, number, heading, guide, wide)
        if cols == 1:
            limit = {1: 298, 10: 411, 44: 392, 52: 378, 53: 305, 54: 305}.get(number, 389 if wide else 523)
            figure(doc.add_paragraph(), doc.add_paragraph(), number, *entries[0], width, limit)
        else:
            table = doc.add_table(rows=2, cols=cols)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.autofit = False
            for i, (title, detail) in enumerate(entries):
                cell = table.cell(0, i)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                figure(cell.paragraphs[0], table.cell(1, i).paragraphs[0], number + i, title,
                       detail, width / cols - 15, 333 if cols == 3 else 351)
        number += cols
    assert number == 58
    doc.save(OUTPUT)
    with ZipFile(OUTPUT) as package:
        xml = etree.fromstring(package.read("word/document.xml"))
        ns = dict(xml.nsmap, a="http://schemas.openxmlformats.org/drawingml/2006/main")
        captions = xml.xpath('//w:p[w:pPr/w:pStyle[@w:val="Caption"]]', namespaces=ns)
        assert len(captions) == 57
        for i, p in enumerate(captions, 1):
            assert "".join(p.xpath('.//w:t/text()', namespaces=ns)).startswith(f"Supp. Fig. S{i}. ")
            assert len(p.xpath('.//w:instrText[contains(., "SEQ SuppFig")]', namespaces=ns)) == 1
        drawings = xml.xpath("//wp:inline//a:blip/@r:embed", namespaces=ns)
        assert len(drawings) == len(IMAGES)
        for rid, source in zip(drawings, IMAGES):
            assert doc.part.related_parts[rid].blob == source.read_bytes(), source
    print(f"{OUTPUT.name}: {number-1} original images and captions verified, {len(PAGES)} planned pages.")


if __name__ == "__main__":
    build()
