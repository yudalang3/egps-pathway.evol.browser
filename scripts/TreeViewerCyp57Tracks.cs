using System;
using System.Collections.Generic;
using System.Linq;
using PhyloTree;
using TreeViewer;
using VectSharp;

namespace Cyp57Tracks
{
    public static class CustomCode
    {
        private const string TrackTable = "__TRACK_TABLE__";
        private const string LegendTable = "__LEGEND_TABLE__";
        private const string ScaleTable = "__SCALE_TABLE__";

        private static Colour HexColour(string hex)
        {
            double red = Convert.ToByte(hex.Substring(1, 2), 16) / 255.0;
            double green = Convert.ToByte(hex.Substring(3, 2), 16) / 255.0;
            double blue = Convert.ToByte(hex.Substring(5, 2), 16) / 255.0;
            return Colour.FromRgb(red, green, blue);
        }

        public static Point[] PerformPlotAction(TreeNode tree, Dictionary<string, Point> coordinates,
                                                Graphics graphics, InstanceStateData stateData)
        {
            try
            {
                return DrawTracks(tree, coordinates, graphics, stateData);
            }
            catch (Exception error)
            {
                Console.Error.WriteLine(error);
                throw;
            }
        }

        private static Point[] DrawTracks(TreeNode tree, Dictionary<string, Point> coordinates,
                                          Graphics graphics, InstanceStateData stateData)
        {
            var font = new Font(FontFamily.ResolveFontFamily(FontFamily.StandardFontFamilies.Helvetica), 10);
            Colour black = Colour.FromRgb(0, 0, 0);
            string[] tracks = TrackTable.Split('\n');
            string[] fields = tracks[0].Split('\t');
            var rows = tracks.Skip(1).Where(line => line.Length > 0).Select(line => line.Split('\t'))
                .ToDictionary(row => row[0]);
            var tips = tree.GetLeaves();
            const double cellWidth = 45;
            double cellHeight = 0.78 * (tips.Max(tip => coordinates[tip.Id].Y) -
                                        tips.Min(tip => coordinates[tip.Id].Y)) / (tips.Count - 1);
            double left = tips.Max(tip => coordinates[tip.Id].X) + 100;
            double top = tips.Min(tip => coordinates[tip.Id].Y);
            double bottom = tips.Max(tip => coordinates[tip.Id].Y);

            foreach (var tip in tips)
            {
                string[] row = rows[tip.Name];
                for (int column = 1; column < fields.Length; column++)
                {
                    graphics.FillRectangle(left + (column - 1) * cellWidth, coordinates[tip.Id].Y - cellHeight / 2,
                        cellWidth - 2, cellHeight, HexColour(row[column]), tag: $"cell-{tip.Name}-{fields[column]}");
                }
            }
            for (int column = 1; column < fields.Length; column++)
                graphics.FillText(left + (column - 1) * cellWidth, top - 14, fields[column], font, black);

            string[][] ends = { new[] { "CYP21A2", "CYP2C19" }, new[] { "CYP24A1", "CYP11B1" } };
            string[] names = { "Clan 2 (n=21)", "Mitochondrial (n=7)" };
            Colour[] highlights = { Colour.FromRgba(0.23, 0.51, 0.96, 0.15), Colour.FromRgba(0.96, 0.62, 0.04, 0.19) };
            for (int index = 0; index < ends.Length; index++)
            {
                var clade = tree.GetLastCommonAncestor(ends[index]);
                Point mrca = coordinates[clade.Id];
                var descendants = clade.GetLeaves();
                double upper = descendants.Min(tip => coordinates[tip.Id].Y) - cellHeight / 2;
                double lower = descendants.Max(tip => coordinates[tip.Id].Y) + cellHeight / 2;
                graphics.FillRectangle(mrca.X, upper, left - 6 - mrca.X, lower - upper,
                    highlights[index], tag: $"clade-{index + 1}");
                graphics.FillText(mrca.X + 4, mrca.Y - 6, names[index], font, black, tag: $"mrca-{index + 1}");
            }

            var colours = LegendTable.Split('\n').Skip(1)
                .Where(line => line.Length > 0).Select(line => line.Split('\t')).ToList();
            double legendY = bottom + 30;
            int columnIndex = 0;
            foreach (var group in colours.Where(row => row[0] != "Expression").GroupBy(row => row[0]))
            {
                double x = left + (columnIndex++) * 160;
                graphics.FillText(x, legendY, group.Key, font, black);
                int index = 0;
                foreach (string[] entry in group)
                {
                    double y = legendY + (++index) * 13;
                    graphics.FillRectangle(x, y - 8, 8, 8, HexColour(entry[2]), tag: $"legend-{group.Key}-{index}");
                    graphics.FillText(x + 12, y, entry[1], font, black);
                }
            }
            double scaleY = legendY + 178;
            string[] scale = ScaleTable.Split('\n')[1].Split('\t');
            graphics.FillText(left, scaleY, "Expression (log2(TPM+1))", font, black);
            int step = 0;
            foreach (string[] entry in colours.Where(row => row[0] == "Expression"))
                graphics.FillRectangle(left + step++, scaleY + 6, 1, 8, HexColour(entry[2]));
            graphics.FillText(left, scaleY + 26, scale[0], font, black);
            graphics.FillText(left + 225, scaleY + 26, scale[1], font, black);
            return new [] { new Point(0, top - 25), new Point(left + 11 * cellWidth, scaleY + 30) };
        }
    }
}
