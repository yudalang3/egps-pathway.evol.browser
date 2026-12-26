# eGPS Pathway Evolution Browser

> **English** | [简体中文](README_zh.md)

A comprehensive **Pathway evolutionary browser** module suite for evolutionary analysis, multiple sequence alignment (MSA), phylogenetic tree construction, and pathway evolution visualization.

![Pathway Evolution Browser screenshot](https://github.com/yudalang3/egps-pathway.evol.browser/blob/main/snapshot/ScreenShot_PEBrowser.png?raw=true)

If you would like a bundled version that includes egps-base, egps-shell, and egps-pathway.evol.browser, please visit: https://github.com/EvolGenLab/eGPS_2.0

> [!IMPORTANT]
> **For end users who don't want to learn eGPS2 in depth**, please go to: https://github.com/yudalang3/egps-pathway.evol.browser/releases/tag/Transfer-Notification

## Overview

**eGPS Pathway Evolution Browser** is a plugin module for the eGPS2 platform that provides 23 module-loader entry points, including the core bioinformatics workflow tools and additional tree/evolution visualization utilities. The module suite supports a complete workflow from gene sequence retrieval to phylogenetic tree construction and evolutionary distance analysis.

### Key Features

- **Pathway evolutionary browser**: Interactive visualization with phylogenetic context of biological pathways
- **Phylogenetic workflows**: Build trees from MSA/MAF/distance matrices
- **MSA toolkit**: MAFFT alignment, trimming, and multi-format viewers
- **Evolutionary distance analysis**: Distance matrix computation and heatmap visualization

## System Requirements

- **Java**: JDK 25 or higher
- **Memory**: Minimum 4GB heap (recommended: `-Xmx8g`)
- **Platform**: Windows, macOS, Linux

### Optional Dependencies

- **MAFFT**: Required for multiple sequence alignment operations (external dependency)
  - The system can auto-detect MAFFT installation paths
  - Supports custom MAFFT configuration

## Project Structure

```
egps-pathway.evol.browser/
├── src/module/                    # Source code modules
│   ├── ambigbse/                 # Ambiguous nucleotide tools
│   ├── evoldist/                 # Evolutionary distance (3 modules)
│   ├── evolview/                 # Evolution visualization modules
│   ├── multiseq/                 # Multiple sequence alignment (6 modules)
│   ├── pill/                     # Pathway illuminator
│   ├── treebuilder/              # Tree construction (4 modules)
│   ├── evoltrepipline/          # Shared pipeline components
│   └── [other utilities]/
├── dependency-egps/              # External JAR dependencies
├── docs/                         # Documentation (current)
├── src/api/rpython/             # External language bridge APIs for R/Python workflows
├── out/                          # Build output
├── CLAUDE.md                    # Developer guidance
├── compile.sh                   # Linux/macOS bash build script
└── compile.bat                  # Windows cmd.exe build script
```

## Build & Compilation

### Automatic Compilation

**Windows (cmd.exe or PowerShell):**

```bat
compile.bat
```

**Linux/macOS/Git Bash/WSL:**

```bash
bash compile.sh
```

### Manual Compilation

**Windows PowerShell:**

```powershell
Get-ChildItem -Path src/api, src/module -Recurse -File -Filter *.java |
  ForEach-Object { $_.FullName } |
  Set-Content -Path "$env:TEMP\egps_pathway_sources.txt" -Encoding ASCII

javac -encoding UTF-8 `
  -d out\production\egps-pathway.evol.browser `
  -cp "dependency-egps/*" `
  "@$env:TEMP\egps_pathway_sources.txt"
```

**Linux/macOS/Git Bash/WSL:**

```bash
javac -encoding UTF-8 \
  -d ./out/production/egps-pathway.evol.browser \
  -cp "dependency-egps/*" \
  $(find src/api src/module -type f -name "*.java")
```

### Build Output

Compiled classes: `./out/production/egps-pathway.evol.browser`

## Running the Application

### Development Mode

**Windows:**

```powershell
java -cp "out\production\egps-pathway.evol.browser;dependency-egps/*" `
  -Xmx12g @eGPS.args `
  egps2.Launcher4Dev
```

**Linux/macOS/Git Bash/WSL:**

```bash
java -cp "out/production/egps-pathway.evol.browser:dependency-egps/*" \
  -Xmx12g @eGPS.args \
  egps2.Launcher4Dev
```

### Production Mode

**Windows:**

```powershell
java -cp "out\production\egps-pathway.evol.browser;dependency-egps/*" `
  -Xmx12g @eGPS.args `
  egps2.Launcher
```

**Linux/macOS/Git Bash/WSL:**

```bash
java -cp "out/production/egps-pathway.evol.browser:dependency-egps/*" \
  -Xmx12g @eGPS.args \
  egps2.Launcher
```

### Launch Specific Module

**Windows:**

```powershell
java -cp "out\production\egps-pathway.evol.browser;dependency-egps/*" `
  -Xmx12g @eGPS.args `
  egps2.Launcher com.package.ModuleClassName
```

**Linux/macOS/Git Bash/WSL:**

```bash
java -cp "out/production/egps-pathway.evol.browser:dependency-egps/*" \
  -Xmx12g @eGPS.args \
  egps2.Launcher com.package.ModuleClassName
```

### Module Launcher Scripts

`launchers/` contains a `launch_module_<name>.bat` / `.sh` pair for each of the 23 modules. Each entry starts the eGPS2 desktop and opens and selects its target module. Scripts locate the project root automatically, including when invoked from another directory.

On Windows, double-click a `.bat` file or run it from PowerShell:

```powershell
.\launchers\launch_module_modern_tree_view.bat
.\launchers\launch_module_pathway_family_browser.bat
```

WSL requires Linux JDK 25 or newer and WSLg or a configured X server. From the project root:

```bash
bash launchers/launch_module_modern_tree_view.sh
bash launchers/launch_module_pathway_family_browser.sh
```

Scripts prefer `JAVA_HOME`, then Java on `PATH`; the WSL entries reject Windows Java. First compile and copy resources for the target platform (`compile.bat` on Windows; `bash compile.sh` in WSL) and provide the JARs in `dependency-egps/`. Launchers do not build automatically and use a `12g` maximum heap. Extra arguments are not forwarded to Launcher; import data through the module UI. Windows failures pause to display the error and preserve the exit code. WSL scripts have not been runtime-verified; validation is left to the user.

Available filename suffixes: `ambiguous_nucleotide`, `evolutionary_distance_view`, `gene_to_distance`, `msa_to_distance`, `gene_browser`, `gene_family_browser`, `modern_tree_view`, `pathway_family_browser`, `tree_barplot`, `mafft_aligner`, `reference_aligner`, `alignment_trimmer`, `alignment_view`, `alignment_diversity`, `gene_to_msa`, `pathway_illuminator`, `tree_from_distance`, `tree_from_maf`, `tree_from_msa`, `gene_to_tree`, `tree_operator`, `tree_node_collector`, `tree_tanglegram`.

## Modules

The suite currently contains 23 module-loader entry points. The core documented workflow modules are organized as follows:

### Sequence Tools
- **ambigbse**: Converts IUPAC ambiguous nucleotide codes (R, Y, M, K, S, W, H, B, V, D, N) to concrete sequences and reverse complements

### Evolutionary Distance Analysis (3 modules)
- **evoldist/gene2dist**: Retrieve MSA from Ensembl/eGPS cloud sequences and compute evolutionary distance
- **evoldist/msa2distview**: Distance matrix calculation from MSA files (JC69, K2P, Tamura-Nei)
- **evoldist/view**: Heatmap visualization of evolutionary distance matrices

### Evolutionary Visualization (3 modules)
- **evolview/gfamily**: Interactive gene family browser with phylogenetic trees and sequence structures
- **evolview/moderntreeviewer**: Modern phylogenetic tree viewer with multiple layouts
- **evolview/pathwaybrowser**: Biological pathway visualization with phylogenetic context

### Multiple Sequence Alignment (6 modules)
- **multiseq/aligner**: MAFFT wrapper for fast multiple sequence alignment
- **multiseq/alignerwithref**: Reference-based MSA with MAFFT
- **multiseq/alignment/trimmer**: Trim MSA based on reference sequence
- **multiseq/alignment/view**: Interactive MSA viewer (ClustalW, FASTA, PHYLIP, NEXUS, etc.)
- **multiseq/deversitydescriptor**: Text-based alignment diversity metrics
- **multiseq/gene2msa**: Retrieve gene sequences from Ensembl/eGPS cloud and generate MSA

### Pathway Tools
- **pill**: Pathway diagram drawing and editing tool (Pathway Illuminator)

### Tree Construction (4 modules)
- **treebuilder/gene2tree**: Obtain MSA from Ensembl/UCSC and construct gene phylogenetic trees
- **treebuilder/frommsa**: Construct phylogenetic trees from multiple sequence alignments
- **treebuilder/frommaf**: Construct phylogenetic trees from MAF (Multiple Alignment Format) files
- **treebuilder/fromdist**: Construct phylogenetic trees from evolutionary distance matrices

### Additional Tree and Evolution Utilities
- **treeconveop**: Tree conversion and node-information operations
- **treenodecoll**: Tree node collection utilities
- **treetanglegram**: Tanglegram visualization tools
- **evolview/genebrowser**: Gene browser visualization
- **evolview/treebarplot**: Tree-associated bar plot visualization

## Architecture

### Module System

The application follows a modular architecture based on the `IModuleLoader` interface:

- Each module implements `IModuleLoader` interface
- UI panels extend `ModuleFace` abstract class
- Dynamic module loading and discovery

### Module Versioning

All modules implement semantic versioning (Major.Minor.Patch):

```java
@Override
public ModuleVersion getVersion() {
    return new ModuleVersion(1, 0, 0);
}
```

### Dependency Management

The codebase maintains a **Directed Acyclic Graph (DAG)** architecture—no circular dependencies between modules.

## Configuration

User configuration is managed by the eGPS shell/mainframe dependency through `EGPSProperties.PROPERTIES_DIR`:
- **First-time launch**: Creates configuration directory structure
- **Module discovery**: Automatic classpath scanning and plugin loading
- **MAFFT integration**: Auto-detection of MAFFT installation paths

## External Language Integration

Java-side R and Python bridge entry points are centralized under `src/api/rpython/`.

Current examples include:

- `API4R`
- `RlangInterfaceEGPS`
- `ModernTreeViewPyLauncher`
- `PathwayFamilyBrowserPyLauncher`
- `EvolTreeManipulator`

## Development

### Logging

**Important**: Always use SLF4J Logger instead of `System.out.println()`:

```java
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

private static final Logger log = LoggerFactory.getLogger(MyClass.class);
log.info("Message: {}", value);
log.error("Error: {}", exception.getMessage());
```

### UTF-8 Encoding

The system enforces UTF-8 encoding:
```
System.setProperty("file.encoding", "UTF-8")
```

### HTML Documentation

For Swing `JEditorPane` support, use **HTML 3.2** with CSS 1.0:
- No HTML5 semantic tags
- No CSS3 features (flexbox, grid, etc.)
- Use inline styles or `<style>` tags
- Use HTML tables for layout

## Dependencies

**Key libraries:**
- Swing/SwingX - GUI framework
- Apache Commons (IO, Math3, Collections4, etc.)
- iText - PDF generation
- MigLayout - UI layout
- HTSJdk - Genomics file formats
- FastJSON - JSON processing
- SLF4J - Logging framework
- POI - Office file handling

See `dependency-egps/` for complete list of JARs.

## License

Software source code and the `yytree` R package are licensed under the Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE) for details.

- **Bundled third-party example data**: Modern Tree View examples `04-bird-orders.nwk` and `05-hiv-sequences.nwk` (from CRAN `ape` 5.8-1, Emmanuel Paradis et al.; citing Sibley & Ahlquist 1990 and Strimmer & Pybus 2001) are standalone aggregated data resources redistributed under **GPL-3** (selected from `ape`'s `GPL-2 | GPL-3` options for Apache-2.0 compatibility). See [SOURCES.txt](src/module/evolview/moderntreeviewer/examples/SOURCES.txt) and [APE-DATA-GPL-3.txt](src/module/evolview/moderntreeviewer/examples/APE-DATA-GPL-3.txt).
- **Distribution isolation & integrated release license**: None of these `ape` GPL-3 data files are bundled in `yytree` (`yytree_*.tar.gz`, `yytree_*.zip`, or `yytree-bridge.jar`). Third-party Java runtime JARs under `dependency-egps/` retain their upstream `LICENSE` and `NOTICE` notices. Because the integrated eGPS2 desktop binary distribution bundles `itextpdf-5.1.3.jar` (GNU AGPLv3), the integrated eGPS2 release packages are distributed as a whole under **GNU AGPLv3** while individual module source repositories remain **Apache-2.0** (one-way compatible with AGPLv3):
  - `egps-base`, `egps-shell`, `egps-SeqTools`, `egps-chorddiagram`, `egps-heatmap`, `egps-sanky-venn`: `https://github.com/EvolGenLab/eGPS_2.0`
  - `egps-pathway.evol.browser` & `yytree`: `https://github.com/yudalang3/egps-pathway.evol.browser`
  - `egps-mutationPre`: `https://github.com/yudalang3/egps-mutationPre`

## Platform Support

- **Windows**: Fully supported
- **macOS**: Fully supported
- **Linux**: Fully supported

## Documentation

For detailed developer information, see:
- [docs/current/README.md](docs/current/README.md) - Current documentation index (local AI developer guidance is in untracked `CLAUDE.md` / `AGENTS.md`)
- [modules_we_have.md](docs/current/modules_we_have.md) - Detailed module specifications (all 23 modules)
- [launchers/README.md](launchers/README.md) & [standalone_launch_roadmap.md](standalone_launch_roadmap.md) - Module launcher scripts and standalone launch architecture evaluation
- [rPackage/README.md](rPackage/README.md) - `yytree` R package user and developer guide
- [src/api/rpython/README.md](src/api/rpython/README.md) - R/Python bridge entry-point guide

## Contributing

When developing or extending modules:

1. Implement `IModuleLoader` interface
2. Extend `ModuleFace` for UI
3. Follow semantic versioning in `getVersion()`
4. Maintain DAG architecture (no circular dependencies)
5. Use SLF4J for logging
6. Add HTML 3.2-compliant documentation

## Contributors

- codex
- Claude

## Support

For issues, questions, or contributions, please refer to the project documentation in [docs/current/](docs/current/).

---

**Project**: eGPS2 Pathway Evolution Browser
**Version**: 2.2.0
**Last Updated**: 2026-12-26
