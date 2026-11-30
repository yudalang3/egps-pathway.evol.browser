package api.rpython.yytree;

import com.itextpdf.text.pdf.PdfDictionary;
import com.itextpdf.text.pdf.PdfName;
import com.itextpdf.text.pdf.PdfObject;
import com.itextpdf.text.pdf.PdfReader;
import com.itextpdf.text.pdf.PdfStream;
import org.apache.pdfbox.Loader;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.pdmodel.graphics.state.RenderingMode;
import org.apache.pdfbox.text.PDFTextStripper;
import org.apache.pdfbox.text.TextPosition;

import javax.swing.JComponent;
import java.awt.*;
import java.io.IOException;
import java.nio.file.*;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/** Cross-platform PDF font discovery, recursive scan, and CJK/Unicode embedding regression test. */
public final class PdfExportTest {
    static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    private static int verifyEmbeddedFonts(PdfDictionary resources, Set<Integer> seen) {
        if (resources == null) return 0;
        int checked = 0;
        PdfDictionary fonts = resources.getAsDict(PdfName.FONT);
        if (fonts != null) {
            for (PdfName key : fonts.getKeys()) {
                PdfDictionary font = fonts.getAsDict(key);
                if (font == null) continue;
                require(font.contains(PdfName.TOUNICODE), "Missing /ToUnicode on PDF font " + key);
                checked++;
            }
        }
        PdfDictionary xobjects = resources.getAsDict(PdfName.XOBJECT);
        if (xobjects != null) {
            for (PdfName key : xobjects.getKeys()) {
                PdfObject ref = xobjects.get(key);
                PdfStream stream = xobjects.getAsStream(key);
                if (stream == null) continue;
                if (PdfName.FORM.equals(stream.getAsName(PdfName.SUBTYPE))) {
                    int id = System.identityHashCode(stream);
                    if (seen.add(id)) {
                        checked += verifyEmbeddedFonts(stream.getAsDict(PdfName.RESOURCES), seen);
                    }
                }
            }
        }
        return checked;
    }

    private static void verifyCjkStyle(Path path, Font font, String text, List<Path> dirs,
                                       boolean requireSynthetic) throws Exception {
        PdfExport.save(singleStringCanvas(font, text), path.toFile(), dirs);
        PdfReader reader = new PdfReader(path.toString());
        try {
            require(verifyEmbeddedFonts(reader.getPageN(1).getAsDict(PdfName.RESOURCES), new HashSet<>()) > 0,
                "Expected embedded fonts in styled PDF");
        } finally { reader.close(); }
        try (PDDocument doc = Loader.loadPDF(path.toFile())) {
            StringBuilder checked = new StringBuilder();
            String extracted = new PDFTextStripper() {
                @Override protected void processTextPosition(TextPosition position) {
                    String glyph = position.getUnicode();
                    if ("中".equals(glyph) || "文".equals(glyph)) {
                        checked.append(glyph);
                        var face = position.getFont();
                        boolean realBold = face.getName().toLowerCase(Locale.ROOT).contains("bold");
                        boolean realItalic = face.getFontDescriptor().getItalicAngle() != 0;
                        boolean syntheticBold = getGraphicsState().getTextState().getRenderingMode() == RenderingMode.FILL_STROKE;
                        boolean syntheticItalic = Math.abs(position.getTextMatrix().getShearX()) > 0.05;
                        String detail = font + ", glyph " + glyph + ", PDF face " + face.getName();
                        require(font.isBold() == (realBold || syntheticBold), "Wrong bold style: " + detail);
                        require(font.isItalic() == (realItalic || syntheticItalic), "Wrong italic style: " + detail);
                        if (requireSynthetic) {
                            require(!realBold && !realItalic, "Expected a regular-only CJK fixture: " + detail);
                        }
                    }
                    super.processTextPosition(position);
                }
            }.getText(doc);
            require(checked.toString().equals("中文"), "Missing target CJK glyphs: " + checked);
            require(extracted.replaceAll("\\s+", "").contains(text), "Missing styled mixed text: " + extracted);
        }
    }

    private static Path fontFile(PdfExport.ResolvedMapper mapper, String key) {
        String name = mapper.delegate.getMapper().get(key).fontName;
        int index = name.lastIndexOf(',');
        return Path.of(index >= 0 ? name.substring(0, index) : name);
    }

    private static JComponent singleStringCanvas(Font font, String text) {
        return new JComponent() {
            @Override public int getWidth() { return 300; }
            @Override public int getHeight() { return 80; }
            @Override public Dimension getSize() { return new Dimension(300, 80); }
            @Override public void print(Graphics g) { paint(g); }
            @Override public void paint(Graphics graphics) {
                Graphics2D g = (Graphics2D) graphics.create();
                try {
                    g.setColor(Color.WHITE);
                    g.fillRect(0, 0, getWidth(), getHeight());
                    g.setColor(Color.BLACK);
                    g.setFont(font);
                    g.drawString(text, 20, 50);
                } finally { g.dispose(); }
            }
        };
    }

