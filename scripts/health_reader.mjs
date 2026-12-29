// Socket-activated local projection. Never return publisher or receiver metadata.
import {constants,realpathSync,lstatSync} from 'node:fs'
import {open} from 'node:fs/promises'
import {createServer} from 'node:http'
import {installed} from './daily.mjs'
import {check} from './snapshot.mjs'

const root='/var/lib/abbey-health'
const owner=Number(process.env.RECEIVER_UID)
check(Number.isSafeInteger(owner)&&owner>0&&owner!==process.getuid()&&process.getuid()!==0)

async function project(){
  const dir=lstatSync(root)
  check(dir.isDirectory()&&realpathSync(root)===root&&dir.uid===owner&&(dir.mode&0o7777)===0o750)
  const file=await open(root+'/installed.json',constants.O_RDONLY|constants.O_NOFOLLOW|constants.O_NONBLOCK)
  try{
    const info=await file.stat()
    check(info.isFile()&&info.uid===owner&&info.gid===dir.gid&&info.nlink===1&&
      (info.mode&0o7777)===0o640&&info.size<=12288)
    const data=Buffer.alloc(12289)
    const {bytesRead}=await file.read(data)
    check(bytesRead===info.size)
    const raw=data.toString('utf8',0,bytesRead)
    const state=JSON.parse(raw)
    check(JSON.stringify(state)===raw)
    const now=Date.now()
    const report=installed(state,now)
    // Withhold even the value when the reader already knows the check has expired.
    const d=report.today
    for(const row of [...Object.values(d.systems),...Object.values(d.availability),d.edgeDns]){
      if('expires' in row&&(now>=report.expires||now>=row.expires)){
        row.status='stale'
        delete row.expires
        delete row.value
      }
    }
    const output=JSON.stringify(report)
    check(Buffer.byteLength(output)<=4096)
    return output
  }finally{await file.close()}
}

const server=createServer({maxHeaderSize:2048},async(req,res)=>{
  res.setHeader('Cache-Control','no-store')
  if(req.method!=='GET'||req.url!=='/summary')return res.writeHead(404).end()
  try{
    const body=await project()
    res.writeHead(200,{'Content-Type':'application/json'}).end(body)
  }catch{res.writeHead(503).end()}
})
server.maxConnections=8
server.setTimeout(2500)
server.listen({fd:3})
