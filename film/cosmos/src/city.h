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
struct Lamp{float x,y,h,r,g,b,k,s;}; static Map<Lamp>LP; static vector<float>LE; static float landheight(double,double); static float relk();
// The shot before stands on the plan of the church lot, which is turned .735 degrees and moved 2 m against true north (film/vegas/data/map_to_plan.npz). The camera starts in that plan and turns to true north while the city shrinks.
static double TRC=1,TRS=0; static const double TRX=1.413,TRY=1.081; static void turn(float lw){double a=.0128327*(1-sm(lw,3.45f,5.2f));TRC=cos(a);TRS=sin(a);}
static inline float edgefade(){return 1;}
// lights seen directly from above. Their light is shared out over the pixels they cover, exactly like the ground light
static void reliefload();
static void lamps(float gain){if(!LP.p)LP=npy<Lamp>("lamps.npy");if(LE.empty()){reliefload();LE.resize(LP.n);par(64,[&](int j,int){for(ll i=LP.n*j/64,e=LP.n*(j+1)/64;i<e;i++)LE[i]=landheight(LP.p[i].x,LP.p[i].y);});}double q=C.W/W;float E=256*gain/(q*q);ll n=LP.n;int J=64;par(J,[&](int j,int){for(ll i=n*j/J,e=n*(j+1)/J;i<e;i++){const Lamp&p=LP.p[i];if(p.s<=0)continue;double r2=(double)p.x*p.x+(double)p.y*p.y;float x,y,k0=1;double d;double tx=p.x-TRX,ty=p.y-TRY;if(!proj({tx*TRC-ty*TRS,tx*TRS+ty*TRC,p.h+LE[i]*relk()-r2/(2*RE)},x,y,d))continue;if(x<-8||y<-8||x>W+8||y>H+8)continue;
   if(C.lw>4.35f&&p.x>-11300&&p.x<29300&&p.y>-15600&&p.y<12800){k0=1-sm(C.lw,4.35f,4.72f);if(k0<=0)continue;}   /* from here on the ground map holds every single lamp itself */
   float a=E*k0*p.s*.55f*(C.h/d)*(C.h/d),s=.56f*max(1.f,PX*.85f);if(q<.5){float z=.22f/q;s=sqrtf(s*s+z*z);}spot(M,x,y,s,{a*p.r,a*p.g,a*p.b});}});}

// ---- the ground is not flat. Height of the land from real surveys, and near the church every roof, tree and car, so things lean outwards and hide what is behind them as they do for a real camera ----
static Map<int16_t>RL; static Map<uint8_t>TP[3]; static const int RLW=1920,RLH=1080;
static void reliefload(){if(!RL.p){RL=npy<int16_t>("relief.npy");for(int k=0;k<3;k++)TP[k]=npy<uint8_t>("top_L"+std::to_string(k)+".npy");}}
static inline bool rltap(int i,double x,double y,float&o,float&w){double p=2.0*pow(4,i);double u=x/p+RLW/2-.5,v=RLH/2-y/p-.5;if(u<0||v<0||u>=RLW-1.01||v>=RLH-1.01)return false;int a=(int)u,b=(int)v;float f=u-a,g=v-b;const int16_t*q=RL.p+((size_t)i*RLH+b)*RLW+a,*r=q+RLW;o=((q[0]*(1-f)+q[1]*f)*(1-g)+(r[0]*(1-f)+r[1]*f)*g)*.5f;w=cl((float)min(min(u,RLW-1.01-u),min(v,RLH-1.01-v))/60.f);return true;}
static float landheight(double x,double y){float s=0,k=1;for(int i=0;i<5&&k>0;i++){float o,w;if(rltap(i,x,y,o,w)){s+=k*w*o;k*=1-w;}}return s;}
static inline float topheight(int k,double x,double y){double p=1/lvpx(k),u=x*p+LVW/2,v=LVH/2-y*p;if(u<0||v<0||u>=LVW||v>=LVH)return 0;return TP[k].p[(size_t)v*LVW+(size_t)u]*.2f;}
// from the point X0,Y0 where a ray would meet the level plane to the point where it meets the land or what stands on it. wall: how much of an upright face is seen; bx,by a point just in front of it
static float RLK=0,TPK=0; static float relk(){return RLK;}
static void relief(double q,double&X,double&Y,float&wall,double&bx,double&by){wall=0;if(RLK<=0)return;double X0=X,Y0=Y,h=C.h,e=0;for(int i=0;i<3;i++){e=landheight(X+TRX,Y+TRY)*RLK;double k=(h-e)/h;X=X0*k;Y=Y0*k;}bx=X;by=Y;if(TPK<=0)return;int k=min(2,max(0,(int)floor(log2(q/.25)+.35)));double r=sqrt(X0*X0+Y0*Y0),p=lvpx(k);const float ZM=42;if(max(fabs(X)/(p*LVW/2),fabs(Y)/(p*LVH/2))>=1){if(k<2)k=2,p=lvpx(2);if(max(fabs(X)/(p*LVW/2),fabs(Y)/(p*LVH/2))>=1)return;}
 int n=(int)cl((float)(ZM*r/h/p*1.1),1,90);double dz=ZM/n;auto at=[&](double z,double&x,double&y){double s=(h-e-z)/h;x=X0*s;y=Y0*s;};double x,y,z=ZM,zp=ZM;for(int i=1;i<=n;i++){z=ZM-dz*i;at(z,x,y);if(topheight(k,x+TRX,y+TRY)*TPK>z){double a=z,b=zp;for(int j=0;j<4;j++){double m=.5*(a+b),u,v;at(m,u,v);if(topheight(k,u+TRX,v+TRY)*TPK>m)a=m;else b=m;}double u,v;at(a,x,y);at(b,u,v);float t=topheight(k,x+TRX,y+TRY)*TPK;X=x;Y=y;if(t-a>.7){wall=cl((t-a-.5f)*2.f);double g=(r>0?1.2*max(p,.4)/r:0);bx=u*(1-g);by=v*(1-g);}return;}zp=z;}}
