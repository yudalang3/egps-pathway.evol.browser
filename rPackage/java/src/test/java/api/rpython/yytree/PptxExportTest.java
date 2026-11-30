package api.rpython.yytree;
import org.apache.poi.xslf.usermodel.*;
import java.awt.*;
import java.awt.geom.*;
public final class PptxExportTest {
    public static void main(String[] args) throws Exception {
        try(var ppt=new XMLSlideShow()) {
            var group=ppt.createSlide().createGroup();
            var parent=new PptxExport.Drawing(group,ppt);
            var child=(PptxExport.Drawing)parent.create();
            child.translate(100,200); child.rotate(Math.PI/2);
            child.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON);
            if(!parent.getTransform().isIdentity() || parent.getRenderingHint(RenderingHints.KEY_ANTIALIASING)!=null)
                throw new AssertionError("Child state leaked");
            child.setFont(new Font("Arial",Font.BOLD,12).deriveFont(12.5f));
            child.drawString("Editable",10f,20f);
            var text=(XSLFTextBox)group.getShapes().get(0);
            if(Math.abs(text.getRotation()-90)>1e-6 || text.getTextParagraphs().get(0).getTextRuns().get(0).getFontSize()!=12.5)
                throw new AssertionError("Rotation/font precision lost");
            double width=child.getFont().getStringBounds("Editable",child.getFontRenderContext()).getWidth();
            var metrics=child.getFont().getLineMetrics("Editable",child.getFontRenderContext());
            double height=metrics.getAscent()+metrics.getDescent();
            var expected=child.getTransform().transform(new Point2D.Double(10+width/2,20-metrics.getAscent()+height/2),null);
            if(expected.distance(text.getAnchor().getCenterX(),text.getAnchor().getCenterY())>.01)
                throw new AssertionError("Text transform lost");
        }
        // BLK-05: multiline free_text draws separate editable XSLFTextBox per non-empty line with increasing Y.
        var scene = com.alibaba.fastjson.JSON.parseObject("""
            {"schema_version":1,"tree":{"labels":["A","B"],"root":3,"edges":[[3,1,1],[3,2,1]]},
             "canvas":{"width":600,"height":400,"margins":[20,40,80,40]},
             "layers":[{"type":"text","mode":"pixel","x":120,"y":100,"text":"First line\\n\\nThird 中文行","locator":"center","gap":0,"size":18,"fill_color":"#123456FF"}]}
            """);
        var panelRef = new java.util.concurrent.atomic.AtomicReference<YyTreeBridge.YyTreePanel>();
        javax.swing.SwingUtilities.invokeAndWait(() -> panelRef.set(new YyTreeBridge.YyTreePanel(scene)));
        var panel = panelRef.get();
        panel.prepare();
        try(var ppt=new XMLSlideShow()) {
            var group=ppt.createSlide().createGroup();
            group.setAnchor(new Rectangle2D.Double(0,0,panel.logicalWidth,panel.logicalHeight));
            group.setInteriorAnchor(new Rectangle2D.Double(0,0,panel.logicalWidth,panel.logicalHeight));
            var g=new PptxExport.Drawing(group,ppt);
            panel.freeShapes.draw(g, panel.layers.getFirst(), true);
            g.dispose();
            if(group.getShapes().size()!=2)
                throw new AssertionError("Expected 2 text boxes for 2 non-empty lines, got "+group.getShapes().size());
            var box1=(XSLFTextBox)group.getShapes().get(0);
            var box2=(XSLFTextBox)group.getShapes().get(1);
            if(!"First line".equals(box1.getText().trim()) || !"Third 中文行".equals(box2.getText().trim()))
                throw new AssertionError("Multiline PPTX text mismatch: "+box1.getText()+" / "+box2.getText());
            if(box2.getAnchor().getY() <= box1.getAnchor().getY() + 15)
                throw new AssertionError("Multiline PPTX text boxes did not advance vertically");
        }
        System.out.println("PPTX state isolation, editable text, multiline text, transform and fractional font passed.");
    }
}
