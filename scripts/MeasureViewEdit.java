package api.rpython.yytree;

import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONArray;
import com.alibaba.fastjson.JSONObject;
import com.alibaba.fastjson.parser.Feature;
import com.itextpdf.text.pdf.PdfReader;
import org.apache.poi.xslf.usermodel.XMLSlideShow;
import org.w3c.dom.Element;

import javax.imageio.ImageIO;
import javax.swing.SwingUtilities;
import javax.xml.parsers.DocumentBuilderFactory;
import java.awt.Dimension;
import java.awt.Point;
import java.awt.event.InputEvent;
import java.awt.event.MouseEvent;
import java.awt.geom.Point2D;
import java.awt.image.BufferedImage;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.List;
import java.util.concurrent.atomic.AtomicReference;

/** Measures C5 through the same Swing listeners, serializer and exporter as the preview. */
public final class MeasureViewEdit {
    private static final Dimension VIEWPORT = new Dimension(860, 620);
    private static final Dimension CANVAS = new Dimension(1000, 800);
    private static final double SNAP_TOLERANCE = 1e-9;
    private static final List<String> MODES = List.of("percent", "relative", "pixel");

    public static void main(String[] args) throws Exception {
        Path work = Path.of(args[1]);
        Path logs = Path.of(args[2]);
        switch (args[0]) {
            case "capture" -> capture(work, logs);
            case "verify" -> verify(work, logs);
            default -> throw new IllegalArgumentException("Unknown stage: " + args[0]);
        }
    }

    private static void capture(Path work, Path logs) throws Exception {
        SwingUtilities.invokeAndWait(YyTreePreview::initializeTheme);
        String base = Files.readString(work.resolve("base.json"));
        var bridge = new YyTreeBridge();
        JSONArray trials = new JSONArray();
        for (double zoom : new double[]{1.0, 1.25, 1.50}) {
            for (Point offset : List.of(new Point(), new Point(48, 36), new Point(96, 72))) {
                String id = "z" + (int) (100 * zoom) + "-p" + offset.x + "-" + offset.y;
                var panel = new AtomicReference<YyTreeBridge.YyTreePanel>();
                var trial = new AtomicReference<Trial>();
                SwingUtilities.invokeAndWait(() -> panel.set(new YyTreeBridge.YyTreePanel(parse(base))));
                panel.get().prepare();
                SwingUtilities.invokeAndWait(() -> trial.set(edit(panel.get(), zoom, offset, id)));
                trials.add(trial.get().metrics());
                Files.writeString(logs.resolve("events.json"), JSON.toJSONString(trials, true));
                String snapshot = trial.get().snapshot();
                Files.writeString(work.resolve(id + "-snapshot.json"), snapshot);
                for (String mode : MODES) {
                    JSONObject layer = FreeShapes.copy(trial.get().arrow());
                    if (!mode.equals(layer.getString("mode"))) panel.get().freeShapes.mode(layer, mode);
                    Files.writeString(logs.resolve(id + "-" + mode + ".R"), FreeShapes.code(List.of(layer)) + "\n");
                }
                bridge.renderPng(snapshot, work.resolve(id + "-snapshot.png").toString());
                for (String ext : List.of("svg", "pdf", "pptx")) {
                    bridge.exportPlot(snapshot, work.resolve(id + "." + ext).toString());
                }
                System.out.println(id + " captured");
            }
        }
    }

    private record Trial(String snapshot, JSONObject arrow, JSONObject metrics) { }

