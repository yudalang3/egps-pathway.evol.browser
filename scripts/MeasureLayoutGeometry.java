package api.rpython.yytree;

import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONObject;
import com.alibaba.fastjson.parser.Feature;
import egps2.frame.gui.EGPSMainGuiUtil;
import module.evolview.model.tree.GraphicsNode;
import module.evolview.phylotree.visualization.layout.TipLabelGeometry;
import org.apache.batik.svggen.SVGGraphics2D;
import org.w3c.dom.Document;

import javax.swing.SwingUtilities;
import javax.xml.parsers.DocumentBuilderFactory;
import java.awt.BasicStroke;
import java.awt.FontMetrics;
import java.awt.Shape;
import java.awt.geom.AffineTransform;
import java.awt.geom.Area;
import java.awt.geom.PathIterator;
import java.awt.geom.Rectangle2D;
import java.awt.image.BufferedImage;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;

/** Measures unclipped drawing primitives from the yytree production renderer. */
public class MeasureLayoutGeometry {
    private static final double MIN_AREA = 0.25;
    private static final double FLATNESS = 0.01;
    private static final String KEY = "size\tlayout\tratio";
    private static final String DIMS = "\ts\twidth\theight";
    private static final String[] GROUPS = {"labels", "tracks", "branches", "dashes"};
    private static final String[] PAIRS = {"ll", "lt", "lb", "ld", "tt", "tb", "td"};
    private static final int METRIC_COLUMNS = 1 + 3 * GROUPS.length + 2 * PAIRS.length;
    private static final String[] RATIOS = {"wide", "square", "tall"};
    private static final int[][] FACTORS = {{16, 9}, {12, 12}, {9, 16}};

    private static final class Primitive {
        final int id;
        final Shape shape;
        final Rectangle2D bounds;
        private Area area;

        Primitive(int id, Shape shape) {
            this.id = id;
            this.shape = shape;
            this.bounds = shape.getBounds2D();
        }

        Area copyArea() {
            if (area == null) area = new Area(shape);
            return (Area) area.clone();
        }
    }

    private static final class RecordingGraphics extends SVGGraphics2D {
        final List<Primitive> branches = new ArrayList<>();
        final List<Primitive> dashes = new ArrayList<>();
        final List<Primitive> tracks = new ArrayList<>();

        RecordingGraphics(Document document) {
            super(document);
        }

        @Override public void draw(Shape shape) {
            BasicStroke stroke = (BasicStroke) getStroke();
            add(stroke.getDashArray() == null ? branches : dashes,
                getTransform().createTransformedShape(stroke.createStrokedShape(shape)));
        }

        @Override public void fill(Shape shape) {
            add(tracks, getTransform().createTransformedShape(shape));
        }
    }

    private static void add(List<Primitive> primitives, Shape shape) {
        primitives.add(new Primitive(primitives.size() + 1, shape));
    }

    private static double area(Area shape) {
        double[] point = new double[6];
        double firstX = 0, firstY = 0, lastX = 0, lastY = 0, twiceArea = 0;
        for (PathIterator path = shape.getPathIterator(null, FLATNESS); !path.isDone(); path.next()) {
            switch (path.currentSegment(point)) {
                case PathIterator.SEG_MOVETO -> {
                    firstX = point[0];
                    firstY = point[1];
                    lastX = 0;
                    lastY = 0;
                }
                case PathIterator.SEG_LINETO -> {
                    double x = point[0] - firstX, y = point[1] - firstY;
                    twiceArea += lastX * y - lastY * x;
                    lastX = x;
                    lastY = y;
                }
                case PathIterator.SEG_CLOSE -> { }
                default -> throw new IllegalStateException("Curve was not flattened");
            }
        }
        return Math.abs(twiceArea) / 2;
    }

    private static double intersection(Primitive a, Primitive b) {
        double width = Math.min(a.bounds.getMaxX(), b.bounds.getMaxX())
            - Math.max(a.bounds.getMinX(), b.bounds.getMinX());
        double height = Math.min(a.bounds.getMaxY(), b.bounds.getMaxY())
            - Math.max(a.bounds.getMinY(), b.bounds.getMinY());
        if (width <= 0 || height <= 0 || width * height <= MIN_AREA) return 0;
        Area intersection = a.copyArea();
        if (b.area == null) b.area = new Area(b.shape);
        intersection.intersect(b.area);
        return area(intersection);
    }

