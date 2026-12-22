"""Build v5_user_edited.md (faithful mirror of user's hand-edited v5.docx) and MTV_manuscript_main_20261215_v7.md.

Preserves 100% of the user's hand-edited text from previous_versions/MTV_manuscript_main_20261215_v5.docx
(before AND after Discussion, including https://github.com/EvolGenLab/eGPS_2.0 in Code Availability),
applying ONLY minimal v6 figure-sync updates (Fig. 3a, Fig. 3c, Fig. 4b Alpha/Beta spirals, legends)
and 7 clear typo/grammar cleanups so Word Track Changes (v5_user -> v7) stays razor-clean and reviewable.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"
ORIG_V5_MD = PKG / "previous_versions/MTV_manuscript_main_20261215_v5.md"
V5_USER_MD = PKG / "previous_versions/MTV_manuscript_main_20261215_v5_user_edited.md"
V7_MD = PKG / "MTV_manuscript_main_20261215_v7.md"


def main():
    orig = ORIG_V5_MD.read_text(encoding="utf-8")
    # Split out stable untouched tail sections (Materials and Methods, References, Tables 1-2, Figure legends)
    mm_idx = orig.index("# Materials and Methods\n")
    concl_idx = orig.index("# Conclusion\n")
    refs_idx = orig.index("# References\n")
    figleg_idx = orig.index("# Figure legends\n")

    frontmatter = orig[: orig.index("# Abstract\n")].replace(
        "Xia Wu1, Ming Zhao1",
        "Xia Wu1, Fengwang Wang1, Ming Zhao1",
    )
    materials_methods = orig[mm_idx:concl_idx]
    references_and_tables = orig[refs_idx:figleg_idx]
    fig_legends_v5 = orig[figleg_idx:]

    # 1. Exact user-edited text from previous_versions/MTV_manuscript_main_20261215_v5.docx
    abstract_v5_user = (
        "# Abstract\n\n"
        "Visualizing phylogenetic and clustering trees alongside multi-omic data is critical to evolutionary genomics and comparative biology. "
        "Yet current tools face two limitations: scripted frameworks ensure reproducibility but hinder interactive refinement, whereas graphical user interfaces enable direct manipulation without converting manual edits back into executable code; "
        "likewise, classic rectangular layouts are suitable for interpretation, whereas circular layouts gain compactness to accommodate large numbers of tips. "
        "Here we introduce Modern Tree View (MTV), a dual-module architecture (the MTV duology) orchestrating a desktop module (MTV-GUI) and an R package (MTV-yytree, distributed as `yytree`) atop a shared Java Swing rendering engine, paired with a novel half-stadium arch layout. "
        "Decoupling plain R specifications from a cached rendering process achieves low latency at 5,000 tips with zero base-layer redraws across 600 stable frames. "
        "Direct edits to nine free-form primitives with node snapping serialize into executable R code passing replay fixtures and reproducing view-varied replays byte for byte. "
        "Together, MTV-GUI (22 total layouts) and MTV-yytree (7 must practical layouts) span diverse trees; across 63 evaluations, the arch layout reduced tilted labels from 96–98% (full circle) to 39–40% while requiring less area on tall 193-tip canvases (2.07 vs 2.82 million px²). "
        "Applied to 57 human cytochrome P450 proteins with 11 tracks, fresh R sessions reproduced all 1,660,000 pixels while distinguishing fixed-geometry replay from layout-changed repositioning. "
        "By uniting interactive editing with reproducible R scripting, MTV advances publication-grade tree visualization for evolutionary and multi-omic communities.\n\n"
        "**Keywords:** Interactive phylogenetic and clustering tree visualization, tree annotation, graphical editing, reproducible analysis, gene families, half-stadium arch layout, script–GUI hybrid workflow\n\n"
    )

    intro_v5_user = (
        "# Introduction\n\n"
        "Phylogenetic and hierarchical clustering trees have become foundational visual scaffolds for integrating evolutionary relationships and heterogeneous biological data across diverse research fields. "
        "Clear, space-efficient, and reproducible tree visualization is therefore critical to both biological discovery and scientific communication. "
        "Over the past two decades, tree visualization tools have evolved along three major technical paradigms, each reflecting distinct design priorities. "
        "First, standalone desktop graphical user interfaces (GUI), exemplified by FigTree (Rambaut 2018) and the earlier eGPS platform (Yu et al. 2019), offer immediate visual feedback, intuitive zooming, and rapid styling without requiring programming expertise; however, they typically lack programmatic multitrack data binding and leave manual adjustments locked inside application-specific session files. "
        "Second, web-based interactive platforms—including iTOL v6 (Letunic and Bork 2024), Evolview v3 (Subramanian et al. 2019), and tvBOT (Xie et al. 2023)—provide rich browser controls, curated annotation templates, and, in the case of tvBOT, exportable JSON drawing states, yet they rely on remote web sessions, impose access or storage tiers for persistent projects, and are less readily embedded in offline automated bioinformatics pipelines. "
        "Third, scripting ecosystems bring rigorous reproducibility and programmatic data operations: in R, `ape` provides core phylogenetic structures (Paradis and Schliep 2019), `ggtree` and `ggtreeExtra` establish a layered grammar for mapping data onto trees and composing concentric or adjacent annotation tracks (Yu et al. 2018; Xu et al. 2021), serialized `ggtree` objects preserve trees, data, and drawing directives together (Xu et al. 2022), and `spiralize` extends circular geometries to Archimedean spirals (Gu and Hübschmann 2022). "
        "In Python, ETE 4 and TreeProfiler scale interactive exploration and metadata summarization to massive phylogenies (Deng et al. 2026), while recent hybrid tools such as TreeViewer (Bianchini and Sánchez-Baracaldo 2024) and Heat-tree (Foster et al. 2026) bridge modular GUI manipulation with command-line or multi-language interfaces.\n\n"
        "Despite the diversity of available tools, two fundamental bottlenecks remain in preparing publication-quality annotated phylogenies. "
        "The first is the disconnection between scripted reproducibility and graphical interactivity. "
        "Script-generated figures offer limited support for both direct graphical refinement (e.g., adding arrows, rectangles, and Bézier curves) and interactive exploration of node-level information. "
        "Refining figures in external vector editors breaks the link to the underlying analysis script, whereas manually specifying graphical coordinates in code is tedious and unintuitive. "
        "Bridging this gap requires translating direct graphical edits into executable R expressions while distinguishing canvas-anchored callouts from identifier-anchored tree annotations across changes in tree layout or canvas dimensions. "
        "The second bottleneck is the geometric trade-off between label legibility and spatial compactness in standard tree layouts. "
        "Rectangular layouts facilitate easy interpretation of the tree and annotation track alignment but become vertically inefficient as tip counts increase. "
        "Circular layouts improve spatial compactness but rotate most tip labels away from horizontal, reducing readability. "
        "Semicircular layouts alleviate angular wraparound but remain susceptible to label crowding. "
        "Combining straight flanks with a curved crown could offer a middle ground, provided that its spatial trade-offs are quantitatively evaluated across tree sizes and canvas aspect ratios.\n\n"
        "Building on our previous development of the eGPS platform and eGPS-oneBuilder for integrated tree construction and interactive interpretation (Yu et al. 2019; Yu et al. 2025; Yu et al. 2026), we designed MTV as a complementary dual-module system that addresses both bottlenecks within one unified rendering engine. "
        "On one hand, MTV-GUI operates inside the eGPS2 desktop workbench for interactive exploration, 22-layout switching, Creative mode topology and branch-length editing, and JSONC parameter reuse. "
        "Complementarily, MTV-yytree (R package) brings declarative `ggplot`-style multitrack annotation, interactive hover inspection, direct manipulation of nine free-form graphical primitives with node snapping, real-time R code generation for reproducible replay, and native editable vector export into R workflows. "
        "Alongside this hybrid architecture, we formulate and systematically evaluate a novel half-stadium arch layout that combines two straight vertical flanks with a semicircular crown. "
        "Below, we present the architecture and cached rendering performance of the MTV duology, validate pixel-exact recovery of human interactive edits as R code, detail its multitrack and free-form annotation suite, survey its 29 combined layouts across MTV-GUI and MTV-yytree, quantitatively benchmark the arch layout across 63 tree–canvas configurations, and demonstrate the complete workflow on the evolution and multi-tissue expression of the 57-member human cytochrome P450 protein superfamily.\n\n"
    )

    results_v5_user = (
        "# Results\n\n"
        "## The architecture of MTV orchestrates the strengths of standalone GUI and R communities\n\n"
        "Modern Tree View (MTV) consists of two complementary modules that support interactive tree exploration and reproducible figure composition through a shared layout and rendering engine (Fig. 1a; Table 1). "
        "**MTV-GUI** is integrated into the cross-platform eGPS2 desktop workbench (Fig. 1b; Supp. Fig. S1) for interactive browsing, multi-selection styling, clade collapsing, subtree extraction, Creative mode tree curation, and declarative styling through 57 standardized VOICE parameters (51 synchronized with JSON-with-comments [JSONC] snapshots). "
        "Curated trees pass downstream as standard Newick files, keeping the two modules cleanly decoupled. "
        "**MTV-yytree** (R package `yytree`) combines the flexibility of R for data manipulation and analysis with the rendering capabilities of Java. "
        "It directly integrates R data frames and matrices with an independent, reusable Java process for tree visualization (Fig. 1a). "
        "Each `yytree` object contains only standard R data structures, allowing figures to be saved, restored, and reproduced using standard R functions. "
        "Both interactive and scripted figure exports use the same vector rendering engine, ensuring consistent graphical output in editable PDF, SVG, and native PPTX formats.\n\n"
        "To ensure smooth interaction with large, densely annotated trees, MTV-yytree uses a two-layer caching strategy that runs in the background (Fig. 1c). "
        "The first layer stores rendered images of the tree, and its associated data tracks at both overview and screen resolutions. "
        "These images are updated only when the layout changes or 120 ms after zooming stops. "
        "The second layer handles interactive elements, such as hover information, crosshairs, snapping guides, and shape dragging, without redrawing the underlying tree and data tracks.\n\n"
        "Offscreen Windows benchmarks on 100-, 1,000-, and 5,000-tip trees with 20 heatmap columns and hover metadata confirmed stable, low-latency scaling (Fig. 1d–f). "
        "Starting the Java environment took a median of 0.97–1.00 s, while subsequent communication with the running Java process averaged 1.58–1.81 ms. "
        "For the 5,000-tip tree, the initial layout required 110.17 ms (full initial cache in 912.65 ms). "
        "Subsequent interactions remained responsive, with a median immediate display update time of 4.43 ms after zooming (full cache rebuild 316.81 ms including the 120 ms timer) and a median hover response time of 3.38 ms (Fig. 1e). "
        "Across all tree sizes, none of the 600 hover or routine screen updates required redrawing the underlying tree (0/600), while each of the 60 completed zoom operations triggered only one redraw. "
        "Memory usage increased predictably with tree size, with the 5,000-tip tree requiring a median Java heap memory of 92.17 MiB after interaction and a peak working set of 272.46 MiB (range 269.63–280.29 MiB; Fig. 1f).\n\n"
        "## Human interactive edited graphics are recoverable from R code\n\n"
        "In our previous efforts, MTV-GUI enabled reproducible visual styling through human-editable JSONC files (through VOICE feature on the eGPS platform) in the dual-pane **Advanced parameters** editor (Fig. 2d; Supp. Figs. S6–S8). "
        "Reloading a saved configuration onto an 11-tip primate tree reproduced branch colors, support values, and tip alignment, however, it still not powerfull. "
        "To achieve the greater flexibility of R scripting, we developed MTV-yytree, which converts direct graphical refinements into executable R expressions. "
        "MTV-yytree converts direct graphical refinements into executable R expressions. "
        "Inside the interactive preview, users create, move, restyle, reorder (Z-order `Forward`/`Backward`), or delete nine free-form primitives with undo/redo (Fig. 2a,b). "
        "Pointer locations map to viewport-independent logical canvas coordinates—`relative` (0–1), `percent` (0–100%), or `pixel`—ensuring that zooming and panning never alter saved geometry or export dimensions. "
        "With **Snap To Point** enabled, anchors, line/arrow endpoints, polygon vertices, and Bézier control points lock onto tree nodes or aligned tips (Fig. 2a; Supp. Figs. S2–S3). "
        "Every edit updates a live code panel serializing all active free layers in drawing order as `+ free_*()` calls; clicking **Copy code** transfers this block back into the user's R script (Fig. 2b; Supp. Fig. S4).\n\n"
        "Replay fidelity was verified across 18 archived fixtures spanning all nine `free_*` primitives, three coordinate modes, node snapping, Z-order changes, empty-layer clearing, multi-line `free_text`, and heatmap edge cases. "
        "All 18/18 fixtures passed clean-session execution, numerical tolerance checks ($10^{-12}$ geometry; $10^{-9}$ snapped coordinates), and within-platform offscreen pixel equivalence with zero-pixel difference (Fig. 2c). "
        "On a three-track 23-tip bird-order tree, adding a text callout and snapping an arrow to the aligned `Passeriformes` tip, copying the generated `free_text()` and `free_arrow()` calls, and re-running them in a fresh R session reproduced all 1,291,500 RGB pixels identically (Fig. 2a,b; Supp. Figs. S2–S5). "
        "Across a 3 × 3 view-invariance matrix crossing zoom (1.00×, 1.25×, 1.50×) and pan offset ((0, 0), (48, 36), (96, 72) px) on a 1,000 × 800 logical canvas, snapping locked both arrow endpoints onto target nodes in 9/9 views (maximum error $5.68 \\times 10^{-14}$ logical px), whereas disabling snapping left endpoints 4.16–6.70 logical px off target (Fig. 2c). "
        "Replaying generated fragments across all three coordinate modes (including `saveRDS`/`readRDS` round trips) produced 27/27 byte-identical PNGs and passed 63/63 native dimension checks across PNG, SVG, PDF, and PPTX.\n\n"
        "## The rich annotation operations with ggplot-style grammar provided by the MTV duology\n\n"
        "MTV-yytree adopts a `ggplot`-style additive grammar, allowing users to build complex phylogenetic figures by combining annotation layers and free-form graphical elements (Fig. 3). "
        "Starting from a base tree object (`yytree(tree) + layout(...)`), users can add categorical annotations (`leaf_annotation_rect`), continuous heatmaps (`leaf_annotation_heatmap`), customizable spacing between annotation tracks (`leaf_annotation_gap`), clade highlighting (`inner2leaf_highlight`), ancestral node annotations (`inner_node_annotation`), and automatically arranged legends. "
        "Annotations are matched to their corresponding tips or internal nodes independently of the input data order (Fig. 3a).\n\n"
        "Nine free-form primitives (`free_text`, `free_line`, `free_ellipse`, `free_rectangle`, `free_polygon`, `free_arrow`, `free_bezier`, `free_bezier_ring`, and `free_heatmap`) compose through the same `+` syntax and interactive editor, avoiding external vector-editor post-processing. "
        "On the seven-member human mitochondrial CYP subtree (Fig. 3b; Supp. Fig. S9), a Bézier curve and ellipse connect `CYP24A1` and `CYP27B1` to their shared kidney expression, while a Bézier ribbon, triangle indicator, rectangle, and arrow highlight adrenal enrichment across the three `CYP11` members within an embedded 7 × 8 `free_heatmap`.\n\n"
        "For interactive exploration, `interact(df)` binds arbitrary R metadata frames to tips and internal nodes for zero-redraw HTML hover cards (Fig. 3c; Supp. Figs. S10–S11). "
        "Hovering over `CYP11B1` links its adrenal heatmap cell to the raw GTEx median (4,988.05 TPM), UniProt accession (`P15538`), mitochondrial localization, and steroid class, while hovering over `CYP46A1` (`Q9Y6A2`) surfaces brain cortex (32.06 TPM) as its highest-expressed tissue. "
        "And in MTV-GUI, desktop annotations complement this with sideward, in-situ, and node-to-leaf clade callouts, name-search highlighting, and batch styling across multi-selected clades.\n\n"
        "In a fixed-task technical comparison across nine tools covering multitrack annotation (T1), cross-session replay (T2), data and geometry revision (T3), and tree editing with downstream annotation (T4) (Fig. 3d), MTV-yytree and `ggtree` + `ggtreeExtra` both completed the full 11-track CYP57 target (T1) and achieved zero-pixel-difference replay across three clean R sessions (T2)—via editor-generated calls in MTV-yytree and prewritten serialized objects in `ggtree`. "
        "TreeViewer reproduced T1 and NEXUS replay (T2) via custom C# modules and achieved exact numeric edits in the 22-tip pruning-and-drag task T4 via CLI (0 branch-length error vs 0.007595 for MTV-GUI drag, both aligning 22/22 downstream tips). "
        "FigTree and anonymous iTOL completed subsets of T1–T4 (FigTree left structural branch length unchanged when assigning a `Length` annotation; anonymous iTOL links did not retain unsaved tracks). "
        "Heat-tree passed tip naming and coloring DOM checks, whereas Evolview v3, tvBOT, and ETE 4 / TreeProfiler remained pending due to local environment or import constraints and are reported transparently as untested (Fig. 3d).\n\n"
        "## Creative mode in MTV-GUI and diverse layout choices for different types of trees across MTV duology\n\n"
        "Before downstream multitrack annotation, researchers often build teaching trees, revise hypothesized topologies, or digitize published phylogenies. "
        "**Creative mode** in MTV-GUI provides an interactive builder on rectangular phylograms for direct structural and branch-length curation (Fig. 4a; Supp. Fig. S12). "
        "Via right-click node menus and keyboard-assisted dragging, users can add children or siblings, insert a parent branch while conserve root-to-tip distances, rename or reorder clades, delete clades with automatic branch-length accumulation across collapsed single-child parents, and horizontally drag multiple selected branches simultaneously. "
        "Unlike non-destructive visual tip alignment, two quick operations in this panel directly overwrite stored Newick branch lengths for schematic or pedagogical trees and should not be used for branch-length-dependent comparative inference; Creative mode also requires an existing initial tree and currently lacks undo/redo.\n\n"
        "Creative mode further supports **`Load image from clipboard`**, placing a reference phylogeny behind the editable canvas for interactive tracing and standard Newick export (Fig. 4a). "
        "In a controlled four-tip tracing test, a single horizontal drag positioned tip A within 0.36 canvas px of the reference endpoint, updating its exported Newick branch length from 1.10 to 2.7979 (target 2.80) while preserving topology and all five remaining branches (Fig. 4a; Supp. Fig. S13). "
        "In a separate 23-tip bird-order clade-restoration test, re-inserting `Ciconiiformes` sister to `Gruiformes` and exporting Newick matched all 23/23 tips to downstream MTV-yytree tracks with a maximum branch-length error of 0.006329 (rounded to 0.0063 in Fig. 4a; Supp. Figs. S14–S15).\n\n"
        "Across both modules, MTV provides **29 layouts** built on the shared layout kernel—**22 desktop layouts in MTV-GUI** across five families (accessible via a unified side panel preserving scale and aspect-ratio controls; Fig. 4b; Supp. Figs. S16–S21) and **7 multitrack scriptable layouts in MTV-yytree** (Fig. 4c):\n\n"
        "1. **MTV-GUI Rectangular (6, including arch) and Circular (5)**: five standard rectangular views—left-to-right phylogram, tip-aligned phylogram, aligned and equal-length cladograms, and internal-nodes-on-Y-axis view (Supp. Figs. S22–S26)—followed by circular views (outward phylograms/cladograms, a 64-tip circular example, and an inward circular cladogram at 63% inner radius; Supp. Figs. S27–S32) and the desktop half-stadium arch (`rect_half_circle`; Supp. Fig. S33).\n"
        "2. **MTV-GUI Spiral (4) and Slant (1)**: Alpha and Beta Archimedean spirals supporting multi-turn trees (e.g., 256 tips across three turns [1,080°] in Alpha mode; Beta screen distances vary with angle and do not represent a uniform Euclidean scale; Supp. Figs. S34–S35), plus a diagonal slant cladogram (Supp. Fig. S36).\n"
        "3. **MTV-GUI Unrooted (6; Supp. Figs. S37–S42)**: phylogram and cladogram variants of equal-angle, equal-daylight, and N-body force-directed layouts for unrooted trees and crowded polytomies.\n"
        "4. **MTV-yytree Multitrack (7; Fig. 4c; Supp. Figs. S43–S52)**: `rect`, `rect_align`, `circ`, `circ_align`, `arch`, `arch_align`, and four-orientation `slant` (`right`, `down`, `left`, `up`), which rotates branches, labels, aligned tracks, and headers in 90° steps while automatically keeping text upright.\n\n"
        "## A novel arch layout combines the advantages of circular and rectangular layout\n\n"
        "To combine horizontal flank readability with compact curved packing, we implemented a **half-stadium arch layout** across MTV-GUI and MTV-yytree (Fig. 5a; full piecewise equations in Materials and Methods). "
        "Tips posit uniformly along an open contour formed by two vertical straight flanks joined by an upper semicircular crown, while cumulative branch lengths map linearly to radial offset from a central vertical spine. "
        "Branches on the left and right flanks run horizontally outward with uniform parallel spacing and horizontal tip labels, whereas crown branches radiate along outward normals to fold long trees back without a bottom circular discontinuity. "
        "In `arch_align`, dashed guides extend shorter branches to a common exterior contour so multitrack annotations wrap smoothly across the flank-to-crown shoulder (e.g., `TBXAS1`–`CYP11B1` in CYP57; Fig. 5a, right; Supp. Figs. S53–S55).\n\n"
        "We benchmarked `arch` and `arch_align` against `rect`, `rect_align`, full 360° `circ`/`circ_align`, and a 180° open circular fan (`fan180`) across three real trees—bird orders (23 tips), human CYP57 (57 tips), and HIV-1 group M (193 tips)—and three equal-area canvases (16:9, 1:1, and 9:16; $1.44 \\times 10^6\\text{ px}^2$ each) under identical font, margin, and track settings (Fig. 5b–e). "
        "At fixed area, 40/63 scenes had zero conflicts, 23 had label–label overlaps, and zero had boundary clipping or label–track/branch collisions ($>0.25\\text{ px}^2$). "
        "All 23-tip scenes passed cleanly. At 57 tips, all arch, rectangular, and circular layouts passed, whereas `fan180` collided on wide and tall canvases (8.8% of labels, 4 pairs each). "
        "At 193 tips on a square canvas, `arch` and `arch_align` incurred 192 colliding label pairs—matching full circular (193 pairs) and halving collisions relative to rectangular and `fan180` (383 pairs each; Fig. 5b). "
        "Meanwhile, only **39.1–40.4%** of arch tip labels tilted $>1^\\circ$ from horizontal, keeping ~60% strictly horizontal versus 95.7–98.4% tilted in full circles and 91.3–97.9% in `fan180` (Fig. 5e).\n\n"
        "Discrete canvas-area grid searches across 1,308 trials determined the minimum conflict- and clipping-free area for each of the 63 combinations (Fig. 5c,d). "
        "Small-canvas track clipping occurred exclusively in circular and open-fan layouts (24 trials; 0 in arch or rectangular layouts). "
        "Optimal geometry depended on both tree scale and aspect ratio (Fig. 5d). "
        "Thus, the arch layout pairs ~60% horizontal flank labels with circular-grade packing on medium trees and superior space efficiency on portrait-constrained large trees; human reading speed and accuracy remain to be tested in user studies.\n\n"
        "## Application of the MTV duology to human cytochrome P450 protein evolution\n\n"
        "We demonstrated the end-to-end MTV workflow on the 57 functional proteins of the human cytochrome P450 (CYP) superfamily (CYP57). "
        "Reviewed UniProtKB protein sequences were aligned with FAMSA (823 columns), assembled into a Poisson-distance BioNJ display phylogeny rooted by convention at the evolutionarily conserved sterol 14$\\alpha$-demethylase `CYP51A1`, and linked by HGNC symbol to three curated categorical tracks (clan, subcellular localization, and substrate class) plus eight GTEx v10 gene-level tissue median expression tracks ($\\log_2(\\text{TPM}+1)$, shared 0–12.2845 scale; Fig. 6a–c).\n\n"
        "Rendered from the same R specification across `rect_align` (Fig. 6a), `arch_align` (Fig. 6b), and `circ_align` (Fig. 6c), MTV-yytree preserved all 57 tips, 171 categorical cells, and 456 non-missing expression values (Supp. Figs. S56–S57). "
        "Across all 10 human CYP clans—six multigene clans (Clan 2 [21], Clan 4 [12], Mitochondrial [7], Clan 3 [5], Clan 7 [5], and retinoic-acid-hydroxylating Clan 26 [3]; 53 proteins total) plus four single-member clans (Clans 19, 20, 46, and 51)—all six multigene clans formed strict monophyletic clades, with the five largest clades ($\\ge 5$ members) shaded and marked by MRCA nodes 1–5. "
        "The multitrack views directly surface well-established superfamily differentiation: expanded xenobiotic clades in Clan 2 and Clan 3 show strong liver and small-intestine enrichment; the seven-member mitochondrial clade splits sharply between adrenal steroidogenesis (`CYP11B1` at 4,988.05 TPM, `CYP11A1`, `CYP11B2`) and renal vitamin D metabolism (`CYP24A1`, `CYP27B1`); and `CYP46A1` displays selective brain-cortex enrichment (32.06 TPM). "
        "(These observations illustrate known superfamily specialization on a display tree rather than constituting new evolutionary or functional inference.)\n\n"
        "In the aligned rectangular preview, we interactively added a `Review` label, snapped an arrow to `CYP46A1`, and snapped a Bézier curve to the Clan 2 MRCA (node 1). "
        "Executing the editor-generated `free_text()`, `free_arrow()`, and `free_bezier()` calls in a fresh R session reproduced all **1,660,000 RGB pixels** (1,000 × 1,660 px) with zero discrepancy (Fig. 6d).\n\n"
        "Finally, revision task T3 contrasted editor-recovered canvas coordinates (MTV-yytree) against node-recalculated coordinates (`ggtree`) on the CYP57 scene (Table 2). "
        "Updating three heatmap cells (`CYP1A1` liver, `CYP2E1` liver, `CYP46A1` brain) preserved all 3/3 overlays within $<0.01$ px in both workflows. "
        "Switching to circular layout or resizing the 1,600 × 1,400 px canvas to portrait (1,400 × 1,600 px) separated the two anchoring semantics: MTV-yytree keeps the canvas-relative text fixed ($<0.01$ px) while its snapped arrow and curve remained at saved canvas positions, diverging from moved nodes (566.40/517.71 px in circular; 78.08/4.85 px in portrait; 1/3 retained). "
        "Conversely, `ggtree` recalculated node endpoints ($<0.01$ px) while its canvas text drifted (833.49 px in circular; 5.50 px in portrait; 2/3 retained). "
        "This defines a practical workflow sequence: bind identifier-matched tracks first, settle layout and aspect ratio, and apply snapped free-form refinements last.\n\n"
    )

    discussion_v5_user = (
        "# Discussion\n\n"
        "## Canvas-anchored versus node-anchored semantics in script–GUI workflows\n\n"
        "Translating direct mouse edits into plain R calls bridges visual polish and computational reproducibility, achieving pixel-exact recovery under fixed geometry across platforms, zoom/pan states, and multitrack case studies (Figs. 2 and 6). "
        "Yet the T3 revision contrast exposes a crucial semantic boundary between recording **canvas coordinates** and recording **node identity** (Table 2). "
        "Because “Snap To Point” captures exact logical coordinates at edit time, snapped annotations remain intact across value updates and viewport navigation, but diverge when a layout switch or aspect-ratio change relocates tree nodes. "
        "Conversely, programmatic node anchoring tracks layout changes automatically while leaving canvas-placed callouts vulnerable to coordinate drift. "
        "In practice, data tracks and clade highlights should always remain identifier-anchored in code, panel labels belong to canvas coordinates, and interactively snapped `free_*` callouts are best finalized after layout geometry is settled. "
        "Storing optional semantic node-ID anchors alongside canvas offsets in `free_*` serialization is a clear priority for future releases.\n\n"
        "## Geometric trade-offs and layout selection guidelines\n\n"
        "The half-stadium arch demonstrates that simple piecewise-continuous geometry can ease the classic readability–compactness trade-off without introducing circular discontinuities (Fig. 5). "
        "Importantly, our 63-scene evaluation shows that optimal layout choice is conditional on both tree size and target page proportion: small trees favor tall rectangles, medium gene families allow `arch_align` to match circular compactness on square frames while retaining ~60% horizontal labels, and large trees exhibit an aspect-ratio crossover favoring full circles on 1:1 canvases but the arch on 9:16 portrait columns. "
        "Authors should therefore benchmark candidate projections at the actual journal column ratio rather than defaulting to one geometry. "
        "Because our evaluation relied on three real trees whose topology, branch lengths, and label lengths co-varied—and measured geometric bounds rather than human perception—controlled factorial sweeps over synthetic tree balance/label length and timed reader comprehension trials are needed to quantify perceptual gains directly.\n\n"
        "## Positioning MTV within the phylogenetic visualization ecosystem\n\n"
        "MTV complements rather than replaces established phylogenetic frameworks. "
        "`ggtree` and `ggtreeExtra` remain unmatched for tight integration with Bioconductor's `treeio` parsers (>20 formats including BEAST and IQ-TREE) and the broader `ggplot2` statistical ecosystem (Yu et al. 2018; Xu et al. 2021; Xu et al. 2022). "
        "Web platforms such as iTOL v6, Evolview v3, and tvBOT excel at zero-install browser sharing and template workflows (Subramanian et al. 2019; Xie et al. 2023; Letunic and Bork 2024), while ETE 4 and TreeProfiler lead in ultra-large (>100,000-tip) semantic zooming and summarization (Deng et al. 2026). "
        "Desktop and hybrid tools such as FigTree, TreeViewer, and Heat-tree offer deep topology curation, modular CLI pipelines, or embeddable multi-language widgets (Rambaut 2018; Bianchini and Sánchez-Baracaldo 2024; Foster et al. 2026). "
        "MTV occupies a distinct niche by uniting an offline 22-layout desktop workbench with Creative mode tracing (MTV-GUI) and a cached Java-backed R multitrack package (MTV-yytree) whose interactive free-shape edits compile directly back into R code and native editable vector graphs.\n\n"
        "## Technical boundaries and future directions\n\n"
        "Users adopting MTV should note four current boundaries. "
        "First, MTV duology exchange trees via standard Newick rather than a unified binary project file; desktop JSONC styles do not auto-translate to R calls, and `yytree` code generation covers only the nine `free_*` primitives via manual copy-and-paste rather than automatic script rewriting. "
        "Second, neither module natively parses NEXUS or BEAST annotation blocks (R users can import them via `ape` or `treeio`), and MTV-GUI lacks Creative mode undo/redo as well as interactive rerooting, midpoint rooting, and node rotation. "
        "Creative mode is also restricted to existing trees in rectangular phylograms, and unlike non-destructive `*_align` dashed guides, its quick branch-alignment buttons overwrite stored branch lengths directly, so schematically edited trees must never be conflated with inferred evolutionary branch lengths. "
        "Third, circular and arch layouts in `yytree` do not yet render outer track column titles, and `free_*` layers occupy a fixed plane above tree and track layers. "
        "Finally, native clipboard tracing ergonomics, remaining third-party tool routes (Evolview v3, tvBOT, full Heat-tree geometry, and ETE 4 / TreeProfiler), cross-hardware visible-display timings, and human perception benchmarks of the arch layout remain important next steps.\n\n"
    )

    conclusion_data_code_v5_user = (
        "# Conclusion\n\n"
        "Modern Tree View unites desktop interactivity (MTV-GUI) and declarative R scripting (MTV-yytree) over a shared Java Swing rendering kernel, closing the gap between manual figure refinement and reproducible phylogenetic analysis. "
        "Its two-tier viewport cache sustains millisecond-scale hover and zooms responsiveness while preserving plain, serializable R specifications, and live R code serialization recovers direct edits to nine free-form primitives with pixel-exact fidelity under fixed geometry. "
        "Paired with Creative mode tree curation, 29 combined layouts, and a quantitatively validated half-stadium arch layout, the MTV duology offers a transparent, flexible framework for publication-grade evolutionary and multi-omic visualization.\n\n"
        "# Data Availability\n\n"
        "The 23-tip `bird.orders` and 193-tip `hivtree.newick` trees originate from `ape` 5.8-1 (Sibley and Ahlquist 1990; Strimmer and Pybus 2001; Paradis and Schliep 2019) and are redistributed in an isolated GPL v3 benchmark-tree directory with upstream attributions. "
        "Human CYP57 protein sequences were retrieved from UniProtKB/Swiss-Prot on 9 December 2026 under CC BY 4.0 (UniProt Consortium 2025; release identifier unrecorded), and eight-tissue median TPM values were obtained on 9 December 2026 via GTEx Portal API v2 (`gtex_v10`; GTEx Project 2024; fixed v10 release prior to v11); we gratefully acknowledge the donors, investigators, and funding agencies of the Genotype-Tissue Expression (GTEx) Project and the curators of UniProtKB. "
        "All CYP57 sequences, alignments, trees, annotation matrices, replay logs, geometric evaluation matrices, editor-generated R fragments, cross-tool placement errors, and performance records are compiled in the accompanying source-data package (`MTV_source_data_20261215_v5.zip`), with permanent archival deposition (Zenodo identifier `xxx`) finalized upon publication.\n\n"
        "# Code Availability\n\n"
        "Source code for MTV-GUI (eGPS Pathway Evolution Browser plugin) and MTV-yytree (R package `yytree`) is publicly available under Apache License 2.0 at https://github.com/yudalang3/egps-pathway.evol.browser (Yu 2026). "
        "The integrated eGPS2 desktop bundle is distributed under GNU AGPL v3 for Windows, Linux, and macOS is at https://github.com/EvolGenLab/eGPS_2.0. "
        "Third-party comparison tools included R 4.5.2, Microsoft OpenJDK 25.0.4.1, `ape` 5.8-1, `pyFAMSA` 0.7.0, `ggtree` 4.0.1, `ggtreeExtra` 1.20.1, FigTree 1.4.4, TreeViewer 2.2.0, and Heat-tree 0.3.1. "
        "Analysis, benchmark, and figure-reproduction scripts will be permanently archived upon publication (`xxx`).\n\n"
    )

    v5_user_full = (
        frontmatter
        + abstract_v5_user
        + intro_v5_user
        + results_v5_user
        + discussion_v5_user
        + materials_methods
        + conclusion_data_code_v5_user
        + references_and_tables
        + fig_legends_v5
    )
    V5_USER_MD.write_text(v5_user_full, encoding="utf-8")

    # 2. Now construct v7 strictly by minimal surgical edits on top of v5_user_full
    #    (so Word Track Changes highlights ONLY these exact figure-syncs & 7 typo cleanups!)
    v7_full = v5_user_full

    replacements = [
        # Typo fix #1 (Abstract)
        ("MTV-yytree (7 must practical layouts)", "MTV-yytree (7 most practical layouts)"),
        # Typo fix #2 (Result 2: grammar + duplicate sentence)
        (
            "reproduced branch colors, support values, and tip alignment, however, it still not powerfull. "
            "To achieve the greater flexibility of R scripting, we developed MTV-yytree, which converts direct graphical refinements into executable R expressions. "
            "MTV-yytree converts direct graphical refinements into executable R expressions.",
            "reproduced branch colors, support values, and tip alignment; however, it is still not powerful enough for complex programmatic layouts. "
            "To achieve the greater flexibility of R scripting, we developed MTV-yytree, which converts direct graphical refinements into executable R expressions."
        ),
        # Figure 3a sync (Result 3 para 1 — preserving user's streamlined structure!)
        (
            "Starting from a base tree object (`yytree(tree) + layout(...)`), users can add categorical annotations (`leaf_annotation_rect`), continuous heatmaps (`leaf_annotation_heatmap`), customizable spacing between annotation tracks (`leaf_annotation_gap`), clade highlighting (`inner2leaf_highlight`), ancestral node annotations (`inner_node_annotation`), and automatically arranged legends. Annotations are matched to their corresponding tips or internal nodes independently of the input data order (Fig. 3a).",
            "Starting from a base tree object (`yytree(tree) + layout(...)`), users can add leaf-label highlights (`leaf_label_render`), custom node markers (`leaf_render`, `inner_node_render`), clade highlighting (`inner2leaf_highlight`), multi-shape ancestral node annotations (`inner_node_annotation`), categorical annotations (`leaf_annotation_rect`), customizable spacing between annotation tracks (`leaf_annotation_gap`), continuous heatmaps (`leaf_annotation_heatmap`), and automatically arranged legends. Annotations are matched to their corresponding tips or internal nodes independently of the input data order (demonstrated on a nine-species eukaryote tree in Fig. 3a)."
        ),
        # Figure 3c sync (Result 3 para 3 — preserving user's streamlined structure!)
        (
            "For interactive exploration, `interact(df)` binds arbitrary R metadata frames to tips and internal nodes for zero-redraw HTML hover cards (Fig. 3c; Supp. Figs. S10–S11). Hovering over `CYP11B1` links its adrenal heatmap cell to the raw GTEx median (4,988.05 TPM), UniProt accession (`P15538`), mitochondrial localization, and steroid class, while hovering over `CYP46A1` (`Q9Y6A2`) surfaces brain cortex (32.06 TPM) as its highest-expressed tissue.",
            "For interactive exploration, `interact(df)` binds arbitrary R metadata frames to tips and internal nodes for zero-redraw HTML hover cards with `Show Crosshair` and `Snap To Point` locking (Fig. 3c; Supp. Figs. S10–S11). Hovering over leaf `CYP11B1` links its adrenal heatmap cell to the raw GTEx median (4,988.05 TPM), UniProt accession (`P15538`), mitochondrial localization, and steroid class (Fig. 3c, top; `CYP46A1` [`Q9Y6A2`] brain cortex 32.06 TPM in Supp. Fig. S11), while hovering near the unlabeled internal `Mammals` MRCA snaps the crosshair onto node #10 and displays separate pointer and snapped coordinates alongside its internal-node card (Fig. 3c, bottom)."
        ),
        # Typo fix #3 (Result 4 para 1)
        ("while conserve root-to-tip distances", "while conserving root-to-tip distances"),
        # Figure 4b sync (Result 4 layout item 2: Alpha & Beta side-by-side)
        (
            "256 tips across three turns [1,080°] in Alpha mode;",
            "256 tips across three turns [1,080°] displayed side-by-side in Alpha and Beta modes in Fig. 4b;"
        ),
        # Typo fix #4 (Result 5 para 1)
        ("Tips posit uniformly along", "Tips are positioned uniformly along"),
        # Typo fix #5 (Result 6 para 4 tense consistency)
        ("MTV-yytree keeps the canvas-relative text fixed", "MTV-yytree kept the canvas-relative text fixed"),
        # Typo fix #6 (Conclusion)
        ("hover and zooms responsiveness", "hover and zoom responsiveness"),
        # Data Availability zip name sync
        (
            "All CYP57 sequences, alignments, trees, annotation matrices, replay logs, geometric evaluation matrices, editor-generated R fragments, cross-tool placement errors, and performance records are compiled in the accompanying source-data package (`MTV_source_data_20261215_v5.zip`)",
            "All CYP57 sequences, alignments, trees, annotation matrices, rich-annotation and interactive GUI scene specifications, replay logs, geometric evaluation matrices, editor-generated R fragments, cross-tool placement errors, and performance records are compiled in the accompanying source-data package (`MTV_source_data_20261215_v6.zip`)"
        ),
        # Typo fix #7 (Code Availability — preserving user's EvolGenLab/eGPS_2.0 URL!)
        (
            "for Windows, Linux, and macOS is at https://github.com/EvolGenLab/eGPS_2.0.",
            "for Windows, Linux, and macOS at https://github.com/EvolGenLab/eGPS_2.0."
        ),
        # Figure 3 legend & Alt text sync (matching new v6 Figure 3)
        (
            "**a** Tree-anchored multitrack detail of the seven-member mitochondrial CYP clade built with `ggplot`-style `+` grammar, showing clade shading, MRCA marker 4, three categorical tracks, and eight GTEx v10 tissue tracks ($\\log_2(\\text{TPM}+1)$, 0–12.28; full tree in Fig. 6). **b** All nine `free_*` primitives combined on the mitochondrial CYP subtree, linking `CYP24A1`/`CYP27B1` to kidney expression (3.79) and the `CYP11` clade to adrenal expression (6.33–12.28) inside a 7 × 8 `free_heatmap`. **c** Interactive `interact(df)` hover cards on CYP57 for `CYP11B1` (adrenal 4,988.05 TPM; $\\log_2 = 12.28$) and `CYP46A1` (brain cortex 32.06 TPM, highest of eight tissues). **d** Nine-tool coverage matrix across fixed tasks T1–T4: V verified, P partial, T pending, — out of scope; * prewritten `ggtree` layers or custom TreeViewer scripts, † FigTree Selected Subtree export, ‡ TreeViewer CLI / calibrated restoration.\n\n"
            "*Alt text:* Four-panel figure showing a multitrack clade detail, all nine free-form primitives on a seven-member subtree, two interactive hover cards for CYP11B1 and CYP46A1, and a nine-by-four cross-tool task matrix.",
            "**a** Rich tree-anchored multitrack showcase built with `ggplot`-style `+` grammar on a nine-species eukaryote tree in `slant` layout, combining leaf-label highlights (`leaf_label_render` on `Human`/`Mouse`), custom node markers (`leaf_render`, `inner_node_render`), translucent clade shading (`inner2leaf_highlight`), three MRCA badge shapes (`rect` `Plants`, `triangle` `Tetrapods`, `ellipse` `Mammals`), two categorical tracks (`leaf_annotation_rect`), a track spacer (`leaf_annotation_gap`), a four-column diverging z-score heatmap (`leaf_annotation_heatmap`), and corner legends. **b** All nine `free_*` primitives combined on the mitochondrial CYP subtree, linking `CYP24A1`/`CYP27B1` to kidney expression (3.79) and the `CYP11` clade to adrenal expression (6.33–12.28) inside a 7 × 8 `free_heatmap`. **c** Interactive `Show Crosshair`, `Snap To Point`, and `interact(df)` hover metadata cards: leaf node `CYP11B1` on CYP57 (adrenal 4,988.05 TPM; $\\log_2 = 12.28$; top; `CYP46A1` in Supp. Fig. S11) and internal MRCA node `Mammals` (node #10) in the full Swing preview showing separate pointer and snapped pixel readouts (bottom). **d** Nine-tool coverage matrix across fixed tasks T1–T4: V verified, P partial, T pending, — out of scope; * prewritten `ggtree` layers or custom TreeViewer scripts, † FigTree Selected Subtree export, ‡ TreeViewer CLI / calibrated restoration.\n\n"
            "*Alt text:* Four-panel figure showing a colorful nine-species slant tree with full ggplot-style multitrack and MRCA annotations, all nine free-form primitives on a seven-member CYP subtree, two interactive Snap To Point hover GUI screenshots for leaf CYP11B1 and internal MRCA Mammals, and a nine-by-four cross-tool task matrix."
        ),
        # Figure 4 legend & Alt text sync (matching new v6 Figure 4 Alpha & Beta spirals)
        (
            "plus a 256-tip three-turn Alpha spiral. **c** All seven scriptable multitrack layouts in MTV-yytree (`rect`, `rect_align`, `circ`, `circ_align`, `arch`, `arch_align`, and four-way upright-rotated `slant`; full-size panels in Supp. Figs. S43–S52).\n\n"
            "*Alt text:* Three-panel figure showing MTV-GUI Creative mode editing and reference tracing on top, ten representative MTV-GUI desktop layouts in the middle, and all seven multitrack MTV-yytree layouts including four-way slant on the bottom.",
            "plus paired 256-tip three-turn Alpha and Beta spirals (full paired plate in Supp. Fig. S34). **c** All seven scriptable multitrack layouts in MTV-yytree (`rect`, `rect_align`, `circ`, `circ_align`, `arch`, `arch_align`, and four-way upright-rotated `slant`; full-size panels in Supp. Figs. S43–S52).\n\n"
            "*Alt text:* Three-panel figure showing MTV-GUI Creative mode editing and reference tracing on top, ten representative MTV-GUI desktop layouts including paired 256-tip Alpha and Beta spirals in the middle, and all seven multitrack MTV-yytree layouts including four-way slant on the bottom."
        ),
    ]

    for old, new in replacements:
        assert old in v7_full, f"Replacement target not found:\n{old[:120]}"
        v7_full = v7_full.replace(old, new, 1)

    assert len(v5_user_full.splitlines()) == len(v7_full.splitlines()), "Line count mismatch between v5_user and v7"
    V7_MD.write_text(v7_full, encoding="utf-8")
    print(f"Wrote {V5_USER_MD.name} ({len(v5_user_full.splitlines())} lines) and {V7_MD.name} ({len(v7_full.splitlines())} lines)")


if __name__ == "__main__":
    main()
