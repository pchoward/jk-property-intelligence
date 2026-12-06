import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createInterface} from 'node:readline';
import {fileURLToPath} from 'node:url';
import test from 'node:test';
import {chromium} from 'playwright-core';

const root=fileURLToPath(new URL('../../',import.meta.url));
const confirmedAddress='101 Fixture Street, Waterbury, CT';
const savedAddress='101 FIXTURE STREET, Waterbury, CT';

async function startServer(db){
 const child=spawn(process.env.JK_TEST_PYTHON||'python',['tests/demo_server.py'],{
  cwd:root,env:{...process.env,PYTHONPATH:root,JK_HISTORY_DB:db},stdio:['ignore','pipe','inherit'],
 });
 const lines=createInterface({input:child.stdout});
 const port=await new Promise((resolve,reject)=>{
  child.once('error',reject);
  child.once('exit',code=>reject(new Error('Fixture server exited before startup: '+code)));
  lines.once('line',resolve);
 });
 lines.close();
 const origin='http://127.0.0.1:'+port;
 let ready=false;
 try{
  for(let attempt=0;attempt<50;attempt++){
   try{
    if((await fetch(origin+'/api/health')).ok){ready=true;break;}
   }catch{}
   await new Promise(resolve=>setTimeout(resolve,100));
  }
  if(!ready)throw new Error('Fixture server health endpoint did not start');
  return {child,origin};
 }finally{
  if(!ready)child.kill();
 }
}

async function stopServer(server){
 if(!server||server.child.exitCode!==null||server.child.signalCode!==null)return;
 const exited=once(server.child,'exit');
 server.child.kill();
 await exited;
}

async function research(page,address){
 await page.getByRole('textbox',{name:'Property address'}).fill(address);
 await page.getByRole('button',{name:'Research property'}).click();
}

test('confirm, inspect partial evidence, save, restart, print and delete',{timeout:60000},async()=>{
 const temp=await mkdtemp(join(tmpdir(),'jk-browser-'));
 const db=join(temp,'history.sqlite3');
 let browser,server;
 try{
  browser=await chromium.launch({executablePath:process.env.JK_TEST_CHROMIUM||undefined});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  page.setDefaultTimeout(7000);
  await page.route('**/*',route=>route.request().url().startsWith(server.origin+'/')?route.continue():route.abort());
  await page.addInitScript(()=>{window.print=()=>document.body.setAttribute('data-print-requested','true');});
  server=await startServer(db);
  await page.goto(server.origin);
  await page.getByText('No saved research.').waitFor();
  await research(page,confirmedAddress);
  await page.getByRole('button',{name:/80070-000000000101/}).click();
  await page.getByRole('heading',{name:'Waterbury assessor parcel record'}).waitFor();
  const summary=page.getByRole('region',{name:'Research summary'});
  await summary.getByText('Confirmed in the app',{exact:true}).waitFor();
  await summary.getByText(/reports 1972, statewide CAMA reports 1980/).waitFor();
  await summary.getByText('Flood hazard remains undetermined',{exact:true}).waitFor();
  await page.getByText('Image failed to load.',{exact:true}).waitFor();
  await summary.getByText('Image delivery failed',{exact:true}).waitFor();
  await page.getByText('600000',{exact:true}).waitFor();
  await page.getByText('No saved research.').waitFor();
  await page.getByRole('button',{name:'Refresh and save research'}).click();
  await page.getByRole('button',{name:savedAddress,exact:true}).waitFor();

  await stopServer(server);
  server=await startServer(db);
  await page.goto(server.origin);
  await page.getByRole('button',{name:savedAddress,exact:true}).click();
  await page.getByText('Image data and delivery URLs are excluded from saved research.').waitFor();
  await page.getByRole('button',{name:'View printable report'}).click();
  await page.getByText('Parcel confirmed in the app',{exact:true}).waitFor();
  await page.getByText(/reports 1972, statewide CAMA reports 1980/).waitFor();
  await page.getByText('Simulated provider outage.',{exact:true}).waitFor();
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);

  await page.getByRole('button',{name:'Print or save PDF'}).click();
  assert.equal(await page.locator('body').getAttribute('data-print-requested'),'true');
  await page.emulateMedia({media:'print'});
  assert.equal(await page.getByRole('button',{name:'Print or save PDF'}).isVisible(),false);
  assert.equal((await page.pdf({preferCSSPageSize:true})).subarray(0,5).toString(),'%PDF-');
  await page.emulateMedia({media:'screen'});
  await page.getByRole('button',{name:'Back to research'}).click();
  page.once('dialog',dialog=>dialog.accept());
  await page.getByRole('button',{name:'Delete '+savedAddress}).click();
  await page.getByText('No saved research.').waitFor();

  await research(page,'102 Fixture Street, Waterbury, CT');
  await page.getByText('No exact statewide address match.',{exact:false}).waitFor();
  await summary.getByText('Confirmation pending',{exact:true}).waitFor();
  await page.getByRole('button',{name:'View printable report'}).click();
  await page.getByText('Parcel confirmation pending',{exact:true}).waitFor();
  await page.getByText('Statewide building and assessment evidence is unavailable.',{exact:true}).waitFor();
 }finally{
  await browser?.close();
  await stopServer(server);
  await rm(temp,{recursive:true,force:true});
 }
});
