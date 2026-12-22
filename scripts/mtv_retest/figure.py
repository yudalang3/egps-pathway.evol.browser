from matrix import *
import sys,io
sys.path.insert(0,'scripts')
from render_curated_figures_20261215_v6 import set_paper_style,draw_panel_header,INK,MUTED,MM,plt,mpl,Rectangle
from lxml import etree as E
import fitz
from PIL import Image
import numpy as np
set_paper_style()
mpl.rcParams.update({"svg.hashsalt":"mtv3d","font.family":"Arial","font.size":8,
                     "svg.fonttype":"none","pdf.fonttype":42,"ps.fonttype":42})
panel_size=(76*MM,106.5*MM)
fig=plt.figure(figsize=panel_size,dpi=300)
ax=fig.add_axes([0,0,1,1],xlim=(0,76),ylim=(106.5,0))
ax.axis("off")
draw_panel_header(ax,'d','Results by workflow and task',size=8.4)
xs=[33.8,44.6,56.7,69]
def txt(x,y,s,sz=6.55,bold=False,col=INK,ha='left'):
    ax.text(x,y,s,va='center',ha=ha,fontsize=sz,fontweight='bold' if bold else 'normal',color=col)
txt(.35,10,'Workflow',6.8,True)
for i,x in enumerate(xs):txt(x,10,'T'+str(i+1),7.25,True,ha='center')
for j,(name,*values) in enumerate(matrix):
    y=17+j*7
    txt(.35,y,name,6.35,False)
    for x,w,v in zip(xs,[10.2,9.3,13,10],values):
        bg,fg={'B':('#E3E5E9','#4D515B'),'P':('#F7ECD9','#74480C'),'NE':('#F1F4F7','#526272'),'3/4':('#DCEAF6','#244F71')}.get(v,('#D7EEE9','#115952'))
        if '·' in v and v!='3·3·3':bg,fg='#E1EDF7','#1C496B'
        ax.add_patch(Rectangle((x-w/2,y-2.98),w,5.96,lw=0,fc=bg))
        txt(x,y,v,6.85,True,fg,'center')
ax.plot([.3,74.5],[79,79],lw=.6,c='#B5C6D1')
for j,s in enumerate(['T1   Complete tracks (11)     T2   Full replays (3)','T3   Marks retained (3)     Data · circular · portrait','T4   Tree export checks (4) including tip matching','*   ggtreeExtra, ggforce (T2–3) and ape (T4)','†   Text columns in T1      P   Partial test','NE   Unresolved outcome      B   Access blocked']):
    txt(.35,83+j*4.1,s,6.35,j<3,INK if j<3 else MUTED)
for fmt in ['pdf','svg','jpg']:
    fig.savefig(dst/('figure_3d.'+fmt),transparent=fmt!='jpg',dpi=300)
fig.savefig(dst/'figure_3d.png',dpi=600,transparent=False)
fig.savefig(dst/'figure_3d.tiff',dpi=600,transparent=False,pil_kwargs={'compression':'tiff_lzw'})
fig.canvas.draw()
panel_bounds=ax.get_window_extent().transformed(fig.dpi_scale_trans.inverted()).bounds
plt.close(fig)
svg=E.parse(str(src/'figures/figure_3.svg'))
old=svg.find(".//*[@id='axes_5']")
panel=E.parse(str(dst/'figure_3d.svg')).find(".//*[@id='figure_1']")
for el in panel.iter():
    if el.get('id'):el.set('id','d_'+el.get('id'))
    if el.get('clip-path'):el.set('clip-path',el.get('clip-path').replace('url(#','url(#d_'))
# The panel fits entirely inside its bounding box.
for el in panel.iter():el.attrib.pop('clip-path',None)
panel.set('transform',f'translate({100*72*MM} {87.5*72*MM})')
panel.set('id','axes_5')
old.getparent().replace(old,panel)
svg.write(str(dst/'figure_3.svg'),encoding='utf-8',xml_declaration=True)
pdf=fitz.open(src/'figures/figure_3.pdf')
page=pdf[0]
def pix(page):return np.frombuffer(page.get_pixmap(dpi=300).samples,dtype=np.uint8)
before=pix(page)
area=fitz.Rect(*[v*72*MM for v in [100,87.5,176,194]])
page.add_redact_annot(area+(-1,-1,1,1),fill=(1,1,1))
page.apply_redactions(images=0,graphics=1)
page.show_pdf_page(area,fitz.open(dst/'figure_3d.pdf'),0)
pdf.save(dst/'figure_3.pdf',garbage=4,deflate=True)
out=fitz.open(dst/'figure_3.pdf')
assert 'Cross-tool task coverage' not in out[0].get_text()
pm=out[0].get_pixmap(dpi=300)
im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
im.save(dst/'figure_3.jpg',dpi=(300,300),quality=97,subsampling=0)
hi=out[0].get_pixmap(dpi=600)
Image.frombytes("RGB",(hi.width,hi.height),hi.samples).save(dst/'figure_3.tiff',dpi=(600,600),compression='tiff_lzw')
changed=np.where((np.asarray(im)!=before.reshape(pm.height,pm.width,3)).any(axis=2))
print('Figure 3 difference bounds at 300 dpi',min(changed[1]),min(changed[0]),max(changed[1]),max(changed[0]))
assert min(changed[1])>=1160 and min(changed[0])>=1010
layout={'schema_version':1,'figure':{'width_pt':pm.width*72/300,'height_pt':pm.height*72/300},'panels':[]}
clips=svg.findall('.//{*}clipPath/{*}rect')
for i,letter in zip([0,1,3,4],'abcd'):
    x,y,w,h=[float(clips[i].get(k)) for k in ['x','y','width','height']]
    if letter=='d':
        assert abs(panel_bounds[2]*72-w)<0.01 and abs(panel_bounds[3]*72-h)<0.01
        assert abs(area.x0-x)<0.01 and abs(area.y0-y)<0.01
    layout['panels'].append({'id':letter,'bbox_pt':[x,y,x+w,y+h]})
layout['row_groups']=[['a','b'],['c','d']]
(b/'figure.alignment-layout.json').write_text(json.dumps(layout,indent=2))