    private static boolean nonHorizontal(double degrees) {
        return Math.abs(Math.IEEEremainder(degrees, 180)) > 1;
    }

    private static void validateFixtures() {
        Primitive base = new Primitive(1, new Rectangle2D.Double(0, 0, 4, 4));
        Primitive touching = new Primitive(2, new Rectangle2D.Double(4, 0, 4, 4));
        Primitive overlapping = new Primitive(3, new Rectangle2D.Double(3, 2, 4, 4));
        Shape tilted = AffineTransform.getRotateInstance(Math.PI / 4).createTransformedShape(base.shape);
        Area outside = overlapping.copyArea();
        outside.subtract(new Area(new Rectangle2D.Double(0, 0, 5, 5)));
        if (intersection(base, touching) != 0 || intersection(base, overlapping) != 2
                || Math.abs(area(new Area(tilted)) - 16) > 1e-8 || area(outside) != 10
                || nonHorizontal(-180) || nonHorizontal(1) || !nonHorizontal(-45)) {
            throw new AssertionError("Geometry fixture mismatch");
        }
        System.out.println("Passed area, contact, intersection, clipping and rotation fixtures.");
    }

    private record Trial(String status, List<Object> data) {
        void write(PrintWriter table, String key, int s, int width, int height) {
            row(table, key, s, width, height, status, String.join("\t", data.stream().map(Object::toString).toList()));
        }
    }

    private static void row(PrintWriter table, Object... values) {
        for (int i = 0; i < values.length; i++) {
            if (i > 0) table.print('\t');
            table.print(values[i]);
        }
        table.println();
    }

    private static final class Evaluation {
        final Path work;
        final Document document;
        final PrintWriter angles, events, errors;

        Evaluation(Path work, PrintWriter angles, PrintWriter events, PrintWriter errors) throws Exception {
            this.work = work;
            this.angles = angles;
            this.events = events;
            this.errors = errors;
            document = DocumentBuilderFactory.newInstance().newDocumentBuilder().newDocument();
        }

        Trial measure(JSONObject scene, String key, int size, int width, int height,
                      List<String> expectedOrder, boolean detail) throws Exception {
            try {
                return geometry(scene, key, size, width, height, expectedOrder, detail);
            } catch (IllegalArgumentException error) {
                if (error.getMessage() != null && error.getMessage().startsWith("Cannot fit labels and tracks")) {
                    return new Trial("cannot_fit", java.util.Collections.nCopies(METRIC_COLUMNS, "NA"));
                }
                throw error;
            }
        }

