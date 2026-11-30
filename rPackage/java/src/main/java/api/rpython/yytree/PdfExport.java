package api.rpython.yytree;

import com.itextpdf.text.Document;
import com.itextpdf.text.Rectangle;
import com.itextpdf.text.pdf.BaseFont;
import com.itextpdf.text.pdf.DefaultFontMapper;
import com.itextpdf.text.pdf.FontMapper;
import com.itextpdf.text.pdf.PdfWriter;

import javax.swing.JComponent;
import java.awt.*;
import java.awt.font.FontRenderContext;
import java.awt.font.GlyphVector;
import java.awt.geom.AffineTransform;
import java.awt.image.BufferedImage;
import java.awt.image.BufferedImageOp;
import java.awt.image.ImageObserver;
import java.awt.image.RenderedImage;
import java.awt.image.renderable.RenderableImage;
import java.io.File;
import java.io.IOException;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.text.AttributedCharacterIterator;
import java.util.*;
import java.util.List;
import java.util.concurrent.ConcurrentHashMap;

/** The existing iText exporter with cross-platform recursive TrueType font discovery and Unicode/CJK fallback. */
final class PdfExport {
    private static final int MAX_FONT_SCAN_DEPTH = 6;

    private static final String[] PREFERRED_CJK_FONTS = {
        "Microsoft YaHei", "SimSun", "NSimSun",
        "WenQuanYi Micro Hei", "WenQuanYi Zen Hei", "Droid Sans Fallback",
        "Noto Sans SC", "Noto Sans CJK SC", "Source Han Sans SC",
        "PingFang SC", "Hiragino Sans GB", "STHeiti", "Songti SC",
        "Arial Unicode MS", "AR PL UMing CN", "AR PL UKai CN"
    };

    private static final String[] PREFERRED_LATIN_FONTS = {
        "DejaVu Sans", "Liberation Sans", "Noto Sans", "Ubuntu",
        "Arial", "Helvetica Neue", "Helvetica", "Times New Roman"
    };

    private static final String[] LOGICAL_FONTS = {
        "Dialog", "DialogInput", "SansSerif", "Serif", "Monospaced"
    };

    private static final String[] LOGICAL_STYLES = {
        "plain", "bold", "italic", "bolditalic"
    };

    private PdfExport() { }

    static List<Path> fontDirectories() {
        List<Path> roots = new ArrayList<>();
        addPathList(roots, System.getProperty("yytree.font.dir"));
        addPathList(roots, System.getenv("YYTREE_FONT_DIR"));

        String windows = System.getenv("WINDIR");
        if (windows != null && !windows.isBlank()) roots.add(Path.of(windows, "Fonts"));
        String localAppData = System.getenv("LOCALAPPDATA");
        if (localAppData != null && !localAppData.isBlank())
            roots.add(Path.of(localAppData, "Microsoft", "Windows", "Fonts"));

        String home = System.getProperty("user.home");
        // Linux system and user font roots
        roots.add(Path.of("/usr/share/fonts"));
        roots.add(Path.of("/usr/local/share/fonts"));
        if (home != null && !home.isBlank()) {
            roots.add(Path.of(home, ".local", "share", "fonts"));
            roots.add(Path.of(home, ".fonts"));
        }
        // macOS system and user font roots
        roots.add(Path.of("/System/Library/Fonts"));
        roots.add(Path.of("/Library/Fonts"));
        if (home != null && !home.isBlank()) {
            roots.add(Path.of(home, "Library", "Fonts"));
        }

        List<Path> existing = new ArrayList<>();
        Set<Path> seen = new LinkedHashSet<>();
        for (Path dir : roots) {
            if (Files.isDirectory(dir)) {
                Path normalized = dir.toAbsolutePath().normalize();
                if (seen.add(normalized)) existing.add(normalized);
            }
        }
        return existing;
    }

    private static void addPathList(List<Path> target, String value) {
        if (value == null || value.isBlank()) return;
        for (String part : value.split(java.util.regex.Pattern.quote(File.pathSeparator))) {
            String trimmed = part.trim();
            if (!trimmed.isEmpty()) target.add(Path.of(trimmed));
        }
    }

