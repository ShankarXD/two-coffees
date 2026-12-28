// Toy-block people: rounded wooden-toy bodies, painted faces. Our own design.
import {T,cl,ss,mix,sin,cos,PI,abs,rng,hstr,noise,cv,tex,rbox,mat,mesh,box,cyl,ball,grp,shade} from './util.js';
const SKIN=['#f2c39b','#e3a97e','#c98a5e','#9a6240','#6f4530','#f6d2b3'],HAIR=['#2b1d17','#5b3a24','#8a5a32','#c98f4a','#a3401f','#1d1b22'],CLO=['#d9483b','#2f6db5','#3a8f5c','#e0a22c','#7d4fa8','#d96a93','#2f8f98','#c96a34','#54627a'];
/* ---- cloth ---- */
const VIV=['#ff4d4d','#2f8ef0','#25b36b','#ffb21f','#9457e8','#ff6fae','#12b8b0','#ff7a2f','#4662e0'];
const clothC={};function cloth(c,p='plain',c2='#ffffff'){return clothC[c+p+c2]||=(()=>{const [k,g]=cv(256,256);g.fillStyle=c;g.fillRect(0,0,256,256);
 if(p=='stripe'){g.fillStyle=c2;for(let y=0;y<256;y+=52)g.fillRect(0,y,256,22)}
 if(p=='plaid'){g.globalAlpha=.45;g.fillStyle=c2;for(let y=0;y<256;y+=64){g.fillRect(0,y,256,22);g.fillRect(y,0,22,256)}g.globalAlpha=.5;g.fillStyle='#000';for(let y=40;y<256;y+=64){g.fillRect(0,y,256,5);g.fillRect(y,0,5,256)}g.globalAlpha=1}
 if(p=='dots'){g.fillStyle=c2;for(let y=0;y<8;y++)for(let x=0;x<8;x++){g.beginPath();g.arc(x*32+(y%2?16:0),y*32+16,6.5,0,7);g.fill()}}
 if(p=='flower'){const r=rng(hstr(c));for(let i=0;i<46;i++){const x=r()*256,y=r()*256;g.fillStyle=i%3?c2:'#ffd35c';for(let a=0;a<5;a++){g.beginPath();g.arc(x+cos(a*1.257)*6,y+sin(a*1.257)*6,4.6,0,7);g.fill()}g.fillStyle='#e8863a';g.beginPath();g.arc(x,y,3,0,7);g.fill()}}
 if(p=='knit'){g.strokeStyle='rgba(0,0,0,.16)';g.lineWidth=3;for(let y=0;y<256;y+=12)for(let x=0;x<256;x+=16){g.beginPath();g.moveTo(x,y);g.lineTo(x+8,y+8);g.lineTo(x+16,y);g.stroke()}}
 const im=g.getImageData(0,0,256,256),d=im.data;for(let i=0;i<d.length;i+=4){const n=((i/4%2)^(Math.floor(i/1024)%2)?6:-6)+(Math.sin(i*12.9898)*43758.5%1)*9;d[i]+=n;d[i+1]+=n;d[i+2]+=n}g.putImageData(im,0,0);
 return new T.MeshStandardMaterial({map:tex(k),roughness:.92})})()}
