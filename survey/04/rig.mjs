import {readFileSync,writeFileSync} from 'node:fs'
import {stripTypeScriptTypes} from 'node:module'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const three=pathToFileURL(resolve('../../runs/upstream/03/node_modules/three/build/three.module.js')).href
const {Vector3}=await import(three)
const src=readFileSync('../../runs/upstream/04/kit/character/skeleton.ts','utf8')
const {solvePose}=await import('data:text/javascript;base64,'+Buffer.from(stripTypeScriptTypes(src).replace('"three"',JSON.stringify(three))).toString('base64'))
const poses=Array.from({length:120},(_,f)=>{
 const t=f/24, wave=Math.sin(8*t),shift=Math.sin(4*t)
 const p=solvePose({hips:[0,1.15+.06*shift,0],turn:.2*shift,lean:[.09*shift,0],
 footR:{p:[-.37,0,0],heading:0},footL:{p:[.37,0,0],heading:0},
 handR:[-.81,1.36+.16*wave,.15],handL:[1+.36*wave,2.86-.2*shift,.26],
 face:{eyes:'moon',mouth:'smile'}},new Vector3(0,0,1))
 return Object.fromEntries(Object.entries(p).filter(([,v])=>v.isVector3).map(([k,v])=>[k,v.toArray()]))
})
writeFileSync('poses.json',JSON.stringify(poses))
