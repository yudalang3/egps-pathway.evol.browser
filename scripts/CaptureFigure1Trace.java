import module.evolview.gfamily.work.gui.tree.PhylogeneticTreePanel;
import module.evolview.model.tree.GraphicsNode;
import module.evolview.moderntreeviewer.gui.ModernTreeOperationPanel;
import module.evolview.phylotree.visualization.graphics.phylogeny.PhyloGraphicsTreeEncoderDecoder;
import module.evolview.phylotree.visualization.graphics.struct.TreeLayout;
import module.evolview.phylotree.visualization.layout.TreeLayoutProperties;

import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.event.InputEvent;
import java.awt.event.MouseEvent;
import java.awt.image.BufferedImage;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.imageio.ImageIO;
import javax.swing.JViewport;
import javax.swing.SwingUtilities;

/** Captures a small background-overlay trace through the production Swing canvas. */
public final class CaptureFigure1Trace {
    private static final int WIDTH = 800;
    private static final int HEIGHT = 420;
    private static final double TARGET_LENGTH = 2.8;

    private record Fixture(PhylogeneticTreePanel panel, GraphicsNode tip) {}

    private static GraphicsNode node(String name, double length, GraphicsNode... children) {
        var node = new GraphicsNode();
        node.setName(name);
        node.setRealBranchLength(length);
        for (var child : children) node.addChild(child);
        return node;
    }

    private static Fixture fixture(double length) {
        var tip = node("A", length);
        var root = node("", 0, node("", 0.9, tip, node("B", 2.05)),
                        node("", 1.4, node("C", 1.4), node("D", 3.0)));
        var properties = new TreeLayoutProperties(root);
        properties.setMyLayout(TreeLayout.RECT_PHYLO_LEFT);
        properties.setShowAxisBar(false);
        properties.setShowScaleBar(false);
        properties.setShowTitle(false);
        properties.getShowLeafPropertiesInfo().setShowLeafLabel(false);
        var panel = new PhylogeneticTreePanel(properties);
        var viewport = new JViewport();
        viewport.setSize(WIDTH, HEIGHT);
        viewport.setView(panel);
        panel.initializeLeftPanel();
        viewport.doLayout();
        properties.setCreativeMode(true);
        return new Fixture(panel, tip);
    }

    private static BufferedImage capture(PhylogeneticTreePanel panel) {
        var image = new BufferedImage(panel.getWidth(), panel.getHeight(), BufferedImage.TYPE_INT_RGB);
        Graphics2D graphics = image.createGraphics();
        graphics.setColor(Color.WHITE);
        graphics.fillRect(0, 0, image.getWidth(), image.getHeight());
        panel.printAll(graphics);
        graphics.dispose();
        return image;
    }

    private static BufferedImage background(PhylogeneticTreePanel panel) {
        var area = panel.getLayoutProperties().getBlankArea();
        var source = capture(panel).getSubimage(area.getLeft(), area.getTop(),
                area.getWorkWidth(panel.getWidth()), area.getWorkHeight(panel.getHeight()));
        var image = new BufferedImage(source.getWidth(), source.getHeight(), BufferedImage.TYPE_INT_RGB);
        // Give the reference a pale blue, three-pixel halo so the overlaid edge stays visible.
        for (int y = 0; y < image.getHeight(); y++) {
            for (int x = 0; x < image.getWidth(); x++) {
                int tone = 255;
                for (int offset = -2; offset <= 2; offset++) {
                    tone = Math.min(tone, source.getRGB(x, Math.clamp(y + offset, 0, image.getHeight() - 1)) & 255);
                    tone = Math.min(tone, source.getRGB(Math.clamp(x + offset, 0, image.getWidth() - 1), y) & 255);
                }
                image.setRGB(x, y, new Color(158 + tone * 97 / 255, 189 + tone * 66 / 255,
                        215 + tone * 40 / 255).getRGB());
            }
        }
        return image;
    }

    private static String newick(Fixture fixture) {
        var snapshot = ModernTreeOperationPanel.exportSnapshot(fixture.panel.getRootNode(), false);
        return new PhyloGraphicsTreeEncoderDecoder().encode(snapshot);
    }

    private static MouseEvent event(PhylogeneticTreePanel panel, int type, int x, int y) {
        boolean drag = type == MouseEvent.MOUSE_DRAGGED;
        return new MouseEvent(panel, type, 0, drag ? InputEvent.BUTTON1_DOWN_MASK : 0,
                x, y, 1, false, drag ? MouseEvent.NOBUTTON : MouseEvent.BUTTON1);
    }

    private static void run(Path work, Path logs) throws Exception {
        var source = fixture(1.10);
        var reference = fixture(TARGET_LENGTH);
        var tip = source.tip;
        var panel = source.panel;
        var fixed = background(reference.panel);
        panel.getLayoutProperties().setBackgroundImage4CreativeMode(fixed);
        var before = capture(panel);
        double original = tip.getXSelf(), goal = reference.tip.getXSelf(), y = tip.getYSelf();
        if (Math.abs(reference.tip.getYSelf() - y) > 1e-9 || goal - original < 40)
            throw new IllegalStateException("Fixture positions do not separate the source and reference");
        int fromX = (int) Math.round(original);
        int toX = fromX + (int) Math.round(goal - original);
        int tipY = (int) Math.round(y);
        Files.writeString(logs.resolve("trace-before.nwk"), newick(source));
        Files.writeString(logs.resolve("trace-target.nwk"), newick(reference));
        panel.getLayoutProperties().getSelectedNodes().add(tip);
        var listener = panel.getTreeListener();
        listener.mousePressed(event(panel, MouseEvent.MOUSE_PRESSED, fromX, tipY));
        listener.mouseDragged(event(panel, MouseEvent.MOUSE_DRAGGED, toX, tipY));
        listener.mouseReleased(event(panel, MouseEvent.MOUSE_RELEASED, toX, tipY));
        double distance = Math.abs(tip.getXSelf() - goal);
        if (distance > 0.51) throw new IllegalStateException("Drag missed reference by " + distance);
        var after = capture(panel);
        ImageIO.write(fixed, "png", work.resolve("trace-background.png").toFile());
        ImageIO.write(before, "png", work.resolve("trace-before.png").toFile());
        ImageIO.write(after, "png", work.resolve("trace-after.png").toFile());
        Files.writeString(logs.resolve("trace-after.nwk"), newick(source));
        Files.writeString(logs.resolve("trace.tsv"),
                "leaf\tinitial_x\tgoal_x\tfinal_x\ty\terror_px\tlength\ttarget_length\tdrag_gestures\tbackground\n"
                + "A\t" + original + "\t" + goal + "\t" + tip.getXSelf() + "\t" + y + "\t" + distance
                + "\t" + tip.getRealBranchLength() + "\t" + TARGET_LENGTH + "\t1\tfixture\n");
    }

    public static void main(String[] args) throws Exception {
        SwingUtilities.invokeAndWait(() -> {
            try {
                run(Path.of(args[0]), Path.of(args[1]));
            } catch (Exception error) {
                throw new IllegalStateException(error);
            }
        });
    }
}
