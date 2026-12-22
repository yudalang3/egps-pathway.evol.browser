using System;
using System.Globalization;
using PhyloTree;
using TreeViewer;

namespace BirdReference
{
    public static class CustomCode
    {
        public static void PerformAction(ref TreeNode tree, TreeCollection trees, InstanceStateData stateData,
                                         Action<double> progressAction)
        {
            string[] measurement = "__BIRD_LENGTHS__".Split('\t');
            double stem = double.Parse(measurement[0], CultureInfo.InvariantCulture);
            double surviving = double.Parse(measurement[1], CultureInfo.InvariantCulture);
            double restored = double.Parse(measurement[2], CultureInfo.InvariantCulture);
            var existing = tree.GetLastCommonAncestor(new[] { "Gruiformes" });
            var ancestor = existing.Parent;
            if (tree.GetLeaves().Count != 22 || existing.Name != "Gruiformes"
                || Math.Abs(existing.Length - (stem + surviving)) > 1e-10)
                throw new InvalidOperationException("The reference reconstruction needs the pruned 22-tip task input.");
            var split = new TreeNode(ancestor) { Length = stem };
            ancestor.Children[ancestor.Children.IndexOf(existing)] = split;
            existing.Parent = split;
            existing.Length = surviving;
            split.Children.Add(existing);
            split.Children.Add(new TreeNode(split) { Name = "Ciconiiformes", Length = restored });
        }
    }
}