    private static Trial edit(YyTreeBridge.YyTreePanel panel, double zoom, Point offset, String id) {
        var preview = new YyTreePreview(panel);
        try {
            var viewport = preview.scroll.getViewport();
            viewport.setExtentSize(VIEWPORT);
            preview.fitToViewport();
            preview.captureInitialScale();
            double initial = panel.zoom;
            String before = panel.scene.toJSONString();
            preview.widthPercent.setValue(100 * zoom / initial);
            require(Math.abs(panel.zoom - zoom) < 1e-12, id + ": zoom control missed target");
            viewport.setViewPosition(new Point()); // Start the same pan gesture from the top left.
            preview.editor.active = true;
            Point press = new Point(VIEWPORT.width / 2, VIEWPORT.height / 2);
            drag(preview, press, new Point(press.x - offset.x, press.y - offset.y), MouseEvent.BUTTON2);
            require(viewport.getViewPosition().equals(offset), id + ": pan gesture missed target");
            require(viewport.getExtentSize().equals(VIEWPORT), id + ": viewport changed size");
            require(before.equals(preview.exportSnapshot()), id + ": navigation changed the base scene");

            var mrcaNode = panel.mrca("A", "B");
            var leafNode = panel.named.get("B");
            var mrca = preview.nodePoints.stream().filter(node -> node.node() == mrcaNode).findFirst().orElseThrow();
            var leaf = preview.nodePoints.stream().filter(node -> node.node() == leafNode).findFirst().orElseThrow();
            Point2D mrcaTarget = new Point2D.Double(mrcaNode.getXSelf(), mrcaNode.getYSelf());
            Point2D leafTarget = panel.tips.get(leafNode);
            Point nearMrca = shifted(screen(preview, mrcaTarget), 5, 4);
            Point nearLeaf = shifted(screen(preview, leafTarget), 5, 4);
            Point outsideLeaf = shifted(screen(preview, leafTarget), -37, 19);
            require(viewport.contains(nearMrca) && viewport.contains(nearLeaf) && viewport.contains(outsideLeaf),
                    id + ": an input point was outside the viewport");
            var editor = preview.editor;
            preview.snap.setSelected(true);
            editor.setTool("arrow");
            drag(preview, nearMrca, outsideLeaf, MouseEvent.BUTTON1);
            require(editor.layers.size() == 1, id + ": the arrow was not created");
            Point2D beforeHandle = endpoint(panel, editor.layers.getFirst(), 2);
            require(beforeHandle.distance(leafTarget) * zoom > 12, id + ": endpoint was already in snap range");
            drag(preview, screen(preview, beforeHandle), nearLeaf, MouseEvent.BUTTON1);
            JSONObject arrow = FreeShapes.copy(editor.layers.getFirst());
            String snapshot = preview.exportSnapshot();
            Point2D observedStart = endpoint(panel, arrow, 1), observedEnd = endpoint(panel, arrow, 2);
            double startError = observedStart.distance(mrcaTarget), endError = observedEnd.distance(leafTarget);

            preview.snap.setSelected(false);
            drag(preview, screen(preview, observedEnd), nearLeaf, MouseEvent.BUTTON1);
            Point2D unsnapped = endpoint(panel, editor.layers.getFirst(), 2);
            Point input = SwingUtilities.convertPoint(viewport, nearLeaf, panel);
            double unsnappedError = unsnapped.distance(input.x / zoom, input.y / zoom);

            require(before.equals(panel.scene.toJSONString()), id + ": editing changed the base scene");
            require(startError <= SNAP_TOLERANCE && endError <= SNAP_TOLERANCE, id + ": node snap error");
            require(unsnappedError <= SNAP_TOLERANCE && unsnapped.distance(leafTarget) > 1,
                    id + ": snap-disabled control was not distinguished from snapping");

            JSONObject metrics = new JSONObject(true);
            metrics.put("id", id);
            metrics.put("zoom", panel.zoom);
            metrics.put("first_fit_zoom", initial);
            metrics.put("display_percent", preview.scalePercent());
            metrics.put("viewport", List.of(VIEWPORT.width, VIEWPORT.height));
            metrics.put("offset", List.of(offset.x, offset.y));
            metrics.put("mrca_node", mrca.id());
            metrics.put("leaf_node", leaf.id());
            metrics.put("mrca_click_view", List.of(nearMrca.x, nearMrca.y));
            metrics.put("leaf_drag_view", List.of(nearLeaf.x, nearLeaf.y));
            metrics.put("initial_endpoint", coordinates(beforeHandle));
            metrics.put("mrca_reference", coordinates(mrcaTarget));
            metrics.put("leaf_reference", coordinates(leafTarget));
            metrics.put("snapped_start", coordinates(observedStart));
            metrics.put("snapped_end", coordinates(observedEnd));
            metrics.put("start_error_px", startError);
            metrics.put("end_error_px", endError);
            metrics.put("snap_off_end", coordinates(unsnapped));
            metrics.put("snap_off_mouse_error_px", unsnappedError);
            metrics.put("snap_off_node_distance_px", unsnapped.distance(leafTarget));
            return new Trial(snapshot, arrow, metrics);
        } finally {
            preview.disposeInteraction();
        }
    }

