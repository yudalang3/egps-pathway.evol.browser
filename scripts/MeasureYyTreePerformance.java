package api.rpython.yytree;

import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONArray;
import com.alibaba.fastjson.JSONObject;
import com.alibaba.fastjson.parser.Feature;
import com.formdev.flatlaf.FlatLightLaf;

import javax.swing.SwingUtilities;
import javax.swing.UIManager;
import java.awt.Dimension;
import java.awt.Point;
import java.awt.Rectangle;
import java.awt.event.MouseEvent;
import java.awt.event.MouseWheelEvent;
import java.awt.image.BufferedImage;
import java.lang.management.ManagementFactory;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/** Stage timings and cache counters on the production preview, without a top-level window. */
public final class MeasureYyTreePerformance {
    private static final Dimension VIEWPORT = new Dimension(1000, 700);
    private static final int HOVERS = 20;
    private static final int CACHE_PAINTS = 20;
    private final JSONArray timings = new JSONArray();
    private final JSONArray memory = new JSONArray();
    private final AtomicReference<YyTreePreview> preview = new AtomicReference<>();

    public static void main(String[] args) throws Exception {
        new MeasureYyTreePerformance().run(Path.of(args[0]), Path.of(args[1]), Integer.parseInt(args[2]));
    }

    private void run(Path input, Path output, int expectedLeaves) throws Exception {
        BufferedImage frame = new BufferedImage(VIEWPORT.width, VIEWPORT.height, BufferedImage.TYPE_INT_RGB);
        String json = Files.readString(input);
        memory("baseline");

        long start = System.nanoTime();
        SwingUtilities.invokeAndWait(YyTreePreview::initializeTheme);
        timed("first_theme_setup", 1, System.nanoTime() - start, 0);
        require(UIManager.getLookAndFeel() instanceof FlatLightLaf, "Production FlatLaf theme was not installed");
        start = System.nanoTime();
        var scene = JSON.parseObject(json, Feature.OrderedField);
        var panelRef = new AtomicReference<YyTreeBridge.YyTreePanel>();
        SwingUtilities.invokeAndWait(() -> panelRef.set(new YyTreeBridge.YyTreePanel(scene)));
        timed("parse_and_construct", 1, System.nanoTime() - start, 0);
        var panel = panelRef.get();
        start = System.nanoTime();
        panel.prepare();
        timed("first_prepare_layout", 1, System.nanoTime() - start, 0);
        require(panel.leaves.size() == expectedLeaves, "Loaded an unexpected number of leaves");
        memory("after_layout");

        try {
            var first = new AtomicReference<RenderWait>();
            SwingUtilities.invokeAndWait(() -> {
                long setupStarted = System.nanoTime();
                var view = new YyTreePreview(panel);
                preview.set(view);
                view.scroll.getViewport().setExtentSize(VIEWPORT);
                view.fitToViewport();
                require(view.canvas.getWidth() > 0 && view.canvas.getHeight() > 0, "Canvas did not acquire a size");
                require(view.scroll.getViewport().getExtentSize().equals(VIEWPORT), "Viewport size changed");
                timed("preview_setup", 1, System.nanoTime() - setupStarted, 0);
                long cacheStarted = System.nanoTime();
                view.cache.start();
                first.set(new RenderWait(cacheStarted, 0, timedReady(view)));
            });
            finish(first.get(), "first_cache_ready", 1);
            SwingUtilities.invokeAndWait(() -> {
                var view = preview.get();
                int before = draws(view);
                require(before >= 2, "Initial cache did not draw both overview and viewport");
                long paintStarted = System.nanoTime();
                paint(view, frame);
                timed("first_cached_paint", 1, System.nanoTime() - paintStarted, draws(view) - before);
            });
            memory("after_first_cache_and_paint");

            for (int step = 1; step <= 4; step++) {
                int sample = step;
                var waiting = new AtomicReference<RenderWait>();
                SwingUtilities.invokeAndWait(() -> waiting.set(zoom(preview.get(), frame, sample)));
                finish(waiting.get(), "zoom_cache_ready", sample);
            }
            SwingUtilities.invokeAndWait(() -> stableView(preview.get(), frame));
            memory("after_interaction");
        } finally {
            if (preview.get() != null) SwingUtilities.invokeAndWait(preview.get()::disposeInteraction);
            frame.flush();
        }

        JSONObject report = new JSONObject(true);
        report.put("pid", ProcessHandle.current().pid());
        report.put("leaves", panel.leaves.size());
        report.put("java", System.getProperty("java.version"));
        report.put("preview_theme", UIManager.getLookAndFeel().getName());
        report.put("max_heap_bytes", Runtime.getRuntime().maxMemory());
        report.put("bridge_workload_args", ManagementFactory.getRuntimeMXBean().getInputArguments());
        report.put("timings", timings);
        report.put("memory", memory);
        Files.writeString(output, JSON.toJSONString(report, true));
    }

    private static CompletableFuture<Long> timedReady(YyTreePreview view) {
        return view.cache.ready.thenApply(ignored -> System.nanoTime());
    }

    private record RenderWait(long start, int drawsBefore, CompletableFuture<Long> ready) { }

