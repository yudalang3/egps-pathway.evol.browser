"""Build the MBE submission copies without changing either source Word file."""
import csv
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Mm, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MS = ROOT / "manuscripts"
OUT = MS / "whole_manuscripts_20261214"
LOG = ROOT / "logs/mtv_mbe_20261214"
TMP = ROOT / "temp/mtv_mbe_20261214"
for folder in (OUT, LOG, TMP):
    folder.mkdir(exist_ok=True, parents=True)
BASE = MS / "MTV_manuscript_public_sources_checked_20261211.docx"
SUPP = MS / "MTV_manuscript_supplement_20261214.docx"
OLD = Document(BASE).paragraphs
MAIN = "MTV_manuscript_MBE_20261214"
LETTER = "MTV_cover_letter_MBE_20261214"
DATA = "MTV_source_data_20261214.zip"
TITLE = "Replaying interactive edits to phylogenetic figures in R with Modern Tree View"
REPO = "https://github.com/yudalang3/egps-pathway.evol.browser"
GEO = ROOT / "logs/layout_geometry/20261210-170145-275"
NAV = ROOT / "logs/c5_view_edit/20261210-215731-052"
PERF = ROOT / "logs/c6_performance/20261210-220850-500"
TASK = ROOT / "logs/tool_tasks/20261210-194151"
FOLLOW = ROOT / "logs/tool_tasks/20261210-212634-followup"
DESK = ROOT / "logs/tool_tasks/20261211-desktop-followup"
F1 = ROOT / "logs/figure_1/20261211"
F3 = ROOT / "logs/figure_3/20261211"
AI = ("We used OpenAI Codex to help write scripts for figure preparation and checks, draft and edit text, "
      "and assemble the manuscript and supplementary figures. The authors are responsible for the analyses and interpretation.")

ABSTRACT = """An arrow placed by hand on a phylogeny can identify a gene of interest, but the R script that generated the tree may contain no record of that choice. We developed Modern Tree View to translate graphical edits into R calls that researchers can incorporate into the script. We tested whether those calls reproduce the edited figure and whether the annotations still identify their targets after revision. All 18 test cases on each of Windows and Windows Subsystem for Linux 2 reproduced the edited images within their respective environments. On a tree of 57 human cytochrome P450 proteins, a new R session reproduced all 1,660,000 pixels of a figure containing 11 annotation tracks, text, an arrow and a curve. Changing three expression values preserved all three graphical placements. Switching to a circular layout or resizing the canvas displaced both node-directed endpoints. A comparison script that recalculated endpoints from node identities retained both. We also evaluated an arch layout that combines straight sides with a semicircular crown. Across 63 combinations of layout, tree and canvas shape, the space needed to avoid overlap and clipping depended on the input. For a 193-tip tree, the arch required less area than a full circle on tall canvases, with the order reversed on square canvases. These tests distinguish edits that can be replayed at fixed geometry from those that require renewed placement when the tree moves."""

