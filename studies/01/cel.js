const cvs=document.querySelector('canvas'),ctx=cvs.getContext('2d'),{sin,cos,PI}=Math
function oval(x,y,a,b,color){ctx.beginPath();ctx.ellipse(x,y,a,b,0,0,2*PI);ctx.fillStyle=color;ctx.fill()}
function poly(color,...p){ctx.fillStyle=color;ctx.beginPath();for(let i=0;i<p.length;i+=2)ctx.lineTo(p[i],p[i+1]);ctx.closePath();ctx.fill()}
function line(x,y,u,v,w,color){ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.strokeStyle=color;ctx.lineWidth=w;ctx.stroke()}
function smooth(t){let a=Math.min(1,Math.max(t,0));return a*a*(3-2*a)}
function boots(t){
 let grad=ctx.createLinearGradient(0,0,0,464);grad.addColorStop(0,'#503933');grad.addColorStop(1,'#13263b');ctx.fillStyle=grad;ctx.fillRect(0,0,826,464)
 for(let i=0;i<62;i++)line((i*71)%830,i*8,(i*71)%830+65,i*8,1+i%4,'#ffe4ac26')
 poly('#e6af51',0,270,826,270,826,289,0,289)
 for(let i=0;i<21;i++)oval(i*42,280,8,4,'#996143')
 for(let j=0;j<2;j++){
 let h=smooth((t-j*.63)/.63)
 let x=126+j*136+(j?435:322)*h,y=354+j*31-86*sin(PI*h)
 ctx.save();ctx.translate(x,y);ctx.rotate(-.22*sin(PI*h))
 oval(18,4,98,7,'#19152577')
 poly('#20263b',-40,-77,-77,-440,47,-440,24,-77)
 poly('#36405a',-33,-86,-66,-440,-40,-440,-10,-90)
 poly('#10182b',-57,-89,33,-89,34,-60,74,-33,106,-28,112,-7,104,0,-60,0)
 poly('#844035',-51,-84,24,-83,24,-59,75,-26,103,-20,104,-10,-54,-10)
 poly('#ffa361',-49,-84,24,-83,72,-28,20,-73,-44,-78)
 line(-53,-8,105,-8,5,'#ffe1a4')
 for(let k=0;k<3;k++)line(11+k*9,-55+k*8,29+k*9,-63+k*8,4,'#ffdfa6')
 ctx.restore()
 ctx.save()
 ctx.globalAlpha=.29
 ctx.translate(0,2*y+6);ctx.scale(1,-1)
 ctx.drawImage(cvs,0,(y-64)*720/464,1280,64*720/464,0,y-64,826,64)
 ctx.restore()
 if(h===1)for(let k=0;k<9;k++){
 let u=t-j*.63-.63;if(u<.35)oval(x+(k%2?88:-66)+(k-4)*77*u,y-(185+62*sin(k*34))*u+660*u*u,1.4,3,'#fffbd8bb')
 }
 }
}
function render(n){
 const t=n/24, a=t<3.5?0:t<7.5?1:t<10?2:t<13.7?1:t<18?3:4
 let c=ctx;c.setTransform(1280/826,0,0,720/464,0,0)
 c.fillStyle='#0c1423';c.fillRect(0,0,826,464)
 if(a===4){
 boots(t-18)
 for(let i=0;i<180;i++){
 let x=(i*133+4000-82*t)%840,y=(i*11+t*(510+i%17*20))%512
 line(x,y,x-2,y+22,.7,'#ffead55a')
 }
 let g=c.createRadialGradient(790,14,18,790,14,725)
 g.addColorStop(0,'#ffe5afdf');g.addColorStop(.5,'#ffb65b44');g.addColorStop(1,'#061e4d55')
 c.fillStyle=g;c.fillRect(0,0,826,464)
 }
 else{
 c.save()
 if(a===1){c.translate(826,0);c.scale(-1,1)}
 c.drawImage(document.images[0],a%2?841:5,a>=2?474:3,826,464,0,0,826,464)
 const j=timeline.jaw[n]
 if(a===1||a===3){
 const x=a===1?431:443,y=a===1?330:202
 if(j>.01){
 c.save();c.translate(x,y);c.rotate(a===1?0:.14)
 let w=(a===1?29:21)*(.65+.35*cos(23*t))
 c.beginPath();c.moveTo(-w,0);c.quadraticCurveTo(0,-9*j,w,0);c.quadraticCurveTo(1,28*j,-w,0);c.fillStyle='#431820';c.fill()
 if(j>.36)oval(0,6*j,w*.57,3*j,'#c57870')
 c.restore()
 }
 if(a===1){
 for(let blink of [3.61,6.59,10.06,12.9]){
 const q=1-Math.abs(t-blink)*7
 if(q>.05)for(let [x0,r] of [[330,.1],[520,-.13]]){
 c.save();c.translate(x0,184);c.rotate(r)
 c.beginPath();c.ellipse(0,0,49,27,0,0,2*PI);c.clip()
 let y=-28+49*q;c.fillStyle='#a16f57';c.fillRect(-50,-40,100,y+40)
 c.beginPath();c.moveTo(-46,y-4);c.quadraticCurveTo(0,y+10,46,y-6);c.lineWidth=4;c.strokeStyle='#38202a';c.stroke()
 c.restore()
 }}
 let q=smooth((t-10.3)/2.6)
 if(t>10){line(329,266,329+13*q,266+90*q,2,'#ffddd680');oval(329+13*q,266+90*q,3,6,'#fff8dcaa')}
 }
 }
 c.restore()
 if(a!==2)for(let i=0;i<(a===3?34:170);i++){
 let p=(101*i+8400-t*52)%850,y=(i*177+t*(410+i%7*39))%517-36
 line(p,y,p-2,y+15+i%24,.45+i%3*.27,'#edf6ff4a')
 }
 if(a===3){let g=ctx.createRadialGradient(733,46,3,733,46,430);g.addColorStop(0,'#ffdc9599');g.addColorStop(1,'#ffb65700');c.globalAlpha=.65+.26*sin(3*t);c.fillStyle=g;c.fillRect(0,0,826,464);c.globalAlpha=1}
 }
 const shade=c.createLinearGradient(0,354,0,464);shade.addColorStop(0,'transparent');shade.addColorStop(1,'#061021c9');c.fillStyle=shade;c.fillRect(0,354,826,110)
 c.fillStyle='white';c.shadowColor='black';c.shadowBlur=6;c.textAlign='center';c.font='600 21px "Segoe UI"'
 for(let cue of timeline.cues)if(t>=cue.start-.08&&t<cue.subtitleEnd)c.fillText(cue.text,413,429)
 if(t<3.45){c.globalAlpha=smooth(t*2)*smooth((3.45-t)*2);c.font='italic 34px Georgia';c.fillText('Ngày con đi',647,350);c.globalAlpha=1}
 c.shadowBlur=0;c.fillStyle='rgba(4,9,20,'+Math.max(1-smooth(t*2),smooth((t-19.43)*2))+')';c.fillRect(0,0,826,464)
 return cvs.toDataURL('image/jpeg',.96).split(',')[1]
}
