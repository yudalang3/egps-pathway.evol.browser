const {chromium}=require("playwright"),fs=require('fs');
const dir="logs/tool_tasks/20261221-retest/",read=f=>fs.readFileSync(f,'utf8').trim();
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const data=read(dir+"cyp57-input.tsv").replace(/\r\n/g,'\n').replace(/^name/,'node_id');
 for(const key of ['node_id',...data.split(/\r?\n/)[0].split('\t').slice(1)]){
 const p=await browser.newPage({viewport:{width:1600,height:1400}});
 await p.setContent('<body style="margin:0"><div id="tree" style="width:100vw;height:100vh"></div>');
 await p.addScriptTag({path:'temp/tool_tasks/vendor/heat-node/node_modules/@grunwaldlab/heat-tree/dist/heat-tree.iife.min.js'});
 const config={name:"CYP57",tree:read("data/case_study/human_cyp57/human_cyp57_bionj.nwk"),metadata:[{name:'CYP57',data}],aesthetics:{tipLabelColor:'Clan'}};
 if(key!=='node_id')config.aesthetics.tipLabelText=key;
 await p.evaluate(config=>HeatTree.heatTree('#tree',config,{layout:'rectangular',isolation:'none',autoZoom:'Both',transitionDuration:0}),config);
 await p.waitForTimeout(700);
 const svg=await p.evaluate(()=>[...document.querySelectorAll('svg')].sort((a,b)=>b.querySelectorAll('text').length-a.querySelectorAll('text').length)[0].outerHTML);
 fs.writeFileSync(dir+'heat/field-'+key+'.svg',svg);
 await p.close();
 }
 }finally{await browser.close()}
})()