BODY = """
# Introduction

A phylogenetic figure often carries two kinds of information. A colour strip may associate every protein in a family with its subcellular location, whereas a single arrow directs the reader to the paralogue discussed in the text. The first association can be recovered by matching identifiers. Recovering the second requires knowing where the author placed the arrow and what the arrow was intended to identify.

Existing tools preserve different parts of this information. The R packages ggtree and ggtreeExtra map observations to trees and arrange data in adjacent panels or concentric tracks (Yu et al. 2018, Xu et al. 2021). A serialized ggtree object can retain the tree, data and drawing instructions together (Xu et al. 2022). The web applications tvBOT and iTOL support saved drawing states and dataset templates, respectively (Xie et al. 2023, Letunic and Bork 2024). TreeViewer combines graphical tree manipulation with modular, scriptable operations (Bianchini and Sánchez-Baracaldo 2024).

We focus on a point in this process at which a researcher has already written an R script and then refines a figure by eye. Can the researcher recover those adjustments as editable R expressions? If a new script run places an arrow at exactly the recorded coordinates, will that arrow still identify the same tip after a change of layout?

Modern Tree View (MTV) extends the eGPS desktop environment from tree construction and interpretation to this figure revision task (Yu et al. 2025, Yu et al. 2026). It connects a tree editor, MTV-GUI, to the R package yytree (MTV-yytree) through a Newick tree. The yytree preview translates changes to graphical annotations into R calls (Fig. 1a). We evaluated this workflow alongside an arch layout designed to accommodate annotation tracks on straight and curved parts of the same tree. We used a human gene family to test which parts of a figure survived replay and which required attention after revision.

# Results

## An R script recovers graphical edits on a fixed canvas

When we moved an object in the preview and copied the resulting R calls into the plotting script, the script recovered its position, style and drawing order. All 18 test cases on each of Windows and Windows Subsystem for Linux 2 (WSL2) passed the execution and layer checks. In every case the regenerated image matched the edited PNG within the same environment.

To test whether the result depended on the view used for editing, we placed an arrow at nine combinations of zoom and pan. Snapping placed both endpoints at the intended nodes in all nine views. The largest error across 18 endpoints was 5.68 × 10⁻¹⁴ logical pixels. With snapping off, the moved endpoint fell 4.16–6.70 pixels from its target (Fig. 1d). The logical canvas remained fixed throughout.

## Layout choices for the same tree

The desktop interface places the tree beside its editing controls (Supp. Fig. S1). A common panel controls branch order and appearance (Supp. Fig. S2). Switching among five layout families preserves the scale controls while exposing parameters specific to each geometry (Supp. Figs. S3–S7). For example, a 256-tip tree occupies three turns of an Alpha spiral (Supp. Fig. S8). Four combinations of spiral type and branch-length treatment display the same 23 bird orders (Supp. Fig. S9). A separate 64-tip example retains the labels around a circle (Supp. Fig. S10).

To isolate the effect of tip alignment, we varied terminal lengths in a demonstration copy of the bird tree. Rectangular views show the difference between extending a guide from a branch and changing the length assigned to the branch itself (Supp. Figs. S11–S16). The corresponding circular views place labels at varying or common radii, with inward and arch views providing two other label positions (Supp. Figs. S17–S22). Pairing phylograms and cladograms under three unrooted algorithms accounts for the remaining six of the 22 desktop layouts (Supp. Figs. S23–S28).

In yytree, clade membership and terminal length follow the same bird orders across rectangular, circular and arch views, each with and without alignment (Supp. Figs. S29–S34). The seventh layout, slant, rotates the labels and both tracks with the branches in four directions (Supp. Figs. S35–S38). The layout gallery illustrates the available controls. We evaluated geometry separately with the original branch lengths and a common set of display settings.

## Canvas shape changes the relative space required by an arch and a circle

The arch places horizontal labels along two straight sides and radial labels around a semicircle. At a fixed area of 1.44 million px², 23 of 63 scenes contained intersecting label boxes. None contained a clipped object above the area threshold (Fig. 2a,b). Every label was involved in an overlap in all 21 scenes for the 193-tip tree. The number of overlapping pairs still distinguished these scenes. On a square canvas, we counted 192 pairs in the arch, 193 in the full circle and 383 in both the rectangle and the open fan. Only two 57-tip scenes showed overlap, both open fans. All 23-tip scenes were free of measured conflicts.

We therefore varied canvas area until each drawing first met both criteria of zero measured overlap and zero clipping (Fig. 2c). For the 193-tip tree, the full circle qualified at 1.56 million px² on a square canvas, compared with 1.94 million for the arch. On a tall canvas, the arch qualified at 2.07 million px² and the full circle at 2.82 million. For the 57-tip tree, the aligned arch and circle tied on a square canvas at 278,784 px². Both tall rectangular layouts qualified at 112,896 px² for the 23-tip tree. Across the fixed canvases, about 39–40% of arch labels deviated from horizontal by more than 1°, compared with 0% in rectangles and 96–98% in full circles (Fig. 2d).

## Eleven annotation tracks follow 57 human cytochrome P450 proteins

We mapped three categorical and eight expression tracks to a tree of 57 human cytochrome P450 proteins (CYP57). Each of the three aligned layouts displayed 171 categorical cells and 456 expression values (Fig. 3a–c). All six multigene clans matched the descendants of their respective most recent common ancestors (MRCAs). We highlighted five of these clades, including the seven mitochondrial genes shown in detail in Fig. 1b.

In the arch, the transition from straight to curved branches is particularly visible near CYP11B1 and TBXAS1 (Supp. Fig. S39). Dashed guides bridge the distance between the actual endpoints and the aligned labels at this transition (Supp. Figs. S40–S41). The same gene identifiers connect the rows of the rectangular view to sectors of the circular view (Supp. Figs. S42–S43). The supplementary views use different palettes for the same expression range.

## Tree edits and graphical edits leave different records

In Creative mode, the operator can change the tree at a selected node (Supp. Fig. S44). A prescribed horizontal drag on a four-tip test tree changed one terminal length from 1.10 to 2.7979 against a target of 2.80 (Fig. 1c, Supp. Fig. S45). The endpoint finished 0.36 canvas pixels from the reference. The exported Newick preserved the topology and the other five lengths. In a separate test, we restored the missing bird order Ciconiiformes as the sister of Gruiformes. All 23 tips matched their annotations after export, with a maximum branch-length error of 0.006329 (Supp. Figs. S46–S47).

An arrow on a figure requires a different record. On the three-track bird demonstration tree, we snapped an arrow to the aligned position of Passeriformes and added text (Supp. Figs. S48–S49). The editor emitted the calls free_text and free_arrow in drawing order. We copied both into the script. A fresh R session then reproduced all 1,291,500 pixels of the edited export (Supp. Figs. S50–S51).

The mitochondrial subtree illustrates all nine types of free graphical annotation, including a heatmap positioned by canvas coordinates (Supp. Fig. S52). In the full tree, hovering over CYP11B1 links an adrenal median of 4,988.05 transcripts per million (TPM) to the displayed log₂ value of 12.28 (Supp. Fig. S53). Moving to CYP46A1 identifies brain cortex as the highest of its eight tissue medians, at 32.0631 TPM (Supp. Fig. S54). These examples show how to check the value behind a coloured cell.

Desktop display settings can also be reused independently of the Newick tree and the R layers. Loading a saved configuration restored branch styling, support labels and tip alignment on a primate teaching tree (Supp. Figs. S55–S57). The reloaded image matched the image produced by applying the same settings directly at all 1,343,680 pixels.

## A change in geometry separates canvas positions from node identities

On the aligned rectangular CYP57 tree, the script reproduced a text label, an arrow to CYP46A1 and a Bézier curve to the Clan 2 MRCA. Every pixel of the 1,000 × 1,660 image matched the edited snapshot (Fig. 3d). The four-tip navigation test also produced 27 byte-identical PNG pairs across three coordinate systems, and all 63 export dimension checks passed (Fig. 4a).

We then compared specific ways of annotating, saving and revising a figure (Fig. 4b). Both yytree and a ggtree script using ggtreeExtra rendered the full multitrack target. Each reproduced its own PNG in three fresh R sessions. The yytree runs executed editor-generated calls. The ggtree runs reopened prewritten layers saved as an R object.

Changing three of the 456 expression cells left all three graphical objects within one pixel of their targets in both scripts. After either a switch to a circle or a change to a portrait canvas, only the text in yytree retained its intended canvas position. The ggtree script recalculated both endpoints from node identities, while its text shifted relative to the canvas (Table 1). Thus the same drawing can pass an exact replay test and still require editing when the geometry changes.

TreeViewer reproduced the multitrack target and three objects through custom modules saved in a NEXUS project. The reopened vector images matched after normalization of generated identifiers. A native text element passed a separate reopening test. FigTree restored a simpler project with two MRCA labels and a liver track. An anonymous iTOL export contained the intended annotation content at different display settings, and updating the heatmap changed the three specified cells. Reopening the anonymous link recovered the tree alone.

For a common edit to a 22-tip bird tree, both MTV-GUI and TreeViewer matched all remaining tips to downstream annotations in three repeats. The target length error was 0.007595 for a simulated drag and zero for a numeric command, respectively. FigTree exported the intended subtree, but assigning a length annotation left the structural length at 21.8. In the separate 23-tip restoration task, a TreeViewer script using calibrated measurements from the reference drawing recovered the original lengths exactly.

## Cached drawing separates immediate feedback from a full redraw

On the Windows test system, the median first response from a new Java process took 0.97–1.00 s across the three tree sizes. Subsequent probes took 1.58–1.81 ms. Median time to prepare the first cache rose from 143 ms for 100 tips to 913 ms for 5,000 tips (Fig. 4c). At 5,000 tips, the first frame after a zoom took a median of 4.43 ms and the updated cache took 316.81 ms, including the settling delay. The median hover response was 3.38 ms (Fig. 4d). All 300 hover frames and 300 stable paints reused the tree layer. Each of the 60 full zoom updates redrew it once. At 5,000 tips, the median sampled peak working set was 272.46 MiB across five runs (range 269.63–280.29 MiB, Fig. 4e).

# Discussion

An editor can record exactly where a researcher placed an arrow without recording which node the researcher had in mind. The distinction matters when a phylogeny is redrawn. In our tests, zooming and panning changed the view of a fixed canvas, and conversion back to canvas coordinates preserved the placement. Changing the layout moved the target itself. A script intended to follow a node across layouts should therefore resolve that node again, for example from a tip identifier or the descendants of a clade. A panel label intended to stay in a corner of the figure benefits from a canvas-relative position.

The practical contribution of MTV is the conversion of direct adjustments into explicit R layers that can be read, revised and run with the rest of the analysis. A serialized plot object also preserves drawing instructions (Xu et al. 2022), and interactive environments can retain a drawing state or a modular project (Xie et al. 2023, Bianchini and Sánchez-Baracaldo 2024). Our comparison isolates the consequences of the chosen representation. In particular, the contrasting errors in Table 1 concern the two scripts we tested. Either workflow could be changed to use other placement rules. The tests give no estimate of the time a researcher would spend making those changes.

The arch offers a second choice when the available page width constrains a tree. Its straight sides accommodate horizontal names, while the crown distributes other labels around a curve. On tall canvases this arrangement reduced the area needed by the 193-tip example relative to the full circle. The reversal on square canvases argues for testing the actual tree at the intended aspect ratio. Tree shape, branch lengths and label text differed among our three inputs. Consequently, tip count alone cannot explain the area thresholds. Timed clade identification and tip-to-track matching would be needed to establish whether the geometry also helps readers.

The CYP57 example illustrates a further distinction. An expression track matched by gene identifier can be redrawn with its tree. A free heatmap aligned by eye requires a separate check of row order and position. The family and tissue medians here serve as a test of data alignment. They do not establish ancestral expression patterns or a history of functional change. For figures that will undergo revision, a useful sequence is to join data by identifier, select the layout and canvas, and then add free annotations. A final check against the intended biological targets remains necessary whenever the tree moves.

# Materials and Methods

## Desktop editing and the R preview

MTV-GUI runs within eGPS2. Its two rectangular phylogram modes support Creative mode. Newick transfers the edited topology, tip names and branch lengths to yytree. Desktop display options are stored separately in JSON with comments (JSONC). For the reload test, we read the same 11-tip Newick file and compared the image obtained after loading the JSONC file with a direct application of its settings.

In R, yytree combines a tree, a logical canvas and ordered layers. It sends the drawing specification as JSON to a Java 25 process managed by processx. The preview converts viewport positions into logical canvas coordinates. With Snap To Point enabled, the search radius is 12 viewport pixels. The editor records the resulting geometry in logical pixels, fractions of canvas dimensions or percentages. It emits R calls for text, lines, arrows, Bézier curves and ribbons, rectangles, ellipses, polygons and heatmaps in drawing order. Users copy this block into their script, replacing the preceding free layers. Uncopied changes remain local to the preview.

## Trees and annotation data

We used bird.orders and hivtree.newick from ape 5.8-1 (Sibley and Ahlquist 1990, Strimmer and Pybus 2001, Paradis and Schliep 2019). The historical bird topology serves as a drawing example. For the gallery and the Passeriformes edit only, we multiplied terminal lengths by fixed factors of approximately 0.82–1.16 in tip order. The spiral comparison, geometric measurements and branch restoration used the original lengths. The synthetic and primate trees are teaching examples.

We matched reviewed human UniProtKB sequences to a curated list of 57 cytochrome P450 genes (Nelson et al. 2004, UniProt Consortium 2025). We used FAMSA through pyFAMSA 0.7.0 with one thread to generate an 823-column alignment (Deorowicz et al. 2016). For each pair, we excluded sites with gaps in either protein and calculated the Poisson distance −ln(1 − p), capping the fraction of differences p at 0.95. We inferred a BioNJ tree with ape and rooted it at CYP51A1 for display (Gascuel 1997, Paradis and Schliep 2019).

We assigned clan and substrate categories from a curated lookup based on Nelson et al. (2004) and Guengerich (2015) and used UniProtKB annotations for subcellular location. We compared the descendants of each multigene clan’s MRCA with its assigned gene set. Expression tracks show log₂(median TPM + 1) across eight tissues on a common scale from 0 to 12.2845 (GTEx Project 2024). We used only public tissue summaries and reference protein sequences. We collected no human specimens or individual-level observations.

## Arch coordinates and layout evaluation

For available width W and height H₀, the arch has height H = min(H₀, ⌊W/0.6⌋), crown radius R = ⌊0.3H⌋ and side length h = H − R. We space tips by their order along a reference outline of length 2h + πR. Each internal node takes the mean outline coordinate of its immediate children. The distance from the central axis on the sides, or from the centre of the semicircle on the crown, is proportional to cumulative display length from the root. The greatest cumulative length maps to R. Dashed guides extend shorter branches to the common outline in the aligned view.

We crossed three trees with three aspect ratios and seven configurations. The benchmark included the rectangular, circular and arch layouts with and without alignment and a 180° open fan. The fan replaced the slant layout in this experiment. Fixed canvases were 1,600 × 900, 1,200 × 1,200 and 900 × 1,600 pixels. We kept the names, order and lengths fixed within each tree, with 12-pixel Arial labels, 24-pixel margins and two synthetic tracks of width 16 pixels each.

We measured intersections between label boxes, between labels and tracks or strokes, and between tracks and other tracks or strokes. We also tested each object for clipping, including dashed guides. Areas had to exceed 0.25 px² to count. We measured label orientation modulo 180°. For each combination we searched sizes (16s, 9s), (12s, 12s) or (9s, 16s) in pixels, starting at s = 16 and increasing by four up to 384. We recorded the first qualifying size on this grid. All 63 searches reached one, across 1,308 trials.

## Editing, replay and export checks

The replay suite covered nine object types, layer order, coordinate conversion, snapping and edge cases for text and heatmaps. Windows and WSL2 runs used local builds based on revision 8207fa8. In each environment, generated expressions had to execute in a fresh R session and reproduce properties and order. Absolute tolerances were 10⁻¹² for geometry and 10⁻⁹ for snapped coordinates. The mean absolute normalized channel difference had to be at most 10⁻⁴ and the maximum difference at most two 8-bit intensity levels. We compared images within each environment.

For navigation, we displayed a four-tip tree on a 1,000 × 800 canvas in an 860 × 620 offscreen Swing viewport. We crossed zoom factors of 1.00, 1.25 and 1.50 with pixel offsets of (0, 0), (48, 36) and (96, 72). We snapped an arrow from an internal node to a leaf, repeated the endpoint movement without snapping and checked all three coordinate modes in fresh R processes and after serialization. We checked 36 PNG files and nine exports each in SVG, PDF and PPTX using the native dimensions of each format.

For tracing, a test program loaded a synthetic background and delivered one horizontal drag to the Swing listener. We read the Newick export with ape. For the CYP57 replay, simulated mouse events positioned the arrow and curve, with text and styling supplied by the test program. The bird demonstration captured the editor’s Copy code output through an in-process clipboard. The hover examples used the native information cards generated by mouse events, displayed beside the viewport so that the cells remained visible.

## Comparison tasks

The cross-tool pilot used a separate CYP57 drawing with two highlighted clades. The annotation task (T1) required 57 tip names, three categorical tracks, eight expression columns, two MRCA labels, highlights and legends. For replay (T2), we compared the saved and reopened figures within each renderer. For revision (T3), we independently changed three expression cells, switched to a circle or resized the 1,600 × 1,400 canvas to 1,400 × 1,600 pixels. We scored the distance from the text to its expected canvas position and from the arrow and curve endpoints to their intended nodes, allowing one pixel per object.

We used ggtree 4.0.1 with ggtreeExtra 1.20.1, TreeViewer 2.2.0 with custom plotting modules, a Java program invoking native FigTree 1.4.4 routines and an anonymous iTOL session. The iTOL export used different dimensions and label sizes. The Heat-tree check covered labels and colours in the document object model. The Evolview and tvBOT sessions stopped before import, and local installation issues prevented testing ETE and TreeProfiler. We report these routes as incomplete.

The tree-editing task (T4) removed Ciconiiformes and changed the Tinamiformes length from 21.8 to 20.8. We compared exported topology and lengths with the target and joined the remaining names to a test table. A separate restoration task started from the pruned tree. MTV-GUI used simulated branch addition and dragging with a length tolerance of 0.017722. The TreeViewer script used lengths calibrated from a reference SVG. These procedures test technical output and exclude manual tracing time and clipboard handling.

## Rendering benchmark

On Windows 11 with an Intel Core i5-1340P, 31.6 GiB RAM, R 4.5.2 and Microsoft OpenJDK 25.0.4.1, we used one fixed-seed random tree each at 100, 1,000 and 5,000 tips. Each carried 20 heatmap columns and tip metadata on a 1,600 × 1,000 canvas with a 1,000 × 700 offscreen viewport. We ran one rehearsal and five measured runs per size. A cold probe included launching the Java virtual machine. Five further probes per process measured resident response time. Separate processes measured layout, cache preparation and interaction.

Each measured run included four zooms, 20 hovers and 20 paints of a stable cache. We recorded used heap at fixed stages and sampled the working set approximately every 40 ms. We report medians and observed ranges by size, pooling events within each phase across runs. Events within a run share a process. The offscreen times exclude display latency and describe one workload per size.
"""


