package api.rpython.yytree;

import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONObject;
import com.alibaba.fastjson.parser.Feature;
import java.awt.geom.Point2D;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.swing.SwingUtilities;

/** Captures the CYP57 editing demonstration and exports its source scenes. */
public final class CaptureFigure3 {
    private static void render(Path work, String scene) throws Exception {
        String json = Files.readString(work.resolve(scene + ".json"));
        var bridge = new YyTreeBridge();
        bridge.renderPng(json, work.resolve(scene + ".png").toString());
        bridge.exportPlot(json, work.resolve(scene + ".svg").toString());
    }

    private static void edit(String base, Path work, Path logs) throws Exception {
        var panel = new YyTreeBridge.YyTreePanel(JSON.parseObject(base, Feature.OrderedField));
        panel.prepare();
        var preview = new YyTreePreview(panel);
        try {
            var editor = preview.editor;
            editor.active = true;
            preview.snap.setSelected(true);
            Point2D tip = panel.tips.get(panel.named.get("CYP46A1"));
            var node = panel.mrca("CYP21A2", "CYP2C19");
            var mrca = new Point2D.Double(node.getXSelf(), node.getYSelf());

            var label = JSON.parseObject("""
                {"type":"text","mode":"pixel","text":"Review","size":25,"locator":"left","gap":0,
                 "fill_color":"#9D3149FF","line_color":null,"line_thickness":0,"line_type":"solid"}
                """);
            label.put("x", tip.getX() - 216);
            label.put("y", tip.getY() - 9);
            editor.add(label);

            editor.setTool("arrow");
            FreeShapeEditorTest.drag(preview, tip.getX() - 120, tip.getY() - 18, tip.getX() + 2, tip.getY() + 2);
            JSONObject arrow = editor.layers.getLast();
            var arrowEnd = new Point2D.Double(panel.freeShapes.value(arrow, "x2", true),
                                               panel.freeShapes.value(arrow, "y2", false));
            arrow.put("line_color", "#9D3149FF");
            arrow.put("line_thickness", 4.0);

            editor.setTool("bezier");
            FreeShapeEditorTest.drag(preview, mrca.getX() - 105, mrca.getY() - 65,
                                    mrca.getX() - 35, mrca.getY() - 30);
            JSONObject curve = editor.layers.getLast();
            Point2D end = panel.freeShapes.point(curve, curve.getJSONArray("points").getJSONArray(3));
            FreeShapeEditorTest.drag(preview, end.getX(), end.getY(), mrca.getX() + 2, mrca.getY() + 2);
            curve = editor.layers.getLast();
            end = panel.freeShapes.point(curve, curve.getJSONArray("points").getJSONArray(3));
            curve.put("line_color", "#9D3149FF");
            curve.put("line_thickness", 4.0);
            if (editor.layers.size() != 3 || arrowEnd.distance(tip) > 1e-9 || end.distance(mrca) > 1e-9) {
                throw new IllegalStateException("Incomplete edit or failed snap");
            }

            var evidence = new JSONObject(true);
            evidence.put("leaf", "CYP46A1");
            evidence.put("leaf_xy", new double[] {tip.getX(), tip.getY()});
            evidence.put("mrca_tips", new String[] {"CYP21A2", "CYP2C19"});
            evidence.put("mrca_xy", new double[] {mrca.getX(), mrca.getY()});
            evidence.put("arrow_snap_error_px", arrowEnd.distance(tip));
            evidence.put("curve_snap_error_px", end.distance(mrca));
            evidence.put("swing_drag_gestures", 3);
            evidence.put("text_and_line_styles", "fixtures");
            evidence.put("leaf_font", panel.labelFont.getFamily());
            Files.writeString(logs.resolve("editor-events.json"), evidence.toJSONString());
            Files.writeString(logs.resolve("editor-code.R"), FreeShapes.code(editor.layers) + "\n");
            Files.writeString(work.resolve("edited.json"), preview.exportSnapshot());
        } finally {
            preview.disposeInteraction();
        }
    }

    public static void main(String[] args) throws Exception {
        String stage = args[0];
        Path work = Path.of(args[1]);
        Path logs = Path.of(args[2]);
        if (stage.equals("capture")) {
            String base = Files.readString(work.resolve("rect_align.json"));
            SwingUtilities.invokeAndWait(() -> {
                try {
                    edit(base, work, logs);
                } catch (Exception error) {
                    throw new IllegalStateException(error);
                }
            });
            for (String scene : new String[] {"edited", "arch_align", "circ_align"}) {
                render(work, scene);
            }
        } else if (stage.equals("replay")) {
            render(work, "replayed");
        } else {
            throw new IllegalArgumentException("Unknown stage " + stage);
        }
    }
}
