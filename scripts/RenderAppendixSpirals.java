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
import javax.swing.JViewport;
import javax.swing.SwingUtilities;
import javax.xml.parsers.DocumentBuilderFactory;
import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Dimension;
import java.awt.Font;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.Consumer;

/** Export the desktop engine's original branch geometry for the appendix. */
public class RenderAppendixSpirals {
    private static final Path EXAMPLES = Path.of("src/module/evolview/moderntreeviewer/examples");
    private static final Color[] CLADES = {
            Color.decode("#2476A6"), Color.decode("#248573"), Color.decode("#BC713C"), Color.decode("#89558A")
    };
    private static final Dimension HERO = new Dimension(1110, 1110);
    private static final Dimension PANEL = new Dimension(560, 560);

    private record Spiral(TreeLayout layout, String filename) {}

    private static final List<Spiral> SPIRALS = List.of(
            new Spiral(TreeLayout.SPRIAL_ALPHA_PHYLO, "alpha_phylogram"),
            new Spiral(TreeLayout.SPRIAL_BETA_PHYLO, "beta_phylogram"),
            new Spiral(TreeLayout.SPRIAL_ALPHA_CLADO, "alpha_cladogram"),
            new Spiral(TreeLayout.SPRIAL_BETA_CLADO, "beta_cladogram")
    );

    public static void main(String[] args) throws Exception {
        if (args.length < 1 || args.length > 2) {
            throw new IllegalArgumentException("Usage: RenderAppendixSpirals <output-directory> [atlas-newick]");
        }
        Path output = Path.of(args[0]);
        Files.createDirectories(output);
        SwingUtilities.invokeAndWait(() -> {
            try {
                if (args.length == 2) renderLayouts(output, Path.of(args[1])); else render(output);
            } catch (Exception error) {
                throw new IllegalStateException(error);
            }
        });
    }

    private static void renderLayouts(Path output, Path atlasTree) throws Exception {
        String bird = Files.readString(atlasTree);
        for (TreeLayout type : TreeLayout.values()) {
            if (type.name().startsWith("SPRIAL_")) continue;
            Dimension canvas = type.name().startsWith("RECT_") && type != TreeLayout.RECT_HALF_CIRCLE
                    || type == TreeLayout.SLOPE_CLADO_ALIGNED_LEFT ? new Dimension(1000, 765) : new Dimension(935, 935);
            BaseLayout layout = createLayout(bird, type, canvas, 0, 23);
            save(output.resolve(type.name().toLowerCase(Locale.ROOT)), canvas,
                    graphics -> drawTree(graphics, layout, 0, 0, canvas));
        }
    }

    private static void render(Path output) throws Exception {
        String synthetic = Files.readString(EXAMPLES.resolve("12-grouped-256.nwk"));
        String bird = Files.readString(EXAMPLES.resolve("04-bird-orders.nwk"));
        BaseLayout hero = createLayout(synthetic, SPIRALS.getFirst().layout(), HERO, 1080, 256);
        save(output.resolve("spiral_256_alpha"), HERO, graphics -> drawTree(graphics, hero, 0, 0, HERO));

        BaseLayout[] layouts = new BaseLayout[SPIRALS.size()];
        for (int index = 0; index < SPIRALS.size(); index++) {
            Spiral spiral = SPIRALS.get(index);
            BaseLayout layout = createLayout(bird, spiral.layout(), PANEL, 720, 23);
            layouts[index] = layout;
            save(output.resolve("spiral_bird_" + spiral.filename()), PANEL,
                    graphics -> drawTree(graphics, layout, 0, 0, PANEL));
        }

        int gutter = 16;
        Dimension plate = new Dimension(2 * PANEL.width + gutter, 2 * PANEL.height + gutter);
        save(output.resolve("spiral_four_layouts"), plate, graphics -> {
            graphics.setColor(Color.decode("#DEE6ED"));
            graphics.drawLine(plate.width / 2, 24, plate.width / 2, plate.height - 24);
            graphics.drawLine(24, plate.height / 2, plate.width - 24, plate.height / 2);
            for (int index = 0; index < layouts.length; index++) {
                int x = (index % 2) * (PANEL.width + gutter);
                int y = (index / 2) * (PANEL.height + gutter);
                drawTree(graphics, layouts[index], x, y, PANEL);
            }
        });
    }