LEGENDS = [
    ("Tree editing and replay of graphical annotations",
     "(a) MTV-GUI exports a Newick tree. The user copies R calls from the yytree preview into the script at the dashed arrow. (b) Dot 4 marks the ancestor of seven mitochondrial CYP genes. The strips and expression tracks follow the order in Fig. 3. (c) The rings mark a fixed reference endpoint before and after a simulated drag. (d) Cells give the distance in logical pixels from the moved endpoint to the target leaf with snapping off. Rows and columns vary zoom and pan. With snapping on, both endpoints reached their targets in all nine views.",
     "A workflow connects the desktop tree editor to R. A shaded clade, two stages of tracing and a three-by-three grid illustrate the data layers and the endpoint tests."),
    ("Geometric constraints on three phylogenies",
     "Rows represent seven configurations. Each block shows wide, square and tall canvases for one tree. Panels a, b and d use 1.44 million px². (a) Percentage of labels involved in overlap. Parentheses give the number of intersecting pairs. (b) Counts of clipped objects at fixed area. Amber marks flag 24 combinations with track clipping at a smaller size during the grid search. (c) First qualifying grid area in millions of px², with logarithmic shading. (d) Percentage of labels tilted by more than 1° from horizontal.",
     "Four matrices compare overlap, clipping, area and orientation. All 193-tip scenes have overlapping labels at the fixed size. The arch and circle exchange their area ranking between square and tall canvases."),
    ("Annotation and replay on a tree of 57 human cytochrome P450 proteins",
     "(a–c) Rectangular, arch and circular views rooted at CYP51A1. From the tips outwards, tracks encode clan, location, substrate and log₂(median TPM + 1) for liver, small intestine (terminal ileum), kidney cortex, adrenal gland, lung, brain cortex, heart left ventricle and testis. Dots mark the MRCAs of five shaded clades. (d) The edited and replayed crops show the arrow to CYP46A1. Panel a includes the curve to the Clan 2 MRCA.",
     "Three trees carry the same classification strips and eight blue expression tracks. Two enlargements show the same arrow at CYP46A1 before and after R replay."),
    ("Fixed-scene replay, comparison tasks and rendering performance",
     "(a) Edited and replayed views of an arrow at 1.50× zoom and offset (96, 72) pixels. (b) T1, annotation. T2, replay. T3, revision. T4, tree editing and transfer. V indicates verified, P partial, T pending and a dash outside scope. Asterisks mark prewritten ggtree layers or custom TreeViewer modules. The dagger marks the FigTree subtree export and the double dagger the TreeViewer numeric edit and scripted restoration. (c–e) Points and lines give medians and ranges for startup and rendering, interaction and memory, respectively. Each tree size had five measured runs, 20 zooms, 100 hovers and 100 stable paints. Full zoom updates include a 120 ms settling delay.",
     "The two arrow images match. A task matrix distinguishes completed and incomplete checks. First cache preparation takes longer for larger trees, while hover frames take a few milliseconds across the three sizes.")
]