    static ResolvedMapper buildMapper(List<Path> directories) {
        DefaultFontMapper mapper = new DefaultFontMapper();
        for (Path dir : directories) {
            if (!Files.isDirectory(dir)) continue;
            var files = new ArrayList<Path>();
            try {
                Files.walkFileTree(dir, EnumSet.of(FileVisitOption.FOLLOW_LINKS), MAX_FONT_SCAN_DEPTH,
                    new SimpleFileVisitor<>() {
                        @Override public FileVisitResult visitFile(Path file, BasicFileAttributes attrs) {
                            if (attrs.isRegularFile()) {
                                String lower = file.getFileName().toString().toLowerCase(Locale.ROOT);
                                if (lower.endsWith(".ttf") || lower.endsWith(".otf") || lower.endsWith(".ttc")) {
                                    files.add(file);
                                }
                            }
                            return FileVisitResult.CONTINUE;
                        }
                        @Override public FileVisitResult visitFileFailed(Path file, IOException exc) {
                            return FileVisitResult.CONTINUE;
                        }
                    });
            } catch (IOException ignored) { }
            Collections.sort(files);
            for (Path file : files) {
                var candidate = new DefaultFontMapper();
                try {
                    candidate.insertFile(file.toFile());
                    candidate.getMapper().forEach((key, params) -> {
                        params.encoding = BaseFont.IDENTITY_H;
                        params.embedded = true;
                        mapper.getMapper().merge(key, params, (first, later) ->
                            createBaseFont(first) == null && createBaseFont(later) != null ? later : first);
                    });
                    candidate.getAliases().forEach(mapper.getAliases()::putIfAbsent);
                } catch (RuntimeException ignored) { }
            }
        }

        Map<String, BaseFont> verifiedCache = new HashMap<>();
        String cjkFallbackName = findFallback(mapper, PREFERRED_CJK_FONTS, '中', verifiedCache);
        if (cjkFallbackName == null) {
            List<String> keys = new ArrayList<>(mapper.getMapper().keySet());
            Collections.sort(keys);
            for (String key : keys) {
                if (canDisplay(mapper, key, '中', verifiedCache)) {
                    cjkFallbackName = key;
                    break;
                }
            }
        }

        String latinFallbackName = findFallback(mapper, PREFERRED_LATIN_FONTS, 'A', verifiedCache);
        if (latinFallbackName == null) {
            List<String> keys = new ArrayList<>(mapper.getMapper().keySet());
            Collections.sort(keys);
            for (String key : keys) {
                if (canDisplay(mapper, key, 'A', verifiedCache)) {
                    latinFallbackName = key;
                    break;
                }
            }
        }

        String logicalFallback = cjkFallbackName != null ? cjkFallbackName : latinFallbackName;
        Set<String> logicalAliases = new HashSet<>();
        if (logicalFallback != null) {
            for (String logical : LOGICAL_FONTS) {
                logicalAliases.add(logical);
                for (String style : LOGICAL_STYLES) {
                    logicalAliases.add(logical + "." + style);
                }
            }
            logicalAliases.forEach(alias -> mapper.getAliases().put(alias, logicalFallback));
        }

        BaseFont cjkBaseFont = cjkFallbackName == null ? null : loadBaseFont(mapper, cjkFallbackName, verifiedCache);
        BaseFont defaultBaseFont = logicalFallback == null ? null : loadBaseFont(mapper, logicalFallback, verifiedCache);
        return new ResolvedMapper(mapper, cjkFallbackName, latinFallbackName, cjkBaseFont, defaultBaseFont,
                                  verifiedCache, logicalAliases);
    }

    private static String findFallback(DefaultFontMapper mapper, String[] candidates, int sampleCodePoint,
                                       Map<String, BaseFont> cache) {
        for (String name : candidates) {
            if (mapper.getMapper().containsKey(name) && canDisplay(mapper, name, sampleCodePoint, cache)) {
                return name;
            }
        }
        return null;
    }

    private static BaseFont loadBaseFont(DefaultFontMapper mapper, String key, Map<String, BaseFont> cache) {
        if (cache.containsKey(key)) return cache.get(key);
        DefaultFontMapper.BaseFontParameters params = mapper.getMapper().get(key);
        BaseFont font = createBaseFont(params);
        cache.put(key, font);
        return font;
    }

    private static BaseFont createBaseFont(DefaultFontMapper.BaseFontParameters params) {
        if (params == null) return null;
        try {
            return BaseFont.createFont(params.fontName, params.encoding, params.embedded, params.cached,
                params.ttfAfm, params.pfb);
        } catch (Exception ignored) {
            return null;
        }
    }

