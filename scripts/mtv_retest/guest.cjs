const {chromium}=require("playwright"),fs=require('fs');
const dir="logs/tool_tasks/20261221-retest/web/",tmp="temp/tool_tasks/20261221-retest/",name="it";
const tree='data/case_study/human_cyp57/human_cyp57_bionj.nwk';
const get=f=>fs.readFileSync(f,'utf8');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 let p=await browser.newPage({viewport:{width:1600,height:1100}});p.setDefaultTimeout(5500);
 const click=(x,y)=>p.mouse.click(x,y),text=t=>p.getByText(t,{exact:true}).first().click(),wait=ms=>p.waitForTimeout(ms);
 const dump=async(tag,v)=>fs.writeFileSync(dir+name+'-'+tag+'.json',JSON.stringify(v,null,1));
 const load=async(f,n)=>{await p.locator('#annoFiles').setInputFiles(f);await wait(n||800)};
 const itol=async()=>{await text('Rectangular');for(const x of ['legend-Clan','legend-Location','legend-Substrate','heatmap-base','mrca','clades'])await load(tmp+'web/itol-'+x+'.txt');await wait(2300)};
try{
 await p.goto(get(dir+'itol-url.txt'),{timeout:45000,waitUntil:'domcontentloaded'});await wait(4800);await itol();await text('Datasets');await wait(1500);
 await click(1553,688);
 await wait(1300);
 await click(1027,580);await wait(500);await dump('manualopts',await p.locator('body').innerText());
 await wait(1300);
 await p.getByText("Manual annotations",{exact:true}).filter({visible:true}).first().click();await p.getByPlaceholder('dataset label',{exact:true}).first().fill('Review');await text('Create dataset');
 await wait(1300);
 await click(730,550);await click(410,91);
 await wait(1300);
 await p.locator('#drawTextLabelAdd').fill("CYP57 review");await click(611,100);await click(820,520);
 await wait(1300);
 await click(402,375);await p.mouse.move(333,446);await p.mouse.down();await p.mouse.move(300,419,{steps:9});await p.mouse.up();await p.keyboard.press('Enter');await click(820,520);await click(480,108);await click(855,124);await click(840,116);await click(855,124);await click(840,132);await p.keyboard.press('Enter');await click(1578,737);
 await wait(1300);
 await text('Export');await p.locator('#rangeC2').click({force:true});await text('Full image');const d=p.waitForEvent('download',{timeout:40000});await p.locator('#exButM').click(); await(await d).saveAs(dir+'review.svg');
 await wait(1300);
 const out=[];for(let i=1;i<=3;i++){const q=await browser.newPage();await q.goto(get(dir+'itol-url.txt'),{timeout:35000,waitUntil:'domcontentloaded'});await q.waitForTimeout(4500);await q.getByText("Datasets",{exact:true}).first().click();await q.waitForTimeout(1100);await q.screenshot({path:dir+'anon'+i+'.png'});out.push((await q.locator('body').innerText()).split('Datasets').pop().slice(0,500));await q.close()}await dump('reload',out)
 }finally{await browser.close()}
})()