EXTRA_REFS = [
    "Deorowicz S, Debudaj-Grabysz A, Gudyś A. 2016. FAMSA: fast and accurate multiple sequence alignment of huge protein families. Sci Rep. 6:33964. doi:10.1038/srep33964",
    "Gascuel O. 1997. BIONJ: an improved version of the NJ algorithm based on a simple model of sequence data. Mol Biol Evol. 14:685–695. doi:10.1093/oxfordjournals.molbev.a025808",
    "GTEx Project. 2024. Adult GTEx v10. Gene-level median transcripts per million by tissue [dataset]. GTEx Portal. Accessed 9 December 2026. https://gtexportal.org/home/downloads/adult-gtex/",
    "Guengerich FP. 2015. Human cytochrome P450 enzymes. In: Ortiz de Montellano PR, editor. Cytochrome P450: structure, mechanism, and biochemistry. 4th ed. Cham: Springer. p. 523–785. doi:10.1007/978-3-319-12108-6_9",
    "Nelson DR, Zeldin DC, Hoffman SMG, Maltais LJ, Wain HM, Nebert DW. 2004. Comparison of cytochrome P450 (CYP) genes from the mouse and human genomes, including nomenclature recommendations for genes, pseudogenes and alternative-splice variants. Pharmacogenetics. 14:1–18. doi:10.1097/00008571-200401000-00001",
    "Sibley CG, Ahlquist JE. 1990. Phylogeny and classification of birds: a study in molecular evolution. New Haven (CT): Yale University Press.",
    "Strimmer K, Pybus OG. 2001. Exploring the demographic history of DNA sequences using the generalized skyline plot. Mol Biol Evol. 18:2298–2305. doi:10.1093/oxfordjournals.molbev.a003776",
    "Yu D. 2026. yytree 0.1.0 [software]. eGPS Pathway Evolution Browser, development snapshot 4da4b88. " + REPO + "/tree/4da4b88b9290482c8c179df92423baea033934d2/rPackage"
]
REFERENCES = sorted([OLD[i].text for i in range(84, 95) if i != 85] + EXTRA_REFS)