    private static boolean canDisplay(DefaultFontMapper mapper, String key, int codePoint, Map<String, BaseFont> cache) {
        BaseFont bf = loadBaseFont(mapper, key, cache);
        return bf != null && bf.charExists(codePoint);
    }

    static void save(JComponent component, File file) throws Exception {
        save(component, file, fontDirectories());
    }

    static void save(JComponent component, File file, List<Path> directories) throws Exception {
        ResolvedMapper resolved = buildMapper(directories);
        Path target = file.toPath().toAbsolutePath();
        Path temporary = Files.createTempFile(target.getParent(), ".yytree-", ".pdf");
        try {
            write(component, temporary, resolved);
            Files.move(temporary, target, StandardCopyOption.REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(temporary);
        }
    }

    private static void write(JComponent component, Path file, ResolvedMapper resolved) throws Exception {
        int width = component.getWidth(), height = component.getHeight();
        try (var stream = Files.newOutputStream(file)) {
            Document document = new Document(new Rectangle(width, height));
            PdfWriter writer = PdfWriter.getInstance(document, stream);
            document.open();
            try {
                var content = writer.getDirectContent();
                var template = content.createTemplate(width, height);
                Graphics2D raw = template.createGraphics(width, height, resolved);
                Graphics2D graphics = new GlyphFallbackGraphics2D(raw, resolved);
                try { component.print(graphics); } finally { graphics.dispose(); }
                content.addTemplate(template, 0, 0);
            } catch (RuntimeException | Error failure) {
                try { document.close(); }
                catch (RuntimeException closeFailure) { failure.addSuppressed(closeFailure); }
                throw failure;
            }
            document.close();
        }
    }

    static final class ResolvedMapper implements FontMapper {
        final DefaultFontMapper delegate;
        final String cjkFallbackName;
        final String latinFallbackName;
        final BaseFont cjkBaseFont;
        final BaseFont defaultBaseFont;
        private final Map<String, BaseFont> awtFontCache = new ConcurrentHashMap<>();
        private final Map<String, BaseFont> verifiedFonts;
        private final Map<String, Font> physicalFonts = new HashMap<>();
        private final List<String> fallbackKeys;
        private final Set<String> logicalAliases;

        ResolvedMapper(DefaultFontMapper delegate, String cjkFallbackName, String latinFallbackName,
                       BaseFont cjkBaseFont, BaseFont defaultBaseFont, Map<String, BaseFont> verifiedFonts,
                       Set<String> logicalAliases) {
            this.delegate = delegate;
            this.cjkFallbackName = cjkFallbackName;
            this.latinFallbackName = latinFallbackName;
            this.cjkBaseFont = cjkBaseFont;
            this.defaultBaseFont = defaultBaseFont;
            this.verifiedFonts = verifiedFonts;
            this.logicalAliases = logicalAliases;
            var ordered = new LinkedHashSet<String>();
            if (cjkFallbackName != null) ordered.add(cjkFallbackName);
            if (latinFallbackName != null) ordered.add(latinFallbackName);
            ordered.addAll(new TreeSet<>(delegate.getMapper().keySet()));
            fallbackKeys = List.copyOf(ordered);
        }

        private BaseFont lookupMapped(Font font) {
            String[] keys;
            String family = font.getFamily();
            if (font.isBold() && font.isItalic()) {
                keys = new String[]{font.getFontName(), family + " Bold Italic", family + " Bold", font.getName(), family};
            } else if (font.isBold()) {
                keys = new String[]{font.getFontName(), family + " Bold", font.getName(), family};
            } else if (font.isItalic()) {
                keys = new String[]{font.getFontName(), family + " Italic", font.getName(), family};
            } else {
                keys = new String[]{font.getFontName(), font.getName(), family};
            }
            for (String key : keys) {
                if (key == null || key.isEmpty()) continue;
                DefaultFontMapper.BaseFontParameters params = font.getStyle() != Font.PLAIN && logicalAliases.contains(key)
                    ? delegate.getMapper().get(key) : delegate.getBaseFontParameters(key);
                BaseFont bf = createBaseFont(params);
                if (bf != null) return bf;
            }
            return null;
        }

        @Override public BaseFont awtToPdf(Font font) {
            if (font instanceof MappedRunFont run) return run.pdfFont;
            if (font != null) {
                BaseFont mapped = resolveCached(font);
                if (mapped != null) return mapped;
                // Never fall back to iText's unembedded Type1 WinAnsi Helvetica/Times/Courier
                // when an OS-specific font name (e.g. Microsoft YaHei on Linux) is absent.
                if (defaultBaseFont != null) return defaultBaseFont;
            }
            return delegate.awtToPdf(font);
        }

        @Override public Font pdfToAwt(BaseFont font, int size) {
            return delegate.pdfToAwt(font, size);
        }

        private static List<String> styledCandidates(String baseKey, Font requested) {
            if (requested.isBold() && requested.isItalic()) {
                return List.of(baseKey + " Bold Italic", baseKey + " Bold Oblique", baseKey + " Bold",
                               baseKey + " Italic", baseKey + " Oblique", baseKey);
            }
            if (requested.isBold()) {
                return List.of(baseKey + " Bold", baseKey);
            }
            if (requested.isItalic()) {
                return List.of(baseKey + " Italic", baseKey + " Oblique", baseKey);
            }
            return List.of(baseKey);
        }

        Font fallbackFont(Font requested, int codePoint) {
            for (String baseKey : fallbackKeys) {
                for (String key : styledCandidates(baseKey, requested)) {
                    DefaultFontMapper.BaseFontParameters params = delegate.getMapper().get(key);
                    if (params == null) continue;
                    BaseFont pdfFont = loadBaseFont(delegate, key, verifiedFonts);
                    if (pdfFont == null || !pdfFont.charExists(codePoint)) continue;
                    Font physical = physicalFonts.computeIfAbsent(params.fontName, ResolvedMapper::loadPhysicalFont);
                    if (physical == null) continue;
                    Font derived = physical.deriveFont(requested.getStyle(), requested.getSize2D())
                        .deriveFont(requested.getTransform());
                    return new MappedRunFont(derived, key + "." + requested.getStyle(), pdfFont);
                }
            }
            throw new IllegalArgumentException(String.format(Locale.ROOT,
                "No embeddable PDF font covers U+%04X. Install a TrueType font or set YYTREE_FONT_DIR.", codePoint));
        }

        private static Font loadPhysicalFont(String name) {
            try {
                int index = name.lastIndexOf(',');
                if (index >= 0 && name.substring(0, index).toLowerCase(Locale.ROOT).endsWith(".ttc")) {
                    File collection = new File(name.substring(0, index));
                    return Font.createFonts(collection)[Integer.parseInt(name.substring(index + 1))];
                }
                return Font.createFont(Font.TRUETYPE_FONT, new File(name));
            } catch (IOException | FontFormatException | RuntimeException ignored) {
                return null;
            }
        }

        private BaseFont resolveCached(Font font) {
            if (font == null) return null;
            String key = font.getFontName() + "|" + font.getName() + "|" + font.getStyle();
            return awtFontCache.computeIfAbsent(key, k -> {
                BaseFont mapped = lookupMapped(font);
                return mapped == null && font.getStyle() == Font.PLAIN ? defaultBaseFont : mapped;
            });
        }
    }

    /** Supplies physical metrics and keeps iText's font-name cache distinct from the requested face. */
    private static final class MappedRunFont extends Font {
        final String cacheKey;
        final BaseFont pdfFont;

        MappedRunFont(Font physical, String cacheKey, BaseFont pdfFont) {
            super(physical);
            this.cacheKey = "__yytree_pdf_" + cacheKey;
            this.pdfFont = pdfFont;
        }

        // Match getFontName() so iText 5.1.3 enables synthetic bold/italic on regular-only fallback faces.
        @Override public String getName() { return cacheKey; }
        @Override public String getFontName() { return cacheKey; }
        @Override public String getFontName(Locale locale) { return cacheKey; }
    }

    private static final class GlyphFallbackGraphics2D extends Graphics2D {
        private final Graphics2D delegate;
        private final ResolvedMapper mapper;

        GlyphFallbackGraphics2D(Graphics2D delegate, ResolvedMapper mapper) {
            this.delegate = delegate;
            this.mapper = mapper;
        }

        @Override public void drawString(String str, int x, int y) {
            drawString(str, (float) x, (float) y);
        }

        @Override public void drawString(String str, float x, float y) {
            if (str.isEmpty()) return;
            Font requested = delegate.getFont();
            BaseFont original = mapper.resolveCached(requested);
            Font runFont = requested;
            int start = 0;
            try {
                for (int i = 0; i < str.length(); ) {
                    int codePoint = str.codePointAt(i);
                    if (!Character.isISOControl(codePoint)) {
                        Font next;
                        if (original != null && original.charExists(codePoint)) next = requested;
                        else if (runFont instanceof MappedRunFont run && run.pdfFont.charExists(codePoint)) next = run;
                        else next = mapper.fallbackFont(requested, codePoint);
                        if (!next.getFontName().equals(runFont.getFontName())) {
                            if (i > start)
                                x += drawRun(str.substring(start, i), runFont, original, x, y);
                            start = i;
                            runFont = next;
                        }
                    }
                    i += Character.charCount(codePoint);
                }
                delegate.setFont(runFont);
                delegate.drawString(str.substring(start), x, y);
            } finally {
                delegate.setFont(requested);
            }
        }

        private float drawRun(String text, Font font, BaseFont original, float x, float y) {
            delegate.setFont(font);
            delegate.drawString(text, x, y);
            BaseFont pdfFont = font instanceof MappedRunFont run ? run.pdfFont : original;
            if (text.length() == 1 && pdfFont != null) return pdfFont.getWidthPoint(text, font.getSize2D());
            return (float) font.getStringBounds(text, delegate.getFontRenderContext()).getWidth();
        }

        @Override public Graphics create() { return new GlyphFallbackGraphics2D((Graphics2D) delegate.create(), mapper); }
        @Override public Graphics create(int x, int y, int width, int height) { return new GlyphFallbackGraphics2D((Graphics2D) delegate.create(x, y, width, height), mapper); }
        @Override public void draw(Shape s) { delegate.draw(s); }
        @Override public boolean drawImage(Image img, AffineTransform xform, ImageObserver obs) { return delegate.drawImage(img, xform, obs); }
        @Override public void drawImage(BufferedImage img, BufferedImageOp op, int x, int y) { delegate.drawImage(img, op, x, y); }
        @Override public void drawRenderedImage(RenderedImage img, AffineTransform xform) { delegate.drawRenderedImage(img, xform); }
        @Override public void drawRenderableImage(RenderableImage img, AffineTransform xform) { delegate.drawRenderableImage(img, xform); }
        @Override public void drawString(AttributedCharacterIterator iterator, int x, int y) { delegate.drawString(iterator, x, y); }
        @Override public void drawString(AttributedCharacterIterator iterator, float x, float y) { delegate.drawString(iterator, x, y); }
        @Override public void drawGlyphVector(GlyphVector g, float x, float y) { delegate.drawGlyphVector(g, x, y); }
        @Override public void fill(Shape s) { delegate.fill(s); }
        @Override public boolean hit(java.awt.Rectangle rect, Shape s, boolean onStroke) { return delegate.hit(rect, s, onStroke); }
        @Override public GraphicsConfiguration getDeviceConfiguration() { return delegate.getDeviceConfiguration(); }
        @Override public void setComposite(Composite comp) { delegate.setComposite(comp); }
        @Override public void setPaint(Paint paint) { delegate.setPaint(paint); }
        @Override public void setStroke(Stroke s) { delegate.setStroke(s); }
        @Override public void setRenderingHint(RenderingHints.Key hintKey, Object hintValue) { delegate.setRenderingHint(hintKey, hintValue); }
        @Override public Object getRenderingHint(RenderingHints.Key hintKey) { return delegate.getRenderingHint(hintKey); }
        @Override public void setRenderingHints(Map<?, ?> hints) { delegate.setRenderingHints(hints); }
        @Override public void addRenderingHints(Map<?, ?> hints) { delegate.addRenderingHints(hints); }
        @Override public RenderingHints getRenderingHints() { return delegate.getRenderingHints(); }
        @Override public void translate(int x, int y) { delegate.translate(x, y); }
        @Override public void translate(double tx, double ty) { delegate.translate(tx, ty); }
        @Override public void rotate(double theta) { delegate.rotate(theta); }
        @Override public void rotate(double theta, double x, double y) { delegate.rotate(theta, x, y); }
        @Override public void scale(double sx, double sy) { delegate.scale(sx, sy); }
        @Override public void shear(double shx, double shy) { delegate.shear(shx, shy); }
        @Override public void transform(AffineTransform Tx) { delegate.transform(Tx); }
        @Override public void setTransform(AffineTransform Tx) { delegate.setTransform(Tx); }
        @Override public AffineTransform getTransform() { return delegate.getTransform(); }
        @Override public Paint getPaint() { return delegate.getPaint(); }
        @Override public Composite getComposite() { return delegate.getComposite(); }
        @Override public void setBackground(Color color) { delegate.setBackground(color); }
        @Override public Color getBackground() { return delegate.getBackground(); }
        @Override public Stroke getStroke() { return delegate.getStroke(); }
        @Override public void clip(Shape s) { delegate.clip(s); }
        @Override public FontRenderContext getFontRenderContext() { return delegate.getFontRenderContext(); }
        @Override public Color getColor() { return delegate.getColor(); }
        @Override public void setColor(Color c) { delegate.setColor(c); }
        @Override public void setPaintMode() { delegate.setPaintMode(); }
        @Override public void setXORMode(Color c1) { delegate.setXORMode(c1); }
        @Override public Font getFont() { return delegate.getFont(); }
        @Override public void setFont(Font font) { delegate.setFont(font); }
        @Override public FontMetrics getFontMetrics(Font f) { return delegate.getFontMetrics(f); }
        @Override public java.awt.Rectangle getClipBounds() { return delegate.getClipBounds(); }
        @Override public void clipRect(int x, int y, int width, int height) { delegate.clipRect(x, y, width, height); }
        @Override public void setClip(int x, int y, int width, int height) { delegate.setClip(x, y, width, height); }
        @Override public Shape getClip() { return delegate.getClip(); }
        @Override public void setClip(Shape clip) { delegate.setClip(clip); }
        @Override public void copyArea(int x, int y, int width, int height, int dx, int dy) { delegate.copyArea(x, y, width, height, dx, dy); }
        @Override public void drawLine(int x1, int y1, int x2, int y2) { delegate.drawLine(x1, y1, x2, y2); }
        @Override public void fillRect(int x, int y, int width, int height) { delegate.fillRect(x, y, width, height); }
        @Override public void clearRect(int x, int y, int width, int height) { delegate.clearRect(x, y, width, height); }
        @Override public void drawRoundRect(int x, int y, int width, int height, int arcWidth, int arcHeight) { delegate.drawRoundRect(x, y, width, height, arcWidth, arcHeight); }
        @Override public void fillRoundRect(int x, int y, int width, int height, int arcWidth, int arcHeight) { delegate.fillRoundRect(x, y, width, height, arcWidth, arcHeight); }
        @Override public void drawOval(int x, int y, int width, int height) { delegate.drawOval(x, y, width, height); }
        @Override public void fillOval(int x, int y, int width, int height) { delegate.fillOval(x, y, width, height); }
        @Override public void drawArc(int x, int y, int width, int height, int startAngle, int arcAngle) { delegate.drawArc(x, y, width, height, startAngle, arcAngle); }
        @Override public void fillArc(int x, int y, int width, int height, int startAngle, int arcAngle) { delegate.fillArc(x, y, width, height, startAngle, arcAngle); }
        @Override public void drawPolyline(int[] xPoints, int[] yPoints, int nPoints) { delegate.drawPolyline(xPoints, yPoints, nPoints); }
        @Override public void drawPolygon(int[] xPoints, int[] yPoints, int nPoints) { delegate.drawPolygon(xPoints, yPoints, nPoints); }
        @Override public void fillPolygon(int[] xPoints, int[] yPoints, int nPoints) { delegate.fillPolygon(xPoints, yPoints, nPoints); }
        @Override public boolean drawImage(Image img, int x, int y, ImageObserver observer) { return delegate.drawImage(img, x, y, observer); }
        @Override public boolean drawImage(Image img, int x, int y, int width, int height, ImageObserver observer) { return delegate.drawImage(img, x, y, width, height, observer); }
        @Override public boolean drawImage(Image img, int x, int y, Color bgcolor, ImageObserver observer) { return delegate.drawImage(img, x, y, bgcolor, observer); }
        @Override public boolean drawImage(Image img, int x, int y, int width, int height, Color bgcolor, ImageObserver observer) { return delegate.drawImage(img, x, y, width, height, bgcolor, observer); }
        @Override public boolean drawImage(Image img, int dx1, int dy1, int dx2, int dy2, int sx1, int sy1, int sx2, int sy2, ImageObserver observer) { return delegate.drawImage(img, dx1, dy1, dx2, dy2, sx1, sy1, sx2, sy2, observer); }
        @Override public boolean drawImage(Image img, int dx1, int dy1, int dx2, int dy2, int sx1, int sy1, int sx2, int sy2, Color bgcolor, ImageObserver observer) { return delegate.drawImage(img, dx1, dy1, dx2, dy2, sx1, sy1, sx2, sy2, bgcolor, observer); }
        @Override public void dispose() { delegate.dispose(); }
    }
}