/* ---- faces: painted, one picture per expression ---- */
const faceC={};
export function faceTex(ex,mo,bl,look,brow,lash,old){const key=[ex,mo,bl,look,brow,lash,old]+'';if(faceC[key])return faceC[key];const [k,g]=cv(384,352),ink='#1c1418';g.lineCap=g.lineJoin='round';const X=[118,266],Y=150;
 const E={calm:[1,0,0],happy:[1,-.1,-6],laugh:[0,-.2,-12],angry:[.82,.5,8],sad:[.86,-.5,-6],cry:[.6,-.55,-6],shock:[1.25,-.15,-26],sleep:[0,-.05,4],smirk:[.72,.18,2],tender:[.8,-.3,-6],worry:[1.05,-.4,-10],whistle:[.95,-.12,-14]}[ex]||[1,0,0];
 X.forEach((x,i)=>{const s=i?1:-1,o=E[0]*(1-bl);
  if(ex=='laugh'||ex=='sleep'||o<.15||(ex=='tender'&&bl)){g.strokeStyle=ink;g.lineWidth=11;g.beginPath();ex=='laugh'?g.arc(x,Y+16,27,PI*1.12,PI*1.88):g.arc(x,Y-8,27,PI*.14,PI*.86);g.stroke()}
  else{const h=36*o,w=25*Math.min(1.1,.9+o*.12);g.save();g.beginPath();g.ellipse(x,Y,w+7,h+7,0,0,7);g.fillStyle='#fff';g.fill();g.clip();const lx=look*9;g.fillStyle='#4a2c1d';g.beginPath();g.ellipse(x+lx,Y+3,21,Math.min(30,h+2),0,0,7);g.fill();g.fillStyle='#140c10';g.beginPath();g.ellipse(x+lx,Y+3,13,Math.min(21,h),0,0,7);g.fill();g.fillStyle='#fff';g.beginPath();g.arc(x+lx+7,Y-8,ex=='cry'||ex=='sad'||ex=='tender'?9:7,0,7);g.arc(x+lx-7,Y+12,4,0,7);g.fill();g.fillStyle='rgba(60,30,40,.25)';g.fillRect(x-50,Y-60,100,60-h*.55);g.restore();
   g.strokeStyle=ink;g.lineWidth=8;g.beginPath();g.ellipse(x,Y,w+7,h+7,0,PI*1.05,PI*1.95);g.stroke();if(lash){g.lineWidth=7;g.beginPath();g.moveTo(x+s*(w+4),Y-h*.45);g.lineTo(x+s*(w+17),Y-h*.72);g.moveTo(x+s*(w-3),Y-h*.8);g.lineTo(x+s*(w+8),Y-h*1.08);g.stroke()}}
  g.save();g.translate(x,Y-62+E[2]);g.rotate(E[1]*s*-1*.75);g.fillStyle=brow;g.beginPath();g.roundRect(-33,-9,66,18,9);g.fill();g.restore();
  if(old){g.strokeStyle='rgba(120,60,40,.35)';g.lineWidth=5;g.beginPath();g.arc(x,Y+34,24,PI*.2,PI*.8);g.stroke()}
  if(ex=='cry'||ex=='sad'&&mo==9){g.fillStyle='rgba(130,205,255,.95)';g.beginPath();g.ellipse(x+s*4,Y+74,10,26,0,0,7);g.fill();g.fillStyle='rgba(255,255,255,.8)';g.beginPath();g.arc(x+s*4-3,Y+84,4,0,7);g.fill()}
  if('happy laugh tender shock'.includes(ex)||lash){g.fillStyle='rgba(240,90,80,.26)';g.beginPath();g.ellipse(x+s*20,Y+62,24,15,0,0,7);g.fill()}});
 const mx=192,my=262;g.strokeStyle=ink;g.lineWidth=10;const open=(w,h,te=1)=>{g.fillStyle='#5a1620';g.beginPath();g.ellipse(mx,my,w,h,0,0,7);g.fill();g.save();g.clip();g.fillStyle='#e8737a';g.beginPath();g.ellipse(mx,my+h*.8,w*.75,h*.6,0,0,7);g.fill();if(te){g.fillStyle='#fff';g.fillRect(mx-w,my-h-4,w*2,h*.55)}g.restore();g.lineWidth=7;g.beginPath();g.ellipse(mx,my,w,h,0,0,7);g.stroke()};
 if(ex=='whistle'){g.fillStyle='#d98a80';g.beginPath();g.ellipse(mx,my-2,23,21,0,0,7);g.fill();g.fillStyle='#4a1018';g.beginPath();g.ellipse(mx,my-2,10,10,0,0,7);g.fill();g.lineWidth=6;g.beginPath();g.ellipse(mx,my-2,23,21,0,0,7);g.stroke();g.fillStyle='rgba(240,90,80,.3)';for(const s of[-1,1]){g.beginPath();g.ellipse(mx+s*86,my-22,26,20,0,0,7);g.fill()}}
 else if(mo&&mo<9&&ex!='laugh')open(20+mo*7,7+mo*9,mo>1);
 else if(ex=='laugh'){g.fillStyle='#5a1620';g.beginPath();g.moveTo(mx-56,my-18);g.quadraticCurveTo(mx,my-6,mx+56,my-18);g.quadraticCurveTo(mx+46,my+44,mx,my+46);g.quadraticCurveTo(mx-46,my+44,mx-56,my-18);g.fill();g.save();g.clip();g.fillStyle='#fff';g.fillRect(mx-60,my-24,120,24);g.fillStyle='#e8737a';g.beginPath();g.ellipse(mx,my+42,34,22,0,0,7);g.fill();g.restore();g.lineWidth=8;g.stroke()}
 else if(ex=='shock')open(24,32,0);
 else{g.beginPath();({happy:()=>g.arc(mx,my-34,48,PI*.2,PI*.8),tender:()=>g.arc(mx,my-30,40,PI*.24,PI*.76),smirk:()=>{g.moveTo(mx-26,my+6);g.quadraticCurveTo(mx+12,my+12,mx+34,my-12)},angry:()=>g.arc(mx,my+34,40,PI*1.22,PI*1.78),sad:()=>g.arc(mx,my+30,34,PI*1.22,PI*1.78),cry:()=>{g.moveTo(mx-34,my+12);g.quadraticCurveTo(mx-16,my-14,mx,my+2);g.quadraticCurveTo(mx+18,my-14,mx+34,my+12)},worry:()=>{g.moveTo(mx-26,my+4);g.quadraticCurveTo(mx-8,my-8,mx+4,my+3);g.quadraticCurveTo(mx+16,my+10,mx+28,my)}}[ex]||(()=>{g.moveTo(mx-22,my);g.lineTo(mx+22,my)}))();g.stroke()}
 return faceC[key]=tex(k)}