def read_rows(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def position_rows():
    yy = {r["variant"]: r for r in read_rows(TASK / "yy-anchors.tsv")}
    gg = {(r["variant"], r["object"]): float(r["error_px"]) for r in read_rows(FOLLOW / "ggtree-device-anchors.tsv")}
    for key, label in [("data", "Data only"), ("circle", "Circle"), ("portrait", "Portrait")]:
        y = yy[key]
        for route, errors in [
            ("yytree", [float(y[k]) for k in ("canvas_text_error_px", "arrow_anchor_error_px", "curve_anchor_error_px")]),
            ("ggtree", [gg[key, k] for k in ("text", "arrow", "curve")])
        ]:
            score = sum(e <= 1 for e in errors)
            assert score == (3 if key == "data" else 1 if route == "yytree" else 2)
            yield [label, route, *["<0.01" if e < .005 else f"{e:.2f}" for e in errors], f"{score}/3"]


def tag(name, **kw):
    node = OxmlElement("w:" + name)
    for key, value in kw.items():
        node.set(qn("w:" + key), str(value))
    return node


def font(style, size):
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string("101923")
    ff = style.element.rPr.rFonts
    for k in list(ff.attrib):
        if k.lower().endswith("theme"):
            del ff.attrib[k]
    ff.set(qn("w:eastAsia"), "SimSun")


def make_doc(letter=False):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Mm(25)
    sec.footer_distance = Mm(12)
    doc.core_properties.author = ""
    doc.core_properties.title = ("Cover letter — " if letter else "") + TITLE
    doc.core_properties.subject = "Molecular Biology and Evolution • Methods"
    doc.core_properties.comments = ""
    doc.settings.element.append(tag("doNotAutoCompressPictures"))
    for name, size in [("Normal", 11.5 if letter else 12), ("Title", 19), ("Heading 1", 15),
                       ("Heading 2", 13), ("Caption", 10.5), ("Footer", 10)]:
        s = doc.styles[name]
        font(s, size)
        s.font.italic = False
        title = name in ("Title", "Heading 1", "Heading 2")
        s.font.bold = title
        pf = s.paragraph_format
        pf.line_spacing = 1.5 if letter or title else 2.0
        pf.alignment = Align.LEFT if title else Align.JUSTIFY
        pf.space_before = Pt(5 if title else 0)
        pf.space_after = Pt(8 if letter else 2)
        pf.widow_control = True
        for elem in s.element.xpath("./w:pPr/w:pBdr | ./w:rPr/w:spacing"):
            elem.getparent().remove(elem)
    if not letter:
        nodes = sec._sectPr
        nodes.insert_element_before(tag("lnNumType", countBy=1, distance=315, restart="continuous"), "w:cols", "w:docGrid")
        f = sec.footer.paragraphs[0]
        f.alignment = Align.CENTER
        f.paragraph_format.line_spacing = 1.0
        f._p.append(tag("fldSimple", instr=" PAGE "))
    return doc


def suppress(p):
    p._p.get_or_add_pPr().get_or_add_widowControl()
    p._p.pPr.insert_element_before(tag("suppressLineNumbers"), "w:spacing", "w:ind", "w:jc")
    return p


def line(doc, text="", size=12, space=6, bold=False):
    p = suppress(doc.add_paragraph())
    p.alignment = Align.LEFT
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(space)
    if text:
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
    return p


def title_page(doc):
    line(doc, "Molecular Biology and Evolution    /    Methods", 11, 13)
    suppress(doc.add_paragraph(TITLE, "Title")).paragraph_format.space_after = Pt(14)
    authors = line(doc, space=12)
    for i, (author, marks) in enumerate([("Dalang Yu","1,2,3,*"), ("Jiayun Xv","1"), ("Xia Wu","1"),
                                         ("Ming Zhao","1"), ("Guangchuang Yu","___"), ("Haipeng Li","4,*")]):
        authors.add_run((", " if i else "") + author).bold = True
        authors.add_run(marks).font.superscript = True
    for i, entry in enumerate([OLD[5].text, OLD[6].text, OLD[7].text, OLD[8].text + ", Shanghai, China",
                               "________________________________________________________"], 1):
        p = line(doc, space=4)
        p.add_run(str(i) if i < 5 else "___").font.superscript = True
        p.add_run(" " + entry).font.size = Pt(11)
    line(doc, "* Correspondence", 11, 0, True)
    line(doc, "Dalang Yu (fyyudalang@nbu.edu.cn) and Haipeng Li (lihaipeng@sinh.ac.cn)", 11, 3)
    line(doc, "________________________________________________________________", 11, 12)
    line(doc, "Keywords", 11, 0, True)
    line(doc, "phylogenetic visualization, tree annotation, graphical editing, reproducibility, gene families, R", 11)
    line(doc, "4 figures    ·    1 table    ·    57 supplementary figures", 11)


def heading(doc, title, new=False, numbered=True):
    h = doc.add_heading(title, 1)
    h.paragraph_format.page_break_before = new
    if not numbered:
        suppress(h)
    return h


def linked(p, name, target):
    link = tag("hyperlink")
    link.set(qn("r:id"), p.part.relate_to(target, RT.HYPERLINK, is_external=True))
    r = p.add_run(name)
    r.font.color.rgb = RGBColor.from_string("184D65")
    link.append(r._r)
    p._p.append(link)


def back_matter(doc):
    start = len(doc.paragraphs)
    heading(doc, "Data and Code Availability")
    doc.add_paragraph("The bird and HIV-1 trees are distributed with ape 5.8-1. The CYP57 analysis used reviewed human UniProtKB proteins retrieved on 9 December 2026. The release identifier was not recorded. The expression data used for the analyses were obtained from the GTEx Portal on 9 December 2026 through API v2 (gtex_v10). These values refer to the fixed v10 release.")
    doc.add_paragraph(f"The accompanying source data file ({DATA}) contains the replay checks, geometry measurements, CYP57 identifiers, annotation counts, original R edits, placement errors and rendering measurements. The archive location for the study builds, analysis scripts and remaining inputs is xxx.")
    p = doc.add_paragraph("Development sources for MTV-GUI and yytree are available in the ")
    linked(p, "eGPS Pathway Evolution Browser repository", REPO)
    p.add_run(" (Yu 2026). The preview requires a compatible eGPS installation and Java 25. The bridge in the public yytree 0.1.0 package differs from the builds used in the replay and performance experiments.")
    heading(doc, "Acknowledgements")
    doc.add_paragraph("We thank the donors and investigators of the Genotype-Tissue Expression (GTEx) Project and the curators of UniProtKB. " + AI)
    doc.add_heading("Funding", 2)
    doc.add_paragraph("This work was supported by ______________________________ (xxxxx).")
    heading(doc, "Conflict of Interest")
    doc.add_paragraph("The authors declare no conflicts of interest.")
    for p in doc.paragraphs[start:]:
        p.paragraph_format.line_spacing = 1.5
    heading(doc, "References", new=True)
    for ref in REFERENCES:
        p = doc.add_paragraph()
        p.alignment = Align.LEFT
        p.paragraph_format.left_indent = Mm(6)
        p.paragraph_format.first_line_indent = Mm(-6)
        p.paragraph_format.keep_together = True
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        match = re.search(r" (doi:10\.\S+|https://\S+)$", ref)
        if match:
            p.add_run(ref[:match.start()] + " ")
            target = match[1].replace("doi:", "https://doi.org/")
            linked(p, match[1] if match[1].startswith("doi:") else ("GTEx Portal" if "gtexportal" in target else "Source repository"), target)
        else:
            p.add_run(ref)


def table_page(doc):
    heading(doc, "Table 1. Placement errors after revising the CYP57 figure", True, False)
    line(doc, "Each revision started from the same base drawing within each R workflow. Values are distances from the intended positions in pixels.", 11, 10)
    tab = doc.add_table(rows=0, cols=6)
    tab.autofit = False
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    for col, w in zip(tab.columns, [29, 26, 20, 28, 28, 29]):
        col.width = Mm(w)
    for i, values in enumerate([["Revision", "Script", "Text", "Arrow tip", "Curve end", "Retained"], *position_rows()]):
        row = tab.add_row()
        for j, (c, value) in enumerate(zip(row.cells, values)):
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if i == 0 or i in (3, 4):
                c._tc.get_or_add_tcPr().append(tag("shd", fill="DAE7EB" if i == 0 else "F0F5F6"))
            borders = tag("tcBorders")
            if not i:
                borders.append(tag("top", val="single", sz=8, color="294E5F"))
            if i in (0, 2, 4, 6):
                borders.append(tag("bottom", val="single", sz=8 if i == 6 else 4, color="708692"))
            c._tc.tcPr.append(borders)
            p = suppress(c.paragraphs[0])
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(5)
            p.alignment = Align.LEFT if j < 2 else Align.RIGHT
            r = p.add_run(value)
            r.font.size = Pt(10.5)
            r.bold = i == 0
    for txt in [
        "An object counted as retained if its error was at most 1 pixel. We evaluated the text against its expected relative canvas position, the arrow against CYP46A1 and the curve against the Clan 2 MRCA. Values below 0.01 include zero.",
        "Data only changed the liver entries for CYP1A1 and CYP2E1 and the brain entry for CYP46A1. Circle changed the layout at 1,600 × 1,400 pixels. Portrait kept the rectangular layout and changed the canvas to 1,400 × 1,600 pixels.",
        "The yytree editor recorded the positions reached by snapping. The ggtree script recalculated the two endpoints from nodes. Errors describe these placement rules within their respective renderers."]:
        p = line(doc, txt, 11, 2)
        p.paragraph_format.space_before = Pt(8)
        p.alignment = Align.JUSTIFY


def main_figures(doc):
    for n, (title, caption, alt) in enumerate(LEGENDS, 1):
        img = TMP / f"fig{n}.png"
        with Image.open(img) as im:
            width = min(453, (511 if n == 3 else 465) * im.width / im.height)
        p = suppress(doc.add_paragraph())
        p.paragraph_format.page_break_before = True
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(8)
        p.alignment = Align.CENTER
        r = p.add_run()
        r.font.size = Pt(1)
        drawing = r.add_picture(str(img), width=Pt(width))
        drawing._inline.docPr.set("descr", alt)
        drawing._inline.docPr.set("name", f"Figure {n}")
        for label, text in [(f"Figure {n}. {title}. ", caption), ("Alt text: ", alt)]:
            p = suppress(doc.add_paragraph(style="Caption"))
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_together = True
            p.add_run(label).bold = True
            p.add_run(text)


def manuscript():
    doc = make_doc()
    title_page(doc)
    heading(doc, "Abstract", True)
    doc.add_paragraph(ABSTRACT)
    for block in BODY.strip().split("\n\n"):
        if block.startswith("# "):
            heading(doc, block[2:])
        elif block.startswith("## "):
            doc.add_heading(block[3:], 2)
        else:
            doc.add_paragraph(re.sub(r"(?:Supp\. )?Figs?\. [S0-9][\w–]*", lambda m: m[0].replace(" ", "\u00a0"), block))
    back_matter(doc)
    table_page(doc)
    main_figures(doc)
    doc.save(OUT / (MAIN + ".docx"))
    supplement = Document(SUPP)
    assert supplement.paragraphs[1].text == OLD[0].text
    supplement.paragraphs[1].runs[0].text = TITLE
    supplement.core_properties.subject = TITLE
    supplement.save(OUT / SUPP.name)


def letter():
    doc = make_doc(True)
    line(doc, "14 December 2026", 11.5, 12)
    line(doc, "Editors, Molecular Biology and Evolution", 12, 10, True)
    line(doc, "Dear Editors,", 11.5, 7)
    doc.add_paragraph(f"Please consider our manuscript “{TITLE}” as a Methods article in Molecular Biology and Evolution.")
    doc.add_paragraph("A researcher can regenerate a phylogeny from a script yet lose the last arrow placed by hand to identify a paralogue. Modern Tree View translates those graphical decisions into R calls. On a tree of 57 human cytochrome P450 proteins, the calls reproduced every pixel of the annotated figure. When we changed the layout, the same coordinates missed their biological targets. We quantify when a saved position suffices and when a script must locate the node again. We also show how canvas shape changes the space required by an arch and a circle. These results give evolutionary biologists practical criteria for preparing figures that will be revised as data and layouts change.")
    doc.add_paragraph("Our earlier eGPS work described the desktop platform and the oneBuilder workflow for tree construction and interpretation (Yu et al. 2025, 2026). This study evaluates the transfer of graphical edits to R, placement after revision and the geometry of annotated trees.")
    doc.add_paragraph("This is the first journal submission of this manuscript. There is no overlapping preprint. The authors declare no conflicts of interest.")
    doc.add_paragraph(AI)
    line(doc, "Confirmation of final approval by all authors    ______________________________", 11, 7)
    line(doc, "Sincerely,", 11.5, 0)
    line(doc, "Dalang Yu    ·    fyyudalang@nbu.edu.cn", 11.5, 0)
    line(doc, "Ningbo Clinical Pathology Diagnosis Center, Ningbo, China", 11, 0)
    doc.save(OUT / (LETTER + ".docx"))


def source_data():
    files = {}

    def include(group, folder, names):
        for name in names.split():
            files[group + "/" + name] = (folder / name).read_bytes()

    def record(name, obj):
        files[name] = (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()

    include("Figure1", F1, "trace.tsv trace-before.nwk trace-after.nwk trace-target.nwk trace-newick-check.json")
    include("Figure1", NAV, "pixel-comparisons.tsv r-replay.tsv export-dimensions.tsv")
    runs = load_json(F1 / "panel-data.json")["C5_runs"]
    record("Figure1/navigation.json", runs)
    for env, folder in [("Windows", "blk040506-windows-native"), ("WSL2", "yytree-linux-validation.m3k3SR")]:
        report = load_json(ROOT / "logs" / folder / "replay.json")
        assert len(report["scenarios"]) == 18 and report["all_passed"]
        assert all(v["md5_equal"] for v in report["scenarios"].values())
        record(f"Figure1/{env}-replay.json", report)
    assert len(runs) == 9 and len(read_rows(NAV / "export-dimensions.tsv")) == 63
    replays = read_rows(NAV / "pixel-comparisons.tsv")
    assert len(replays) == 27 and all(r["byte_equal"] == "true" for r in replays)
    include("Figure2", GEO, "fixed-with-rates.tsv area-search.tsv minima.tsv")
    fixed = read_rows(GEO / "fixed-with-rates.tsv")
    assert len(fixed) == 63 and sum(int(r["ll_pairs"]) > 0 for r in fixed) == 23
    assert len(read_rows(GEO / "area-search.tsv")) == 1308
    minima = {(r["size"],r["layout"],r["ratio"]):int(r["area"]) for r in read_rows(GEO / "minima.tsv")}
    assert [minima["193", l, r] for r in ["square","tall"] for l in ["circ","arch"]] == [1557504,1937664,2822400,2073600]
    include("Figure3", F3, "clades.tsv editor-code.R editor-events.json pixel-check.json render-check.json r-replay.json")
    source = load_json(ROOT / "logs/case_study_provenance.json")
    assert all(hashlib.sha256((ROOT / x["path"]).read_bytes()).hexdigest() == x["sha256"] for x in source["outputs"].values())
    identifiers = read_rows(ROOT / "data/case_study/human_cyp57/human_cyp57_categorical.tsv")
    assert len({r["gene"] for r in identifiers}) == 57
    files["Figure3/identifiers.tsv"] = ("gene\tuniprot_acc\tgencode_id\n" +
        "".join(f"{r['gene']}\t{r['uniprot_acc']}\t{r['gencode_id']}\n" for r in identifiers)).encode()
    record("Figure3/input-provenance.json", dict(
        date=source["generated_utc"], proteins=source["sources"]["uniprot"]["query"],
        expression=source["sources"]["gtex"], sha256={n:x["sha256"] for n,x in source["outputs"].items()}))
    assert load_json(F3 / "pixel-check.json")["changed_pixels"] == 0
    include("Figure4/performance", PERF, "timings.tsv timing-summary-ms.tsv memory-summary-mib.tsv working-set-peaks.tsv")
    include("Figure4/tasks", TASK, "mtv-validation.tsv mtv-reference-validation.tsv yy-editor-code.R yy-anchors.tsv")
    include("Figure4/tasks", FOLLOW, "ggtree-device-anchors.tsv yy-exact-cell-changes.tsv itol-heatmap-cell-changes.tsv treeviewer-t4-repeats.tsv")
    include("Figure4/tasks", DESK, "bird-validation.tsv verification.json")
    scores = []
    for i, folder in enumerate([TASK, TASK.parent/"20261210-195747-458", TASK.parent/"20261210-213004-232"], 1):
        y = load_json(folder/"yy-pixel-check.json")
        g = read_rows((folder/"ggtree-verified" if i == 1 else folder)/"ggtree-replay.tsv")[0]
        scores.append([i,y["mean_abs_diff"],y["max_channel_diff"],float(g["mean_pixel_error"]),float(g["max_pixel_error"])])
    assert all(max(x[1:]) == 0 for x in scores)
    record("Figure4/tasks/within-renderer-replay.json",
           dict(columns=["trial","yytree_mean","yytree_max","ggtree_mean","ggtree_max"],rows=scores))
    files["Figure4/tasks/table1.tsv"] = ("revision\tscript\ttext_px\tarrow_px\tcurve_px\tretained\n" +
        "".join("\t".join(r) + "\n" for r in position_rows())).encode()
    include("Supplement", ROOT / "logs/appendix-innovation", "settings.json")
    include("Supplement", ROOT / "logs/appendix-roundtrip", "editing-check.json replay-check.json")
    include("Supplement", MS / "workthrough/p_innovation_points/preview/appendix/roundtrip", "copied_free_shapes.R")
    assert load_json(ROOT/"logs/appendix-roundtrip/replay-check.json")["differing_pixels"] == 0
    assert load_json(ROOT/"logs/appendix-innovation/settings.json")["differentPixelsAfterReload"] == 0
    files["README.txt"] = (TITLE + """

Source measurements for Figures 1–4, Table 1 and selected supplementary examples

These are measurement records and code fragments. The archive excludes binaries,
third-party programs, protein sequences and expression matrices. For inputs, see
the Data and Code Availability section of the manuscript. Tab-separated files
use a header row. JSON files preserve named fields and nested measurements.

Figure1
The two replay reports compare each rendering with its own platform's snapshot.
Navigation records give zoom, viewport offset and target distances in logical
pixels. The dimension checks use the units in the export table. The four-tip
Newick files and trace measurements describe the drag on tip A.

Figure2
The tree sizes 23, 57 and 193 identify bird.orders, CYP57 and hivtree.newick.
Match records by size, layout and ratio. In fixed-with-rates.tsv the prefixes
l, t, b and d in pair counts denote labels, tracks, branches and dashed guides.
ll_pairs counts intersecting label pairs. ll_affected counts distinct labels.
Rates are fractions. Clip areas are square pixels. The grid search table gives
all attempted sizes, including those too small to draw. minima.tsv records the
first qualifying area in square pixels for each combination.

Figure3
Identifiers link gene symbols to UniProtKB and GENCODE identifiers. The input
hashes describe the original study files. The expression source was Adult GTEx
v10, GTEx Portal API v2, 9 December 2026. The editor fragment is appended to the
existing plot definition. It is not an independent R program. Pixel counts refer
to the rectangular scene. Clade counts include all six multigene clans.

Figure4 and Table 1
Panel a uses the Figure1 replay checks. The tasks directory includes selected
measurements for the tested routes. For Table 1, read yy-anchors.tsv and
ggtree-device-anchors.tsv. The reference positions are specific to each script.
Count errors at or below one pixel before rounding. The within-renderer replay
record contains the three verification runs using the finalized definitions.
Performance data are from 10 December 2026. Ignore trial 0 (rehearsal).
Timings are in milliseconds. Memory summaries are in MiB. Zoom and hover
observations are nested within five independent process runs per size.

Supplement
The R fragment and the two replay records cover the Passeriformes example
(S48–S51). settings.json compares direct application and reload (S55–S57).
""").encode()
    for name, data in files.items():
        assert not re.search(rb"(?:\b[A-Za-z]:[\\/]|(?<!\w)/home/|/Users/|@nbu\.edu|@sinh\.ac)", data), name
    files["SHA256SUMS.txt"] = "".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(files.items())).encode()
    with ZipFile(OUT / DATA, "w", ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            z.writestr(name, data)
    print("Source records:", len(files))


if __name__ == "__main__":
    source_data()
    manuscript()
    letter()