        private Trial geometry(JSONObject scene, String key, int size, int width, int height,
                               List<String> expectedOrder, boolean detail) throws Exception {
            scene.getJSONObject("canvas").put("width", width);
            scene.getJSONObject("canvas").put("height", height);
            var panel = new YyTreeBridge.YyTreePanel(scene);
            panel.prepare();
            if (!panel.labelFont.getFamily(Locale.ROOT).equals("Arial") || panel.labelFont.getSize2D() != 12f)
                throw new IllegalStateException("Unexpected font: " + panel.labelFont);
            if (!panel.leaves.stream().map(GraphicsNode::getName).toList().equals(expectedOrder))
                throw new IllegalStateException("Unexpected leaf order");
            for (Object edgeValue : scene.getJSONObject("tree").getJSONArray("edges")) {
                var edge = (com.alibaba.fastjson.JSONArray) edgeValue;
                var child = panel.nodes.get(edge.getIntValue(1));
                if (child.getRealBranchLength() != edge.getDoubleValue(2))
                    throw new IllegalStateException("Drawing changed a real branch length");
            }
            var graphics = new BufferedImage(1, 1, BufferedImage.TYPE_INT_ARGB).createGraphics();
            EGPSMainGuiUtil.setupHighQualityRendering(graphics);
            graphics.setRenderingHint(java.awt.RenderingHints.KEY_TEXT_ANTIALIASING,
                                      java.awt.RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
            FontMetrics metrics = graphics.getFontMetrics(panel.labelFont);
            graphics.dispose();
            List<Primitive> labels = new ArrayList<>();
            int rotated = 0;
            for (GraphicsNode leaf : panel.leaves) {
                double degrees = 0;
                if (panel.code <= 2) {
                    add(labels, panel.labelBounds(leaf, metrics));
                } else {
                    TipLabelGeometry placement = panel.code <= 4 ? panel.circularLabelGeometry(leaf, metrics)
                        : panel.archLabelGeometry(leaf, metrics);
                    var tip = panel.tips.get(leaf);
                    add(labels, placement.boundsAt(tip.x, tip.y));
                    degrees = Math.toDegrees(placement.rotation());
                }
                boolean tilted = nonHorizontal(degrees);
                if (tilted) rotated++;
                if (detail) {
                    Rectangle2D bounds = labels.getLast().bounds;
                    row(angles, key, labels.size(), leaf.getName(), degrees, tilted, bounds.getX(),
                        bounds.getY(), bounds.getWidth(), bounds.getHeight());
                }
            }
            var recorder = new RecordingGraphics(document);
            panel.drawTree(recorder);
            panel.drawTracks(recorder);
            recorder.dispose();
            if (labels.size() != size || recorder.tracks.size() != size * 2)
                throw new IllegalStateException("Missing label or annotation cell");
            var groups = List.of(labels, recorder.tracks, recorder.branches, recorder.dashes);
            var canvas = new Rectangle2D.Double(0, 0, width, height);
            List<Object> data = new ArrayList<>();
            data.add(rotated);
            boolean fits = true;
            for (int group = 0; group < groups.size(); group++) {
                int clipped = 0;
                double clippedArea = 0;
                for (Primitive primitive : groups.get(group)) {
                    if (canvas.contains(primitive.bounds)) continue;
                    Area outside = primitive.copyArea();
                    outside.subtract(new Area(canvas));
                    double amount = area(outside);
                    if (amount <= MIN_AREA) continue;
                    clipped++;
                    clippedArea += amount;
                    if (detail) row(events, key, "clip_" + GROUPS[group], primitive.id, 0, amount);
                }
                fits &= clipped == 0;
                data.add(groups.get(group).size());
                data.add(clipped);
                data.add(clippedArea);
            }
            int[][] pairIndices = {{0, 0}, {0, 1}, {0, 2}, {0, 3}, {1, 1}, {1, 2}, {1, 3}};
            var sorted = groups.stream()
                .map(group -> group.stream().sorted(Comparator.comparingDouble(p -> p.bounds.getMinX())).toList())
                .toList();
            for (int index = 0; index < PAIRS.length; index++) {
                int first = pairIndices[index][0], second = pairIndices[index][1];
                boolean[] affected = new boolean[groups.get(first).size() + 1];
                int pairs = 0;
                for (Primitive a : groups.get(first)) {
                    for (Primitive b : sorted.get(second)) {
                        if (b.bounds.getMinX() >= a.bounds.getMaxX()) break;
                        if (first == second && a.id >= b.id) continue;
                        double amount = intersection(a, b);
                        if (amount <= MIN_AREA) continue;
                        pairs++;
                        affected[a.id] = true;
                        if (first == second) affected[b.id] = true;
                        if (detail) row(events, key, PAIRS[index], a.id, b.id, amount);
                    }
                }
                int involved = 0;
                for (boolean value : affected) if (value) involved++;
                data.add(pairs);
                data.add(involved);
                fits &= pairs == 0;
            }
            return new Trial(fits ? "pass" : "conflict", data);
        }

        Trial retry(JSONObject scene, String key, int size, int width, int height,
                    List<String> order, boolean detail) throws Exception {
            // A failed detailed measurement may leave partial rows, so fail the run instead.
            if (detail) return measure(scene, key, size, width, height, order, true);
            for (int attempt = 1; attempt <= 3; attempt++) {
                try {
                    return measure(scene, key, size, width, height, order, false);
                } catch (Exception error) {
                    row(errors, key, width, height, attempt, error.getClass().getSimpleName(),
                        String.valueOf(error.getMessage()).replaceAll("[\t\r\n]+", " "));
                }
            }
            return new Trial("error", java.util.Collections.nCopies(METRIC_COLUMNS, "NA"));
        }

        void run(Path logs, PrintWriter fixed, PrintWriter search, PrintWriter minima) throws Exception {
            List<Path> scenes;
            try (var files = Files.list(work)) {
                scenes = files.filter(path -> path.toString().endsWith(".json")).sorted().toList();
            }
            if (scenes.size() != 21) throw new IllegalStateException("Expected 21 scene definitions");
            for (Path path : scenes) {
                String[] name = path.getFileName().toString().replace(".json", "").split("_", 2);
                int size = Integer.parseInt(name[0]);
                String layout = name[1];
                JSONObject scene = JSON.parseObject(Files.readString(path), Feature.OrderedField);
                List<String> order = Files.readAllLines(logs.resolve("annotations-" + size + ".tsv")).stream()
                    .skip(1).map(line -> line.split("\t", 2)[0]).toList();
                for (int ratio = 0; ratio < RATIOS.length; ratio++) {
                    String key = String.join("\t", name[0], layout, RATIOS[ratio]);
                    int x = FACTORS[ratio][0], y = FACTORS[ratio][1];
                    Trial base = retry(scene, key, size, 100 * x, 100 * y, order, true);
                    base.write(fixed, key, 100, 100 * x, 100 * y);
                    if (layout.equals("arch") && size == 57 || layout.equals("fan180") && size == 193 && ratio == 0
                            || layout.equals("rect_align") && size == 23 && ratio == 2) {
                        Trial repeat = measure(scene, key, size, 100 * x, 100 * y, order, false);
                        if (!repeat.equals(base)) throw new IllegalStateException("Metrics drifted in " + key);
                        String filename = key.replace('\t', '-');
                        String json = scene.toJSONString();
                        var bridge = new YyTreeBridge();
                        bridge.renderPng(json, work.resolve(filename + ".png").toString());
                        bridge.exportPlot(json, work.resolve(filename + ".svg").toString());
                    }
                    boolean error = false;
                    int firstPass = 0;
                    for (int s = 16; s <= 384; s += 4) {
                        Trial trial = retry(scene, key, size, s * x, s * y, order, false);
                        trial.write(search, key, s, s * x, s * y);
                        error |= trial.status.equals("error");
                        if (!trial.status.equals("pass")) continue;
                        firstPass = s;
                        break;
                    }
                    String status = error ? "unconfirmed" : firstPass == 0 ? "above_grid" : "minimum";
                    if (firstPass == 0) row(minima, key, "NA", "NA", "NA", status, "NA");
                    else row(minima, key, firstPass, x * firstPass, y * firstPass, status, 144 * firstPass * firstPass);
                    System.out.println(key + "\t" + base.status + "\t" + status + "\t" + firstPass);
                    fixed.flush();
                    search.flush();
                    minima.flush();
                }
            }
        }
    }