/* ---- who is who ---- */
export const ROLE={candy:{f:1,hair:'bun',hairc:'#ff7fb8',top:'#27c4bd',pat:'stripe',c2:'#ffffff',skirt:'#ff5b95',apron:'#fff3b8'},gamer:{hair:'short',hairc:'#5b3fd6',top:'#12c2b0',pat:'plain',leg:'#2c3272',phones:'#ffcc33'},skater:{f:1,hair:'pony',hairc:'#14b8a8',top:'#ffc62e',pat:'plain',leg:'#3a4db8',skirt:0},hero:{k:1,hair:'curly',top:'#2f6df0',pat:'plain',leg:'#ffcc33',cape:'#e8322f'},artist:{f:1,hair:'bob',hairc:'#ff6fae',top:'#ffd23f',pat:'dots',c2:'#fff',skirt:'#5a4bd6',scarf:'#31b89a'},ringmaster:{hair:'top',top:'#d3222e',pat:'plain',leg:'#23263a',vest:'#ffd35c',must:1,wide:1.1},rockgran:{old:1,f:1,hair:'curly',hairc:'#a56bff',top:'#ff4d6d',pat:'dots',c2:'#fff',skirt:'#2b2b45',glasses:'#ffcc33',scarf:'#2fd0c0'},kido:{k:1,hair:'curly',top:'#e0862c',pat:'stripe',c2:'#fff4dc',leg:'#4a5a78'},kidz:{k:1,hair:'short',top:'#3a8f5c',pat:'plain',leg:'#2e3a55'},qb:{hair:'short',hairc:'#c98f4a',top:'#b3262e',pat:'stripe',c2:'#fff',leg:'#e9e4d6',must:0,wide:1.12},nurse:{f:1,hair:'bun',top:'#3f93a8',pat:'plain',leg:'#3f93a8'},boss:{hair:'short',top:'#23283a',pat:'plain',leg:'#23263a',vest:'#e9e2d0',must:1,wide:1.1},waitress:{f:1,hair:'pony',top:'#f29ac0',pat:'plain',skirt:'#f29ac0',apron:'#fff'},coach:{hair:'cap',hatc:'#b3262e',top:'#54627a',pat:'plain',leg:'#2b2b33',must:1,wide:1.15},teen:{f:1,hair:'long',top:'#7d4fa8',pat:'knit',leg:'#33486b'},janitor:{hair:'cap',hatc:'#3f6f64',top:'#4e6f8a',pat:'plain',leg:'#33486b',must:1},kid:{k:1,hairc:'#2b1d17',hair:'cap',hatc:'#d9483b',top:'#f3efe4',pat:'stripe',c2:'#2f6db5',leg:'#4a5a78'},girl:{k:1,f:1,hair:'pig',top:'#e0a22c',pat:'plain',skirt:'#7d4fa8'},grandpa:{old:1,hair:'bald',beard:1,hairc:'#eef0f2',top:'#7a5a3c',pat:'plaid',c2:'#c9a26a',leg:'#4b4238',sus:1},grandma:{old:1,f:1,hair:'bun',hairc:'#f1f1f4',top:'#a63d57',pat:'flower',c2:'#ffd9e2',skirt:'#6b2f48',glasses:1},baker:{hair:'chef',top:'#f4efe6',pat:'plain',leg:'#5a4a3c',apron:'#c98f4a',must:1,wide:1.18},teacher:{f:1,hair:'bob',top:'#3f6f64',pat:'plain',skirt:'#2e3f4a',glasses:1},dad:{hair:'short',top:'#b8442f',pat:'plaid',c2:'#2b2b33',leg:'#33486b',must:0},mom:{f:1,hair:'long',top:'#2f8f98',pat:'dots',c2:'#fff',skirt:'#e9dcc3'},mayor:{hair:'top',top:'#2b2f45',pat:'plain',leg:'#23263a',vest:'#8c2f39',must:1,wide:1.15},doctor:{hair:'short',hairc:'#b9b2a8',top:'#f5f7f8',pat:'plain',leg:'#4d5b68',glasses:1,coat:1},bride:{f:1,hair:'long',top:'#fbf7ef',pat:'plain',skirt:'#fbf7ef',flowers:1},groom:{hair:'short',top:'#2e3a55',pat:'plain',leg:'#2e3a55',vest:'#e9e2d0'},guard:{hair:'cap',hatc:'#24406b',top:'#2f5288',pat:'plain',leg:'#1f3050'},farmer:{hair:'straw',top:'#d8a93e',pat:'plaid',c2:'#7a4a1f',leg:'#3f5f8c',sus:1},man:{},woman:{f:1}};
export function person(role,seed=1,over={}){const r=rng(hstr(role)+seed*97),b={...(ROLE[role]||{}),...over},CL=b.vivid?VIV:CLO,f=b.f,P={role,seed,ph:r()*9};const pick=a=>a[Math.floor(r()*a.length)];
 const s0=pick(SKIN),skin=b.skin||s0;P.skin=skin;const hc=b.hairc||(r()<.12?'#cfc8c0':pick(HAIR)),hs=b.hair||pick(f?['bob','long','bun','pony','curly']:['short','short','curly','cap','straw','side']),top=cloth(b.top||pick(CL),b.pat||pick(['plain','stripe','plaid','knit','dots']),b.c2||pick(['#ffffff','#f1d9a8','#22283a'])),leg=cloth(b.leg||pick(['#33486b','#4b4238','#5b6270','#6b4a34'])),sk=mat(skin,{roughness:.62}),hm=mat(hc,{roughness:.7}),sh0=pick(['#3a2a22','#23232b','#7a4a2c']),shoe=mat(b.shoe||sh0,{roughness:.5}),wd=(b.wide||1)*(f?.92:1);
 const root=grp(),S=b.k?.7:b.old?.96:1+r()*.06-.03;root.scale.setScalar(S);const hs2=b.k?1.24:1;
 const hip=grp(root,0,.62,0),tor=grp(hip);P.root=root;P.hip=hip;P.tor=tor;P.S=S;
 // legs with a knee
 const legs=[-1,1].map(s=>{const a=grp(hip,s*.125,0,0);box(a,.2,.36,.22,f&&b.skirt!==0?sk:leg,0,-.15,0,.07);const k=grp(a,0,-.31,0);box(k,.18,.3,.2,f&&b.skirt!==0?sk:leg,0,-.13,0,.06);box(k,.2,.12,.3,shoe,0,-.25,.045,.05);return{a,k}});P.legs=legs;
 box(tor,.5*wd,.58,.32*(b.wide||1),top,0,.29,0,.1);
 if(f&&b.skirt!==0){const sc=b.skirt||pick(CL),sp=pick(['plain','plain','dots']),sm=cloth(sc,b.skpat||sp,'#fff');P.skirt=cyl(tor,.25,.37,.46,sm,0,-.1,0,22);P.skirt.scale.z=.82}
 else{box(tor,.49*wd,.16,.325*(b.wide||1),leg,0,.03,0,.06);box(tor,.5*wd,.05,.33*(b.wide||1),'#3a2a20',0,.11,0,.02)}
 const fz=.165*(b.wide||1);
 if(b.apron){box(tor,.38,.62,.03,cloth(b.apron,'plain'),0,.12,fz+.005,.014);box(tor,.16,.1,.035,mat(shade(b.apron,.8)),0,.08,fz+.02,.01)}
 if(b.vest)box(tor,.52*wd,.46,.345*(b.wide||1),cloth(b.vest),0,.3,0,.09),box(tor,.13,.44,.02,'#f7f3ea',0,.32,fz+.012,.005),box(tor,.1,.06,.04,'#c9a227',0,.5,fz+.02,.015);
 if(b.sus)for(const s of[-1,1])box(tor,.05,.5,.345,'#5a3520',s*.14,.31,0,.012);
 if(b.coat){box(tor,.53,.86,.35,cloth('#f7f9fa'),0,.14,0,.08);box(tor,.02,.8,.36,'#cfd6da',0,.14,0,.005);box(tor,.09,.07,.02,'#d9483b',.14,.4,.19,.006)}
 if(!b.vest&&!b.apron&&!b.coat&&r()<.6)for(let i=0;i<3;i++)ball(tor,.016,'#f6eedd',0,.17+i*.13,fz);
 // arms with an elbow; hands
 P.arms=[-1,1].map(s=>{const a=grp(tor,s*(.25*wd+.07),.52,0);box(a,.16,.3,.18,b.coat?cloth('#f7f9fa'):top,0,-.11,0,.07);const e=grp(a,0,-.25,0);box(e,.145,.24,.16,b.coat?cloth('#f7f9fa'):f&&r()<.5||b.k?sk:top,0,-.09,0,.06);const h=grp(e,0,-.25,0);box(h,.14,.14,.15,sk,0,0,0,.06);box(h,.05,.09,.06,sk,-s*.075,.015,.03,.024);return{a,e,h,s}});
 // head
 const N=grp(tor,0,.58,0),H=grp(N,0,.04,0);H.scale.setScalar(hs2);P.neck=N;P.head=H;box(N,.18,.1,.18,sk,0,.01,0,.04);box(H,.5,.5,.46,sk,0,.26,0,.13);for(const s of[-1,1])box(H,.06,.12,.1,sk,s*.262,.25,0,.028);ball(H,b.old?.045:.034,mat(shade(skin,.9),{roughness:.6}),0,.215,.242);
 P.fm=new T.MeshStandardMaterial({transparent:true,roughness:.45,polygonOffset:true,polygonOffsetFactor:-2});P.face=mesh(new T.PlaneGeometry(.43,.394),P.fm,H,0,.245,.2325,0);P.face.receiveShadow=true;P.brow=b.old?'#d9dadd':shade(hc,.8);P.lash=!!f;P.old=!!b.old;
 const cap=(c,t=1)=>{box(H,.54,.2,.5,c,0,.46,-.005,.1)},HB=(w,h,d,x,y,z,ro=.07)=>box(H,w,h,d,hm,x,y,z,ro);
 if(hs=='bald'){for(const s of[-1,1])HB(.07,.2,.3,s*.25,.3,-.07);HB(.5,.22,.08,0,.28,-.22)}
 else if(hs=='chef'){HB(.53,.14,.42,0,.36,-.05);const w=mat('#fdfbf6');cyl(H,.24,.23,.18,w,0,.56,0);for(let i=0;i<7;i++)ball(H,.13,w,cos(i*.9)*.16,.7+.03*(i%2),sin(i*.9)*.15);ball(H,.17,w,0,.74,0)}
 else{ // crown of hair with chunky locks
  if(hs!='cap'&&hs!='top'&&hs!='straw'){HB(.54,.2,.5,0,.46,-.01,.09);HB(.54,.34,.14,0,.32,-.2,.06);for(const s of[-1,1])HB(.07,.22,.34,s*.258,.37,-.05,.03);for(let i=0;i<4;i++)HB(.16,.1+.03*(i%2),.08,-.19+i*.125,.44-.012*(i%2),.235,.035)}
  else{HB(.53,.26,.42,0,.34,-.06,.08)}
  if(hs=='long'){HB(.52,.62,.13,0,.12,-.22,.06);for(const s of[-1,1])HB(.09,.5,.2,s*.265,.16,-.08,.04)}
  if(hs=='bob')for(const s of[-1,1])HB(.1,.36,.38,s*.265,.24,-.05,.045);
  if(hs=='bun'){ball(H,.15,hm,0,.64,-.08);ball(H,.05,'#d9483b',0,.55,.0)}
  if(hs=='pony'){HB(.14,.46,.14,0,.2,-.32,.06);ball(H,.06,'#d96a93',0,.42,-.29)}
  if(hs=='pig')for(const s of[-1,1]){HB(.13,.3,.13,s*.33,.22,-.05,.06);ball(H,.055,'#d96a93',s*.3,.38,-.05)}
  if(hs=='curly'){for(let i=0;i<22;i++){const a=i*2.4,y=.34+.22*(i/22);ball(H,.095,hm,cos(a)*.25*(1.15-(y-.3)),y+.03,sin(a)*.22*(1.1-(y-.3))-.03)}}
  if(hs=='side')HB(.3,.1,.14,.1,.5,.18,.045);
  if(hs=='cap'){const c=mat(b.hatc||pick(CL));box(H,.545,.19,.5,c,0,.48,-.01,.09);box(H,.38,.035,.24,c,0,.405,.32,.016);ball(H,.025,c,0,.585,0)}
  if(hs=='straw'){const c=mat('#e3c374');cyl(H,.5,.52,.03,c,0,.43,0,26);cyl(H,.24,.28,.17,c,0,.52,0);cyl(H,.285,.29,.05,'#b8442f',0,.465,0)}
  if(hs=='top'){const c=mat('#20222f',{roughness:.45});cyl(H,.38,.38,.03,c,0,.44,0,26);cyl(H,.25,.23,.36,c,0,.62,0,24);cyl(H,.247,.24,.06,'#8c2f39',0,.49,0,24)}}
 if(b.flowers)for(let i=0;i<9;i++)ball(H,.045,['#ffffff','#ffc2d1','#ffe08a'][i%3],cos(i*.7-.3)*.26,.53+.02*(i%2),sin(i*.7-.3)*.22);
 if(b.beard){HB(.46,.24,.12,0,.06,.19,.055);HB(.34,.16,.12,0,-.07,.18,.05);HB(.2,.12,.1,0,-.16,.17,.04);for(const s of[-1,1])HB(.17,.06,.06,s*.075,.165,.25,.026)}
 if(b.must)for(const s of[-1,1])HB(.13,.05,.05,s*.06,.17,.25,.022);
 if(b.glasses){const m=mat(typeof b.glasses=='string'?b.glasses:'#3a2a30',{roughness:.3,metalness:.4});for(const s of[-1,1]){const t=mesh(new T.TorusGeometry(.082,.011,8,28),m,H,s*.083,.272,.252)}box(H,.03,.014,.014,m,0,.28,.255,.005)}
 if(b.scarf){const c=cloth(b.scarf,'knit');box(N,.4,.13,.38,c,0,.005,0,.06);box(tor,.12,.32,.06,c,.11,.38,fz+.03,.025)}
 if(b.cape){const c=cloth(b.cape);const q=grp(tor,0,.55,-.17);q.rotation.x=.16;box(q,.6*wd,.86,.035,c,0,-.42,0,.015);box(tor,.56*wd,.1,.36,c,0,.55,0,.04)}
 if(b.bow){const c=mat(b.bow,{roughness:.6});for(const s of[-1,1])ball(H,.085,c,s*.085+.12,.62,.1).scale.set(1.2,.9,.6);ball(H,.045,mat(shade(b.bow,.8)),.12,.62,.13)}
 if(b.phones){const c=mat(b.phones,{roughness:.35});const t=mesh(new T.TorusGeometry(.3,.032,10,26,PI),c,H,0,.33,0);for(const s of[-1,1]){const e=cyl(H,.105,.105,.09,c,s*.31,.27,0,20);e.rotation.z=PI/2}}
 if(b.crown){const c=mat(b.crown,{metalness:.6,roughness:.3});cyl(H,.22,.2,.12,c,0,.62,0,20);for(let i=0;i<7;i++)mesh(new T.ConeGeometry(.05,.13,6),c,H,cos(i*.9)*.19,.73,sin(i*.9)*.19)}
 root.traverse(o=>{o.frustumCulled=false});P.hold=grp(P.arms[0].h);P.holdL=grp(P.arms[1].h);P.carry=grp(root);P.top=(.62+.58+.62*hs2)*S;P.eye=(.62+.62+.27*hs2)*S;return P}
