// Every piece of Ali's game Tounes Rush, one after the other, to stdout. Only reads the game's file:
//   node tools/tounes_export.mjs PLAY.html PART PARTS      (this process makes every PARTS-th piece, from PART on)
// tools/shared_assets.py runs it and writes the shared folder. Per piece: the length of a line of JSON (4 bytes), the
// line {group, name, face, n} or {group, name, error}, then n corners: positions (float32 x 3), normals (int8 x 4), colors
// (uint8 x 4, linear, with alpha). `face`: where its front looks in the game ('back': +z, 'ahead': -z, 'left' or 'right': a side of the street).
// The list of pieces follows the game's own counter (Workshop/archive/crew-weights.tgz there) and adds what came later.
import {readFileSync} from 'node:fs';
const [play, part, parts] = [process.argv[2], +process.argv[3] || 0, +process.argv[4] || 1];
const code = readFileSync(play, 'utf8').split('<script type="module">')[1].split('var YQ=new URLSearchParams(location.search);')[0];
const {jobs, soup} = new Function('location', code + `
return (()=>{                                   // a room of its own: the game has thousands of names
const jobs=[],add=(group,name,make,face='back')=>jobs.push({group,name,make,face});
// every triangle of an object as it stands: the near model of each pair, colors linear, no glow sprites and no effects
const v=new K(),byte=x=>Math.max(0,Math.min(255,Math.round(x*255)));
function soup(root){root=root?.object||root?.obj||root?.m||root;if(!root?.traverse)throw Error('nothing built');
 root.visible=true;root.updateMatrixWorld(true);const P=[],N=[],C=[];
 (function walk(o){if(!o.visible)return;const g=o.geometry,p=g?.attributes?.position;
  if(o.isMesh&&p&&!(o.userData.lod!==undefined&&!(o.userData.lod&1))){
   const ix=g.index,n=g.attributes.normal,q=g.attributes.color,mats=[].concat(o.material),end=Math.min((g.drawRange?.start||0)+(g.drawRange?.count??Infinity),ix?ix.count:p.count);
   const runs=mats.length>1&&g.groups.length?g.groups.map(r=>[r.start,Math.min(r.start+r.count,end),mats[r.materialIndex]]):[[g.drawRange?.start||0,end,mats[0]]];
   for(const [a,b,m] of runs){if(!m||m.isShaderMaterial||m.map||(m.transparent&&m.opacity<.05))continue;
    const k=m.color||{r:1,g:1,b:1},alpha=m.transparent?m.opacity:1,flat=m.flatShading||!n;
    for(let r=0;r<(o.isInstancedMesh?o.count:1);r++){const M=o.matrixWorld.clone(),T={r:1,g:1,b:1};
     if(o.isInstancedMesh){const I=M.clone();o.getMatrixAt(r,I);M.multiply(I);if(o.instanceColor)[T.r,T.g,T.b]=[0,1,2].map(e=>o.instanceColor.array[r*3+e])}
     const e=M.elements,det=M.determinant(),turn=det<0?[0,2,1]:[0,1,2],s=det<0?-1:1;
     // the inverse transpose of the 3 x 3 part, up to its length: how normals turn
     const J=[e[5]*e[10]-e[6]*e[9],e[6]*e[8]-e[4]*e[10],e[4]*e[9]-e[5]*e[8],e[2]*e[9]-e[1]*e[10],e[0]*e[10]-e[2]*e[8],e[1]*e[8]-e[0]*e[9],e[1]*e[6]-e[2]*e[5],e[2]*e[4]-e[0]*e[6],e[0]*e[5]-e[1]*e[4]];
     for(let i=a;i+2<b;i+=3)for(const j of turn){const t=ix?ix.getX(i+j):i+j;v.fromBufferAttribute(p,t).applyMatrix4(M);P.push(v.x,v.y,v.z);
      if(flat)N.push(0,0,0,0);else{const x=n.getX(t),y=n.getY(t),z=n.getZ(t),X=J[0]*x+J[3]*y+J[6]*z,Y=J[1]*x+J[4]*y+J[7]*z,Z=J[2]*x+J[5]*y+J[8]*z,L=s*Math.hypot(X,Y,Z)||1;N.push(Math.round(X/L*127),Math.round(Y/L*127),Math.round(Z/L*127),0)}
      C.push(byte(k.r*T.r*(q?q.getX(t):1)),byte(k.g*T.g*(q?q.getY(t):1)),byte(k.b*T.b*(q?q.getZ(t):1)),byte(alpha*(q&&q.itemSize>3?q.getW(t):1)))}}}}
  for(const x of o.children)walk(x)})(root);
 return {pos:Float32Array.from(P),nrm:Int8Array.from(N),col:Uint8Array.from(C)}}

const w=new Av(new r0,Zl);w._segmentScenery=()=>{};w.contact.update=()=>{};w._updateBackdrops=()=>{};w._showBackdrop=()=>{};w.crowd=null;crew.busy=true;
const sides=[['floor',0,'back'],['left',-1,'left'],['right',1,'right']];
for(const id in houseRooms)houseRooms[id].forEach(([n],k)=>{for(const s of [-1,1])add('houses',id+' '+n+(s<0?' left':' right'),()=>houseSide(id,k,s),s<0?'left':'right')});
for(const id in landmarks)for(const d of landmarks[id])add('landmarks',id+' '+d.name,()=>landmarkModel(d));
Zl.forEach((r,i)=>{const c=()=>w._cache(i);
 for(let k=0;k<Math.min(10,Alt+pavingCount(r.id));k++)add('street-floors',r.id+' floor '+k,()=>(c(),w._build(r,'ground',k)));
 for(let h=0;h<Clt;h++)for(const l of [-1,1])add('houses-first',r.id+' house '+h+(l<0?' left':' right'),()=>(c(),w._build(r,'side',h,l)),l<0?'left':'right');
 add('city-gates',r.id+' gate',()=>(c(),w._build(r,'gate',0)));add('horizons',r.id+' horizon',()=>(c(),w._build(r,'backdrop',0)));
 (r.setPiece?.segments||[]).forEach((q,k)=>{if(q.repeatOf&&q.repeatOf('setground',0)!==k&&r.id==='carthage')return;
  const G={medina:'souks',sahara:'oasis',djerba:'pier'}[r.id]||(r.id==='eljem'?'el-jem':r.id);
  for(const [p,s,f] of sides)if(p==='floor'?q.ground:s<0?q.left:q.right)add(G,k+' '+(q.room||q.style||r.id)+' '+p,()=>(c(),w._build(r,p==='floor'?'setground':'setside',k,s||undefined)),f)});
});
const seenH=new Set;grandHarbour().segments.forEach((q,k)=>{for(const [p,s,f] of sides){const key=p+q.repeatOf(p==='floor'?'setground':'setside',s);if(seenH.has(key))continue;seenH.add(key);
 add('harbour',k+' '+HARBOUR_WAY[k][s<0?1:s?2:0]+' '+p,()=>{const S=harbourShelf(w),was=S.r.setPiece;S.use(grandHarbour());try{return w._build(S.r,p==='floor'?'setground':'setside',k,s||undefined)}finally{S.use(was)}},f)}});
villageWay.forEach(([n,m],k)=>sides.forEach(([p,,f],j)=>add('village',n+' '+m+' '+p,()=>villageBuild(w,k,j),f)));
arenaWay.forEach(([n,m],k)=>sides.forEach(([p,,f],j)=>add('arena',n+' '+m+' '+p,()=>arenaBuild(w,k,j),f)));
dunePieces.forEach(([n,m])=>sides.forEach(([p,s,f])=>add('dunes','storm '+n+' '+m+' '+p,()=>duneBuild(w,n,m,s),f)));
[...new Set(lagoonKinds)].forEach(n=>sides.forEach(([p,s,f])=>add('lagoon',n+' '+p,()=>lagoonBuild(w,n,s),f)));
for(const [n,m] of [...['plank','cloth','bounce'].flatMap(k=>[0,1,2].map(n=>[k,n])),['stairs',0],['terrace',0],['square',0],['gate',0]])add('rooftops',n+' '+m+' floor',()=>roofBuild(w,'ground',n,m));
for(const n of ['stairs','0','1','2','3','square','squareB'])for(const s of [-1,1])add('rooftops','side '+n+(s<0?' left':' right'),()=>roofBuild(w,'side',n,0,s),s<0?'left':'right');
add('rooftops','skyline',()=>skylineModel());
for(const n of lsaNames)add('dunes',n,()=>lsaMade(w,n));
const done=new Set,thing=(g,n,k)=>{if(done.has(k+n))return;done.add(k+n);add(g,n,()=>districtKit(n,k,0))};
for(const n in streetThings)thing('street-things',n,streetThings[n].kind);for(const n in soukCarts)thing('street-things',n,soukCarts[n].kind);
for(const n in galleyCargo)thing('ship-things',n,galleyCargo[n].kind);for(const n in roofThings)thing('street-things',n,roofThings[n].kind);
for(const id in districtChoices)districtChoices[id].forEach((L,k)=>{for(const n of L)thing('street-things-first',n,['block','jump','duck'][k])});
for(const r of Zl)for(const k of ['jump','duck','block','mover'])add('street-things-first',r.id+' '+k,()=>r.makeObstacle?.(k,new Qt('a'),{lane:1}));
for(const c in landmarks)for(const k of ['spring','boost'])add('game-signs','pad '+c+' '+k,()=>padModel(k,c));
for(const id of ['shield','magnet','harissa','carpet','makroudh','camel','brik','moby'])add('game-signs','gift '+id,()=>z6(id));
// people and animals of the pavement, each in the middle of its act; animals in every coat, people in the first
for(const L of streetLooks)L.coats.slice(0,L.animal?9:1).forEach((coat,k)=>add(L.animal?'animals':'people',L.name+(k?' '+(k+1):''),()=>streetShow(L.name,{T:1,q:.3,e:0,yaw:0,coat})));
for(const n in windowFolk)add('window-people',n,()=>stageModel('t',A=>windowFolk[n].build(A)));
for(const n in windowFrames)add('windows',n,()=>stageModel('t',A=>(windowFrames[n].build||windowFrames[n])(A)));
for(const n in folk)add('village-guests',n,()=>folkModel(n));
for(const q of pieFleet)add('boats',q.name,()=>pieModel(q));
add('animals','lion',()=>lionModel());
for(const [n,draw] of Object.entries({orange:gardOrange,roses:gardRoses,fig:gardFigTree,almond:gardAlmond,banana:gardBanana,bicycle:gardBicycle,olive:gardOlive,basil:gardBasil,cages:gardCages,pomegranate:gardPomegranate,lemonfan:gardLemonFan}))
 add('plants',n,()=>{const A=soukTools('city '+n);gardStage(A,1,draw,0,0,0,1);return A.finish()});
if(typeof umpScenes!=='undefined')for(const id in umpScenes)if(umpScenes[id].build)for(let k=0;k<(umpScenes[id].k||1);k++)add('rain-scenes',id+' '+(k+1),()=>umpModel(id,k));
let worn='';lE({outfitOf:()=>worn,ownsOutfit:()=>true});const looks={yasmine:['','wedding','kit'],hamma:['','jebba','track'],nour:['','away','festival'],elyssa:['','tyrian','golden'],hannibal:['','golden','desert'],qattous:['','tuxedo','sand']};
for(const id in looks)for(const o of looks[id])add('runners',id+' '+(o||'classic'),()=>{worn=o;return cg(id).object},'ahead');
return {jobs,soup}})()`)({search: ''});

const send = buf => new Promise(ok => process.stdout.write(buf, ok));
for (let i = part; i < jobs.length; i += parts) {
  const {group, name, make, face} = jobs[i], line = {i, group, name, face};
  let s = null;
  try { s = soup(make()); line.n = s.pos.length / 3; if (!line.n) throw Error('no triangles') } catch (e) { s = null; line.n = 0; line.error = String(e.message || e).slice(0, 160) }
  const text = Buffer.from(JSON.stringify(line)), size = Buffer.alloc(4);
  size.writeUInt32LE(text.length);
  await send(Buffer.concat([size, text, ...(s ? [s.pos, s.nrm, s.col].map(a => Buffer.from(a.buffer, a.byteOffset, a.byteLength)) : [])]));
}