    private static Point shifted(Point point, int dx, int dy) {
        return new Point(point.x + dx, point.y + dy);
    }

    private static Point screen(YyTreePreview preview, Point2D logical) {
        Point canvasPoint = new Point((int) Math.round(logical.getX() * preview.canvas.zoom),
                (int) Math.round(logical.getY() * preview.canvas.zoom));
        return SwingUtilities.convertPoint(preview.canvas, canvasPoint, preview.scroll.getViewport());
    }

    private static void drag(YyTreePreview preview, Point from, Point to, int button) {
        int mask = InputEvent.getMaskForButton(button);
        mouse(preview, MouseEvent.MOUSE_PRESSED, from, mask, button);
        mouse(preview, MouseEvent.MOUSE_DRAGGED, to, mask, MouseEvent.NOBUTTON);
        mouse(preview, MouseEvent.MOUSE_RELEASED, to, 0, button);
    }

    private static void mouse(YyTreePreview preview, int type, Point viewPoint, int mask, int button) {
        Point point = SwingUtilities.convertPoint(preview.scroll.getViewport(), viewPoint, preview.canvas);
        preview.canvas.dispatchEvent(new MouseEvent(preview.canvas, type, 0, mask, point.x, point.y, 1, false, button));
    }

    private static Point2D endpoint(YyTreeBridge.YyTreePanel panel, JSONObject arrow, int endpoint) {
        return new Point2D.Double(panel.freeShapes.value(arrow, "x" + endpoint, true),
                panel.freeShapes.value(arrow, "y" + endpoint, false));
    }

    private static List<Double> coordinates(Point2D point) {
        return List.of(point.getX(), point.getY());
    }

