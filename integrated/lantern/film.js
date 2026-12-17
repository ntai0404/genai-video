function ease(a,b,t){let q=min(1,max(0,(t-a)/(b-a)));return q*q*(3-2*q)}
function spark(x,y,r,color){
 poly(color,x,y-r,x+r*.19,y-r*.16,x+r*.8,y,x+r*.19,y+r*.16,x,y+r,x-r*.19,y+r*.16,x-r*.8,y,x-r*.19,y-r*.16)
}
function star(t,x,y,r,say){
 loc(x,y,r/50,.15*sin(t*3))
 glow(0,0,170,'#3fefFFdd');glow(0,0,87,'#bcffff')
 let points=[]
 for(let i=0;i<10;i++){
 let a=PI*i/5-PI/2,h=i%2?29:52;points.push(h*cos(a),h*sin(a))}
 poly('#70efff',...points);poly('#ecffff',...points.map(v=>v*.87-2))
 for(let i of [-1,1])oval('#064181',10*i-2,-4,3,6)
 oval('#135081',-2,8,4,say?2+abs(sin(t*21))*5:1)
 end()
}
const lines=[[2.9,4.9,'Tớ rơi từ trên trời xuống.'],[7.35,9.6,'Vậy thì bám chặt đuôi tớ nhé.'],[12.85,14.7,'Nhưng cậu đâu biết bay.'],[15.85,17.85,'Tớ chỉ cần một cơn gió.'],[24.9,26.95,'Tớ thấy các chị rồi!'],[30.35,33,'Đi đi. Các chị đang đợi cậu.']]
function paint(t){
 c.resetTransform();c.scale(1.5,1.5)
 let a=t<10,b=t>=10&&t<20.5
 let shot=t<5?0:t<10?1:t<14.7?2:t<18?3:t<20.5?4:t<27?5:6
 let x,y,s,r=0,l=0,u=0,v=0,X,Y,R,wind=ease(15,19,t)
 c.fillStyle='#060f28';c.fillRect(0,0,1280,720)
 if(shot===0){
 x=414;y=590;s=1.1;l=-.55+.84*ease(.8,1.8,t)-.26*ease(2,3,t)
 let h=min(1,t/1.6)
 X=1150-408*h;Y=-100+652*h*h-128*ease(1.6,2.4,t)+sin(4*t)*12;R=37
 if(t<1.6)poly('#83eaff88',X-7,Y,X+7,Y,X+120,Y-320)
 }else if(shot===1){
 x=300;y=869;s=2.8;l=.12-.32*ease(6.7,8,t)+.11*sin(t*3)
 let h=ease(8.3,10,t)
 X=940+26*sin(t*3)-1160*h;Y=425+25*sin(4*t)-300*sin(h*PI);R=81
 }else if(shot===2){
 x=-102+600*(1-(1-min((t-10)/4,1))**1.25);y=425;s=.74;u=1-ease(13.4,14,t);l=-.13
 X=x-189;Y=269+24*sin(4*t);R=27
 }else if(shot===3){
 x=620;y=827;s=2.65;l=-.03-.42*ease(15.6,17.4,t)
 X=87;Y=230+20*sin(t*5);R=69
 }else if(shot===4){
 let h=max(0,t-18.5)
 x=498+403*h;y=425+18*sin(PI*ease(18,18.5,t))-245*h+103*h*h;s=.74;v=ease(18.4,18.85,t);r=-.36*sin(h*2);l=-.21
 X=x-177;Y=y-132+51*v+18*sin(4*t);R=28
 }else if(shot===5){
 let h=(t-20.5)/6.5
 x=308+647*h;y=568-24*h+47*sin(8*h);s=.95+.74*sin(PI*h);v=1;r=.22*cos(8*h);l=-.2
 X=x-238*s;Y=y-132*s+24*sin(5*t);R=39*s
 }else{
 let h=ease(28.4,33.7,t)
 x=523+66*sin((t-27)*.7);y=538+25*sin(t*2);s=1.12;v=1;r=-.06+.07*sin(t*2);l=-.45
 X=x-247+(954-x+247)*h;Y=y-126+(169-y+126)*h-145*sin(PI*h);R=43-22*h
 }
 // Camera cuts use a fixed lens per setup. Background art stays rigid.
 let z=[1,1.8,1,1.9,1,1.25,1][shot]
 c.drawImage(document.images[a?0:b?1:2],shot===5?-320*(t-20.5)/6.5:640*(1-z),shot===3?-230:360*(1-z),1280*z,720*z)
 c.fillStyle=a?'#080c3022':'#06082625';c.fillRect(0,0,1280,720)
 for(let i=0;i<88;i++){
 let f=(i*71%97)/97,p=(i*197+12800-(12+f*27)*(t+wind*4*max(0,t-18)))%1390-45,q=(i*79+14*sin(t+i)+9000-t*8)%720
 if(wind&&i%4===0)poly('#9aeaff55',p,q,p+125*f*wind,q-12*f,p+78*f*wind,q-6*f+1)
 else spark(p,q,(2+3*f)*(1+.6*sin(i+t*3)),'#ffe193ad')
 }
 if(t>27){
 let last
 for(let [i,[px,py]] of [[490,181],[627,126],[762,213],[954,169],[1072,267],[1155,212]].entries()){
 let k=ease(27+i*.47,27.6+i*.47,t)
 if(last){c.beginPath();c.moveTo(...last);c.lineTo(last[0]+(px-last[0])*k,last[1]+(py-last[1])*k);c.strokeStyle='#8ceeffac';c.lineWidth=1.4;c.stroke()}
 last=[px,py];if(i!==3){glow(px,py,65*k,'#4adfff');spark(px,py,(17+6*sin(t*4+i))*k,'#fffde8')}
 }}
 if(t<18.7)oval('#06072288',x,y+2,114*s,9*s)
 if(t>1.6&&t<2.36){let h=(t-1.6)/.76;c.strokeStyle='rgba(115,237,255,'+(1-h)+')';c.beginPath();c.ellipse(742,586,150*h,20*h,0,0,PI*2);c.stroke()}
 fox(t,x,y,s,r,l,u,v,(t>7.5&&t<8.96)||(t>16&&t<17.19)||(t>30.5&&t<32.7))
 for(let j=1;j<21;j++){
 let d=j/21
 if(t>9.7&&t<30.6)spark(X-190*d,Y+20*sin(j+t*6)+30*d,6*(1-d),'#b7ffff')
 }
 star(t,X,Y,R,(t>3&&t<4.2)||(t>13&&t<14)||(t>25&&t<26.42))
 if(t>=33.6){glow(954,169,260*ease(33.6,34.1,t),'rgba(122,244,255,'+(.9*(1-ease(34,35,t)))+')');spark(954,169,92*ease(33.65,34,t)*(1-ease(34,35,t)),ivory)}
 let grad=c.createLinearGradient(0,532,0,720);grad.addColorStop(0,'transparent');grad.addColorStop(1,'#020419dd');c.fillStyle=grad;c.fillRect(0,532,1280,188)
 c.fillStyle='#050a18';c.fillRect(0,0,1280,44);c.fillRect(0,676,1280,44)
 c.textAlign='center';c.fillStyle='white';c.font='600 30px "Segoe UI"';c.shadowColor='#071126';c.shadowBlur=7
 for(let [start,stop,line] of lines)if(t>=start&&t<stop)c.fillText(line,640,642)
 if(t>=33){c.globalAlpha=ease(33,33.7,t);c.font='italic 54px Georgia';c.fillStyle=ivory;c.shadowColor=ink;c.shadowBlur=14;c.fillText('Nhờ gió về trời',885,489);c.fillText('Nhờ gió về trời',885,489);c.globalAlpha=1}
 c.shadowBlur=0;c.fillStyle='rgba(3,8,21,'+max(1-ease(0,.55,t),ease(35.25,36,t))+')';c.fillRect(0,0,1280,720)
}