    private static BaseLayout createLayout(String newick, TreeLayout type, Dimension canvas,
                                           int extent, int leafCount) throws Exception {
        Color darkBranch = Color.decode("#3D4B5D");
        boolean hero = leafCount == 256;
        boolean spiralLayout = type.name().startsWith("SPRIAL_");
        GraphicsNode root = parseTree(newick, leafCount);
        TreeLayoutProperties properties = new TreeLayoutProperties(root);
        properties.setMyLayout(type);
        properties.setShowTitle(false);
        properties.setShowAxisBar(false);
        properties.setShowScaleBar(false);
        int margin = hero ? 28 : spiralLayout ? 22 : 34;
        properties.setBlankArea(new BlankArea(margin, margin, margin, margin));
        if (spiralLayout) {
            var spiral = properties.getSprialLayoutPropertiy();
            spiral.setGlobalStartDegree(0);
            spiral.setGlobalExtendingDegree(extent);
            spiral.setGapSize(hero ? 16 : 14);
            spiral.setBetaFactor(1.0);
        } else {
            properties.setGlobalFont(new Font("Arial", Font.PLAIN, 19));
            if (type == TreeLayout.INNER_CIR_CLADO) {
                properties.getCircularLayoutPropertiy().setInnerRadiusRatio(0.63);
            }
        }
        LeafLabelStateInitializer.applyInitialLeafLabelState(properties, !spiralLayout);
        styleClade(root, darkBranch, hero ? 2.1f : 1.8f);
        List<GraphicsNode> groups = hero ? colorGroups(root) : birdColorGroups(root);
        for (int index = 0; index < groups.size(); index++) {
            styleClade(groups.get(index), CLADES[index], hero ? 2.3f : 2.0f);
        }
        var host = new PhylogeneticTreePanel(properties);
        var viewport = new JViewport();
        viewport.setSize(canvas);
        viewport.setView(host);
        host.initializeLeftPanel();
        if (properties.getMyLayout() != type) throw new IllegalStateException("Layout fallback: " + type);
        BaseLayout layout = host.getCurrLayout();
        layout.calculateForPainting(canvas.width, canvas.height);
        return layout;
    }

    private static void styleClade(GraphicsNode node, Color color, float width) {
        var style = node.getDrawUnit();
        style.setLineColor(color);
        style.setStroke(new BasicStroke(width, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
        style.setCircleRadius(0);
        for (int index = 0; index < node.getChildCount(); index++) {
            styleClade((GraphicsNode) node.getChildAt(index), color, width);
        }
    }

    private static GraphicsNode parseTree(String newick, int leafCount) throws Exception {
        MTVImportInforBean input = new MTVImportInforBean();
        input.setInput_nwk_string(newick.strip());
        GraphicsNode root = new TreeParser4MTV().parseTree(input).orElseThrow();
        if (GraphicTreePropertyCalculator.getLeaves(root).size() != leafCount) {
            throw new IllegalArgumentException("Unexpected tip count");
        }
        return root;
    }

    private static List<GraphicsNode> colorGroups(GraphicsNode root) {
        List<GraphicsNode> groups = new ArrayList<>(List.of(root));
        while (groups.size() < CLADES.length) {
            int largest = 0;
            for (int index = 1; index < groups.size(); index++) {
                if (GraphicTreePropertyCalculator.getLeafNumber(groups.get(index))
                        > GraphicTreePropertyCalculator.getLeafNumber(groups.get(largest))) largest = index;
            }
            GraphicsNode split = groups.remove(largest);
            for (int child = 0; child < split.getChildCount(); child++) {
                groups.add(largest + child, (GraphicsNode) split.getChildAt(child));
            }
        }
        if (groups.size() != CLADES.length) throw new IllegalArgumentException("Expected four clades");
        return groups;
    }

    private static List<GraphicsNode> birdColorGroups(GraphicsNode root) {
        var leaves = GraphicTreePropertyCalculator.getLeaves(root).stream()
                .collect(java.util.stream.Collectors.toMap(GraphicsNode::getName, leaf -> leaf));
        return List.of(
                GraphicTreePropertyCalculator.getMostRecentCommonAnsester(leaves.get("Struthioniformes"), leaves.get("Anseriformes")),
                GraphicTreePropertyCalculator.getMostRecentCommonAnsester(leaves.get("Galbuliformes"), leaves.get("Coraciiformes")),
                GraphicTreePropertyCalculator.getMostRecentCommonAnsester(leaves.get("Apodiformes"), leaves.get("Strigiformes")),
                GraphicTreePropertyCalculator.getMostRecentCommonAnsester(leaves.get("Columbiformes"), leaves.get("Passeriformes"))
        );
    }

    private static void drawTree(Graphics2D graphics, BaseLayout layout, int x, int y, Dimension size) {
        Graphics2D tree = (Graphics2D) graphics.create(x, y, size.width, size.height);
        try {
            layout.paintGraphics(tree);
        } finally {
            tree.dispose();
        }
    }

    private static void draw(Graphics2D graphics, Dimension size, Consumer<Graphics2D> plot) {
        graphics.setColor(Color.WHITE);
        graphics.fillRect(0, 0, size.width, size.height);
        graphics.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        graphics.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        plot.accept(graphics);
    }

    private static void save(Path output, Dimension size, Consumer<Graphics2D> plot) throws Exception {
        BufferedImage image = new BufferedImage(2 * size.width, 2 * size.height, BufferedImage.TYPE_INT_RGB);
        Graphics2D graphics = image.createGraphics();
        try {
            graphics.scale(2, 2);
            draw(graphics, size, plot);
        } finally {
            graphics.dispose();
        }
        ImageIO.write(image, "png", Path.of(output + ".png").toFile());
        var document = DocumentBuilderFactory.newInstance().newDocumentBuilder().newDocument();
        var vector = new SVGGraphics2D(document);
        vector.setSVGCanvasSize(size);
        draw(vector, size, plot);
        try (var writer = Files.newBufferedWriter(Path.of(output + ".svg"), StandardCharsets.UTF_8)) {
            vector.stream(writer, true);
        }
        vector.dispose();
    }
}
