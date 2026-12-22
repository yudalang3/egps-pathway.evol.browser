const {chromium}=require("playwright"),fs=require('fs');
const dir="logs/tool_tasks/20261221-retest/web/",tree='data/case_study/human_cyp57/human_cyp57_bionj.nwk';
async function run(browser,variant){
 const p=await browser.newPage({viewport:{width:1600,height:1100}});
 p.setDefaultTimeout(8000);
 const click=(x,y)=>p.mouse.click(x,y),text=t=>p.getByText(t,{exact:true}).first().click(),wait=ms=>p.waitForTimeout(ms);
 const file=async(f,n)=>p.evaluate(f=>window.fixture=f,{name:n||f.split('/').pop(),contents:fs.readFileSync(f,'utf8')});
 const entry=async(x,y,v)=>{await click(x,y);await p.keyboard.press("Control+a");await p.keyboard.type(String(v));await p.keyboard.press('Enter');await wait(450)};
 const download=async(y,f)=>{const d=p.waitForEvent('download',{timeout:24000});await click(1570,y);await p.getByText('Download',{exact:true}).last().click({timeout:2200}).catch(()=>{});await(await d).saveAs(dir+f);await wait(700)};
 await p.context().addInitScript(()=>{window.showOpenFilePicker=async()=>{const f=new File([window.fixture.contents],window.fixture.name,{type:'text/plain'});return [{kind:'file',name:f.name,getFile:async()=>f}]}}); 
 try {
 await p.goto("https://www.chiplot.online/canvas/normalTree.html",{waitUntil:'domcontentloaded',timeout:50000});
 await wait(5500);await p.getByText('Got it!',{exact:true}).first().click({timeout:1300}).catch(()=>{});
 if(variant.startsWith('replay')){
   await file(dir+'aligned-base.json');await click(1569,315);await wait(4500);await text('export');await wait(500)
 }else{
   await file(tree);await click(1569,107);await wait(3300);
   await click(1320,24);await click(22,22);await wait(900);
   await file(dir+'../cyp57-'+(variant==='data'?'updated':'input')+'.tsv','data.tsv');
   await click(212,292);await wait(1200);await text('data.tsv');await click(32,1051);
   await p.locator('select').filter({hasText:'text map'}).first().selectOption({label:'text map'});await text('Select all');await text('Add');await wait(900)
   await click(1090,118);await wait(500);await click(97,380);await wait(650);
   await entry(1510,102,1160);await click(1260,24);await wait(500);await click(1265,119);await wait(500);
   await entry(1510,141,(variant==='portrait'?370.42:423.33));await entry(1510,180,variant==='portrait'?423.33:370.42);await entry(1510,310,318);await text('export');await wait(450);
 }
 const prefix='aligned-'+variant;
 await p.screenshot({path:dir+prefix+'.png'});
 await download(313,prefix+'.svg');if(variant==='base')await download(401,prefix+'.json');
 console.log(prefix,fs.readFileSync(dir+prefix+'.svg','utf8').split('text-circle-style-text-map-0').length-1);
 }finally{await p.close()}
}
(async()=>{const browser=await chromium.launch({channel:'chrome',headless:true});
 try{for(const v of process.argv.slice(2))await run(browser,v)}finally{await browser.close()}})()
