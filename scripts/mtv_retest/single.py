from pathlib import Path
import csv,re,subprocess
b=Path("logs/tool_tasks/20261221-retest")
out=b/'figtree'
t=Path('temp/tool_tasks/20261221-retest')
jar='temp/tool_tasks/vendor/FigTree/FigTree v1.4.4/lib/figtree.jar'
with (b/'cyp57-input.tsv').open() as h:tab={x.pop('name'):x for x in csv.DictReader(h,delimiter='\t')}
s=(b/'figtree-base.nex').read_text()
for k in next(iter(tab.values())):
    def annotate(m):
        return m[1]+m[2]+',Field="'+tab[m[1]][k]+'"]'
    nx=re.sub(r'(\w+)(\[&Liver=[^\]]+)\]',annotate,s).replace('="Names"','="Field"')
    (out/(k+'.nex')).write_text(nx)
    with (out/(k+'.log')).open('w') as log:
        subprocess.run(['java','-Djava.awt.headless=true','-Djava.util.prefs.PreferencesFactory=FigTreeMemoryPreferences','-cp',str(t)+';'+jar,'figtree.application.FigTreeApplication','-graphic','SVG','-width','1600','-height','1400',str(out/(k+'.nex')),str(out/(k+'.svg'))],stdout=log,stderr=log,check=True)
