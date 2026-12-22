package api.rpython.yytree;

import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONObject;
import com.alibaba.fastjson.parser.Feature;
import graphic.engine.guicalculator.BlankArea;
import module.evolview.gfamily.work.gui.tree.PhylogeneticTreePanel;
import module.evolview.model.tree.GraphicsNode;
import module.evolview.moderntreeviewer.io.MTVImportInforBean;
import module.evolview.moderntreeviewer.io.TreeParser4MTV;
import module.evolview.phylotree.visualization.graphics.struct.TreeLayout;
import module.evolview.phylotree.visualization.graphics.struct.util.GraphicTreePropertyCalculator;
import module.evolview.phylotree.visualization.layout.BaseLayout;
import module.evolview.phylotree.visualization.layout.LeafLabelStateInitializer;
import module.evolview.phylotree.visualization.layout.TreeLayoutProperties;
import org.apache.batik.svggen.SVGGraphics2D;

import javax.imageio.ImageIO;
import javax.swing.JToolTip;
import javax.swing.JViewport;
import javax.swing.SwingUtilities;
import javax.xml.parsers.DocumentBuilderFactory;
import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Component;
import java.awt.Container;
import java.awt.Dimension;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.event.MouseEvent;
import java.awt.image.BufferedImage;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicReference;
import java.util.function.Consumer;

/**
 * Generates v6 publication assets directly from the real MTV-GUI and MTV-yytree engines:
 * 1) 256-tip 3-turn Beta spiral (matching Alpha spiral palette/extent) + paired Alpha/Beta plate
 * 2) Live FlatLaf Swing GUI screenshot of rPackage/human_test/run7_interaction_for_human.R
 *    with Show Crosshair + Snap To Point active on internal MRCA node Mammals.
 */