    private static void verify(Path work, Path logs) throws Exception {
        JSONArray trials = JSON.parseArray(Files.readString(logs.resolve("events.json")));
        require(trials.size() == 9, "Expected all 9 view conditions");
        var bridge = new YyTreeBridge();
        StringBuilder dimensions = new StringBuilder("scenario\tformat\tunit\twidth\theight\tviewBox\n");
        StringBuilder pixels = new StringBuilder("scenario\tmode\tmean_abs_rgb_diff\tmax_channel_diff\tbyte_equal\n");
        for (int i = 0; i < trials.size(); i++) {
            String id = trials.getJSONObject(i).getString("id");
            Path referencePath = work.resolve(id + "-snapshot.png");
            BufferedImage reference = ImageIO.read(referencePath.toFile());
            size(dimensions, id, "snapshot PNG", "px", reference.getWidth(), reference.getHeight(), "");

            var factory = DocumentBuilderFactory.newInstance();
            factory.setFeature("http://apache.org/xml/features/nonvalidating/load-external-dtd", false);
            factory.setFeature("http://xml.org/sax/features/external-general-entities", false);
            factory.setFeature("http://xml.org/sax/features/external-parameter-entities", false);
            Element svg = factory.newDocumentBuilder().parse(work.resolve(id + ".svg").toFile()).getDocumentElement();
            String viewBox = svg.getAttribute("viewBox");
            if (!viewBox.isEmpty()) {
                require(Arrays.equals(Arrays.stream(viewBox.trim().split("[ ,]+")).mapToDouble(Double::parseDouble).toArray(),
                        new double[]{0, 0, CANVAS.width, CANVAS.height}), id + ": SVG viewBox mismatch");
            }
            size(dimensions, id, "SVG", "px", svgLength(svg, "width"), svgLength(svg, "height"), viewBox);
            var pdf = new PdfReader(work.resolve(id + ".pdf").toString());
            try {
                require(pdf.getNumberOfPages() == 1, id + ": unexpected PDF page count");
                var box = pdf.getPageSize(1);
                size(dimensions, id, "PDF MediaBox", "pt", box.getWidth(), box.getHeight(), "");
            } finally {
                pdf.close();
            }
            try (var stream = Files.newInputStream(work.resolve(id + ".pptx")); var pptx = new XMLSlideShow(stream)) {
                require(pptx.getSlides().size() == 1, id + ": unexpected PPTX slide count");
                var slide = pptx.getCTPresentation().getSldSz();
                long emuPerPoint = org.apache.poi.util.Units.EMU_PER_POINT;
                size(dimensions, id, "PPTX slide", "EMU", slide.getCx(), slide.getCy(), "", emuPerPoint);
            }

            for (String mode : MODES) {
                Path replay = work.resolve(id + "-" + mode + ".png");
                bridge.renderPng(Files.readString(work.resolve(id + "-" + mode + ".json")), replay.toString());
                BufferedImage rendered = ImageIO.read(replay.toFile());
                size(dimensions, id, "replay PNG " + mode, "px", rendered.getWidth(), rendered.getHeight(), "");
                PixelDiff diff = compare(reference, rendered);
                boolean identical = Files.mismatch(referencePath, replay) < 0;
                pixels.append(id).append('\t').append(mode).append('\t').append(diff.mean()).append('\t')
                        .append(diff.max()).append('\t').append(identical).append('\n');
                require(diff.mean() <= 1e-4 && diff.max() <= 2, id + ": replay PNG pixels differ in " + mode);
            }
            Files.writeString(logs.resolve("export-dimensions.tsv"), dimensions);
            Files.writeString(logs.resolve("pixel-comparisons.tsv"), pixels);
        }
        System.out.println("9 sets of export dimensions and 27 replay PNG comparisons passed.");
    }

    private static double svgLength(Element svg, String attribute) {
        return Double.parseDouble(svg.getAttribute(attribute).replaceFirst("px$", ""));
    }

    private static void size(StringBuilder log, String id, String format, String unit, double width, double height, String viewBox) {
        size(log, id, format, unit, width, height, viewBox, 1);
    }

    private static void size(StringBuilder log, String id, String format, String unit, double width, double height,
                             String viewBox, long factor) {
        log.append(id).append('\t').append(format).append('\t').append(unit).append('\t').append((long) width)
                .append('\t').append((long) height).append('\t').append(viewBox).append('\n');
        require(width == CANVAS.width * factor && height == CANVAS.height * factor, id + ": wrong " + format + " dimensions");
    }

    private record PixelDiff(double mean, int max) { }

    private static PixelDiff compare(BufferedImage left, BufferedImage right) {
        long total = 0;
        int max = 0;
        int width = left.getWidth(), height = left.getHeight();
        for (int y = 0; y < height; y++) {
            int[] a = left.getRGB(0, y, width, 1, null, 0, width);
            int[] b = right.getRGB(0, y, width, 1, null, 0, width);
            for (int x = 0; x < width; x++) {
                for (int shift = 0; shift <= 16; shift += 8) {
                    int diff = Math.abs(((a[x] >> shift) & 0xff) - ((b[x] >> shift) & 0xff));
                    total += diff;
                    max = Math.max(max, diff);
                }
            }
        }
        return new PixelDiff(total / (3.0 * 255 * width * height), max);
    }

    private static JSONObject parse(String json) {
        return JSON.parseObject(json, Feature.OrderedField);
    }

    private static void require(boolean condition, String message) {
        if (!condition) throw new IllegalStateException(message);
    }
}
