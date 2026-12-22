import figtree.application.ExportTreeDialog;
import figtree.application.FigTreeFrame;
import figtree.treeviewer.ExtendedTreeViewer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import javax.swing.SwingUtilities;
import jebl.evolution.taxa.Taxon;
import jebl.evolution.trees.RootedTree;

/** Drive FigTree's selection and export actions on the benchmark bird tree. */
public final class ProbeFigTreeBirdEditing extends FigTreeFrame {
    private ProbeFigTreeBirdEditing() {
        super("FigTree local export test");
    }

    private void exportNewick(Path path, boolean selection) throws Exception {
        try (var out = Files.newBufferedWriter(path, StandardCharsets.UTF_8)) {
            writeTreeFile(out, ExportTreeDialog.Format.NEWICK, false, false, false, false, selection);
        }
    }

    private void test(Path input, Path work) throws Exception {
        if (!readFromFile(input.toFile())) throw new IllegalStateException("FigTree did not open the input");
        var viewerField = FigTreeFrame.class.getDeclaredField("treeViewer");
        viewerField.setAccessible(true);
        var viewer = (ExtendedTreeViewer) viewerField.get(this);
        var tree = (RootedTree) viewer.getCurrentTree();
        var present = tree.getTaxa().stream().map(Taxon::getName).sorted().toList();
        if (present.size() != 23 || !present.contains("Ciconiiformes")) throw new IllegalStateException("Unexpected input");
        exportNewick(work.resolve("original-export.nwk"), false);

        viewer.selectTaxa(present.stream().filter(name -> !name.equals("Ciconiiformes")).toList());
        exportNewick(work.resolve("selected-exclusion.nwk"), true);
        exportNewick(work.resolve("after-selection-full.nwk"), false);

        viewer.clearSelectedTaxa();
        viewer.selectTaxa(List.of("Tinamiformes"));
        var target = tree.getNode(Taxon.getTaxon("Tinamiformes"));
        double before = tree.getLength(target);
        viewer.annotateSelected("Length", 20.8);
        double after = tree.getLength(target);
        System.out.printf("Annotation on node: %s; on taxon: %s%n",
                target.getAttribute("Length"), tree.getTaxon(target).getAttribute("Length"));
        System.out.printf(java.util.Locale.ROOT, "Tinamiformes structural length %.15g -> %.15g%n", before, after);
        exportNewick(work.resolve("after-length-annotation.nwk"), false);
    }

    public static void main(String[] args) throws Exception {
        SwingUtilities.invokeAndWait(() -> {
            var frame = new ProbeFigTreeBirdEditing();
            try {
                frame.test(Path.of(args[0]), Path.of(args[1]));
            } catch (Exception e) {
                throw new IllegalStateException("FigTree bird exercise failed", e);
            } finally {
                frame.dispose();
            }
        });
    }
}