/* ---- acting. t = seconds inside the shot ---- */
const A=(P,i,x,z=0,e=0,y=0)=>{const a=P.arms[i];a.a.rotation.set(x,y,a.s*z);a.e.rotation.set(e,0,0)},Lg=(P,i,x,k=0,z=0)=>{P.legs[i].a.rotation.set(x,0,(i?1:-1)*z);P.legs[i].k.rotation.x=k};
export function act(P,name,ex,t,o={}){const q=t+P.ph,w=sin(q*1.7);let mo=0,dy=0;P.hip.position.set(0,.62,0);P.hip.rotation.set(0,0,0);P.tor.rotation.set(0,sin(q*.9)*.03,0);P.tor.position.y=0;P.neck.rotation.set(sin(q*1.1)*.03,sin(q*.6)*.08,0);A(P,0,sin(q*1.3)*.04,.09,-.12);A(P,1,-sin(q*1.3)*.04,.09,-.12);Lg(P,0,0);Lg(P,1,0);if(P.skirt)P.skirt.visible=true;const N=P.neck.rotation,Tr=P.tor.rotation,Hp=P.hip,be=(f,k=1)=>abs(sin(q*f))*k;
 const M={stand(){},play(){const j=sin(q*17),i=sin(q*11.3);A(P,0,-1.12+.07*j,-.12,-.6);A(P,1,-1.1-.06*i,-.12,-.62);N.x=.16;Tr.z=.035*sin(q*3.1);Tr.x=.08},shrug(){const u=.5+.5*sin(q*2);A(P,0,-.55,.45,-1.15-.1*u);A(P,1,-.55,.45,-1.15-.1*u);N.z=.12},watch(){N.x=-.22},down(){N.x=.42+.02*w;Tr.x=.1;A(P,0,.05,.06,-.1);A(P,1,.05,.06,-.1)},
  laugh(){const b=sin(q*13);Tr.x=-.13+.05*b;dy=.012*b;N.x=-.15+.05*b;A(P,0,-.75,.05,-1.65);A(P,1,-.75,.05,-1.65)},
  point(){A(P,0,-1.62+.04*sin(q*7),.12,-.05);Tr.y=.18;N.x=-.12},laughpoint(){M.laugh();A(P,0,-1.65+.06*sin(q*9),.1,-.05);Tr.y=.15},
  cheer(){const b=be(7);dy=.13*b;A(P,0,-2.75+.25*sin(q*14),.25,-.2);A(P,1,-2.75-.25*sin(q*14),.25,-.2);N.x=-.2;Lg(P,0,-.15*b,.3*b);Lg(P,1,.1*b,.25*b)},
  hammer(){const u=(q*1.25)%1,h=u<.55?ss(u/.55):1-ss((u-.55)/.16);Tr.x=.35+.16*(1-h);A(P,0,-1.15-1.35*h,.02,-.45-.5*h);A(P,1,-.95,.1,-.5);N.x=.12;Lg(P,0,-.35,.5);Lg(P,1,.28,.2);dy=-.05},
  walk(){const s=sin(q*6.2);Lg(P,0,s*.55,Math.max(0,-cos(q*6.2))*.7);Lg(P,1,-s*.55,Math.max(0,cos(q*6.2))*.7);A(P,0,-s*.5,.06,-.25);A(P,1,s*.5,.06,-.25);dy=.02*abs(cos(q*6.2));Tr.x=.05},
  run(){const f=11,s=sin(q*f);Lg(P,0,s*.95,Math.max(0,-cos(q*f))*1.3);Lg(P,1,-s*.95,Math.max(0,cos(q*f))*1.3);A(P,0,-s*1.1,.08,-1.35);A(P,1,s*1.1,.08,-1.35);dy=.06*abs(cos(q*f));Tr.x=.22;N.x=-.12},
  climb(){M.walk();Tr.x=.16;N.x=-.1},sit(){Hp.position.y=.24;Lg(P,0,-1.5,.25,.1);Lg(P,1,-1.42,.2,.12);A(P,0,-.55,.02,-.5);A(P,1,-.55,.02,-.5);Tr.x=.12},
  sitsad(){M.sit();N.x=.2;Tr.x=.26;const b=ex=='cry'?.02*sin(q*9):0;Tr.x+=b;A(P,0,-.8,-.05,-.9);A(P,1,-.8,-.05,-.9)},chair(){Hp.position.y=.52;Lg(P,0,-1.45,1.45,.04);Lg(P,1,-1.45,1.45,.04);A(P,0,-.6,.0,-.55);A(P,1,-.6,.0,-.55);Tr.x=.08},
  hands(){M.chair();Tr.x=.3;A(P,0,-1.2,-.05,-.25);A(P,1,-1.2,-.05,-.25);N.x=.12},
  bed(){Hp.rotation.x=-.72;Hp.position.y=.24;Lg(P,0,-.82,0);Lg(P,1,-.82,0);N.x=.6;A(P,0,-.45,.12,-.2);A(P,1,-.45,.12,-.2);dy=.004*w},
  talk(){N.y=.08*sin(q*2.3);N.x=.03*sin(q*5);A(P,0,-.55-.25*sin(q*3.1),.1,-1.0);A(P,1,-.2,.08,-.35)},shout(){Tr.x=-.06;N.x=-.16;A(P,0,-1.05,-.3,-1.62);A(P,1,-1.05,-.3,-1.62)},
  gasp(){Tr.x=-.1;A(P,0,-1.0,-.12,-1.85);A(P,1,-1.0,-.12,-1.85);dy=.015*sin(q*20)*(t<.5)},peek(){Tr.x=.18;N.x=-.05+.02*w;A(P,0,-1.5,.0,-1.15);A(P,1,-1.5,.0,-1.15);dy=-.03},sneak(){M.walk();Tr.x=.3;dy-=.07;N.x=-.2;A(P,0,-.7,.1,-1.3);A(P,1,-.7,.1,-1.3)},
  carry(){A(P,0,-1.35,-.02,-.35);A(P,1,-1.35,-.02,-.35);M.legsWalk&&0;const s=sin(q*6);Lg(P,0,s*.42,Math.max(0,-cos(q*6))*.6);Lg(P,1,-s*.42,Math.max(0,cos(q*6))*.6);Tr.x=-.08;dy=.02*abs(cos(q*6))},overhead(){A(P,0,-2.95,.05,-.05);A(P,1,-2.95,.05,-.05);const s=sin(q*6);Lg(P,0,s*.42,Math.max(0,-cos(q*6))*.6);Lg(P,1,-s*.42,Math.max(0,cos(q*6))*.6);dy=.02*abs(cos(q*6))},
  hold(){A(P,0,-1.15,-.18,-.75);A(P,1,-1.15,-.18,-.75);N.x=.1},give(){A(P,0,-1.4,-.05,-.12);A(P,1,-1.4,-.05,-.12);N.x=-.1},stop(){A(P,0,-1.55,.1,-.05);A(P,1,-1.55,.1,-.05)},
  wave(){A(P,0,-2.7,.35+.3*sin(q*9),-.3)},hipshand(){A(P,0,.25,.62,-1.35);A(P,1,.25,.62,-1.35);N.y=.06*sin(q*3)},cross(){A(P,0,-.85,-.42,-1.5);A(P,1,-.8,-.42,-1.5);N.y=.1*sin(q*1.6)},
  bell(){const s=sin(q*7);A(P,0,-2.5+.45*s,.02,-.25);A(P,1,-2.4+.45*s,.02,-.25);Tr.x=.12-.12*s;dy=.03*s;N.x=-.3},snap(){const u=ss(t/.35);A(P,0,-.62,.1+.2*u,-.72);A(P,1,-.62,.1+.2*u,-.72);Tr.x=.06;Lg(P,0,-1.1,1.3);N.x=.2},
  dance(){const s=sin(q*2.1);Tr.z=.06*s;Hp.rotation.y=0;A(P,0,-1.35,.28,-.35);A(P,1,-1.2,-.05,-.5);Lg(P,0,.16*s,.12);Lg(P,1,-.16*s,.12);dy=.02*abs(s);N.x=.05;N.z=.06*s},hug(){A(P,0,-1.45,-.3,-.7);A(P,1,-1.45,-.3,-.7);N.z=.2;Tr.x=.12},
  held(){Hp.rotation.x=-.8;Lg(P,0,-.85,1.15);Lg(P,1,-.75,1.15);A(P,0,-.45,-.02,-1.0);A(P,1,-.45,-.05,-1.15);N.x=.42;N.y=-.62},kneel(){Hp.position.y=.36;Lg(P,0,-1.4,1.45);Lg(P,1,.1,1.5);Tr.x=.1;A(P,0,-1.1,-.05,-.6);A(P,1,-1.1,-.05,-.6);N.x=.1},dig(){M.kneel();const s=sin(q*8);Tr.x=.32;N.x=-.12;A(P,0,-1.0-.4*s,-.1,-.45+.3*s);A(P,1,-1.0+.4*s,-.1,-.45-.3*s)},cheerlow(){M.cheer();dy*=.5},look(){A(P,0,-2.35,-.15,-1.6);N.x=-.3}};
 (M[name]||M.stand)();P.hip.position.y+=dy;if(o.nod)N.x+=o.nod;if(o.turn)N.y+=o.turn;
 if(o.say!=null&&'talk shout stand hands bed hold give chair down kneel dance held carry'.includes(name)||name=='shout'){const v=abs(sin(q*11)*.7+sin(q*17.3)*.5);mo=o.say===0?0:v>.75?3:v>.4?2:v>.15?1:0}
 const bl=(q%3.4)<.11&&!'laugh sleep'.includes(ex)?1:0,L=o.eyes||0;P.fm.map=faceTex(ex||'calm',mo,bl,L,P.brow,P.lash,P.old);P.fm.needsUpdate=!P._m;P._m=1}
