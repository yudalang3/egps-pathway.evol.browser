package api.rpython.yytree;

import com.itextpdf.text.pdf.PRStream;
import com.itextpdf.text.pdf.PdfArray;
import com.itextpdf.text.pdf.PdfDictionary;
import com.itextpdf.text.pdf.PdfName;
import com.itextpdf.text.pdf.PdfNumber;
import com.itextpdf.text.pdf.PdfObject;
import com.itextpdf.text.pdf.PdfReader;
import com.itextpdf.text.pdf.PdfStream;
import org.apache.pdfbox.Loader;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.text.PDFTextStripper;

import javax.swing.JComponent;
import java.awt.*;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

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

    private static String collectFormStreams(PdfDictionary resources, Set<Integer> seen) throws IOException {
        if (resources == null) return "";
        StringBuilder sb = new StringBuilder();
        PdfDictionary xobjects = resources.getAsDict(PdfName.XOBJECT);
        if (xobjects != null) {
            for (PdfName key : xobjects.getKeys()) {
                PdfStream stream = xobjects.getAsStream(key);
                if (stream instanceof PRStream pr && PdfName.FORM.equals(stream.getAsName(PdfName.SUBTYPE))) {
                    int id = System.identityHashCode(stream);
                    if (seen.add(id)) {
                        sb.append(new String(PdfReader.getStreamBytes(pr), StandardCharsets.ISO_8859_1)).append('\n');
                        sb.append(collectFormStreams(stream.getAsDict(PdfName.RESOURCES), seen));
                    }
                }
            }
        }
        return sb.toString();
    }

    private static boolean hasFallbackFontMatching(PdfDictionary resources, Set<Integer> seen, boolean checkBold) {
        if (resources == null) return false;
        PdfDictionary fonts = resources.getAsDict(PdfName.FONT);
        if (fonts != null) {
            for (PdfName key : fonts.getKeys()) {
                PdfDictionary font = fonts.getAsDict(key);
                if (font == null) continue;
                PdfName base = font.getAsName(PdfName.BASEFONT);
                String baseName = base == null ? "" : base.toString().toLowerCase(Locale.ROOT);
                if (baseName.contains("arial")) continue;
                if (checkBold && baseName.contains("bold")) return true;
                if (!checkBold) {
                    PdfArray descendants = font.getAsArray(PdfName.DESCENDANTFONTS);
                    PdfDictionary desc = descendants != null && !descendants.isEmpty()
                        ? descendants.getAsDict(0).getAsDict(PdfName.FONTDESCRIPTOR)
                        : font.getAsDict(PdfName.FONTDESCRIPTOR);
                    PdfNumber angle = desc == null ? null : desc.getAsNumber(PdfName.ITALICANGLE);
                    if (angle != null && Math.abs(angle.doubleValue()) > 0.1) return true;
                }
            }
        }
        PdfDictionary xobjects = resources.getAsDict(PdfName.XOBJECT);
        if (xobjects != null) {
            for (PdfName key : xobjects.getKeys()) {
                PdfStream stream = xobjects.getAsStream(key);
                if (stream != null && PdfName.FORM.equals(stream.getAsName(PdfName.SUBTYPE))) {
                    int id = System.identityHashCode(stream);
                    if (seen.add(id) && hasFallbackFontMatching(stream.getAsDict(PdfName.RESOURCES), seen, checkBold))
                        return true;
                }
            }
        }
        return false;
    }

    private static boolean hasItalicShearTm(String contentStream) {
        Matcher m = Pattern.compile(
            "([-+]?[0-9]*\\.?[0-9]+)\\s+([-+]?[0-9]*\\.?[0-9]+)\\s+([-+]?[0-9]*\\.?[0-9]+)\\s+([-+]?[0-9]*\\.?[0-9]+)\\s+[-+]?[0-9]*\\.?[0-9]+\\s+[-+]?[0-9]*\\.?[0-9]+\\s+Tm")
            .matcher(contentStream);
        while (m.find()) {
            double c = Double.parseDouble(m.group(3));
            if (Math.abs(c) > 0.05) return true;
        }
        return false;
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

            // Verify fallback runs preserve Bold and Italic styling (either real styled face or iText synthetic bold/italic).
            Path boldPdf = tempRoot.resolve("bold-fallback.pdf");
            PdfExport.save(singleStringCanvas(new Font("Arial", Font.BOLD, 14), "Bold中文B"), boldPdf.toFile(), dirs);
            try (PDDocument doc = Loader.loadPDF(boldPdf.toFile())) {
                String compact = new PDFTextStripper().getText(doc).replaceAll("\\s+", "");
                require(compact.contains("Bold中文B"), "Missing bold mixed-script text: " + compact);
            }
            PdfReader boldReader = new PdfReader(boldPdf.toString());
            try {
                PdfDictionary res = boldReader.getPageN(1).getAsDict(PdfName.RESOURCES);
                require(verifyEmbeddedFonts(res, new HashSet<>()) >= 2, "Expected embedded Latin + CJK fonts in bold-fallback.pdf");
                String streamText = collectFormStreams(res, new HashSet<>());
                boolean realBold = hasFallbackFontMatching(res, new HashSet<>(), true);
                boolean syntheticBold = streamText.contains("2 Tr");
                require(realBold || syntheticBold,
                    "Bold styling lost on CJK fallback run (neither bold fallback face nor '2 Tr' synthetic bold found)");
            } finally { boldReader.close(); }

            Path italicPdf = tempRoot.resolve("italic-fallback.pdf");
            PdfExport.save(singleStringCanvas(new Font("Arial", Font.ITALIC, 14), "Italic中文I"), italicPdf.toFile(), dirs);
            try (PDDocument doc = Loader.loadPDF(italicPdf.toFile())) {
                String compact = new PDFTextStripper().getText(doc).replaceAll("\\s+", "");
                require(compact.contains("Italic中文I"), "Missing italic mixed-script text: " + compact);
            }
            PdfReader italicReader = new PdfReader(italicPdf.toString());
            try {
                PdfDictionary res = italicReader.getPageN(1).getAsDict(PdfName.RESOURCES);
                require(verifyEmbeddedFonts(res, new HashSet<>()) >= 2, "Expected embedded Latin + CJK fonts in italic-fallback.pdf");
                String streamText = collectFormStreams(res, new HashSet<>());
                boolean realItalic = hasFallbackFontMatching(res, new HashSet<>(), false);
                boolean syntheticItalic = hasItalicShearTm(streamText);
                require(realItalic || syntheticItalic,
                    "Italic styling lost on CJK fallback run (neither italic fallback face nor sheared Tm found)");
            } finally { italicReader.close(); }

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
