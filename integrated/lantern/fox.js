const c=canvas.getContext('2d'),{sin,cos,PI,abs,max,min}=Math;
function poly(color,...p){c.fillStyle=color;c.beginPath();for(let i=0;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);c.closePath();c.fill()}
function oval(color,x,y,a,b=a){c.fillStyle=color;c.beginPath();c.ellipse(x,y,a,b,0,0,2*PI);c.fill()}
function loc(x,y,s=1,r=0){c.save();c.translate(x,y);c.rotate(r);c.scale(s,s)}
function end(){c.restore()}
function glow(x,y,r,color){let g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,'transparent');oval(g,x,y,r)}
const red='#f84331',wine='#92203b',rust='#cc2431',lit='#ff8651',ivory='#fff1cf',ink='#251534',gold='#ffcc54'
function fox(t,x,y,s,ang,look,run,fly,talk){
 const phase=t*15, breath=sin(3*t)*2, hop=run*abs(sin(phase))*14
 loc(x,y-hop,s,ang)
 // Folded plume, moving about the hips
 loc(-55,-97,1,.19*sin(t*3)+.1+fly*(-.43))
 let ty=-85+20*sin(t*3-1)
 poly(red,10,12,-52,29,-122,6,-181,-49,-229,ty,-125,ty+8,-71,-44)
 poly(wine,10,12,-52,29,-122,6,-181,-49,-100,-12)
 poly(lit,-71,-44,-125,ty+8,-229,ty,-117,-52)
 poly(ivory,-229,ty,-125,ty+8,-158,-50,-137,-46,-153,-23,-181,-49)
 poly('#ffbe8e',-229,ty,-158,-50,-137,-46,-153,-23)
 end()
 function leg(front,far){
   const dir=front?1:-1,a=phase+(far?PI:0)+(front?1.9:0)
   let dx=run*53*cos(a)+dir*fly*(75+(far?-27:0)+8*sin(4*t)),dy=run*max(0,sin(a))*42+fly*(47+dir*7)
   loc((front?56:-52)+(far?dir*-20:0),-87)
   let k=dx*.48-dir*11,h=46-dy*.5
   poly(far?wine:rust,-19,-4,18,-9,k+9,h,dx+5,85-dy,dx-10,85-dy,k-13,h)
   poly(far?'#401933':ink,k-11,h,k+9,h,dx+6,76-dy,dx+17,81-dy,dx+17,87-dy,dx-11,87-dy)
   if(!far)poly(red,-19,-4,18,-9,k-9,h)
   end()
 }
 leg(0,1);leg(1,1)
 poly(rust,-84,-98,-48,-137+breath,44,-128+breath,77,-161,79,-78,41,-57,-19,-68,-64,-56)
 poly(red,-84,-98,-48,-137+breath,44,-128+breath,41,-57,-15,-83)
 poly(lit,-84,-98,-48,-137+breath,44,-128+breath,-31,-123)
 poly(ivory,-15,-78,45,-84,82,-141,90,-91,53,-55)
 leg(0,0);leg(1,0)
 // Silk ribbon and brass bell
 let w=sin(t*6)*9
 poly('#062c55',56,-137,21,-149,-56,-160+w,-124,-140-w,-93,-135-w,-116,-119-w,-54,-142+w,34,-125)
 poly('#31d9d0',53,-144,15,-157,-58,-164+w,-124,-140-w,-56,-153+w,43,-130)
 poly('#087e95',27,-151,87,-134,82,-111,30,-128)
 oval(gold,79+4*sin(t*5),-105,10);oval(ivory,82+4*sin(t*5),-109,3)
 loc(63,-155+breath,1,look+.035*sin(4*t))
 poly(wine,0,-28,44,-89,46,-16)
 poly(lit,6,-31,44,-89,34,-32)
 poly(red,-54,-10,-31,-54,27,-48,57,-11,89,-4,47,26,-18,30,-67,5,-44,2)
 poly(lit,-31,-54,27,-48,57,-11,20,-40)
 poly(rust,-54,-10,-31,-54,-18,30,-67,5,-44,2)
 poly(ivory,-56,3,-15,-6,11,6,52,-10,89,-4,47,26,-18,30)
 poly('#efac88',-56,3,-18,30,47,26,5,20)
 loc(-25,-28,1,.07*sin(5*t)+.17*max(0,sin(t*7))**12)
 poly(red,-22,18,-40,-67,26,-7)
 poly(ink,-40,-67,-10,-40,-33,-33)
 poly('#78213e',-16,4,-28,-42,11,-10)
 poly('#ffb07a',-16,4,-24,-22,0,-6)
 end()
 poly(ink,72,-5,90,-4,80,6)
 let blink=abs(sin(t*1.37+.4))<.085
 if(!blink){oval(ink,29,-14,9,13);oval('#ad5127',31,-9,6,6);oval('white',33,-20,3.7)}
 poly(ink,12,blink?-14:-27,37,blink?-10:-22,24,blink?-8:-18)
 poly(ivory,6,-32,21,-33,12,-28)
 poly('#ed7957',9,2,28,0,14,5)
 poly(ink,41,9,55,12,78,5,55,15+(talk?8*abs(sin(20*t)):0))
 end();end()
}
