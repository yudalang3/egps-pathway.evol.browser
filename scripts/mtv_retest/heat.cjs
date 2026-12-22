const {chromium}=require('playwright'),fs=require('fs');
const base='logs/tool_tasks/20261221-retest/',dir=base+'heat/';
fs.mkdirSync(dir,{recursive:true});
const read=f=>fs.readFileSync(f,'utf8').trim();
const src='data/case_study/human_cyp57/human_cyp57_bionj.nwk';
const bird='src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk';
async function main(){
const browser=await chromium.launch({channel:'chrome',headless:true});
try {
const rows={};
for(const tag of ['base','reload1','reload2','reload3','Liver','data','circle','portrait','bird','control']){
 const w=tag==='portrait'?1400:1600,h=tag==='portrait'?1600:1400;
 const page=await browser.newPage({viewport:{width:w,height:h}});
 const ann=read(base+(tag==='data'?'cyp57-updated.tsv':'cyp57-input.tsv')).replace(/^name/,'node_id');
 const config={name:tag==='bird'?'bird':'CYP57',tree:read(tag==='bird'?bird:src)};
 if(tag!=='bird')Object.assign(config,{metadata:[{name:'CYP57',data:ann}],aesthetics:{tipLabelColor:['data','Liver'].includes(tag)?'Liver':'Clan'}});
 if(tag==='control')Object.assign(config,{name:'bird22',tree:read('temp/tool_tasks/20261221-retest/bird-expected.nwk'),metadata:[{name:'Groups',data:read(base+'bird-groups.tsv').replace('taxon','node_id')}],aesthetics:{tipLabelColor:'group'}});
 await page.setContent('<body style="margin:0"><div id="tree" style="width:100vw;height:100vh"></div>');
 await page.addScriptTag({path:'temp/tool_tasks/vendor/heat-node/node_modules/@grunwaldlab/heat-tree/dist/heat-tree.iife.min.js'});
 await page.evaluate(({config,tag})=>{HeatTree.heatTree('#tree',config,{layout:tag==='circle'?'circular':'rectangular',isolation:'none',autoZoom:'Both',transitionDuration:0})},{config,tag});
 await page.waitForTimeout(800);
 const info=await page.evaluate(()=>{const svg=[...document.querySelectorAll('svg')].sort((a,b)=>b.querySelectorAll('text').length-a.querySelectorAll('text').length)[0];return {svg:svg.outerHTML,text:document.body.innerText.slice(0,2000),labels:[...svg.querySelectorAll('text')].map(x=>[x.textContent.trim(),getComputedStyle(x).fill,x.getBBox().width]),controls:[...document.querySelectorAll('[title]')].map(x=>x.title)}});
 fs.writeFileSync(dir+tag+'.svg',info.svg);delete info.svg;rows[tag]=info;
 await page.screenshot({path:dir+tag+'.png'});await page.close();
 console.log(tag,info.labels.length);
}
fs.writeFileSync(dir+'observations.json',JSON.stringify(rows,null,1));
}finally{await browser.close()}}
main()
