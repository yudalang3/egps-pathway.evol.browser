using System.Collections.Generic;
using System.IO;
using PhyloTree;
using TreeViewer;
using VectSharp;

namespace BirdReferenceImage
{
    public static class CustomCode
    {
        public static Point[] PerformPlotAction(TreeNode tree, Dictionary<string, Point> coordinates,
                                                Graphics graphics, InstanceStateData stateData)
        {
            var image = new RasterImage(File.ReadAllBytes("__REFERENCE_RGB__"), 1600, 1400, PixelFormats.RGB, false);
            graphics.DrawRasterImage(0, 1000, 1600, 1400, image, tag: "reference-png");
            return new[] { new Point(0, 1000), new Point(1600, 2400) };
        }
    }
}
