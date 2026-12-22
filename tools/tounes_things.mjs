// The single street objects of Ali's game Tounes Rush as plain triangles. Only reads the game's files:
//   node tools/tounes_things.mjs PLAY.html FOLDER_WITH_things-*.js_AND_thing-view.js OUT.json
// tools/tounes_kit.py runs it and makes the kit.
import {readFileSync, writeFileSync, readdirSync} from 'node:fs';
import {join} from 'node:path';
const [play, dir, target] = process.argv.slice(2), rd = f => readFileSync(join(dir, f), 'utf8');
const html = readFileSync(play, 'utf8'), code = html.split('<script type="module">')[1].split('var YQ=new URLSearchParams(location.search);')[0];
const files = ['things-base.js', ...readdirSync(dir).filter(f => /^things-\d+\.js$/.test(f)).sort(), 'thing-view.js'];
const out = await new Function('location', code + '\n' + files.map(rd).join('\n') + `
const res={};
for(const n of Object.keys(streetThings)){try{
 soukCarts[n]=streetThings[n];const Q=districtKit(n,streetThings[n].kind,0),O=Q.obj.clone();O.position.set(-Q.mid.x,streetThings[n].kind==='duck'?0:-Q.low,-Q.mid.z);const root=new r0;root.add(O);root.updateMatrixWorld(true);const parts={};
 root.traverse(o=>{if(!o.isMesh||!o.visible||!o.geometry?.attributes?.position)return;
  const g=o.geometry,P=g.attributes.position,C=g.attributes.color,ix=g.index,m=Array.isArray(o.material)?o.material[0]:o.material,b=m.color||{r:1,g:1,b:1},
   s=C&&(C.array instanceof Uint8Array||C.array instanceof Uint8ClampedArray)?1/255:1,key=(m.isMeshBasicMaterial?'glow':'std')+(m.side===2?'2':'')+(m.transparent?'t':''),q=parts[key]??={pos:[],col:[]},N=ix?ix.count:P.count,v=o.position.clone();
  const reps=o.isInstancedMesh?o.count:1;for(let r=0;r<reps;r++){const M=o.matrixWorld.clone();if(o.isInstancedMesh){const I=M.clone();o.getMatrixAt(r,I);M.multiply(I)}const flip=M.determinant()<0;
   for(let i=0;i+2<N;i+=3)for(const j of flip?[0,2,1]:[0,1,2]){const k=ix?ix.array[i+j]:i+j;v.fromBufferAttribute(P,k).applyMatrix4(M);q.pos.push(+v.x.toFixed(4),+v.y.toFixed(4),+v.z.toFixed(4));
    q.col.push(b.r*(C?C.array[k*C.itemSize]*s:1),b.g*(C?C.array[k*C.itemSize+1]*s:1),b.b*(C?C.array[k*C.itemSize+2]*s:1))}}});
 const T=streetThings[n];res[n]={city:T.city,kind:T.kind,wheels:!!T.wheels,note:T.note||null,parts}}catch(e){res[n]={error:String(e).slice(0,120)}}}
return res`)({search: ''});
writeFileSync(target, JSON.stringify(out));
