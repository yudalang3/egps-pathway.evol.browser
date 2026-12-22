package api.rpython.yytree;

import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONObject;
import com.alibaba.fastjson.parser.Feature;
import module.evolview.gfamily.work.gui.tree.PhylogeneticTreePanel;
import module.evolview.model.tree.GraphicsNode;
import module.evolview.moderntreeviewer.io.TreeExportHandler;
import module.evolview.phylotree.visualization.graphics.struct.TreeLayout;
import module.evolview.phylotree.visualization.layout.TreeLayoutProperties;

import javax.swing.JViewport;
import javax.swing.JMenuItem;
import javax.swing.JPopupMenu;
import javax.swing.SwingUtilities;
import java.awt.event.InputEvent;
import java.awt.event.MouseEvent;
import java.awt.geom.Point2D;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/** Replays fixed task gestures through the Swing listeners, without timing a human operator. */
public class CompareToolTasks {
    private static void require(boolean condition, String message) {
        if (!condition) throw new IllegalStateException(message);
    }

    private static double milliseconds(long started) {
        return (System.nanoTime() - started) / 1_000_000.0;
    }

    private static String read(Path root, String name) throws Exception {
        return Files.readString(root.resolve(name + ".json"));
    }

    private static YyTreeBridge.YyTreePanel prepare(String json) throws Exception {
        var reference = new AtomicReference<YyTreeBridge.YyTreePanel>();
        SwingUtilities.invokeAndWait(() -> reference.set(new YyTreeBridge.YyTreePanel(JSON.parseObject(json, Feature.OrderedField))));
        var panel = reference.get();
        panel.prepare();
        return panel;
    }

    private static Point2D anchor(YyTreeBridge.YyTreePanel panel, GraphicsNode node) {
        return node.getChildCount() == 0 ? panel.tips.get(node) : new Point2D.Double(node.getXSelf(), node.getYSelf());
    }

    private static Point2D arrowEnd(YyTreeBridge.YyTreePanel panel, JSONObject arrow) {
        return new Point2D.Double(panel.freeShapes.value(arrow, "x2", true), panel.freeShapes.value(arrow, "y2", false));
    }

    private static Point2D curveEnd(YyTreeBridge.YyTreePanel panel, JSONObject curve) {
        return panel.freeShapes.point(curve, curve.getJSONArray("points").getJSONArray(3));
    }

    private static void editorTrial(Path work, Path logs) throws Exception {
        var panel = prepare(read(work, "yy-base"));
        var reference = new AtomicReference<YyTreePreview>();
        var snapshot = new AtomicReference<String>();
        var code = new AtomicReference<String>();
        long started = System.nanoTime();
        SwingUtilities.invokeAndWait(() -> {
            var preview = new YyTreePreview(panel);
            reference.set(preview);
            var editor = preview.editor;
            editor.active = true;
            preview.snap.setSelected(true);
            Point2D target = anchor(panel, panel.named.get("CYP46A1"));
            Point2D mrca = anchor(panel, panel.mrca("CYP21A2", "CYP2C19"));
            editor.add(JSON.parseObject("""
                {"type":"text","mode":"pixel","x":62,"y":30,"text":"CYP57 review",
                 "fill_color":"#000000FF","line_color":null,"line_thickness":0,"line_type":"solid",
                 "size":18,"locator":"left","gap":0}
                """));
            editor.setTool("arrow");
            FreeShapeEditorTest.drag(preview, target.getX() - 80, target.getY() - 18, target.getX() + 2, target.getY() + 2);
            require(editor.layers.size() == 2 && arrowEnd(panel, editor.layers.getLast()).distance(target) < 1e-7,
                    "Arrow failed to snap to CYP46A1");
            editor.setTool("bezier");
            FreeShapeEditorTest.drag(preview, mrca.getX() - 100, mrca.getY() - 60, mrca.getX() - 36, mrca.getY() - 30);
            require(editor.layers.size() == 3, "Curve creation failed");
            Point2D end = curveEnd(panel, editor.layers.getLast());
            FreeShapeEditorTest.drag(preview, end.getX(), end.getY(), mrca.getX() + 2, mrca.getY() + 2);
            require(curveEnd(panel, editor.layers.getLast()).distance(mrca) < 1e-7, "Curve failed to snap to Clan 2 MRCA");
            snapshot.set(preview.exportSnapshot());
            code.set(FreeShapes.code(editor.layers));
        });
        var preview = reference.get();
        SwingUtilities.invokeAndWait(preview::disposeInteraction);
        Files.writeString(work.resolve("yy-editor-snapshot.json"), snapshot.get());
        Files.writeString(logs.resolve("yy-editor-code.R"), code.get());
        Files.writeString(logs.resolve("yy-editor.tsv"), "route\tgestures\ttext_fixture\tcode_serializer\ttechnical_ms\n"
            + "Swing-events\t3\t1\t1\t" + milliseconds(started) + "\n");
    }

