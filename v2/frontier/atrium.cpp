// A small analytical set. World units are metres. stdout is RGB24.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <vector>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
using namespace std;
struct V{
 double x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(double t)const{return {x*t,y*t,z*t};}
 V operator*(V t)const{return {x*t.x,y*t.y,z*t.z};}
 double dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V unit()const{return *this*(1/sqrt(dot(*this)));}
};
double sat(double x){return max(0.,min(1.,x));}
double mix(double x,double y,double t){return x+(y-x)*t;}
double fract(double x){return x-floor(x);}
double sq(double x){return x*x;}
V gold={1,.59,.23}, key=V{-.72,1,-.44}.unit(), sky={.08,.25,.30};
const double R=.225;
V ball,cam,rightv,fwd;
double spin,cy,dist;
double height(double t){
 t=max(0.,t-.35);
 double y=1.8,v=0;
 while(t>0){
  double step=(v+sqrt(v*v+19.62*y))/9.81;
  if(t<=step)return y+v*t-4.905*t*t;
  t-=step; v=(9.81*step-v)*.78; y=0;
  if(v<.22)return 0;
 }
 return y;
}
double tileHash(int x,int z){unsigned n=unsigned(x)*2654435761u+unsigned(z)*1597334677u;
 n=(n^(n>>16))*2246822519u;return (n^(n>>13))*.00000000023283064;}
