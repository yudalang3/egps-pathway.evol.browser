const {chromium}=require('playwright'),fs=require('fs');
const dir='logs/tool_tasks/20261221-retest/web/';
fs.mkdirSync(dir,{recursive:true});
const tree='data/case_study/human_cyp57/human_cyp57_bionj.nwk',bird='src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk';
const sites={tvbot:'https://www.chiplot.online/tvbot.html',evol:'https://www.evolgenius.info/evolview-v3/',itol:'https://itol.embl.de/upload.cgi'};
async function capture(page,name){
 await page.waitForTimeout(1500);
 await page.screenshot({path:dir+name+'.png',timeout:4500}).catch(()=>{});
 const result=await page.evaluate(()=>({title:document.title,body:document.body.innerText.slice(0,3000),inputs:[...document.querySelectorAll('input,textarea,button,[title]')].map(x=>[x.tagName,x.type,x.id,x.name,x.placeholder,x.title,x.innerText?.slice(0,36)]).slice(0,170)}));
 fs.writeFileSync(dir+name+'.json',JSON.stringify(result,null,1));
}
async function run(name){
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 let p=await browser.newPage({viewport:{width:1600,height:1100}});
 p.setDefaultTimeout(10000);
 const link=dir+name+'-url.txt';
 if(name==='bird')sites.bird=sites.itol;
 if(name==='tvbot')await p.context().addInitScript(()=>{
   window.showOpenFilePicker=async()=>{
     const f=new File([window.fixture.contents],window.fixture.name,{type:'text/plain'});
     return [{kind:'file',name:f.name,getFile:async()=>f}]}
 });
 await p.goto(fs.existsSync(link)?fs.readFileSync(link,'utf8'):sites[name],{waitUntil:'domcontentloaded',timeout:45000});
 await p.waitForTimeout(3500);await capture(p,name);
 console.log(name,p.url().split('/').slice(0,3),p.frames().length);
 if(name==='bird'){
 const data=fs.readFileSync(bird,'utf8');
 if(!fs.existsSync(link)){
 await p.fill('#tname','Bird orders');await p.fill('#tree_text',data);await p.locator('input[type=submit]').click();
 await p.waitForTimeout(7000);if(p.url().includes('/tree/')) fs.writeFileSync(link,p.url())}
 const names=data.match(/[A-Za-z]+(?=:)/g).filter(n=>n!=='Ciconiiformes');
 if(names.length!==22)throw Error(names.join(' '));
 fs.writeFileSync(dir+'prune.txt','PRUNE\nDATA\n'+names.join('\n')+'\n');
 await p.locator('#annoFiles').setInputFiles(dir+'prune.txt');await p.waitForTimeout(3000);await capture(p,'itol-pruned');
 await p.locator('#export-tab').click();await p.locator('#exportFormat').selectOption({label:'Newick tree'});await capture(p,'newick');
 const down=p.waitForEvent('download',{timeout:40000});await p.locator('#exButM').click();
 await (await down).saveAs(dir+'pruned.nwk')
 }
 if(name==='tvbot'){
 const popup=p.context().waitForEvent('page',{timeout:5000}).catch(()=>null);
 await p.getByText('Get Started',{exact:true}).first().click();
 p=(await popup)||p;await p.waitForTimeout(4000);await capture(p,'tv-editor');
 console.log(p.url());
 const tests=process.env.MTV_CONTROL ? [['control','temp/tool_tasks/20261221-retest/bird-expected.nwk']] : [['cyp',tree],['bird',bird]];
 for(const [tag,src] of tests){
 if(tag==='bird'){await p.reload({waitUntil:'domcontentloaded'});await p.waitForTimeout(4000)}
 await p.getByText('Got it!',{exact:true}).click({timeout:1000}).catch(()=>{});
 p.on('pageerror',e=>console.log(e.message.slice(0,150)));
 await p.evaluate(f=>window.fixture=f,{name:tag+'.nwk',contents:fs.readFileSync(src,'utf8')});
 await p.mouse.click(1569,107);
 await p.waitForTimeout(3500);await capture(p,'tv-'+tag);
 console.log(await p.evaluate(()=>[document.querySelectorAll('canvas').length,document.querySelectorAll('svg text').length,document.body.innerText.slice(-380)]));
 await p.mouse.click(1569,145);await capture(p,'tv-view-'+tag);
 await p.keyboard.press('Escape');
 await p.getByText('export',{exact:true}).first().click({timeout:2500}).catch(()=>{});await capture(p,'tv-'+tag+'-export');
 for(const [y,ext] of [[313,'svg'],[401,'json']]){
 const event=p.waitForEvent('download',{timeout:16000}).catch(()=>null);
 await p.mouse.click(1570,y);await p.getByText('Download',{exact:true}).last().click({timeout:2200}).catch(()=>{});const d=await event;
 if(d)await d.saveAs(dir+'tv2-'+tag+'.'+d.suggestedFilename().split('.').pop());else await capture(p,'tv-dialog-'+tag+ext);
 }
 await p.mouse.click(1318,24);await capture(p,'tv-layer-'+tag);
 const backup=dir+'tv2-'+tag+'.json';
 if(fs.existsSync(backup)){
 await p.reload({waitUntil:'domcontentloaded'});await p.waitForTimeout(4000);
 await p.getByText('Got it!',{exact:true}).click({timeout:1000}).catch(()=>{});
 await p.evaluate(f=>window.fixture=f,{name:tag+'.json',contents:fs.readFileSync(backup,'utf8')});
 await p.mouse.click(1569,315);await p.waitForTimeout(3600);await capture(p,'tv2-reopen-'+tag);
 await p.getByText('branches',{exact:true}).first().click({timeout:2000}).catch(()=>{});await capture(p,'tv2-branches-'+tag)
 }
 }
 }
 if(name==='itol'){
 if(!fs.existsSync(link)){
 await p.fill('#tname','CYP57');await p.fill('#tree_text',fs.readFileSync(tree,'utf8'));
 await p.locator('input[type=submit]').click();await p.waitForTimeout(8000);
 if(p.url().includes('/tree/'))fs.writeFileSync(link,p.url());
 }
 await capture(p,'itol-editor');
 await p.getByText('Rectangular',{exact:true}).first().click();
 for(const x of ['legend-Clan','legend-Location','legend-Substrate','heatmap-base','mrca','clades']){
 await p.locator('#annoFiles').setInputFiles('temp/tool_tasks/20261221-retest/web/itol-'+x+'.txt');await p.waitForTimeout(650)}
 await p.waitForTimeout(4000);await capture(p,'itol-files');
 await p.getByText('Datasets',{exact:true}).first().click();await capture(p,'itol-data');
 await p.getByText('Export',{exact:true}).first().click();await capture(p,'itol-export');
 console.log(await p.evaluate(()=>Array.from(document.querySelectorAll('select,input,button,a,label,span')).filter(n=>n.offsetWidth&&n.offsetHeight&&(/^(Export|Full image|Clade|Off)$/.test(n.innerText?.trim())||n.tagName==='SELECT')).map(n=>n.outerHTML.slice(0,160))));
 await p.locator('#rangeC2').click({force:true});await p.getByText('Full image',{exact:true}).first().click();await capture(p,'itol-full');
 const download=async name=>{
 const savePopup=pop=>pop.on('download',d=>d.saveAs(dir+name+'.svg'));
 p.context().once('page',savePopup);
 const event=p.waitForEvent('download',{timeout:25000}).catch(()=>null);
 await p.locator('#exButM').click();await p.waitForTimeout(6000);await capture(p,'exporting');
 const d=await event;if(d)await d.saveAs(dir+name+'.svg');else console.log('no download');
 p.context().off('page',savePopup);
 };
 await download('cyp57');
 await p.locator('#annoFiles').setInputFiles('temp/tool_tasks/20261221-retest/web/itol-heatmap-data.txt');
 await p.waitForTimeout(1500);await p.getByText('Datasets',{exact:true}).first().click();
 await p.locator('label[for="ds-toggle-3"]').last().click({force:true});
 await p.getByText('Export',{exact:true}).first().click();await capture(p,'itol-change');
 await download('updated');
 await p.getByText('Basic',{exact:true}).first().click();await p.getByText('Circular',{exact:true}).first().click();await capture(p,'itol-circle');
 }
 if(name==='evol'){
 await p.waitForTimeout(7000);await capture(p,'evol2');
 for (const f of p.frames()){
 console.log(f.url().split('?')[0],(await f.locator('body').innerText({timeout:3000})).slice(0,400));
 const guest=f.getByText(/Try me|Use without an account/i).first();
 if(await guest.isVisible()){await guest.click();await p.waitForTimeout(6000);await capture(p,'guest');console.log((await f.locator('body').innerText()).slice(0,350));break}
 }
 }
 }catch(e){console.error(name,e.message)}finally{await browser.close()}
}
Promise.all((process.argv.length>2?process.argv.slice(2):Object.keys(sites)).map(run));
