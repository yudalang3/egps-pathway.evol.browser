using System.Collections.Generic;
using PhyloTree;
using TreeViewer;
using VectSharp;

namespace Cyp57Marks
{
    public static class CustomCode
    {
        public static Point[] PerformPlotAction(TreeNode tree, Dictionary<string, Point> coordinates,
                                                Graphics graphics, InstanceStateData stateData)
        {
            Colour black = Colour.FromRgb(0, 0, 0);
            var font = new Font(FontFamily.ResolveFontFamily(FontFamily.StandardFontFamilies.Helvetica), 18);
            graphics.FillText(62, 30, "CYP57 review", font, black, tag: "replay-text");
            Point leaf = coordinates[tree.GetLastCommonAncestor(new[] { "CYP46A1" }).Id];
            Point mrca = coordinates[tree.GetLastCommonAncestor(new[] { "CYP21A2", "CYP2C19" }).Id];
            graphics.StrokePath(new GraphicsPath().MoveTo(leaf.X - 80, leaf.Y - 22).LineTo(leaf),
                                black, 2, tag: "replay-arrow");
            graphics.FillPath(new GraphicsPath().MoveTo(leaf).LineTo(leaf.X - 10, leaf.Y - 7)
                .LineTo(leaf.X - 12, leaf.Y + 1).Close(), black, tag: "replay-arrow-head");
            graphics.StrokePath(new GraphicsPath().MoveTo(mrca.X - 102, mrca.Y - 34)
                .CubicBezierTo(mrca.X - 85, mrca.Y - 46, mrca.X - 56, mrca.Y + 4, mrca.X, mrca.Y),
                black, 1, tag: "replay-bezier");
            return new[] { new Point(0, 0), new Point(1064, 798) };
        }
    }
}
