// Compile just the pinned provider. No browser, listener or real fetch.
import assert from 'node:assert/strict'
import {build} from 'vite'

const [mode,source]=process.argv.slice(2)
const synthetic=source==='synthetic'
let marked=synthetic
let calls=0
globalThis.fetch=async (url,options)=>{
  assert.equal(url,synthetic?'/fixtures/calendar.json':'/api/calendar')
  assert.equal(options.headers['X-Calendar-View'],'snapshot')
  assert.equal(options.method??'GET','GET')
  calls++
  return Response.json({health:'ready',events:[],acquired:Date.now(),
    firstYear:Number(new Intl.DateTimeFormat('en-US',{year:'numeric',timeZone:'America/Chicago'}).format()),
    ...(marked?{fixture:'synthetic-calendar-v1'}:{})})
}
await build({configFile:false,mode,logLevel:'error',build:{
  ssr:'src/calendar/events.ts',outDir:'probe',rollupOptions:{output:{entryFileNames:'events.mjs'}}
}})
const {calendarProvider}=await import('./probe/events.mjs')
const read=()=>calendarProvider().acquire(new AbortController().signal)
assert.deepEqual((await read()).events,[])
marked=!marked
await assert.rejects(read(),{name:'Error'})
assert.equal(calls,2)
