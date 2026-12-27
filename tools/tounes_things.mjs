// What stands and lives in the streets of Ali's game Tounes Rush, as plain triangles: the street objects, the
// animals and the people (each in the pose of its act, in every coat) and the plants of the Medina. Only reads the game's file:
//   node tools/tounes_things.mjs PLAY.html OUT.json      (PLAY.html: version 19 or later)
// tools/tounes_kit.py runs it and makes the kit.
import {readFileSync, writeFileSync} from 'node:fs';
const [play, target] = process.argv.slice(2);
const code = readFileSync(play, 'utf8').split('<script type="module">')[1].split('var YQ=new URLSearchParams(location.search);')[0];
const out = await new Function('location', code + `
const res={};
// every triangle of an object, by look: positions in its own space, colors linear
function soup(root){const parts={},v=new K();root.updateMatrixWorld(true);
 root.traverse(o=>{if(!o.isMesh||!o.visible||!o.geometry?.attributes?.position)return;
  const g=o.geometry,P=g.attributes.position,C=g.attributes.color,ix=g.index,m=Array.isArray(o.material)?o.material[0]:o.material,b=m.color||{r:1,g:1,b:1},
   s=C&&(C.array instanceof Uint8Array||C.array instanceof Uint8ClampedArray)?1/255:1,key=(m.isMeshBasicMaterial?'glow':'std')+(m.side===2?'2':'')+(m.transparent?'t':''),q=parts[key]??={pos:[],col:[]},N=ix?ix.count:P.count;
  const reps=o.isInstancedMesh?o.count:1;for(let r=0;r<reps;r++){const M=o.matrixWorld.clone();if(o.isInstancedMesh){const I=M.clone();o.getMatrixAt(r,I);M.multiply(I)}const flip=M.determinant()<0;
   for(let i=0;i+2<N;i+=3)for(const j of flip?[0,2,1]:[0,1,2]){const k=ix?ix.array[i+j]:i+j;v.fromBufferAttribute(P,k).applyMatrix4(M);q.pos.push(+v.x.toFixed(4),+v.y.toFixed(4),+v.z.toFixed(4));
    q.col.push(b.r*(C?C.array[k*C.itemSize]*s:1),b.g*(C?C.array[k*C.itemSize+1]*s:1),b.b*(C?C.array[k*C.itemSize+2]*s:1))}}});
 return parts}
const keep=(name,make)=>{try{res[name]=make()}catch(e){res[name]={error:String(e).slice(0,160)}}};
for(const n of Object.keys(streetThings))keep(n,()=>{soukCarts[n]=streetThings[n];const T=streetThings[n],Q=districtKit(n,T.kind,0),O=Q.obj.clone();
 O.position.set(-Q.mid.x,T.kind==='duck'?0:-Q.low,-Q.mid.z);const root=new r0;root.add(O);return{group:'thing',kind:T.kind,parts:soup(root)}});
for(const L of streetLooks.filter(l=>l.animal))for(const [k,coat] of L.coats.entries())
 keep('animal '+L.name+(k?' '+k:''),()=>({group:'animal',cities:L.cities||null,parts:soup(streetShow(L.name,{T:1,q:.3,e:0,yaw:0,coat}))}));
// the plants look straight at the street here; the game turns them by up to 45 degrees
for(const [n,draw] of Object.entries({orange:gardOrange,roses:gardRoses,fig:gardFigTree,almond:gardAlmond,banana:gardBanana,bicycle:gardBicycle,
 olive:gardOlive,basil:gardBasil,cages:gardCages,pomegranate:gardPomegranate,lemonfan:gardLemonFan}))
 keep('plant '+n,()=>{const A=soukTools('city '+n);gardStage(A,1,draw,0,0,0,1);return{group:'plant',parts:soup(A.finish())}});
for(const L of streetLooks.filter(l=>!l.animal))for(const [k,coat] of L.coats.entries())
 keep('person '+L.name+(k?' '+k:''),()=>({group:'person',cities:L.cities||null,parts:soup(streetShow(L.name,{T:1,q:.3,e:0,yaw:0,coat}))}));
return res`)({search: ''});
writeFileSync(target, JSON.stringify(out));
