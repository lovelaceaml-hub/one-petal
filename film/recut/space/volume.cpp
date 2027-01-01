// One Petal. Perspective recovery from the verified numerical light-cone passes.
// Let an emitter lie at X,Y,Z. The observed radius is f X/(D-Z) for camera
// distance D. The measured ratio R=(D1-Z)/(D0-Z) gives its relative depth.
// Any intermediate observation between the two lies on that same ray.
#include <algorithm>
#include <cmath>
#include <cstdint>
namespace {
constexpr int w=1920,h=1080;
using pixel=uint8_t;
struct c3 {float a,b,c;};
inline c3 operator +(c3 a,c3 b){return {a.a+b.a,a.b+b.b,a.c+b.c};}
inline c3 operator *(c3 a,float s){return {a.a*s,a.b*s,a.c*s};}
inline c3 lerp(c3 a,c3 b,float t){return a*(1-t)+b*t;}
inline float sat(float x){return std::min(1.f,std::max(0.f,x));}
inline float sm(float x){float y=sat(x);return y*y*(3-2*y);}
inline c3 read(const pixel* p){return {float(p[2]),float(p[1]),float(p[0])};}
inline c3 bilerp(const pixel*src,float x,float y){
  int i=(int)x,j=(int)y;
  const auto*s=src+3*(j*w+i);
  x-=i;y-=j;
  return lerp(lerp(read(s),read(s+3),x),lerp(read(s+w*3),read(s+(w+1)*3),x),y);
}
inline float clipx(float x){return std::min(w-1.001f,std::max(0.f,x));}
inline float clipy(float x){return std::min(h-1.001f,std::max(0.f,x));}
inline c3 expose(const pixel*src,float x,float y,float s,float shutter){
  // Integrate a bounded analytic shutter near the edge of the field. One
  // reading near the centre of the lens at low velocities, five when fast.
  c3 a=bilerp(src,clipx(x*s+w*.5f-.5f),clipy(y*s+h*.5f-.5f));
  float max=std::max(std::abs(x),std::abs(y));
  if(shutter*max<.32f)return a;
  const float m=s*shutter*max;
  float sh=s*shutter/std::sqrt(1+m*m/38.f);
  float t=sm((m-.32f)/1.f);
  auto pair=[&](float e){
      return bilerp(src,clipx(x*(s+e)+w*.5f-.5f),clipy(y*(s+e)+h*.5f-.5f))
            +bilerp(src,clipx(x*(s-e)+w*.5f-.5f),clipy(y*(s-e)+h*.5f-.5f));
  };
  c3 sum=pair(.221f*sh);
  if(m<2.0f)return lerp(a,sum*.5f,t*.68f);
  float large=.4f*sm((m-2.f)/2.1f);
  return lerp(a*.32f+sum*.34f,pair(.405f*sh)*.5f,large);
}
}
extern "C" void reproject(const pixel *aa,const pixel *bb,const float *R,unsigned short *out,
          int W,int H,float dt,float shutter,float ea,float eb,float message,float grade){
  float coverage=dt*(.68f+.32f*dt*(3-2*dt));
  for(int j=0;j<H;j++){
    float y=(j+.5f)*(float(h)/H)-h*.5f;
    for(int i=0;i<W;i++,out+=3,R++){
       float x=(i+.5f)*(float(w)/W)-w*.5f;
       float r=*R;float s0=1+dt*(r-1),s1=s0/r;
       float sh=shutter;
       float d=std::min(w*.5f-std::abs(x*s0),h*.5f-std::abs(y*s0));
       // Newly visible matter beyond the earlier field is drawn from the
       // second observation only. Easing keeps the boundary well off-screen.
       float alpha=(1-coverage)*sm((d-1.7f)/42.f);
       c3 b=expose(bb,x,y,s1,sh)*eb; c3 value=b;
       if(alpha>.00015f){
          c3 a=expose(aa,x,y,s0,sh)*ea;
          // Recover continuous filament contrast without falsely doubling bright nodes.
          value=lerp(b,a,alpha);
          float k=alpha*(1-alpha)*.58f;
          float diff=std::abs((a.a+a.b+a.c)-(b.a+b.b+b.c))*.3333333f;
          value=value*(1+k*diff/(58+diff));
       }
       float v=x/w,q=y/h;
       float gain=1.f;
       if(message>.0001f)gain-=message*.36f*std::exp(-(v*v*23+q*q*46));
       gain*=1.f-grade*.28f*(v*v+q*q*.73f);
       float Y=.27f*value.a+.625f*value.b+.105f*value.c;
       float chroma=grade*.18f*sm((Y-7)*.045f);
       auto store=[&](float u){return (unsigned short)(sat((u+chroma*(u-Y))*gain/255)*65535+.5f);};
       out[0]=store(value.a);
       out[1]=store(value.b);
       out[2]=store(value.c);
    }
  }
}