public final class RenderV6SpiralsAndGui {
    private static final Path EXAMPLES = Path.of("src/module/evolview/moderntreeviewer/examples");
    private static final Color[] CLADES = {
            Color.decode("#2476A6"), Color.decode("#248573"), Color.decode("#BC713C"), Color.decode("#89558A")
    };
    private static final Dimension HERO = new Dimension(1110, 1110);

    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.ENGLISH);
        if (args.length < 2) {
            throw new IllegalArgumentException("Usage: RenderV6SpiralsAndGui <spirals|hover_run7> <output-dir> [scene-json]");
        }
        String mode = args[0];
        Path outDir = Path.of(args[1]);
        Files.createDirectories(outDir);
        if ("spirals".equals(mode)) {
            SwingUtilities.invokeAndWait(() -> {
                try {
                    renderSpirals(outDir);
                } catch (Exception e) {
                    throw new IllegalStateException(e);
                }
            });
        } else if ("hover_run7".equals(mode)) {
            Path scenePath = Path.of(args[2]);
            captureRun7Hover(scenePath, outDir);
        } else {
            throw new IllegalArgumentException("Unknown mode: " + mode);
        }
    }

    private static void renderSpirals(Path outDir) throws Exception {
        String synthetic = Files.readString(EXAMPLES.resolve("12-grouped-256.nwk"));
        BaseLayout alpha = createSpiralLayout(synthetic, TreeLayout.SPRIAL_ALPHA_PHYLO, HERO, 1080, 256);
        BaseLayout beta = createSpiralLayout(synthetic, TreeLayout.SPRIAL_BETA_PHYLO, HERO, 1080, 256);

        saveVectorAndPng(outDir.resolve("spiral_256_alpha"), HERO, g -> drawTree(g, alpha, 0, 0, HERO));
        saveVectorAndPng(outDir.resolve("spiral_256_beta"), HERO, g -> drawTree(g, beta, 0, 0, HERO));

        int gutter = 28;
        Dimension pairSize = new Dimension(2 * HERO.width + gutter, HERO.height);
        saveVectorAndPng(outDir.resolve("spiral_256_alpha_beta_pair"), pairSize, g -> {
            g.setColor(Color.decode("#DEE6ED"));
            g.drawLine(HERO.width + gutter / 2, 36, HERO.width + gutter / 2, pairSize.height - 36);
            drawTree(g, alpha, 0, 0, HERO);
            drawTree(g, beta, HERO.width + gutter, 0, HERO);
        });
        System.out.println("Rendered 256-tip Alpha & Beta spirals into " + outDir);
    }

    private static BaseLayout createSpiralLayout(String newick, TreeLayout type, Dimension canvas,
                                                 int extent, int leafCount) throws Exception {
        Color darkBranch = Color.decode("#3D4B5D");
        MTVImportInforBean input = new MTVImportInforBean();
        input.setInput_nwk_string(newick.strip());
        GraphicsNode root = new TreeParser4MTV().parseTree(input).orElseThrow();
        if (GraphicTreePropertyCalculator.getLeaves(root).size() != leafCount) {
            throw new IllegalArgumentException("Unexpected tip count");
        }
        TreeLayoutProperties properties = new TreeLayoutProperties(root);
        properties.setMyLayout(type);
        properties.setShowTitle(false);
        properties.setShowAxisBar(false);
        properties.setShowScaleBar(false);
        properties.setBlankArea(new BlankArea(28, 28, 28, 28));
        var spiral = properties.getSprialLayoutPropertiy();
        spiral.setGlobalStartDegree(0);
        spiral.setGlobalExtendingDegree(extent);
        spiral.setGapSize(16);
        spiral.setBetaFactor(1.0);
        LeafLabelStateInitializer.applyInitialLeafLabelState(properties, false);
        styleClade(root, darkBranch, 2.1f);
        List<GraphicsNode> groups = colorGroups(root);
        for (int i = 0; i < groups.size(); i++) {
            styleClade(groups.get(i), CLADES[i], 2.3f);
        }
        var host = new PhylogeneticTreePanel(properties);
        var viewport = new JViewport();
        viewport.setSize(canvas);
        viewport.setView(host);
        host.initializeLeftPanel();
        if (properties.getMyLayout() != type) {
            throw new IllegalStateException("Layout fallback: " + type);
        }
        BaseLayout layout = host.getCurrLayout();
        layout.calculateForPainting(canvas.width, canvas.height);
        return layout;
    }

    private static void styleClade(GraphicsNode node, Color color, float width) {
        var style = node.getDrawUnit();
        style.setLineColor(color);
        style.setStroke(new BasicStroke(width, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
        style.setCircleRadius(0);
        for (int i = 0; i < node.getChildCount(); i++) {
            styleClade((GraphicsNode) node.getChildAt(i), color, width);
        }
    }

    private static List<GraphicsNode> colorGroups(GraphicsNode root) {
        List<GraphicsNode> groups = new ArrayList<>(List.of(root));
        while (groups.size() < CLADES.length) {
            int largest = 0;
            for (int i = 1; i < groups.size(); i++) {
                if (GraphicTreePropertyCalculator.getLeafNumber(groups.get(i))
                        > GraphicTreePropertyCalculator.getLeafNumber(groups.get(largest))) {
                    largest = i;
                }
            }
            GraphicsNode split = groups.remove(largest);
            for (int c = 0; c < split.getChildCount(); c++) {
                groups.add(largest + c, (GraphicsNode) split.getChildAt(c));
            }
        }
        return groups;
    }

    private static void drawTree(Graphics2D g, BaseLayout layout, int x, int y, Dimension size) {
        Graphics2D sub = (Graphics2D) g.create(x, y, size.width, size.height);
        try {
            layout.paintGraphics(sub);
        } finally {
            sub.dispose();
        }
    }

    private static void drawWhite(Graphics2D g, Dimension size, Consumer<Graphics2D> plot) {
        g.setColor(Color.WHITE);
        g.fillRect(0, 0, size.width, size.height);
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        plot.accept(g);
    }

    private static void saveVectorAndPng(Path stem, Dimension size, Consumer<Graphics2D> plot) throws Exception {
        BufferedImage img = new BufferedImage(2 * size.width, 2 * size.height, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        try {
            g.scale(2, 2);
            drawWhite(g, size, plot);
        } finally {
            g.dispose();
        }
        ImageIO.write(img, "png", Path.of(stem + ".png").toFile());
        var doc = DocumentBuilderFactory.newInstance().newDocumentBuilder().newDocument();
        var svg = new SVGGraphics2D(doc);
        svg.setSVGCanvasSize(size);
        drawWhite(svg, size, plot);
        try (var w = Files.newBufferedWriter(Path.of(stem + ".svg"), StandardCharsets.UTF_8)) {
            svg.stream(w, true);
        }
        svg.dispose();
    }

    private static void layoutTree(Container container) {
        container.doLayout();
        for (Component c : container.getComponents()) {
            if (c instanceof Container nested) layoutTree(nested);
        }
    }

    private static void captureRun7Hover(Path scenePath, Path outDir) throws Exception {
        JSONObject scene = JSON.parseObject(Files.readString(scenePath), Feature.OrderedField);
        // Tune logical canvas aspect to fill the single-row Swing preview cleanly without dead grey band
        JSONObject canvasObj = scene.getJSONObject("canvas");
        if (canvasObj != null) {
            canvasObj.put("width", 960);
            canvasObj.put("height", 560);
        }
        SwingUtilities.invokeAndWait(YyTreePreview::initializeTheme);
        var panel = new YyTreeBridge.YyTreePanel(scene);
        panel.prepare();
        var ref = new AtomicReference<YyTreePreview>();
        SwingUtilities.invokeAndWait(() -> {
            var view = new YyTreePreview(panel);
            ref.set(view);
            view.setSize(860, 520);
            layoutTree(view);
            view.fitToViewport();
            view.captureInitialScale();
            layoutTree(view);
            view.cache.start();
        });
        var view = ref.get();
        YyTreeBridge.awaitRendering(view);
        try {
            var target = view.nodePoints.stream()
                    .filter(n -> "Mammals".equals(n.node().getName()))
                    .findFirst().orElseThrow(() -> new IllegalStateException("Mammals node not found"));
            SwingUtilities.invokeAndWait(() -> {
                try {
                    view.crosshair.setSelected(true);
                    view.snap.setSelected(true);
                    // Place pointer 4 viewport px away from Mammals MRCA so Mouse vs Snap coordinates clearly demonstrate snapping
                    int x = (int) Math.round(target.x() * view.canvas.zoom) + 4;
                    int y = (int) Math.round(target.y() * view.canvas.zoom) + 3;
                    var move = new MouseEvent(view.canvas, MouseEvent.MOUSE_MOVED, System.currentTimeMillis(),
                            0, x, y, 0, false);
                    view.navigation.mouseMoved(move);
                    String html = view.canvas.getToolTipText();
                    if (view.hovered != target || html == null || !html.contains("Mammals")) {
                        throw new IllegalStateException("Snap hover failed on Mammals: hovered=" + view.hovered);
                    }
                    JToolTip tip = view.canvas.createToolTip();
                    tip.setTipText(html);
                    tip.setSize(tip.getPreferredSize());
                    int height = Math.max(view.getHeight(), tip.getHeight());
                    int width = view.getWidth() + 18 + tip.getWidth();
                    BufferedImage plate = new BufferedImage(2 * width, 2 * height, BufferedImage.TYPE_INT_RGB);
                    Graphics2D g = plate.createGraphics();
                    try {
                        g.scale(2, 2);
                        g.setColor(Color.WHITE);
                        g.fillRect(0, 0, width, height);
                        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
                        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
                        view.printAll(g);
                        g.translate(view.getWidth() + 18, (height - tip.getHeight()) / 2);
                        tip.printAll(g);
                    } finally {
                        g.dispose();
                    }
                    Path outPng = outDir.resolve("run7_snap_mammals_gui.png");
                    ImageIO.write(plate, "png", outPng.toFile());
                    JSONObject audit = new JSONObject(true);
                    audit.put("target_node", "Mammals");
                    audit.put("node_type", "Internal");
                    audit.put("crosshair_selected", view.crosshair.isSelected());
                    audit.put("snap_selected", view.snap.isSelected());
                    audit.put("pointer_label", view.coordinates.getText());
                    audit.put("snap_label", view.snappedCoordinates.getText());
                    audit.put("image_width_px", plate.getWidth());
                    audit.put("image_height_px", plate.getHeight());
                    Files.writeString(outDir.resolve("run7_snap_mammals_audit.json"), JSON.toJSONString(audit, true));
                    System.out.println("Captured run7_snap_mammals_gui.png: " + audit.toJSONString());
                } catch (Exception e) {
                    throw new IllegalStateException(e);
                }
            });
        } finally {
            SwingUtilities.invokeAndWait(view::disposeInteraction);
        }
    }
}