    private void finish(RenderWait waiting, String phase, int sample) throws Exception {
        long ready = waiting.ready().get(30, TimeUnit.SECONDS);
        SwingUtilities.invokeAndWait(() -> {
            var view = preview.get();
            require(view.cache.isCurrent(), phase + ": completed cache was not current");
            int redraws = draws(view) - waiting.drawsBefore();
            require(redraws >= 1, phase + ": no new cache draw observed");
            timed(phase, sample, ready - waiting.start(), redraws);
        });
    }

    private RenderWait zoom(YyTreePreview view, BufferedImage frame, int sample) {
        Rectangle visible = view.scroll.getViewport().getViewRect();
        int direction = sample % 2 == 1 ? -1 : 1;
        MouseWheelEvent event = new MouseWheelEvent(view.canvas, MouseEvent.MOUSE_WHEEL, 0, 0,
                visible.x + visible.width / 2, visible.y + visible.height / 2,
                0, false, MouseWheelEvent.WHEEL_UNIT_SCROLL, 1, direction);
        require(view.cache.isCurrent(), "Zoom started with a stale cache");
        int before = draws(view);
        double initialZoom = view.canvas.zoom;
        long started = System.nanoTime();
        view.canvas.dispatchEvent(event);
        long handled = System.nanoTime();
        require(view.canvas.zoom != initialZoom && !view.cache.isCurrent(), "Wheel did not invalidate the view");
        CompletableFuture<Long> ready = timedReady(view);
        paint(view, frame);
        timed("zoom_handler", sample, handled - started, 0);
        timed("zoom_immediate_paint", sample, System.nanoTime() - started, draws(view) - before);
        return new RenderWait(started, before, ready);
    }

    private void stableView(YyTreePreview view, BufferedImage frame) {
        require(view.cache.isCurrent(), "Stable-view tests require a current cache");
        Rectangle visible = view.scroll.getViewport().getViewRect();
        double zoom = view.canvas.zoom;
        List<Point> positions = view.nodePoints.stream()
                .filter(node -> node.node().getChildCount() == 0)
                .map(node -> new Point((int) Math.round(node.x() * zoom), (int) Math.round(node.y() * zoom)))
                .filter(visible::contains).distinct().sorted(Comparator.comparingInt(point -> point.y)).toList();
        require(positions.size() > HOVERS, "Not enough visible leaf positions for hover probes");
        for (int sample = 1; sample <= HOVERS; sample++) {
            Point point = positions.get(sample * positions.size() / (HOVERS + 1));
            var previous = view.hovered;
            int before = draws(view);
            MouseEvent event = new MouseEvent(view.canvas, MouseEvent.MOUSE_MOVED, 0, 0,
                    point.x, point.y, 0, false, MouseEvent.NOBUTTON);
            long start = System.nanoTime();
            view.canvas.dispatchEvent(event);
            long handled = System.nanoTime();
            require(view.hovered != null && view.hovered != previous
                    && view.canvas.getToolTipText() != null && view.canvas.getToolTipText().contains("benchmark_group"),
                    "Expected a distinct leaf hover with metadata at " + point);
            paint(view, frame);
            int delta = draws(view) - before;
            timed("hover_handler", sample, handled - start, 0);
            timed("hover_to_paint", sample, System.nanoTime() - start, delta);
            require(delta == 0 && view.cache.isCurrent(), "Stable hover redrew the base scene");
        }
        for (int sample = 1; sample <= CACHE_PAINTS; sample++) {
            int before = draws(view);
            long start = System.nanoTime();
            paint(view, frame);
            int delta = draws(view) - before;
            timed("stable_cache_paint", sample, System.nanoTime() - start, delta);
            require(delta == 0 && view.cache.isCurrent(), "Stable cache paint redrew the base scene");
        }
    }

    private static void paint(YyTreePreview view, BufferedImage frame) {
        Rectangle visible = view.scroll.getViewport().getViewRect();
        var graphics = frame.createGraphics();
        try {
            graphics.setClip(0, 0, visible.width, visible.height);
            graphics.translate(-visible.x, -visible.y);
            view.canvas.paintComponent(graphics);
        } finally {
            graphics.dispose();
        }
    }

    private static int draws(YyTreePreview view) {
        return view.canvas.sceneDrawCount.get();
    }

    private void timed(String phase, int sample, long nanos, int redraws) {
        JSONObject row = new JSONObject(true);
        row.put("phase", phase);
        row.put("sample", sample);
        row.put("ms", nanos / 1_000_000.0);
        row.put("base_draws", redraws);
        timings.add(row);
    }

    private void memory(String phase) {
        var bean = ManagementFactory.getMemoryMXBean();
        var heap = bean.getHeapMemoryUsage();
        JSONObject row = new JSONObject(true);
        row.put("phase", phase);
        row.put("heap_used_bytes", heap.getUsed());
        row.put("heap_committed_bytes", heap.getCommitted());
        row.put("nonheap_used_bytes", bean.getNonHeapMemoryUsage().getUsed());
        row.put("gc_collections", ManagementFactory.getGarbageCollectorMXBeans().stream()
                .mapToLong(gc -> Math.max(0, gc.getCollectionCount())).sum());
        row.put("gc_ms", ManagementFactory.getGarbageCollectorMXBeans().stream()
                .mapToLong(gc -> Math.max(0, gc.getCollectionTime())).sum());
        memory.add(row);
    }

    private static void require(boolean condition, String message) {
        if (!condition) throw new IllegalStateException(message);
    }
}