    private static void render(Path work, Path logs, String scene, String target) throws Exception {
        String json = read(work, scene);
        var bridge = new YyTreeBridge();
        bridge.renderPng(json, logs.resolve(target + ".png").toString());
        bridge.exportPlot(json, logs.resolve(target + ".svg").toString());
    }

    private static void yyResults(Path work, Path logs) throws Exception {
        render(work, logs, "yy-editor-snapshot", "yy-editor");
        render(work, logs, "yy-handwritten-example", "yy-handwritten-example");
        var times = new ArrayList<>(List.of("variant\ttrial\ttechnical_ms"));
        var anchors = new ArrayList<>(List.of("variant\tarrow_anchor_error_px\tcurve_anchor_error_px\tcanvas_text_error_px\tretained"));
        var targets = new ArrayList<>(List.of("variant\ttip_x\ttip_y\tmrca_x\tmrca_y\ttext_x\ttext_y"));
        for (String variant : List.of("base", "data", "circle", "portrait")) {
            String scene = "yy-replay-" + variant;
            for (int trial = 1; trial <= 3; trial++) {
                long start = System.nanoTime();
                render(work, logs, variant.equals("base") ? "yy-base" : scene, "yy-" + variant + "-" + trial);
                times.add(variant + "\t" + trial + "\t" + milliseconds(start));
            }
            var panel = prepare(read(work, scene));
            var shapes = panel.layers.stream().filter(layer -> layer.containsKey("mode")).toList();
            require(shapes.size() == 3, "Missing free shape");
            double arrow = arrowEnd(panel, shapes.get(1)).distance(anchor(panel, panel.named.get("CYP46A1")));
            Point2D curveTarget = anchor(panel, panel.mrca("CYP21A2", "CYP2C19"));
            double curve = curveEnd(panel, shapes.get(2)).distance(curveTarget);
            var tipTarget = anchor(panel, panel.named.get("CYP46A1"));
            targets.add(variant + "\t" + tipTarget.getX() + "\t" + tipTarget.getY() + "\t" +
                    curveTarget.getX() + "\t" + curveTarget.getY() + "\t" +
                    62.0 * panel.logicalWidth / 1600 + "\t" + 30.0 * panel.logicalHeight / 1400);
            Point2D text = new Point2D.Double(panel.freeShapes.value(shapes.getFirst(), "x", true),
                                              panel.freeShapes.value(shapes.getFirst(), "y", false));
            double textError = text.distance(62.0 * panel.logicalWidth / 1600, 30.0 * panel.logicalHeight / 1400);
            int retained = (arrow <= 1 ? 1 : 0) + (curve <= 1 ? 1 : 0) + (textError <= 1 ? 1 : 0);
            anchors.add(variant + "\t" + arrow + "\t" + curve + "\t" + textError + "\t" + retained);
        }
        render(work, logs, "yy-replay-base", "yy-reopened");
        Files.write(logs.resolve("yy-trials.tsv"), times);
        Files.write(logs.resolve("yy-anchors.tsv"), anchors);
        Files.write(logs.resolve("yy-targets.tsv"), targets);
    }

    private static class EditingPanel extends PhylogeneticTreePanel {
        EditingPanel(TreeLayoutProperties properties) { super(properties); }
        @Override protected String requestBranchLength(String value, String error) {
            require(error == null && Double.parseDouble(value) == 21.8, "Unexpected current length or retry");
            return "20.8";
        }
        @Override protected boolean confirmSubtreeRemoval(GraphicsNode node, int nodes, long leaves, boolean contract) {
            return true;
        }
    }

