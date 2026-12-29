// Standalone Playwright acceptance against the real portal configuration.
import {chromium,firefox} from 'playwright'
import {readFileSync,writeFileSync,existsSync,unlinkSync,copyFileSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import assert from 'node:assert/strict'
import {setTimeout as pause} from 'node:timers/promises'

const root=process.env.LAB
const url='http://127.0.0.1:18084'
const endpoint=url+'/api/abbey-health'
const headers={Connection:'close','Sec-Fetch-Site':'same-origin','X-Abbey-Health':'seven'}
const get=()=>fetch(endpoint,{headers})
const gate=root+'/abbey-health.enabled'
async function stage(name){
  for(let i=0;i<600;i++){
    if(existsSync(root+'/ipc/'+name))return
    await pause(100)
  }
  throw Error('Missing stage '+name)
}
function resume(name){writeFileSync(root+'/ipc/'+name+'.done','ok')}
async function configure(enabled){
  if(enabled)copyFileSync(root+'/gate',gate)
  else unlinkSync(gate)
  execFileSync(root+'/nginx',['-p',root,'-c',root+'/nginx.conf','-e','stderr','-t'])
  process.kill(Number(readFileSync(root+'/nginx.pid')),'SIGHUP')
  for(let i=0;i<50;i++){
    await pause(100)
    const response=await fetch(url+'/release.json',{headers:{Connection:'close'}})
    if((response.headers.get('X-Abbey-Health')==='installed')===enabled)return
  }
  throw Error('Gate did not change')
}
async function render(engine,enabled,expected){
  const browser=await engine.launch()
  try{
    const page=await browser.newPage({viewport:{width:768,height:1024}})
    if(enabled)await page.clock.install({time:new Date(expected.expires-15000)})
    let reads=0
    await page.route('**/*',route=>{
      const u=route.request().url()
      if(u===endpoint)reads++
      return u.startsWith(url+'/')&&!u.includes('/api/nws/')?route.continue():route.abort()
    })
    await page.addInitScript(()=>localStorage.setItem('glass-onion.preferences',JSON.stringify({
      version:3,autoHome:false,integrations:{'abbey-health':{enabled:true}}})))
    await page.goto(url)
    await page.locator('main').waitFor()
    await page.keyboard.press('m')
    await page.getByRole('button',{name:'Abbey Health',exact:true}).click({timeout:4000})
    const panel=page.locator('.health-report')
    if(!enabled){
      await panel.getByText(/No report source/).waitFor({timeout:3000})
      assert.equal(reads,0)
      return
    }
    const cards=panel.locator('section')
    await cards.last().waitFor({timeout:5000})
    assert.equal(await cards.count(),7)
    assert.doesNotMatch(await panel.innerText(),/Simulation|fictional/i)
    assert.match(await cards.first().innerText(),/Unknown/)
    assert.match(await cards.first().innerText(),/Reachable/)
    assert.match(await cards.nth(3).innerText(),/Technitium DNS/)
    assert.match(await cards.last().innerText(),/Stale/)
    assert.equal(await cards.first().locator('time').first().getAttribute('datetime'),
      new Date(expected.today.systems.dev.at).toISOString())
    await cards.last().scrollIntoViewIfNeeded()
    await page.clock.fastForward(16000)
    await panel.locator('h2').filter({hasText:'Stale'}).waitFor({timeout:4000})
    await page.keyboard.press('Escape')
    assert.ok(reads>0)
  }finally{await browser.close()}
}
assert.equal((await get()).status,404)
await render(chromium,false)
await stage('accepted')
await configure(true)
const first=await get()
assert.equal(first.status,200)
assert.equal(first.headers.get('cache-control'),'no-store')
const data=await first.json()
assert.deepEqual(Object.keys(data).sort(),['expires','schema','source','today'])
assert.equal(data.source,'installed')
assert.equal(data.today.definition,3)
assert.equal((await fetch(endpoint,{headers:{Connection:'close'}})).status,403)
assert.equal((await fetch(endpoint,{headers:{...headers,'Sec-Fetch-Site':'cross-site'}})).status,403)
assert.equal((await fetch(url+'/api/calendar')).status,403)
assert.equal((await fetch(url+'/api/commutes?other')).status,400)
assert.equal((await fetch(url+'/api/nws/active')).status,400)
assert.equal((await fetch(url+'/api/other')).status,404)
assert.equal((await fetch(endpoint,{headers,method:'POST'})).status,405)
assert.equal((await fetch(endpoint+'?other',{headers})).status,400)
assert.equal((await fetch(endpoint+'/extra',{headers})).status,404)
for(const engine of [chromium,firefox])await render(engine,true,data)
resume('accepted')
await stage('rejected')
assert.deepEqual(await (await get()).json(),data)
resume('rejected')
await stage('missing')
assert.equal((await get()).status,503)
resume('missing')
await stage('invalid')
assert.equal((await get()).status,503)
resume('invalid')
await stage('expired')
const expired=await (await get()).json()
assert.deepEqual(expired.today.systems.dev,{status:'stale',at:data.today.systems.dev.at})
resume('expired')
await stage('withdrawn')
assert.equal((await (await get()).json()).today.systems.dev.status,'missing')
resume('withdrawn')
await stage('restored')
const restored=await (await get()).json()
assert.ok(restored.today.systems.dev.at>data.today.systems.dev.at)
assert.equal(restored.today.edgeDns.value,'healthy')
await configure(false)
assert.equal((await get()).status,404)
await render(firefox,false)
resume('restored')
console.log('Production nginx and both browsers passed disabled, installed, rejection, missing, invalid, expiry, withdrawal, recovery and disablement')