    public static void main(String[] args) throws Exception {
        List<Path> dirs = PdfExport.fontDirectories();
        require(!dirs.isEmpty(), "Expected at least one existing system font directory");

        PdfExport.ResolvedMapper mapper = PdfExport.buildMapper(dirs);
        require(!mapper.delegate.getMapper().isEmpty(), "Recursive font scan registered zero TrueType fonts");
        require(mapper.cjkFallbackName != null,
            "Install an embeddable TrueType CJK font or set YYTREE_FONT_DIR");

        Path tempRoot = Files.createTempDirectory("yytree-pdf-font-test-");
        Path nested = Files.createDirectories(tempRoot.resolve("sub").resolve("deep"));
        String prevProp = System.getProperty("yytree.font.dir");
        try {
            String sampleFontPath = mapper.delegate.getMapper().get(mapper.cjkFallbackName).fontName;
            int comma = sampleFontPath.lastIndexOf(',');
            Path sourceFont = Path.of(comma >= 0 ? sampleFontPath.substring(0, comma) : sampleFontPath);
            if (Files.isRegularFile(sourceFont)) {
                Path preferred = Files.copy(sourceFont, nested.resolve(sourceFont.getFileName()));
                Path otherRoot = Files.createDirectory(tempRoot.resolve("other"));
                Files.copy(sourceFont, otherRoot.resolve(sourceFont.getFileName()));
                System.setProperty("yytree.font.dir", tempRoot.toString());
                require(PdfExport.fontDirectories().getFirst().equals(tempRoot.toAbsolutePath().normalize()),
                    "yytree.font.dir was not placed first in fontDirectories()");
                PdfExport.ResolvedMapper nestedMapper = PdfExport.buildMapper(List.of(nested.getParent(), otherRoot));
                String selected = nestedMapper.delegate.getMapper().get(mapper.cjkFallbackName).fontName;
                require(selected.equals(preferred.toString()) || selected.startsWith(preferred + ","),
                    "Same-name font in lower priority directory displaced " + preferred + ": " + selected);
            }

            Path pdfPath = tempRoot.resolve("unicode-fallback.pdf");
            JComponent canvas = new JComponent() {
                @Override public int getWidth() { return 400; }
                @Override public int getHeight() { return 200; }
                @Override public Dimension getSize() { return new Dimension(400, 200); }
                @Override public void print(Graphics g) { paint(g); }
                @Override public void paint(Graphics graphics) {
                    Graphics2D g = (Graphics2D) graphics.create();
                    try {
                        g.setColor(Color.WHITE);
                        g.fillRect(0, 0, getWidth(), getHeight());
                        g.setColor(Color.BLACK);
                        g.setFont(new Font(Font.SANS_SERIF, Font.PLAIN, 14));
                        g.drawString("Logical ASCII", 20, 40);
                        g.setFont(new Font("Arial", Font.PLAIN, 14));
                        g.drawString("Physical Latin", 20, 80);
                        g.setFont(new Font("NonExistentCrossPlatformFont", Font.BOLD, 12));
                        g.drawString("Unmapped Bold Fallback", 20, 160);
                        g.setFont(new Font("Arial", Font.PLAIN, 14).deriveFont(14.5f));
                        g.drawString("Mixed 中文 fallback", 20, 120);
                        g.drawString("A\u05D0中B", 20, 140);
                    } finally { g.dispose(); }
                }
            };
            PdfExport.save(canvas, pdfPath.toFile(), dirs);
            require(Files.size(pdfPath) > 0, "Exported PDF is empty");

            PdfReader reader = new PdfReader(pdfPath.toString());
            try {
                PdfDictionary page = reader.getPageN(1);
                int fontCount = verifyEmbeddedFonts(page.getAsDict(PdfName.RESOURCES), new HashSet<>());
                require(fontCount > 0, "Expected at least one embedded /ToUnicode font in PDF");
            } finally { reader.close(); }

            try (PDDocument doc = Loader.loadPDF(pdfPath.toFile())) {
                String extracted = new PDFTextStripper().getText(doc);
                String compact = extracted.replaceAll("\\s+", "");
                require(compact.contains("LogicalASCII"), "Missing logical ASCII text in PDF: " + extracted);
                require(compact.contains("PhysicalLatin"), "Missing physical Latin text in PDF: " + extracted);
                require(compact.contains("UnmappedBoldFallback"), "Missing unmapped bold fallback text in PDF: " + extracted);
                require(compact.contains("Mixed中文fallback"),
                    "Missing CJK fallback text under physical Latin font in PDF: " + extracted);
                require(compact.contains("A\u05D0中B"), "Lost mixed-script glyphs: " + extracted);
            }

            // A restricted scan forces use of the regular CJK face, even if the system has a bold face.
            Path onlyRegular = Files.createDirectory(tempRoot.resolve("regular"));
            Path cjk = fontFile(mapper, mapper.cjkFallbackName);
            Files.copy(cjk, onlyRegular.resolve(cjk.getFileName()));
            Path latin = fontFile(mapper, mapper.latinFallbackName);
            if (!Files.exists(onlyRegular.resolve(latin.getFileName()))) {
                Files.copy(latin, onlyRegular.resolve(latin.getFileName()));
            }
            for (int style : new int[]{Font.PLAIN, Font.BOLD, Font.ITALIC, Font.BOLD | Font.ITALIC}) {
                Font latinFace = new Font(mapper.latinFallbackName, style, 20);
                verifyCjkStyle(tempRoot.resolve("mixed-regular-" + style + ".pdf"),
                    latinFace, "A中文B", List.of(onlyRegular), true);
                verifyCjkStyle(tempRoot.resolve("unmapped-" + style + ".pdf"),
                    new Font("UnmappedReviewFont", style, 20), "中文", List.of(onlyRegular), true);
                verifyCjkStyle(tempRoot.resolve("logical-" + style + ".pdf"),
                    new Font(Font.SANS_SERIF, style, 20), "中文", List.of(onlyRegular), true);
                verifyCjkStyle(tempRoot.resolve("mixed-system-" + style + ".pdf"),
                    latinFace, "A中文B", dirs, false);
            }

            // BLK-05: multiline free_text (ASCII + CJK + blank line) renders distinct monotonically increasing line Ys.
            String multilineScene = """
                {"schema_version":1,"tree":{"labels":["A","B"],"root":3,"edges":[[3,1,1],[3,2,1]]},
                 "canvas":{"width":600,"height":400,"margins":[20,40,80,40]},
                 "layers":[{"type":"text","mode":"pixel","x":60,"y":90,"text":"First line\\n\\nThird 中文行","locator":"left","gap":0,"size":18,"fill_color":"#000000FF"}]}
                """;
            Path multilinePdf = tempRoot.resolve("multiline-free-text.pdf");
            new YyTreeBridge().exportPlot(multilineScene, multilinePdf.toString());
            PdfReader mlReader = new PdfReader(multilinePdf.toString());
            try {
                require(verifyEmbeddedFonts(mlReader.getPageN(1).getAsDict(PdfName.RESOURCES), new HashSet<>()) > 0,
                    "Expected embedded fonts in multiline free_text PDF");
            } finally { mlReader.close(); }
            try (PDDocument doc = Loader.loadPDF(multilinePdf.toFile())) {
                java.util.List<Float> firstY = new java.util.ArrayList<>();
                java.util.List<Float> thirdY = new java.util.ArrayList<>();
                String extracted = new PDFTextStripper() {
                    @Override protected void processTextPosition(TextPosition position) {
                        String u = position.getUnicode();
                        if ("F".equals(u)) firstY.add(position.getYDirAdj());
                        if ("中".equals(u)) thirdY.add(position.getYDirAdj());
                        super.processTextPosition(position);
                    }
                }.getText(doc);
                String compact = extracted.replaceAll("\\s+", "");
                require(compact.contains("Firstline") && compact.contains("Third中文行"),
                    "Missing multiline free_text content in PDF: " + extracted);
                require(!firstY.isEmpty() && !thirdY.isEmpty() && thirdY.getFirst() > firstY.getFirst() + 15,
                    "Multiline PDF lines did not advance vertically: " + firstY + " vs " + thirdY);
            }

            byte[] savedPdf = Files.readAllBytes(pdfPath);
            try {
                PdfExport.save(canvas, pdfPath.toFile(), List.of());
                throw new AssertionError("Expected PDF export with no embeddable fonts to fail");
            } catch (IllegalArgumentException expected) {
                require(expected.getMessage().contains("U+004C"), "Missing glyph diagnostic: " + expected);
                require(java.util.Arrays.equals(savedPdf, Files.readAllBytes(pdfPath)),
                    "Failed export replaced existing PDF");
            }
        } finally {
            if (prevProp == null) System.clearProperty("yytree.font.dir");
            else System.setProperty("yytree.font.dir", prevProp);
            try (var walk = Files.walk(tempRoot)) {
                walk.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                    try { Files.deleteIfExists(p); } catch (IOException ignored) { }
                });
            }
        }
        System.out.println("PdfExportTest passed (cjkFallback=" + mapper.cjkFallbackName
            + ", latinFallback=" + mapper.latinFallbackName
            + ", registeredFonts=" + mapper.delegate.getMapper().size() + ").");
    }
}