    private static class Export extends TreeExportHandler {
        final Path destination;
        final CountDownLatch finished = new CountDownLatch(1);
        Throwable error;
        Export(Path destination) { this.destination = destination; }
        @Override protected Path chooseDestination(Class<?> owner) { return destination; }
        @Override protected boolean confirmOverwrite(Path path) {
            throw new IllegalStateException("Trial needs its own destination: " + path);
        }
        @Override protected void success(Path path) { finished.countDown(); }
        @Override protected void failure(Path path, Throwable failure) { error = failure; finished.countDown(); }
    }

    private static String snapshot(GraphicsNode node) {
        if (node.getChildCount() == 0) return node.getName() + ":" + node.getRealBranchLength();
        var children = new ArrayList<String>();
        for (int index = 0; index < node.getChildCount(); index++) {
            children.add(snapshot((GraphicsNode) node.getChildAt(index)));
        }
        return "(" + String.join(",", children) + ")" + (node.getParentCount() == 0 ? "" : ":" + node.getRealBranchLength());
    }

    private static MouseEvent mouse(EditingPanel panel, int type, int x, int y, boolean held) {
        return new MouseEvent(panel, type, System.currentTimeMillis(), held ? InputEvent.BUTTON1_DOWN_MASK : 0,
                              x, y, 1, false, held ? MouseEvent.NOBUTTON : MouseEvent.BUTTON1);
    }

    private static EditingPanel editingPanel(GraphicsNode root) {
        var properties = new TreeLayoutProperties(root);
        properties.setMyLayout(TreeLayout.RECT_PHYLO_LEFT);
        properties.setShowAxisBar(false);
        properties.setShowScaleBar(false);
        properties.setShowTitle(false);
        var panel = new EditingPanel(properties);
        var viewport = new JViewport();
        viewport.setSize(1600, 1400);
        viewport.setView(panel);
        panel.initializeLeftPanel();
        viewport.doLayout();
        properties.setCreativeMode(true);
        return panel;
    }

    private static double dragBranch(EditingPanel panel, GraphicsNode tip, double logicalChange) {
        panel.clearNodeSelection();
        panel.getLayoutProperties().getSelectedNodes().add(tip);
        double ratio = panel.getCurrLayout().getCanvas2logicRatio();
        require(Double.isFinite(ratio) && ratio > 4, "Invalid drag scale: " + ratio);
        int x = (int) Math.round(tip.getXSelf()), y = (int) Math.round(tip.getYSelf());
        int end = x + (int) Math.round(ratio * logicalChange);
        var listener = panel.getTreeListener();
        listener.mousePressed(mouse(panel, MouseEvent.MOUSE_PRESSED, x, y, false));
        listener.mouseDragged(mouse(panel, MouseEvent.MOUSE_DRAGGED, end, y, true));
        listener.mouseReleased(mouse(panel, MouseEvent.MOUSE_RELEASED, end, y, false));
        return 1 / ratio;
    }

    private static void mtvReference(Path work, Path logs) throws Exception {
        String source = read(work, "bird-template");
        var wrongCopy = prepare(source);
        long recoveryStarted = System.nanoTime();
        SwingUtilities.invokeAndWait(() -> {
            var panel = editingPanel(wrongCopy.root);
            require(panel.removeSubtree(wrongCopy.named.get("Anseriformes"), true), "Recovery fixture edit failed");
        });
        var freshCopy = prepare(source);
        require(freshCopy.named.containsKey("Anseriformes") && freshCopy.leaves.size() == 22, "Reload did not recover the template");
        double recoveryMs = milliseconds(recoveryStarted);
        var destination = new Export(logs.resolve("mtv-reference-edited.nwk"));
        double[] pixel = new double[1];
        SwingUtilities.invokeAndWait(() -> {
            var panel = editingPanel(freshCopy.root);
            GraphicsNode tip = freshCopy.named.get("Gruiformes");
            try {
                var listener = panel.getTreeListener();
                var method = listener.getClass().getDeclaredMethod("getPopupMenu4creativeMode", GraphicsNode.class);
                method.setAccessible(true);
                var menu = (JPopupMenu) method.invoke(listener, tip);
                for (var component : menu.getComponents())
                    if (component instanceof JMenuItem item && item.getText().equals("Add sibling and merge")) item.doClick();
            } catch (Exception error) {
                throw new IllegalStateException(error);
            }
            var parent = (GraphicsNode) tip.getParent();
            require(parent.getChildCount() == 2, "Merge did not add a sibling");
            ((GraphicsNode) parent.getChildAt(1)).setName("Ciconiiformes");
            // 0.7 is annotated on the task reference. The drag still quantizes to screen pixels.
            pixel[0] = dragBranch(panel, parent, 0.7 - parent.getRealBranchLength());
            require(Math.abs(parent.getRealBranchLength() - 0.7) <= pixel[0], "Reference drag missed the target");
            destination.export(panel, CompareToolTasks.class);
        });
        require(destination.finished.await(20, TimeUnit.SECONDS) && destination.error == null, "Reference export failed");
        Files.writeString(logs.resolve("mtv-reference.tsv"), "one_pixel\trecovery_technical_ms\trecovery_actions\n"
            + pixel[0] + "\t" + recoveryMs + "\t1\n");
    }

