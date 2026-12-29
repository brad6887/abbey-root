// Runs as the unprivileged receiver with the pinned Glass Onion parser.
import {readFileSync} from 'node:fs'
import {installed,publication} from './daily.mjs'
import {check} from './snapshot.mjs'

function decode(text){
  const value=JSON.parse(text)
  check(JSON.stringify(value)===text) // reject duplicates and noncanonical encodings
  return value
}

const [prior,input]=JSON.parse(readFileSync(0,'utf8')).map(decode)
const delivered=Date.now()
const {today,revision}=publication(input,delivered)
check(Buffer.byteLength(JSON.stringify(input.report))<=4096)
if(prior!==null){
  installed(prior,delivered)
  check(revision>prior.publication.revision)
}
// Preserve per-check high water marks even across missing or stale reports.
const history=prior===null?{}:prior.history
function remember(key,row){
  if(row.status==='missing'){
    if(history[key])history[key]={at:history[key].at,status:'stale'}
    return
  }
  const last=history[key]
  if(last){
    check(row.at>=last.at)
    if(row.at===last.at&&row.status!=='stale')
      check(row.status===last.status&&row.value===last.value&&row.expires===last.expires)
  }
  if('expires' in row)check(row.expires>delivered)
  history[key]=row
}
for(const id of Object.keys(today.systems)){
  remember('units-'+id,today.systems[id])
  remember('connection-'+id,today.availability[id])
}
remember('dns',today.edgeDns)
process.stdout.write(JSON.stringify({publication:input,delivered,history}))