    private static PrintWriter open(Path logs, String name, String header) throws Exception {
        PrintWriter writer = new PrintWriter(logs.resolve(name).toFile(), StandardCharsets.UTF_8);
        writer.println(header);
        return writer;
    }

    public static void main(String[] args) throws Exception {
        validateFixtures();
        Path work = Path.of(args[0]), logs = Path.of(args[1]);
        String header = KEY + DIMS + "\tstatus\tnonhorizontal_n";
        for (String group : GROUPS) header += "\t" + group + "_n\t" + group + "_clip_n\t" + group + "_clip_area";
        for (String pair : PAIRS) header += "\t" + pair + "_pairs\t" + pair + "_affected";
        try (var fixed = open(logs, "fixed.tsv", header);
             var search = open(logs, "area-search.tsv", header);
             var minima = open(logs, "minima.tsv", KEY + DIMS + "\tstatus\tarea");
             var angles = open(logs, "fixed-labels.tsv", KEY + "\tleaf_id\tleaf\tdegrees\tnonhorizontal\tx\ty\twidth\theight");
             var events = open(logs, "fixed-events.tsv", KEY + "\tmetric\tfirst_id\tsecond_id\tarea");
             var errors = open(logs, "errors.tsv", KEY + "\twidth\theight\tattempt\tclass\tmessage")) {
            var evaluation = new Evaluation(work, angles, events, errors);
            SwingUtilities.invokeAndWait(() -> {
                try {
                    evaluation.run(logs, fixed, search, minima);
                } catch (Exception error) {
                    throw new IllegalStateException("Evaluation did not finish", error);
                }
            });
            for (PrintWriter writer : List.of(fixed, search, minima, angles, events, errors)) {
                if (writer.checkError()) throw new IllegalStateException("Cannot write a result table");
            }
        }
    }
}