    private static void mtvTrials(Path work, Path logs) throws Exception {
        var rows = new ArrayList<>(List.of("trial\tnumeric_tolerance\tedit_technical_ms\texport_technical_ms"));
        for (int trial = 1; trial <= 3; trial++) {
            String name = "mtv-" + trial;
            var scenePanel = prepare(read(work, "bird-original"));
            var destination = new Export(logs.resolve(name + ".nwk"));
            double[] result = new double[3];
            long started = System.nanoTime();
            SwingUtilities.invokeAndWait(() -> {
                var panel = editingPanel(scenePanel.root);
                require(panel.removeSubtree(scenePanel.named.get("Ciconiiformes"), true), "Delete clade failed");
                var tip = scenePanel.named.get("Tinamiformes");
                try {
                    var listener = panel.getTreeListener();
                    var method = listener.getClass().getDeclaredMethod("getPopupMenu4creativeMode", GraphicsNode.class);
                    method.setAccessible(true);
                    var menu = (JPopupMenu) method.invoke(listener, tip);
                    for (var component : menu.getComponents())
                        if (component instanceof JMenuItem item && item.getText().equals("Set branch length…")) item.doClick();
                } catch (ReflectiveOperationException e) {
                    throw new IllegalStateException(e);
                }
                result[0] = 1e-8;
                require(tip.getRealBranchLength() == 20.8, "Numeric input did not edit target length");
                try {
                    Files.writeString(work.resolve(name + "-snapshot.nwk"), snapshot(scenePanel.root) + ";");
                } catch (Exception error) {
                    throw new IllegalStateException(error);
                }
                result[1] = milliseconds(started);
                destination.export(panel, CompareToolTasks.class);
            });
            require(destination.finished.await(20, TimeUnit.SECONDS) && destination.error == null,
                    "Newick export failed: " + destination.error);
            result[2] = milliseconds(started) - result[1];
            rows.add(trial + "\t" + result[0] + "\t" + result[1] + "\t" + result[2]);
        }
        Files.write(logs.resolve("mtv-edits.tsv"), rows);
    }

    public static void main(String[] args) throws Exception {
        Path work = Path.of(args[1]), logs = Path.of(args[2]);
        switch (args[0]) {
            case "editor" -> editorTrial(work, logs);
            case "yy-results" -> yyResults(work, logs);
            case "mtv" -> mtvTrials(work, logs);
            case "reference" -> mtvReference(work, logs);
            case "treeviewer-reference-annotated" ->
                render(work, logs, "treeviewer-reference-restored-annotated", "bird-restored-annotated");
            case "treeviewer-annotated" -> {
                for (int trial = 1; trial <= 3; trial++) {
                    String name = "treeviewer-" + trial + "-annotated";
                    render(work, logs, name, name);
                }
            }
            case "annotated" -> {
                render(work, logs, "bird-original", "bird-reference");
                for (int trial = 1; trial <= 3; trial++)
                    render(work, logs, "mtv-" + trial + "-annotated", "mtv-" + trial + "-annotated");
                if (Files.isRegularFile(work.resolve("mtv-reference-annotated.json")))
                    render(work, logs, "mtv-reference-annotated", "mtv-reference-annotated");
                if (Files.isRegularFile(work.resolve("treeviewer-edited-annotated.json")))
                    render(work, logs, "treeviewer-edited-annotated", "treeviewer-edited-annotated");
            }
            default -> throw new IllegalArgumentException("Unknown stage " + args[0]);
        }
    }
}
