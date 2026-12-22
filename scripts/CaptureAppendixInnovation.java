package api.rpython.yytree;

import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONObject;
import com.alibaba.fastjson.parser.Feature;
import egps2.Launcher;
import module.evolview.gfamily.work.gui.tree.PhylogeneticTreePanel;
import module.evolview.moderntreeviewer.io.MTVImportInforBean;
import module.evolview.moderntreeviewer.io.TreeParser4MTV;
import module.evolview.moderntreeviewer.para.TreeSettings;
import module.evolview.moderntreeviewer.para.TreeSettingsEditor;
import module.evolview.moderntreeviewer.para.TreeSettingsPreferences;
import module.evolview.phylotree.visualization.layout.TreeLayoutProperties;

import javax.imageio.ImageIO;
import javax.swing.*;
import java.awt.*;
import java.awt.event.MouseEvent;
import java.awt.image.BufferedImage;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/** Run the preview and desktop editor in separate JVMs so each installs its own theme. */
public final class CaptureAppendixInnovation {
    private static final Path WORK = Path.of("temp/appendix-innovation");
    private static final Path OUT = Path.of("manuscripts/workthrough/p_innovation_points/preview/appendix/innovation");
    private static final Path LOG = Path.of("logs/appendix-innovation");
    private static final Path TREE = Path.of("src/module/evolview/moderntreeviewer/examples/02-primate-support.nwk");

    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.ENGLISH);
        Files.createDirectories(OUT);
        Files.createDirectories(LOG);
        if (args[0].equals("hover")) {
            captureHover();
        } else if (args[0].equals("settings")) {
            SwingUtilities.invokeAndWait(() -> {
                try {
                    UIManager.setLookAndFeel(UIManager.getSystemLookAndFeelClassName());
                    Launcher.lafPrepare();
                    captureSettings();
                } catch (Exception e) {
                    throw new IllegalStateException(e);
                }
            });
        } else throw new IllegalArgumentException("Expected hover or settings");
    }

    private static void layout(Container container) {
        container.doLayout();
        for (Component child : container.getComponents()) {
            if (child instanceof Container nested) layout(nested);
        }
    }

    private static BufferedImage paint(int width, int height, java.util.function.Consumer<Graphics2D> draw) {
        var image = new BufferedImage(2 * width, 2 * height, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = image.createGraphics();
        try {
            g.scale(2, 2);
            g.setColor(Color.WHITE);
            g.fillRect(0, 0, width, height);
            g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
            g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
            draw.accept(g);
        } finally {
            g.dispose();
        }
        return image;
    }

    private static void save(BufferedImage image, String filename) throws Exception {
        ImageIO.write(image, "png", OUT.resolve(filename + ".png").toFile());
    }

    private static void captureHover() throws Exception {
        var scene = JSON.parseObject(Files.readString(WORK.resolve("hover.json")), Feature.OrderedField);
        var ref = new AtomicReference<YyTreePreview>();
        SwingUtilities.invokeAndWait(YyTreePreview::initializeTheme);
        var panel = new YyTreeBridge.YyTreePanel(scene);
        panel.prepare();
        SwingUtilities.invokeAndWait(() -> {
            var view = new YyTreePreview(panel);
            ref.set(view);
            view.setSize(968, 534);
            layout(view);
            view.fitToViewport();
            view.captureInitialScale();
            view.widthPercent.setValue(100 / panel.zoom);
            layout(view);
            view.cache.start();
        });
        var view = ref.get();
        var checks = new JSONObject(true);
        try {
            for (String gene : new String[]{"CYP11B1", "CYP46A1"}) {
                var target = view.nodePoints.stream().filter(n -> gene.equals(n.node().getName())).findFirst().orElseThrow();
                SwingUtilities.invokeAndWait(() -> {
                    var viewport = view.scroll.getViewport();
                    int top = (int)Math.round(target.y() * view.canvas.zoom - viewport.getHeight() / 2.0);
                    viewport.setViewPosition(new Point(0, top));
                    view.cache.renderNow();
                });
                YyTreeBridge.awaitRendering(view);
                SwingUtilities.invokeAndWait(() -> {
                    try {
                        int x = (int)Math.round(target.x() * view.canvas.zoom);
                        int y = (int)Math.round(target.y() * view.canvas.zoom);
                        var move = new MouseEvent(view.canvas, MouseEvent.MOUSE_MOVED, System.currentTimeMillis(),
                                0, x, y, 0, false);
                        view.navigation.mouseMoved(move);
                        String html = view.canvas.getToolTipText();
                        if (view.hovered != target || !view.cache.isCurrent() || html == null || !html.contains(gene)) {
                            throw new IllegalStateException("Unexpected hover result at " + gene);
                        }
                        var layers = scene.getJSONArray("layers");
                        var rows = layers.getJSONObject(layers.size() - 1).getJSONArray("data");
                        var row = rows.toJavaList(JSONObject.class).stream()
                                .filter(r -> gene.equals(r.getString("name"))).findFirst().orElseThrow();
                        for (String field : row.keySet()) {
                            if (!html.contains(row.getString(field)) || (!field.equals("name") && !html.contains(field))) {
                                throw new IllegalStateException("Missing tooltip field " + field);
                            }
                        }
                        JToolTip tip = view.canvas.createToolTip();
                        tip.setTipText(html);
                        tip.setSize(tip.getPreferredSize());
                        // Put the real popup beside its viewport so no tree or expression cell is obscured.
                        int height = Math.max(view.getHeight(), tip.getHeight());
                        var plate = paint(view.getWidth() + 18 + tip.getWidth(), height, g -> {
                            view.printAll(g);
                            g.translate(view.getWidth() + 18, (height - tip.getHeight()) / 2);
                            tip.printAll(g);
                        });
                        save(plate, "hover_" + gene);
                        checks.put(gene, row);
                    } catch (Exception e) {
                        throw new IllegalStateException(e);
                    }
                });
            }
            Files.writeString(LOG.resolve("hover.json"), JSON.toJSONString(checks, true));
        } finally {
            SwingUtilities.invokeAndWait(view::disposeInteraction);
        }
    }

    private static BufferedImage renderTree(Map<String, Object> changes) throws Exception {
        var input = new MTVImportInforBean();
        input.setInput_nwk_string(Files.readString(TREE).strip());
        input.setNwkFormat(0);
        var root = new TreeParser4MTV().parseTree(input).orElseThrow();
        if (!root.hasBootstrapValue() || root.getBootstrapValue() != 100) {
            throw new IllegalStateException("The example requires Newick support values");
        }
        var properties = new TreeLayoutProperties(root);
        TreeSettings.apply(properties, TreeSettings.defaults());
        TreeSettings.apply(properties, changes);
        var tree = new PhylogeneticTreePanel(properties);
        var viewport = new JViewport();
        viewport.setSize(680, 494);
        viewport.setView(tree);
        tree.initializeLeftPanel();
        var layout = tree.getCurrLayout();
        layout.calculateForPainting(viewport.getWidth(), viewport.getHeight());
        return paint(viewport.getWidth(), viewport.getHeight(), g -> {
            layout.paintGraphics(g);
            layout.drawFixedTitle(g, viewport.getWidth(), viewport.getHeight());
        });
    }

    private static int[] pixels(BufferedImage image) {
        return image.getRGB(0, 0, image.getWidth(), image.getHeight(), null, 0, image.getWidth());
    }

    private static void captureSettings() throws Exception {
        Path file = OUT.resolve("primates.jsonc");
        var editor = new TreeSettingsEditor(Files.readString(file));
        editor.setSize(940, 502);
        layout(editor);
        layout(editor);
        save(paint(editor.getWidth(), editor.getHeight(), editor::printAll), "settings_editor");
        var changes = TreeSettings.parse(editor.text());
        var before = renderTree(Map.of());
        var after = renderTree(changes);
        Path saved = WORK.resolve("saved-primates.jsonc");
        new TreeSettingsPreferences(saved).saveAsync(editor.text()).get(10, TimeUnit.SECONDS);
        var restored = new TreeSettingsPreferences(saved).loadAsync().get(10, TimeUnit.SECONDS);
        if (restored.warning() != null || !changes.equals(restored.values()) || !restored.text().equals(editor.text())) {
            throw new IllegalStateException("Settings did not round-trip");
        }
        var reopened = renderTree(restored.values());
        if (Arrays.equals(pixels(before), pixels(after)) || !Arrays.equals(pixels(after), pixels(reopened))) {
            throw new IllegalStateException("Expected a visible edit and identical restored output");
        }
        save(before, "primates_default");
        save(reopened, "primates_restored");
        var check = new JSONObject(true);
        check.put("input", TREE.getFileName().toString());
        check.put("newickFormat", 0);
        check.put("theme", UIManager.getLookAndFeel().getName());
        check.put("parameters", changes);
        check.put("comparedPixels", after.getWidth() * after.getHeight());
        check.put("differentPixelsAfterReload", 0);
        Files.writeString(LOG.resolve("settings.json"), JSON.toJSONString(check, true));
    }
}
