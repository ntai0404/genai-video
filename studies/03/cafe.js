const {cos,sin,PI,min,max}=Math;
const canvas=document.querySelector("canvas"), g=canvas.getContext("2d");
const W=canvas.width,H=canvas.height,wide=W>H;
const brown="#311714",cream="#fff1d0",red="#ed4224",gold="#ffbd30",mint="#95dfb1";
function transform(x,y,r=0,k=1){g.save();g.translate(x,y);g.rotate(r);g.scale(k,k)}
function back(){g.restore()}
function path(d,f,s,w=5){const p=new Path2D(d);if(f){g.fillStyle=f;g.fill(p)}if(s){g.lineWidth=w;g.strokeStyle=s;g.stroke(p)}}
function oval(x,y,a,b,f,s,w=5){g.beginPath();g.ellipse(x,y,a,b,0,0,PI*2);g.fillStyle=f;g.fill();if(s){g.lineWidth=w;g.strokeStyle=s;g.stroke()}}
const box=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h)}
function shine(x,y,k,r,f){transform(x,y,r,k);path('M0 -20 Q2 -2 16 0 Q2 2 0 20 Q-2 2 -16 0 Q-2 -2 0 -20',f);back()}
function bean(x,y,r,size){transform(x,y,r,size);oval(0,0,29,19,'#85432d',brown,4);path('M-25 0C-6 -20 7 15 26 -2',null,cream,3);back()}
function mug(t,i){
 let bob=7*sin(t*PI*2),done=t>=12;
 oval(0,135,185+bob,22,brown)
 transform(0,bob,sin(PI*t)*.045)
 for(let side of [-1,1]){
 transform(52*side,100,.12*sin(t*PI*2))
 box(-8,-18,16,37,brown)
 oval(side*8,24,28,12,red,brown,6)
 back()}
 path('M94 -52C236 -115 238 69 103 53L108 24C200 31 182 -63 110 -24Z',cream,brown,9)
 path('M-137 -79Q-134 78 -73 102Q-8 128 73 102Q134 78 137 -79Z',cream,brown,9)
 path('M-131 -61 Q-117 87 -12 108 Q-122 116 -131 -61','#ecc087')
 oval(0,-78,137,42,cream,brown,8)
 oval(0,-75,120,31,'#ad5121',brown,4)
 oval(0,-70,113,24,'#52271b')
 for(let j=0;j<3;j++){
 const p=t*(i===2?7:1)+j*2.094
 oval(cos(p)*79,-70+sin(p)*14,15,4,'#df923f')}
 if(i===1)for(let j=0;j<11;j++){
 let p=((t-5)*.9+j*.084)%1
 transform(49*sin(j*39),-205+135*p*p,p*6)
 box(-5,-5,11,11,brown);box(-4,-4,9,9,'#ffffff')
 back()}
 if(i===2&&!done){
 let p=t*8
 transform(cos(p)*60,-72+sin(p)*11,.28*cos(p))
 path('M-6 0L-11 -118Q-11 -151 1 -151Q13 -151 11 -118L6 0','#add7e2',brown,5)
 path('M-6 -108L-6 -133',null,'white',3)
 back()}
 if(i===0||done)for(let j=0;j<3;j++){
 transform(-52+j*51,-130-9*sin(t*4+j),.12*sin(t*5+j))
 path('M0 0C40 -25 -24 -32 0 -62',null,cream,8);back()}
 for(let s of [-1,1]){
 transform(s*57,7,.07*s)
 if(i===0)path('M-17 -12L15 0L-17 12',null,brown,8)
 else if(done||sin(t*3.3)>.98)path('M-15 4Q0 -17 15 4',null,brown,7)
 else{oval(0,-4,11,18,brown);oval(-3,-10,3,4,cream)}
 oval(s*15,20,15,8,'#fd9174');back()}
 if(i===0)path('M-21 46Q0 17 21 46',null,brown,7)
 else if(i===1)oval(0,35,9,12,brown)
 else {path('M-27 30L27 30Q1 85 -27 30',brown,brown);oval(0,44,13,7,red)}
 back()
}
let labels=[];
function label(str,x,y,size,color,width,slant=false){
 g.font=(slant?"italic ":"")+"900 "+size+"px 'Segoe UI Black', 'Segoe UI', sans-serif";
 g.textAlign="center";g.textBaseline="middle";
 const m=g.measureText(str),ratio=min(width/m.width,1)
 const pt=(x,y)=>{let p=g.getTransform().transformPoint(new DOMPoint(x,y));return [p.x,p.y]}
 labels.push([str,pt(x-m.actualBoundingBoxLeft*ratio,y-m.actualBoundingBoxAscent),pt(x+m.actualBoundingBoxRight*ratio,y+m.actualBoundingBoxDescent)])
 g.fillStyle=color;g.fillText(str,x,y,width)
}
function paint(t){
 labels=[]
 const i=t<5?0:t<10?1:t<13?2:3,age=t-[0,5,10,13][i],bg=[gold,mint,'#f59557','#ffce52'][i]
 g.lineCap=g.lineJoin="round"
 box(0,0,W,H,bg)
 for(let x=-60;x<W+60;x+=38)for(let y=-60;y<H+60;y+=38)
 oval(x+t*2,y+t*1.6,1.6,1.6,'#512a1e1a')
 const X=wide?340:320,Y=wide?345:344
 const cupX=wide?907:314,cupY=wide?401:790;
 transform(cupX,cupY)
 const burst=1+sin(t*PI)*.035;
 oval(0,-25,233*burst,233*burst,'#ffffff38')
 for(let j=0;j<8;j++){
 let a=j*PI/4+t*.17,xx=cos(a)*254,yy=sin(a)*208-12
 if(j%3===0)bean(xx,yy,a*2,.8)
 else shine(xx,yy,1+.4*sin(5*t+j),.3*sin(t+j),brown)}
 mug(t,i)
 back()
 transform(X,Y)
 box(-102,-180,204,39,brown)
 label('CÀ PHÊ   /   01',0,-163,21,cream,163)
 const pair=[['CÀ PHÊ','ĐẮNG QUÁ À?'],['THỬ MỘT','NHÚM MUỐI'],['KHUẤY','THẬT ĐỀU'],['GIỜ THÌ','NẾM LẠI!']][i]
 const bump=1-.20*max(0,1-age*3)**2+.035*sin(age*16)*Math.exp(-age*3)
 transform(0,0,0,bump)
 label(pair[0],0,-52,93,brown,488)
 box(-246,8,492,119,red)
 label(pair[1],0,83,69,cream,438,true)
 back()
 if(i===1)label('Chỉ một chút thôi!',0,164,30,brown,415)
 back()
 let fx=wide?X:320,fy=wide?566:1090
 for(let j=0;j<4;j++){
 let bx=fx-195+j*100
 box(bx,fy,90,7,'#33100038')
 box(bx,fy,90*min(1,max(0,(t-[0,5,10,13][j])/[5,5,3,3][j])),7,brown)}
 return labels
}
if(typeof gm!=='undefined')gm.onFrame(t=>paint(t))
