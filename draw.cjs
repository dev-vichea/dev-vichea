// Run with Node.js to rebuild all the local SVG files in assets/.
const fs = require("node:fs");
const path = require("node:path");
const dir = path.join(__dirname, "assets");
fs.mkdirSync(dir, {recursive:true});
function write(name, svg) {
  fs.writeFileSync(path.join(dir, name + ".svg"), svg + "\n");
}
let seed = 80085;
function random() {
  seed = (1664525 * seed + 1013904223) >>> 0;
  return seed / 4294967296;
}
const between = (a,b) => a + Math.floor(random() * (b-a+1));
const escape = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
function label(x,y,size,txt,fill='#fff3ff',weight=500,center=false,font='Arial, Helvetica, sans-serif',space=0) {
  return '<text x="'+x+'" y="'+y+'" font-family="'+font+'" font-weight="'+weight+'" font-size="'+size+'" letter-spacing="'+space+'" fill="'+fill+'" text-anchor="'+(center?'middle':'start')+'">'+escape(txt)+'</text>';
}
const mono = 'Menlo, Consolas, monospace';
function box(x,y,w,h,r,color,stroke='none',sw=1) {
  return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+color+'" stroke="'+stroke+'" stroke-width="'+sw+'"/>';
}
function svg(w,h,title,body,padding=0) {
  const width = w + 2 * padding;
  const height = h + 2 * padding;
  const viewBox = [-padding, -padding, width, height].join(' ');
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+viewBox+'" width="'+width+'" height="'+height+'" role="img">\n<title>'+escape(title)+'</title>\n'+body+'\n</svg>';
}
// Small grid of colored cells. Merge horizontal runs to keep the SVG paths compact.
let W,H,grid;
function start(w,h) {
  W=w; H=h;
  grid=Array.from({length:h},()=>Array(w).fill(null));
}
function rect(x,y,w,h,c) {
  x=Math.round(x); y=Math.round(y);
  for (let row=Math.max(y,0);row<Math.min(H,y+h);row++) {
    if(x+w>0 && x<W)grid[row].fill(c,Math.max(0,x),Math.min(W,x+w));
  }
}
function dot(x,y,c){rect(x,y,1,1,c)}
function disk(x,y,r,c) {
  for(let i=-r; i<=r;i++) {
    const dx=Math.round(Math.sqrt(r*r-i*i));
    rect(x-dx,y+i,dx*2+1,1,c);
  }
}
function line(x,y,tx,ty,c,width=1){
  const n=Math.max(Math.abs(tx-x),Math.abs(ty-y));
  for (let i=0;i<=n;i++)rect(x+(tx-x)*i/n,y+(ty-y)*i/n,width,width,c);
}
function paths(scale) {
  const groups = new Map();
  grid.forEach((row,y)=>{
    for(let x=0;x<W;){
      const c=row[x]; let end=x+1;
      while(end<W && row[end]===c) end++;
      if(c)groups.set(c,(groups.get(c)||'')+'M'+x+' '+y+'h'+(end-x)+'v1H'+x+'Z');
      x=end;
    }
  });
  return '<g shape-rendering="crispEdges" transform="scale('+scale+')">\n'+[...groups].map(([c,d])=>'<path fill="'+c+'" d="'+d+'"/>').join('\n')+'\n</g>';
}
function star(x,y,n,color) {
  rect(x-n,y,2*n+1,1,color); rect(x,y-n,1,2*n+1,color);
  dot(x,y,'#fff2d9');
}
function cloud(x,y,w,h,base,lit){
  const peaks = Array.from({length:8},()=>[random()*.8+.1,random()*.7+.3,random()*.22+.1]);
  for(let i=0;i<w;i++){
    const t=i/w;
    const height=Math.round(h*Math.sin(Math.PI*t)**.65*Math.max(...peaks.map(([pos,amp,span])=>amp*Math.sqrt(Math.max(0,1-((pos-t)/span)**2)))));
    rect(x+i,y-height,1,height,base);
    if (height>0 && t>.23)dot(x+i,y-height,lit);
  }
  for(let i=0;i<4;i++)rect(x+between(-4,w-4),y+between(0,2),between(3,10),1,base);
}
function moon(cx,cy,r){
  for(let y=-r;y<=r;y++)for(let x=-r;x<=r;x++){
    const dist=Math.hypot(x,y);
    if(dist>r+.4 || Math.hypot(x+r*.41,y-r*.25)<r*.86)continue;
    const tone=dist>r-1.1?'#fff6da':y<0?'#ffdfc1':y>r*.45?'#de88cb':'#ffb8cf';
    dot(cx+x,cy+y,random()<.15?'#ffcad8':tone);
  }
}
function tower(cx,y,h,c,edge) {
  const top=y-h;
  rect(cx-3,top+7,7,h-7,c);
  for(let i=0;i<3;i++){
    const span=4+i*3, base=top+7+i*4;
    for(let x=-span;x<=span;x++){
      const roof=base+Math.round(Math.abs(x)*.52)-(Math.abs(x)===span?2:0);
      rect(cx+x,roof,1,Math.max(1,y-roof),c);
      dot(cx+x,roof,edge);
    }
  }
  rect(cx,top,1,9,c);rect(cx-1,top+4,3,5,c);dot(cx,top,'#ffc796');
  for(let x=-7;x<=7;x+=3)rect(cx+x,y-6,1,3,'#ed96bb');
}
function city(horizon,large){
  const shades=['#653879','#402055','#200f37','#100b21'];
  const light=['#a05898','#95589a','#884f91','#643866'];
  for(let layer=0;layer<4;layer++){
    for(let x=-4;x<W;){
      const w=between(4,11);
      const weight=.22+.95*Math.pow(Math.abs(2*x/W-1),1.7);
      const h=Math.max(2,Math.floor(between(6,large?29:16)*weight*(1-layer*.135)));
      const y=horizon-h;
      const c=shades[layer];
      rect(x,y,w,h,c);rect(x,y,w,1,light[layer]);rect(x+1,y-2,w-3,2,c);
      if(random()<.35)rect(x+2,y-between(3,6),1,6,c);
      for(let j=y+2;j<horizon-1;j+=3)for(let i=x+1;i<x+w-1;i+=3){
        if(random()<.5)rect(i,j,1,between(1,2),random()<.21?'#ffc899':random()<.4?'#a75d9e':'#57366f');
      }
      x+=w+between(0,3);
    }
    if(large&&layer===2){
      tower(16,horizon,32,'#210e30','#b463ac');tower(49,horizon,26,'#251032','#cb78ad');
      tower(32,horizon,44,'#180e2c','#df83bc');
      for(let n=0;n<3;n++){
        const x=W-51+14*n,h=[29,39,27][n],y=horizon-h;
        rect(x,y,10,h,'#190e30');rect(x+2,y-2,6,2,'#29183f');
        rect(x+5,y-6,1,5,'#351941');dot(x+5,y-6,'#ffb08e');
        rect(x+1,y+1,1,h-2,'#63376f');
        for(let j=3;j<h;j+=3)rect(x+4,y+j,5,1,random()<.42?'#d97cba':'#452754');
      }
    }
  }
  rect(0,horizon-1,W,2,'#10091e');
}
function scene(large,base) {
  const horizon=H-(large?16:4);
  const cx=large?312:W-21,cy=large?25:15;
  for(let i=0;i<(large?176:52);i++){
    const x=between(1,W-1),y=between(2,horizon-12);
    if(large&&x>52 && x<W-52 && y>12&&y<78)continue;
    if(Math.hypot(cx-x,cy-y)>14)dot(x,y,random()<.63?'#985ca5':'#f9bea5');
  }
  const positions=large?[[24,30],[59,48],[93,15],[261,13],[280,53],[342,13],[212,85],[131,80],[153,8]]:[[10,21],[39,14],[W-38,9],[W-10,31],[W-47,36]];
  positions.forEach(([x,y],i)=>star(x,y,i%3===0?2:1,i%2?'#b789eb':'#ec96cf'));
  moon(cx,cy,large?16:9);
  if(large){
    line(46,11,29,19,'#745281');line(33,17,29,19,'#ffb8d9');star(29,19,1,'#ffb8ce');
    cloud(-10,48,63,10,'#4c2868','#905695');cloud(303,40,60,10,'#633470','#b769a6');
    cloud(296,34,17,5,'#432054','#86548a');
    cloud(8,64,28,4,'#753c81','#a85b98');
  }
  for(let x=-12;x<W;x+=between(30,50)){
    cloud(x,horizon-between(6,12),between(35,74),between(6,large?16:10),'#85428e','#c679ab');
  }
  for(let i=0;i<W;i++){
    const height=Math.floor((Math.cos(i*.11)+Math.sin(i*.17)*.64+2.4)*(large?3.1:2));
    rect(i,horizon-height,1,height,'#59306f');
  }
  city(horizon,large);
  if(large){
    for(let i=0;i<370;i++){
      const x=between(0,W-1),y=between(horizon+1,H-2);
      const colors=Math.abs(x-W*.5)<between(9,112)?['#f1a1bf','#ab528d','#e186b8','#ffcdac']:['#1f0e34','#4c245d','#793f7f','#3f275a'];
      rect(x,y,between(1,9),1,colors[between(0,3)]);
    }
  }
  const defs='<defs><linearGradient id="sky" x2="0" y2="1">'+
    '<stop stop-color="#100d24"/><stop offset=".43" stop-color="'+base+'"/><stop offset=".73" stop-color="#713475"/><stop offset=".86" stop-color="#ff9ebb"/><stop offset=".87" stop-color="#4d235a"/><stop offset="1" stop-color="#100b23"/></linearGradient>'+
    '<radialGradient id="glow"><stop stop-color="#ffbaba" stop-opacity=".45"/><stop offset="1" stop-color="#ef75c1" stop-opacity="0"/></radialGradient></defs>';
  return defs+box(0,0,W*3,H*3,0,'url(#sky)')+'<circle cx="'+cx*3+'" cy="'+cy*3+'" r="'+(large?105:60)+'" fill="url(#glow)"/>';
}
const glyphs={
 V:[17,17,17,17,17,10,4], I:[31,4,4,4,4,4,31], C:[15,16,16,16,16,16,15],
 H:[17,17,17,31,17,17,17], E:[31,16,16,30,16,16,31], A:[14,17,17,31,17,17,17],
 N:[17,25,25,21,19,19,17], G:[15,16,16,23,17,17,14]
};
function title(name) {
  let x=70;
  for(const ch of name){
    if(ch===' '){x+=7;continue;}
    const light=x<180?'#fff2dd':'#ecb2ff',shade=x<180?'#f5d0e2':'#cc8dfa';
    for(const off of [2,0])glyphs[ch].forEach((bits,row)=>{
      for(let i=0;i<5;i++)if(bits&(16>>i))rect(x+i*3,29+row*3+off,3,3,off?'#541e61':row<5?light:shade);
    });
    x+=18;
  }
}
function banner(){
  start(360,120);
  let body=scene(true,'#261539');
  title('VICHEA CHHENG');
  for(const i of [0,1]){
    rect(34+227*i,59,64,1,'#905189');
  }
  body+=paths(3);
  body+=label(540,61,22,'> hello_world()','#eeb8ef',500,true,mono,1);
  body+=label(540,186,18,'SOFTWARE DEVELOPMENT STUDENT','#f8d7f0',600,true,mono,4);
  body+=box(322,207,436,38,9,'#1b102e','#9a599f',2);
  body+=label(540,233,19,'Flutter   /   Python   /   TypeScript','#fae7ff',600,true,mono,1);
  body+=box(5,5,1070,350,11,'none','#bd78ba',2);
  for(const x of [15,1065])for(const y of [15,345]){
    body+='<path d="M'+x+' '+(y-6)+'l6 6-6 6-6-6Z" fill="#ffd2ea"/>';
  }
  write('vichea',svg(1080,360,'Vichea Chheng — Software development student',body));
}
banner();
const ink='#170e2d',white='#fff0dd',light='#e9c1fd',purple='#9157c6',dark='#4f2c80',blue='#85deed',pink='#f28cbd',gold='#ffd185';
function microphone(){
  for(let i=0;i<28;i++){
    const x=24+i*4;
    const h=Math.round(2+Math.abs(Math.sin(i*.82)*Math.sin(i*.33))*11);
    rect(x,28-h,2,h*2+1,i%3?pink:light);
  }
  rect(77,37,7,13,ink);rect(79,40,3,9,light);
  rect(69,48,23,5,ink);rect(71,49,19,2,light);
  for(let i=0;i<3;i++){
    const c=[ink,light,ink][i];
    disk(80,28,17-2*i,c);rect(63+2*i,23,35-4*i,6,c);rect(67,19,27,10,ink);
  }
  for(let i=0;i<3;i++){
    const c=[ink,purple,light][i];
    disk(80,16,11-i*2,c);disk(80,27,11-i*2,c);rect(69+i*2,16,23-i*4,12,c);
  }
  for(let i=0;i<4;i++){
    rect(71,15+i*4,7,2,dark);rect(83,15+i*4,7,2,dark);
  }
  rect(77,9,6,2,white);rect(73,12,4,2,white);rect(74,30,12,2,pink);
  star(55,12,2,white);star(105,43,2,pink);
}
function book(){
  for(let i=0;i<2;i++){
    const dir=i?1:-1;
    for(let u=0;u<34;u++){
      const x=80+dir*u, y=19+Math.round((1-u/34)**3*7);
      rect(x,y,1,27,ink);rect(x,y+2,1,23,purple);
      if(u<31)rect(x,y,1,23,light);
      if(u<29)rect(x,y-1,1,21,i?'#edcafa':'#fff0e0');
      if(u<26&&u>4)for(let j=4;j<19;j+=4)rect(x,y+j,1,1,i?'#b886c3':'#ddb5c5');
    }
  }
  rect(79,26,2,20,'#9967bb');rect(95,32,4,14,pink);rect(96,45,2,1,'#a53d72');
  line(65,6,72,13,white,2);line(72,6,65,13,white,2);
  rect(78,8,7,2,light);rect(78,12,7,2,light);
  rect(90,5,8,2,gold);rect(90,6,2,5,gold);rect(90,9,8,2,gold);rect(96,10,2,5,gold);rect(90,14,8,2,gold);
  star(43,14,2,light);star(117,31,3,gold);
}
function trophy(){
  for(let i=0;i<2;i++){
    const x=i?92:52;
    rect(x,11,17,19,ink);rect(x+2,13,13,15,gold);rect(x+5,16,7,9,ink);
    rect(x+5,27,12,4,ink);rect(x+5,26,10,2,'#dc8249');
  }
  rect(75,33,11,11,ink);rect(77,35,7,9,gold);
  rect(67,42,27,10,ink);rect(70,44,21,5,purple);rect(76,45,9,3,gold);
  for(let y=0;y<30;y++){
    const span=18-Math.round((y/29)**3*14);
    rect(80-span,y+7,span*2+1,1,ink);
    if(y>1)rect(82-span,y+7,span*2-3,1,'#de8057');
    if(y>1)rect(82-span,y+7,span*2-7,1,gold);
    if(y>1&&y<23)rect(84-span,y+7,2,1,white);
  }
  rect(61,6,39,7,ink);rect(63,8,35,3,white);
  const shape=['   #   ','  ###  ','#######',' ##### ',' ##### ',' ## ## ',' #   # '];
  shape.forEach((row,y)=>[...row].forEach((p,x)=>{if(p==='#')rect(73+x*2,15+y*2,2,2,'#ab4e61')}));
  star(41,27,3,white);star(114,11,2,light);star(103,39,2,pink);
}
function board(){
  line(64,39,58,50,ink,4);line(93,39,98,50,ink,4);
  rect(48,9,64,34,ink);rect(50,11,60,30,purple);rect(52,13,56,26,'#f7d7ee');
  rect(58,18,17,15,dark);rect(60,20,13,11,pink);disk(87,28,9,dark);disk(87,28,7,'#87d8d5');
  line(102,26,119,9,ink,6);line(103,26,119,10,gold,4);line(100,29,96,34,ink,4);
  rect(118,9,5,5,pink);rect(116,12,5,4,pink);
  const cursor=['#','#w#','#ww#','#www#','#wwww#','#wwwww#','#ww####','#w#','#'];
  cursor.forEach((row,y)=>[...row].forEach((p,x)=>rect(69+2*x,27+2*y,2,2,p==='#'?ink:white)));
  star(39,23,2,white);star(116,34,2,pink);
}
function card(slug,name,artist,base,stack,lines){
  start(160,59);
  let body=scene(false,base);
  artist();
  body=box(0,0,480,372,16,'#151021')+'<clipPath id="frame">'+box(0,0,480,372,16,'white')+'</clipPath><g clip-path="url(#frame)">'+body+paths(3)+'</g>';
  body+=label(23,216,29,name,'#fff2ff',700);
  body+=label(24,242,16,stack,'#dbaff8',600,false,mono,1.3);
  lines.forEach((l,i)=>body+=label(24,274+i*25,20,l,'#e4dce9'));
  body+=box(23,318,187,35,8,'#d3abf8')+label(36,342,17,'View repository','#261339',700);
  body+='<path d="M182 341l12-12m-12 0h12v12" stroke="#261339" stroke-width="2.4" fill="none"/>';
  body+=box(1.5,1.5,477,369,15,'none','#885b99',3);
  write(slug,svg(480,372,name+' — '+lines.join(' '),body,4));
}
card('speechlab','SpeechLab Khmer',microphone,'#342049','PYTHON  /  TYPESCRIPT',['Turn Khmer text into speech with six','voice profiles that run locally.']);
card('math','Khmer Math Lab',book,'#2c2054','PYTHON  /  SYMPY',['Enter an equation in Khmer and follow','the solution step by step.']);
card('kwizz','Kwizz',trophy,'#431f49','FLUTTER  /  SUPABASE',['Play trivia, earn points, and compete','for a place on the podium.']);
card('drawo','Drawo',board,'#20214b','REACT  /  TYPESCRIPT',['Sketch with friends and organize','shared whiteboards into collections.']);
function badge(slug,key,value) {
  const mid=key.length*9+22, w=mid+value.length*9+22;
  const body=box(0,0,w,30,5,'#292036')+box(mid,0,w-mid,30,5,'#b18bce')+box(mid,0,6,30,0,'#b18bce')+
    label(mid/2,20,14,key,'#fff1ff',600,true,mono)+label((w+mid)/2,20,14,value,'#1c112a',700,true,mono);
  write(slug,svg(w,30,key+' '+value,body));
}
badge('email','@','Email');
badge('facebook','f','Facebook');
badge('github','<>','GitHub');
// Each tool tile has a distinct hand-drawn pixel symbol.
function tools(){
  const rows=[];
  const icons=[
    ['Flutter','#6ed8ff',()=>{line(3,9,10,2,blue,3);line(4,10,9,15,'#3d8ebf',3);line(6,11,10,7,blue,3)}],
    ['Dart',blue,()=>{for(let y=2;y<16;y++){let x=Math.max(2,10-y);rect(x,y,Math.min(16,7+y)-x,1,y<8?'#80dbfa':'#2585cb')}line(3,7,12,16,'#1472a2',2)}],
    ['Python',gold,()=>{rect(5,2,9,7,'#64ace4');rect(2,6,4,7,'#64ace4');rect(5,10,9,7,gold);rect(13,6,4,7,gold);dot(7,4,ink);dot(11,14,ink)}],
    ['TypeScript',blue,()=>rect(2,2,15,15,'#3468b0')],
    ['React',blue,()=>{for(let a=0;a<3;a++){for(let k=0;k<100;k++){let x=8*Math.cos(k/15),y=3*Math.sin(k/15),b=a*Math.PI/3;dot(9+x*Math.cos(b)-y*Math.sin(b),9+y*Math.cos(b)+x*Math.sin(b),blue)}}disk(9,9,1,white)}],
    ['Laravel',pink,()=>{for(const [x,y] of [[2,3],[10,6],[6,11]]){rect(x,y,7,6,pink);rect(x+1,y+1,5,4,'#3b1f39')}line(2,8,6,15,pink)}],
    ['Supabase','#68e4b3',()=>{for(let y=1;y<18;y++){const x=y<9?10-y:8;rect(x,y,y<9?y+1:18-y,1,y<9?'#8df1bd':'#4ace9b')}}],
    ['Git','#fd927b',()=>{for(let i=-8;i<=8;i++)rect(Math.abs(i)+1,i+9,17-2*Math.abs(i),1,'#fa8267');line(6,5,12,11,ink);rect(7,6,1,8,ink);disk(7,6,1,ink);disk(7,13,1,ink);disk(12,11,1,ink)}],
  ];
  icons.forEach(([name,c,paint],i)=>{
    let body="";
    const cx=59;
    body+=box(cx-41,2,82,82,16,'#1a142b','#5d426f',2);
    start(19,19);paint();
    body+='<g transform="translate('+(cx-28.5)+' 14)">'+paths(3)+'</g>';
    if(name==='TypeScript')body+=label(cx+4,56,21,'TS','#fff',700,true);
    body+=label(cx,111,19,name,'#ead8fd',600,true);
    rows.push(body);
  });
  for(let i=0;i<2;i++){
    const strip=rows.slice(i*4,i*4+4).map((art,j)=>'<g transform="translate('+117*j+' 0)">'+art+'</g>').join('\n');
    write('tools-'+(i+1),svg(468,124,icons.slice(i*4,i*4+4).map(icon=>icon[0]).join(', '),box(0,0,468,124,12,'#100e1c')+strip));
  }
}
tools();
