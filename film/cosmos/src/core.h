// One Petal, cosmos part: shared tools. Lengths in metres, camera looks down -z at the subject plane z=0, x right, y up (bearing 35 at the church).
#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cmath>
#include <vector>
#include <array>
#include <thread>
#include <atomic>
#include <functional>
#include <algorithm>
#include <string>
#include <chrono>
#include <immintrin.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using std::vector; using std::max; using std::min; using std::string; typedef long long ll;
static int W=3840,H=2160,NT=2; static float PX=1;   // PX = output pixels per pixel of a 3840 wide frame
static string DIR; static bool VERB=false;
static double now(){return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}
static void par(int n,const std::function<void(int,int)>&f){if(NT==1){for(int i=0;i<n;i++)f(i,0);return;}std::atomic<int>k{0};vector<std::thread>t;for(int i=0;i<NT;i++)t.emplace_back([&,i]{int j;while((j=k++)<n)f(j,i);});for(auto&x:t)x.join();}
struct V3{double x,y,z;}; static inline V3 operator*(V3 a,double s){return{a.x*s,a.y*s,a.z*s};} static inline V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static inline V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static inline double dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline double len(V3 a){return sqrt(dot(a,a));} static inline V3 unit(V3 a){return a*(1/len(a));} static inline V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
struct F3{float x,y,z;}; static inline F3 operator*(F3 a,float s){return{a.x*s,a.y*s,a.z*s};} static inline F3 operator+(F3 a,F3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static inline F3 operator*(F3 a,F3 b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline float cl(float x,float a=0,float b=1){return x<a?a:x>b?b:x;}
static inline float sm(float x,float a,float b){float t=cl((x-a)/(b-a));return t*t*(3-2*t);}
static inline float mix(float a,float b,float t){return a+(b-a)*t;} static inline F3 mix(F3 a,F3 b,float t){return{mix(a.x,b.x,t),mix(a.y,b.y,t),mix(a.z,b.z,t)};}
static float curve(float x,std::initializer_list<std::pair<float,float>>p){auto q=p.begin();if(x<=q->first)return q->second;for(auto r=q+1;r!=p.end();q=r,++r)if(x<=r->first){float t=(x-q->first)/(r->first-q->first);return mix(q->second,r->second,t);}return q->second;}
static float s2l(float c){c/=255;return c<=.04045f?c/12.92f:powf((c+.055f)/1.055f,2.4f);}
struct Img{int w=0,h=0;vector<float>d;void set(int W_,int H_){w=W_;h=H_;d.assign((size_t)w*h*3,0);}void zero(){par(h,[&](int y,int){memset(&d[(size_t)y*w*3],0,sizeof(float)*w*3);});}float*at(int x,int y){return&d[((size_t)y*w+x)*3];}};
static Img M,S;                      // moving layer (gets the zoom blur) and far sky layer (does not move)
static F3 NIGHT,STREET,GLOW;         // film colours in linear light, from spec.py
static vector<float>OCC;             // share of the far sky that is hidden, per pixel
// ---- hashing and noise ----
static inline uint32_t h32(uint32_t h){h^=h>>16;h*=0x7feb352du;h^=h>>15;h*=0x846ca68bu;return h^(h>>16);}
static inline uint32_t hh(int x,int y,int z=0,int w=0){return h32(x*0x9E3779B1u+h32(y*0x85EBCA77u+h32(z*0xC2B2AE3Du+h32(w*0x27D4EB2Fu+0x165667B1u))));}
struct Rng{uint64_t s;Rng(uint64_t a){s=(a+1)*0x9E3779B97F4A7C15ull;s^=s>>29;s*=0xBF58476D1CE4E5B9ull;s^=s>>32;if(!s)s=1;}inline uint32_t u(){s^=s<<13;s^=s>>7;s^=s<<17;return s>>32;}inline float f(){return u()*(1.f/4294967296.f);}float n(){float a=f()+1e-9f;return sqrtf(-2*logf(a))*cosf(6.2831853f*f());}};
static inline float hs(int x,int y,int z){return hh(x,y,z)*(1.f/4294967296.f);}
static float ns(float x,float y,float z){int X=floorf(x),Y=floorf(y),Z=floorf(z);float u=x-X,v=y-Y,w=z-Z;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);return mix(mix(mix(hs(X,Y,Z),hs(X+1,Y,Z),u),mix(hs(X,Y+1,Z),hs(X+1,Y+1,Z),u),v),mix(mix(hs(X,Y,Z+1),hs(X+1,Y,Z+1),u),mix(hs(X,Y+1,Z+1),hs(X+1,Y+1,Z+1),u),v),w);}
static float fbm(float x,float y,float z,int n,float g=.5f){float s=0,a=.5f;while(n--){s+=a*ns(x,y,z);x=x*2.03f+7.1f;y=y*2.01f+3.3f;z=z*2.05f+1.7f;a*=g;}return s;}
// ---- splats: E is total light in squares of an output pixel, s the gaussian radius in output pixels ----
static vector<std::atomic_flag>*LK=nullptr; static const int LR=8;   // row locks, so one big buffer is enough
static void locks(){static vector<std::atomic_flag>l(8192/LR+2);LK=&l;for(auto&f:l)f.clear();}
struct Lock{int a,b;Lock(int y0,int y1){a=y0/LR;b=y1/LR;for(int i=a;i<=b;i++)while((*LK)[i].test_and_set(std::memory_order_acquire));}~Lock(){for(int i=a;i<=b;i++)(*LK)[i].clear(std::memory_order_release);}};
static inline float fexp(float x){x=x<-20?-20:x;x*=1.44269504f;float f=floorf(x),r=x-f;union{int32_t i;float v;}u;u.i=((int)f+127)<<23;return u.v*(1+r*(.6930f+r*(.2414f+r*(.0520f+r*.0135f))));}
static void spot(Img&I,float x,float y,float s,F3 c){float R=s*3.4f;if(x<-R||y<-R||x>I.w+R||y>I.h+R||!(x==x))return;x-=.5f;y-=.5f;int xa=max(0,(int)ceilf(x-R)),xb=min(I.w-1,(int)floorf(x+R)),ya=max(0,(int)ceilf(y-R)),yb=min(I.h-1,(int)floorf(y+R));if(xa>xb||ya>yb)return;float is=.70710678f/s,ex[64];
 if(xb-xa<64){float sx=0,sy=0,ey[64];for(int i=xa;i<=xb;i++){float u=(i-x)*is;sx+=ex[i-xa]=fexp(-u*u);}if(yb-ya<64){for(int i=ya;i<=yb;i++){float u=(i-y)*is;sy+=ey[i-ya]=fexp(-u*u);}float n=1/(6.2831853f*s*s);
   Lock l(ya,yb);for(int j=ya;j<=yb;j++){float*o=I.at(xa,j),k=n*ey[j-ya];F3 q=c*k;for(int i=0;i<=xb-xa;i++,o+=3){o[0]+=q.x*ex[i];o[1]+=q.y*ex[i];o[2]+=q.z*ex[i];}}return;}}
 float n=1/(6.2831853f*s*s);for(int j=ya;j<=yb;j++){float v=(j-y)*is;v=v*v;Lock l(j,j);float*o=I.at(xa,j);for(int i=xa;i<=xb;i++,o+=3){float u=(i-x)*is,k=n*fexp(-u*u-v);o[0]+=c.x*k;o[1]+=c.y*k;o[2]+=c.z*k;}}}
// ---- camera ----
struct Cam{double W,h,t,f,r;float lw,sf;int fr;}C;   // frame width at the subject plane, camera height, seconds, focal length in pixels, zoom per frame
static inline bool proj(V3 p,float&x,float&y,double&d){d=C.h-p.z;if(d<=0)return false;double q=C.f/d;x=W*.5f+p.x*q;y=H*.5f-p.y*q;return true;}
// ---- files ----
static size_t fsize(const string&p){struct stat s;return stat(p.c_str(),&s)?0:s.st_size;}
template<class T>struct Map{T*p=nullptr;size_t n=0,b=0;bool open(const string&f,size_t off=0){int d=::open(f.c_str(),O_RDONLY);if(d<0){fprintf(stderr,"missing %s\n",f.c_str());exit(2);}b=fsize(f);char*m=(char*)mmap(0,b,PROT_READ,MAP_PRIVATE,d,0);::close(d);p=(T*)(m+off);n=(b-off)/sizeof(T);return true;}T operator[](size_t i)const{return p[i];}};
static size_t npyoff(const string&f){FILE*g=fopen(f.c_str(),"rb");if(!g){fprintf(stderr,"missing %s\n",f.c_str());exit(2);}unsigned char h[12];if(fread(h,1,12,g)!=12)exit(2);fclose(g);return h[6]==1?10+h[8]+256*h[9]:12+h[8]+256*h[9]+65536*(h[10]);}
template<class T>static Map<T> npy(const string&n){Map<T>m;string f=DIR+"/"+n;m.open(f,npyoff(f));return m;}
