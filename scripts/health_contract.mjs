// Release preparation on the Node 24 build host. Never execute source from a report.
import {stripTypeScriptTypes} from 'node:module'
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'

const [, , source, destination]=process.argv
for(const name of ['daily','snapshot']){
  const text=readFileSync(join(source,name+'.ts'),'utf8')
  const js=stripTypeScriptTypes(text).replaceAll("'./snapshot.ts'","'./snapshot.mjs'")
  writeFileSync(join(destination,name+'.mjs'),js,{flag:'wx'})
}
