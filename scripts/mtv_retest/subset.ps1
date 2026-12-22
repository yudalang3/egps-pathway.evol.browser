$ErrorActionPreference='Stop'
$w='temp/tool_tasks/20261221-retest/combined'
$l='logs/tool_tasks/20261221-retest/combined'
New-Item -ItemType Directory -Force $w,$l | Out-Null
$jar='temp/tool_tasks/vendor/FigTree/FigTree v1.4.4/lib/figtree.jar'
$probe=Get-Content scripts/ProbeFigTreeBirdEditing.java -Raw
$last='exportNewick(work.resolve("after-length-annotation.nwk"), false);'
$probe.Replace($last,$last+'
        viewer.clearSelectedTaxa();
        viewer.selectTaxa(present.stream().filter(name -> !name.equals("Ciconiiformes")).toList());
        exportNewick(work.resolve("combined.nwk"), true);') | Set-Content "$w/ProbeFigTreeBirdEditing.java" -Encoding utf8NoBOM
javac -encoding UTF-8 -cp $jar -d $w "$w/ProbeFigTreeBirdEditing.java" scripts/FigTreeMemoryPreferences.java
java '-Djava.util.prefs.PreferencesFactory=FigTreeMemoryPreferences' -cp "$w;$jar" ProbeFigTreeBirdEditing src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk $l *> "$l/check.log"