double noise(double x,double z){
 int a=floor(x),b=floor(z);double u=fract(x),v=fract(z);
 return mix(mix(tileHash(a,b),tileHash(a+1,b),u),mix(tileHash(a,b+1),tileHash(a+1,b+1),u),v);
}
double slats(V p){
 double a=p.x+p.y*.72-.51*(p.z+.44*p.y);
 double w=fract((a+.5)/1.6);
 return .22+.78*sat((w-.25)*36)*sat((.97-w)*26);
}
V back(V o,V d){
 V p=o+d*((-3-o.z)/d.z);
 double r=sqrt(sq(p.x)+sq(p.y-1.28));
 double a=slats(p);
 if(r<1.95){
   if(abs(r-1.86)<.015||abs(r-1.65)<.006)return gold*2.6;
   if(r<1.46){
    V q=o+d*((-5.-o.z)/d.z);
    double rad=sqrt(sq(q.x-.32)+sq(q.y-1.8));
    V sun=V{1,.65,.31}*(1.3+1.1*exp(-rad*rad));
    if(rad<.83)sun=V{3.5,2.5,1.2};
    if(q.y<.9+.24*sin(q.x*2.3)+.14*cos(q.x*4))sun={.62,.36,.24};
    if(q.y<.55+.32*sin(q.x*1.71+2.))sun={.24,.23,.19};
    return sun;
   }
   return V{.09,.24,.24}*(.28+(.9-.8*abs(p.x)/2)*a);
 }
 double rib=fract((abs(p.x)+.02)*3.9);
 V col=V{.03,.15,.17}*(.32+.85*exp(-abs(p.x)*.34));
 if(rib<.055)col=gold*.83;
 else col=col*(.32+rib);
 return col*(a+.15)+gold*(.011+.085*exp(-sq(r-1.95)*4));
}
V sphere(V p,V n,V d){
 double band=abs(n.x*sin(spin)*.53+n.y*.78+n.z*sqrt(.3916-sq(sin(spin)*.53)));
 V c={1.,.033,.012};
 if(abs(band-.29)<.029||abs(band-.365)<.009)c={1,.82,.44};
 double light=sat(n.dot(key));
 double facing=sat(-n.dot(d));
 V ref=d+n*(2*facing);
 V env=ref.z<-.1?back(p,ref):sky;
 double spec=pow(sat(n.dot((key-d).unit())),95);
 return c*(V{.26,.20,.22}+V{1.75,1.48,1.33}*light+sky*(sat(-n.y)*.85))
       +env*(.042+.39*pow(1-facing,4))+V{2.,1.8,1.6}*spec+gold*(.8*pow(1-facing,4));
}
double hit(V o,V d){
 V h=ball-o;double b=d.dot(h),det=b*b-h.dot(h)+R*R;
 return det>0?b-sqrt(det):-1;
}
V trace(V d){
 double t=hit(cam,d);
 double g=d.y<-.0001?-cam.y/d.y:1e5;
 // cylindrical brass screens on the near sides
 double tpost=1e6; V norm{};
 for(int i:{-1,1}){
 V h=V{1.49*i,0,1.38}-cam;h.y=0;
 double a=1-d.y*d.y,b=d.dot(h),det=b*b-a*(h.dot(h)-.065);
 if(det>0){double u=(b-sqrt(det))/a;if(u>0&&u<tpost){
  tpost=u;norm=V{d.x*u-h.x,0,d.z*u-h.z}.unit();}}
 }
 if(tpost<min(t>0?t:1e6,g))return V{.018,.041,.045}+gold*(.05+.55*pow(sat(norm.x*.8+norm.z*.6),16)+.85*pow(sat(norm.z),55));
 if(t>0&&t<g){V p=cam+d*t;return sphere(p,(p-ball)*(1/R),d);}
 if(g>(-3-cam.z)/d.z)return back(cam,d);
 V p=cam+d*g;
 V h=ball-p;
 double radius=sqrt(max(0.,h.dot(h)-sq(h.dot(key))));
 double pen=.014+.065*ball.y;
 double shade=.15+.85*sat((radius-R+pen)/(pen*2));
 double ao=1-.87*exp(-h.dot(h)*5.8);
 double x=p.x,z=p.z;
 double grain=noise(x*120,z*120);
 double vein=noise(x*4,z*4)+.4*noise(x*19,z*19);
 double radial=sqrt(x*x+z*z);
 V c=V{.032,.17,.17}*(.41+.3*vein+.27*grain);
 if(abs(radial-1.3)<.013||abs(radial-1.35)<.005||abs(radial-2.7)<.016)c=gold;
 if(fract(x*.67+.5)<.0025||fract(z*.67+.5)<.0025)c=c*.26;
 V refl=d;refl.y=-d.y;refl.x+=.012*(grain-.5);refl=refl.unit();
 double u=hit(p,refl);
 V reflected=u>0?sphere(p+refl*u,(p+refl*u-ball)*(1/R),refl):back(p,refl);
 return (c*(.45+1.17*slats(p)*shade)+reflected*(.045+.13*pow(1+d.y,4)))*ao;
}
unsigned char film(double c){c=max(0.,c-.004);return 255*sat((c*(6.2*c+.5))/(c*(6.2*c+1.7)+.12));}
int main(int argc,char**argv){
#ifdef _WIN32
 _setmode(_fileno(stdout),_O_BINARY);
#endif
 int w=atoi(argv[1]),h=w*9/16;
 vector<unsigned char> buf(w*h*3);
 for(int i=atoi(argv[2]);i<atoi(argv[3]);++i){
 double tm=i/30.,s=tm/6.,a=.56*sin(2.9*s-1.45);
 ball={0,height(tm)+R,0};spin=.8+min(tm,4.0)*1.76;
 cy=1.08-.78*sat((tm-1.)/4);dist=4.85-2.12*s;
 cam={sin(a)*dist,cy,cos(a)*dist};rightv={cos(a),0,-sin(a)};fwd={-sin(a),0,-cos(a)};
 #pragma omp parallel for schedule(dynamic,4)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
  V col{};
  for(int k=0;k<4;k++){
   double u=(x+.25+.5*(k%2)-w*.5)/h,v=(h*.5-y-.25-.5*(k/2))/h;
   V d=(fwd*1.62+rightv*u+V{0,v,0}).unit();
   col=col+trace(d)*(.25*(1-.38*(u*u+v*v)));
  }
  int p=(y*w+x)*3;
  buf[p]=film(col.x);buf[p+1]=film(col.y);buf[p+2]=film(col.z);
 }
 fwrite(buf.data(),1,buf.size(),stdout);
 }
}
