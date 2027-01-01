// A fresh browser in the proxy's loopback namespace. Never start a Vite server.
import assert from 'node:assert/strict'
import {chromium,firefox} from 'playwright'
import {readFileSync} from 'node:fs'
import {networkInterfaces} from 'node:os'
assert.deepEqual(Object.keys(networkInterfaces()), ['lo'])
assert.match(process.env.SYSTEMD_EXEC_PID ?? '', /^\d+$/)
const mode = process.argv[2]
const nginx = process.argv[3]==='nginx'
const root = nginx?'/clyde-calendar/':'/'
const marker = readFileSync('marker','utf8')
const origin = 'http://127.0.0.1:8080'
const question = "What's on the calendar tomorrow?"
const headers = {'X-Clyde':'calendar', 'Content-Type':'application/json',
  Origin:origin, 'Sec-Fetch-Site':'same-origin'}

async function post(route, body='', extra={}) {
  return fetch(origin+'/api/clyde/'+route, {method:'POST', headers:{...headers,...extra}, body})
}

async function check() {
  if(mode.endsWith('-route')){
    const enabled=mode==='calendar-route'
    for(let i=0;i<30;i++){
      const page=await fetch(origin+root,{method:'HEAD'})
      if(page.headers.has('x-clyde-calendar')===enabled)break
      await new Promise(resolve=>setTimeout(resolve,100))
    }
    const page=await fetch(origin+root)
    assert.equal(page.status,200)
    assert.equal(await (await fetch(origin+'/')).text(),'ordinary')
    if(!enabled){
      assert.equal(await page.text(),'ordinary')
      assert.equal((await post('challenge')).status,403)
      assert.equal((await post('turn','{}')).status,403)
      return
    }
    assert((await page.text()).includes('/clyde-calendar/assets/'))
    assert.equal(page.headers.get('cache-control'),'no-store')
    assert.equal(page.headers.get('permissions-policy'),'microphone=()')
    for(const extra of [{'X-Clyde':'unknown'},{Origin:'https://invalid.test'},{Cookie:'bad'},
      {'Sec-Fetch-Site':'cross-site'},{Authorization:'bad'},{'Content-Type':'text/plain'}])
      assert.equal((await post('challenge','',extra)).status,403)
    assert.equal((await post('turn','x'.repeat(513))).status,413)
    assert.equal((await post('challenge?query')).status,400)
    assert.equal((await fetch(origin+'/api/clyde/turn')).status,405)
    return
  }
  if (!['browser','firefox'].includes(mode)) {
    const challenge = await post('challenge')
    assert.equal(challenge.status, 200)
    const body = JSON.stringify({question, source:'synthetic', client:'1'.repeat(32)})
    const start = performance.now()
    const turn = await post('turn', body, {'X-Clyde-Nonce':await challenge.text()})
    if(mode==='recovered'){
      assert.equal(turn.status,200)
      assert.equal(turn.headers.get('cache-control'),'no-store')
      assert.match(await turn.text(),/^calendar\.tomorrow\.v1\|synthetic\|/)
      return
    }
    if(mode==='timeout'){
      assert([503,504].includes(turn.status))
      assert(performance.now()-start >= 4800 && performance.now()-start < 6500)
    } else assert.equal(turn.status, 503)
    assert.equal(await turn.text(), '')
    return
  }
  const browser = mode==='firefox'
    ? await firefox.launch({firefoxUserPrefs:{'media.navigator.enabled':false,'media.volume_scale':'0.0'}})
    : await chromium.launch({args:['--mute-audio','--disable-speech-api']})
  try {
    const page = await browser.newPage({serviceWorkers:'block'})
    const requests = [], logs = []
    page.on('console', message => logs.push(message.text()))
    const today = new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Chicago'}).format()
    const shift = n => new Date(Date.parse(today)+n*86400000).toISOString().slice(0,10)
    const events = ['Local','Work','Local'].map((category,i)=>({
      id:String(i), title:'Orchid '+marker+i, category, private:i===2,
      allDay:true, start:shift(1), end:shift(2)
    }))
    let live = 0, snapshots = 0
    await page.route('**/*', route=>{
      const req = route.request()
      const url = new URL(req.url())
      if(url.pathname==='/api/calendar') live++
      if(url.origin!==origin) return route.abort()
      if(nginx && (url.pathname===root || url.pathname.startsWith(root+'assets/')))return route.continue()
      if(!nginx && (url.pathname==='/' || /^\/assets\/[\w.-]+$/.test(url.pathname)))
        return route.fulfill({path:'dist'+(url.pathname==='/'?'/index.html':url.pathname)})
      if(url.pathname==='/fixtures/calendar.json'){
        snapshots++
        return route.fulfill({json:{fixture:'synthetic-calendar-v1',health:'ready',
          acquired:Date.now(),firstYear:Number(today.slice(0,4)),events}})
      }
      if(['/api/clyde/challenge','/api/clyde/turn'].includes(url.pathname) && !url.search){
        requests.push(req.postData()??'')
        logs.push(JSON.stringify(req.headers()))
        return route.continue()
      }
      return route.abort()
    })
    await page.addInitScript(()=>localStorage.setItem('glass-onion.preferences',JSON.stringify({
      version:3,vacation:true,integrations:{calendar:{enabled:true,vacation:true,
        days:[0,1,2,3,4,5,6],start:'00:00',end:'00:00',regions:['feature'],choices:['Work','Local']}}
    })))
    await page.goto(origin+root)
    const ask = page.getByRole('button',{name:question})
    const panel = page.locator('aside').filter({hasText:'Synthetic calendar'})
    const clients=new Set()
    for(const offset of [0,2]){
      await ask.click({timeout:5000})
      await panel.getByText(/Tomorrow you have|I can't verify/).waitFor({timeout:6500})
      const result = await panel.innerText()
      assert(result.includes('Orchid '+marker+'0 all day and a busy period'))
      assert(!result.includes(marker+'1') && !result.includes(marker+'2'))
      assert.equal(requests.length,offset+2)
      assert.equal(requests[offset],'')
      const turn = JSON.parse(requests[offset+1])
      assert.match(turn.client,/^[a-f0-9]{32}$/)
      assert.deepEqual(turn,{question,source:'synthetic',client:turn.client})
      clients.add(turn.client)
      await panel.getByText('Dismiss').click()
    }
    assert.equal(clients.size,2)
    assert.equal(snapshots,1)
    logs.push(await page.evaluate(()=>JSON.stringify([localStorage,sessionStorage,history.state])))
    assert.equal(live,0)
    assert(![...logs,...requests].join('').includes(marker))
  } finally {
    await browser.close()
  }
}
check().catch(error=>{
  console.error('Rehearsal failed',error.name,error.stack.match(/probe\.mjs:\d+/)?.[0])
  process.exitCode=1
})
