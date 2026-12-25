// The ground at night. A stack of twelve real maps, each twice as wide as the one before, and 1.4 million separate lights over the valley.
#pragma once
#include "core.h"
static const double RE=6371000.; static const int LVW=7680,LVH=4320,NLV=12; static double lvpx(int k){return .25*pow(2,k);}
struct Level{Map<uint16_t>m;bool ok=false;}; static Level LV[NLV];
static bool level(int k){if(k<0||k>=NLV)return false;if(!LV[k].ok){string n="night_L"+std::to_string(k)+".npy";if(!fsize(DIR+"/"+n))return false;LV[k].m=npy<uint16_t>(n);LV[k].ok=true;}return true;}
static inline F3 h3(const uint16_t*p){__m128 v=_mm_cvtph_ps(_mm_loadl_epi64((const __m128i*)p));alignas(16) float f[4];_mm_store_ps(f,v);return{f[0],f[1],f[2]};}
static inline __m128 hv(const uint16_t*p){return _mm_cvtph_ps(_mm_loadl_epi64((const __m128i*)p));}
// bilinear sample of level k at x,y metres; false when outside
static inline bool taplv(int k,double x,double y,__m128&o){double p=1/lvpx(k),u=x*p+LVW/2-.5,v=LVH/2-y*p-.5;if(u<0||v<0||u>=LVW-1.01||v>=LVH-1.01)return false;int i=(int)u,j=(int)v;float a=u-i,b=v-j;const uint16_t*q=LV[k].m.p+((size_t)j*LVW+i)*3,*r=q+LVW*3;
 __m128 A=_mm_set1_ps(a),B=_mm_set1_ps(b),t=hv(q),s=hv(r);t=_mm_add_ps(t,_mm_mul_ps(A,_mm_sub_ps(hv(q+3),t)));s=_mm_add_ps(s,_mm_mul_ps(A,_mm_sub_ps(hv(r+3),s)));o=_mm_add_ps(t,_mm_mul_ps(B,_mm_sub_ps(s,t)));return true;}
// light of the ground averaged over a footprint of q metres (one output pixel)
static inline bool groundlight(double x,double y,double q,F3&o){float l=log2(q/.25)+.0f;l=max(0.f,l);int k=min(NLV-1,(int)l);float f=min(1.f,l-k);__m128 s=_mm_setzero_ps(),t;int n=0;double e=q*.25;while(k<NLV&&!(LV[k].ok))k++;if(k>=NLV)return false;
 for(int i=0;i<4;i++)if(taplv(k,x+((i&1)?e:-e),y+((i&2)?e:-e),t)){s=_mm_add_ps(s,t);n++;}
 __m128 u;bool c=k+1<NLV&&LV[k+1].ok&&taplv(k+1,x,y,u);if(n==4){s=_mm_mul_ps(s,_mm_set1_ps(.25f));if(c)s=_mm_add_ps(_mm_mul_ps(s,_mm_set1_ps(1-f)),_mm_mul_ps(u,_mm_set1_ps(f)));}else if(c)s=u;else{bool g=false;for(int z=k+2;z<NLV&&!g;z++)if(LV[z].ok&&taplv(z,x,y,s))g=true;if(!g)return false;}
 alignas(16) float r[4];_mm_store_ps(r,s);o={r[0],r[1],r[2]};return true;}
struct Lamp{float x,y,h,r,g,b,k,s;}; static Map<Lamp>LP;
static inline float edgefade(){return 1;}
// lights seen directly from above. Their light is shared out over the pixels they cover, exactly like the ground light
static void lamps(float gain){if(!LP.p)LP=npy<Lamp>("lamps.npy");double q=C.W/W;float E=256*gain/(q*q);ll n=LP.n;int J=64;par(J,[&](int j,int){for(ll i=n*j/J,e=n*(j+1)/J;i<e;i++){const Lamp&p=LP.p[i];if(p.s<=0)continue;double r2=(double)p.x*p.x+(double)p.y*p.y;float x,y;double d;if(!proj({p.x,p.y,p.h-r2/(2*RE)},x,y,d))continue;if(x<-8||y<-8||x>W+8||y>H+8)continue;
   float a=E*p.s*.55f*(C.h/d)*(C.h/d),s=.56f*max(1.f,PX*.85f);if(q<.5){float z=.22f/q;s=sqrtf(s*s+z*z);}spot(M,x,y,s,{a*p.r,a*p.g,a*p.b});}});}
