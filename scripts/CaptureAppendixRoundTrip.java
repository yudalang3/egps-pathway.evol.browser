package api.rpython.yytree;

import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONObject;
import com.alibaba.fastjson.parser.Feature;

import javax.imageio.ImageIO;
import javax.swing.SwingUtilities;
import java.awt.Color;
import java.awt.Component;
import java.awt.Container;
import java.awt.Font;
import java.awt.Graphics2D;
import java.awt.datatransfer.Clipboard;
import java.awt.datatransfer.DataFlavor;
import java.awt.geom.Point2D;
import java.awt.image.BufferedImage;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;

/** Exercise the real editor and render its components without showing a desktop window. */
public final class CaptureAppendixRoundTrip {
    public static void main(String[] args) throws Exception {
        Path work = Path.of(args[0]);
        JSONObject scene = JSON.parseObject(Files.readString(work.resolve("base.json")), Feature.OrderedField);
        var preview = new AtomicReference<YyTreePreview>();
        try {
            SwingUtilities.invokeAndWait(() -> {
                try {
                    YyTreePreview.initializeTheme();
                    var panel = new YyTreeBridge.YyTreePanel(scene);
                    panel.prepare();
                    var view = new YyTreePreview(panel);
                    preview.set(view);
                    view.setSize(1256, 1140);
                    layout(view);
                    view.fitToViewport();
                    view.cache.start();
                    edit(view, work);
                } catch (Exception error) {
                    throw new IllegalStateException(error);
                }
            });

            var view = preview.get();
            YyTreeBridge.awaitRendering(view);
            var ready = new AtomicBoolean();
            long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(5);
            while (!ready.get() && System.nanoTime() < deadline) {
                SwingUtilities.invokeAndWait(() -> ready.set(view.editor.copyButton.isEnabled()));
                if (!ready.get()) Thread.sleep(25);
            }
            if (!ready.get()) throw new IllegalStateException("Generated code did not become copyable");

            SwingUtilities.invokeAndWait(() -> {
                try {
                    recordCopy(view.editor, work);
                    var arrow = view.editor.layers.getLast();
                    view.editor.snap(new Point2D.Double(view.canvas.freeShapes.value(arrow, "x2", true),
                            view.canvas.freeShapes.value(arrow, "y2", false)));
                    capture(view, work.resolve("editing_preview.png"));
                } catch (Exception error) {
                    throw new IllegalStateException(error);
                }
            });
        } finally {
            if (preview.get() != null) SwingUtilities.invokeAndWait(preview.get()::disposeInteraction);
        }
    }

    private static void edit(YyTreePreview view, Path work) throws Exception {
        var editor = view.editor;
        // Instantiate the exact editor components without showing a JDialog or using the desktop clipboard.
        var buildDialog = FreeShapeEditor.class.getDeclaredMethod("buildDialog");
        buildDialog.setAccessible(true);
        buildDialog.invoke(editor);
        editor.active = true;
        view.snap.setSelected(true);
        view.hint.setText("Drag shapes to edit · Space + drag to pan · Wheel to zoom");

        Point2D tip = view.canvas.tips.get(view.canvas.named.get("Passeriformes"));
        if (tip == null) throw new IllegalStateException("The annotation target is missing");
        var label = JSON.parseObject("""
            {"type":"text","mode":"pixel","text":"Selected tip","size":25,"locator":"left","gap":0,
             "fill_color":"#A3423CFF","line_color":null,"line_thickness":0,"line_type":"solid"}
            """);
        label.put("x", tip.getX() - 245);
        label.put("y", tip.getY() + 101);
        editor.add(label);

        editor.setTool("arrow");
        FreeShapeEditorTest.drag(view, tip.getX() - 94, tip.getY() + 94, tip.getX() + 2, tip.getY() + 2);
        JSONObject arrow = editor.layers.getLast();
        double endX = view.canvas.freeShapes.value(arrow, "x2", true);
        double endY = view.canvas.freeShapes.value(arrow, "y2", false);
        double error = tip.distance(endX, endY);
        if (editor.layers.size() != 2 || !"arrow".equals(arrow.getString("type")) || error > 1e-9) {
            throw new IllegalStateException("The edit did not snap the arrow to its expected leaf");
        }
        arrow.put("line_color", "#A3423CFF");
        arrow.put("line_thickness", 3.5);
        arrow.put("head_style", "filled");
        editor.setTool("select");

        var evidence = new JSONObject(true);
        evidence.put("target_tip", "Passeriformes");
        evidence.put("snap_error_canvas_pixels", error);
        evidence.put("editor_drag_events", 1);
        evidence.put("example_styles", "Set by the capture driver");
        evidence.put("clipboard", "Private in-process clipboard");
        Files.writeString(work.resolve("editing-check.json"), evidence.toJSONString());
        Files.writeString(work.resolve("edited.json"), view.exportSnapshot());
    }

    private static void recordCopy(FreeShapeEditor editor, Path work) throws Exception {
        Clipboard clipboard = new Clipboard("yytree-appendix");
        editor.copyCode(clipboard);
        String copied = (String) clipboard.getData(DataFlavor.stringFlavor);
        if (!copied.equals(FreeShapes.code(editor.layers))) throw new IllegalStateException("Stale copied code");
        Files.writeString(work.resolve("copied_free_shapes.R"), copied + "\n");
        Container content = editor.dialog.getContentPane();
        content.setSize(1040, 570);
        editor.code.setFont(new Font("Consolas", Font.PLAIN, 14));
        editor.code.setWrapStyleWord(true);
        layout(content);
        capture(content, work.resolve("copy_code.png"));
    }

    private static void layout(Container container) {
        container.doLayout();
        for (Component child : container.getComponents()) {
            if (child instanceof Container nested) layout(nested);
        }
    }

    private static void capture(Component component, Path output) throws Exception {
        var image = new BufferedImage(2 * component.getWidth(), 2 * component.getHeight(), BufferedImage.TYPE_INT_RGB);
        Graphics2D graphics = image.createGraphics();
        try {
            graphics.scale(2, 2);
            graphics.setColor(Color.WHITE);
            graphics.fillRect(0, 0, component.getWidth(), component.getHeight());
            component.printAll(graphics);
        } finally {
            graphics.dispose();
        }
        ImageIO.write(image, "png", output.toFile());
    }
}
