// Petal skin and veins at the hand over from part "micro": the same cells and threads, copied from micro.cpp so that both sides of the join show one petal.
// Cells sit on a lattice that wraps, so the picture is also a seamless tile. Units: micrometres.
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <omp.h>
using std::min; using std::max;
static const float PI=3.14159265f;
static const int NI=100,NJ=270; static const float LU=47.f,LV=17.4f,TU=NI*LU,TV=NJ*LV;
static inline float cl(float x,float a=0,float b=1){return x<a?a:(x>b?b:x);}
static inline float sm(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static inline float mixf(float a,float b,float t){return a+(b-a)*t;}
static inline uint32_t hu(int x,int y,int z){uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*1274126177u;h=(h^(h>>13))*1103515245u;h^=h>>16;h*=0x85ebca6bu;return h^(h>>13);}
static inline float hs(int x,int y,int z){return (hu(x,y,z)&0xffffff)*(1.f/16777215.f);}
static inline int wr(int i,int n){i=((i%n)+n)%n;return i>=(n+1)/2?i-n:i;}
// value noise whose lattice wraps after pu, pv cells: u,v are given in units of the tile period
static inline float n2(float x,float y,int s,int pu,int pv){float X=floorf(x),Y=floorf(y),u=x-X,v=y-Y;int i=(int)X,j=(int)Y;u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);
 int i0=wr(i,pu),i1=wr(i+1,pu),j0=wr(j,pv),j1=wr(j+1,pv);float a=hs(i0,j0,s),b=hs(i1,j0,s),c=hs(i0,j1,s),d=hs(i1,j1,s);return 2*((a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v)-1;}
static inline float N(float u,float v,float lu,float lv,int s,float ou=0,float ov=0){int pu=max(1,(int)lroundf(TU/lu)),pv=max(1,(int)lroundf(TV/lv));return n2(u/TU*pu+ou,v/TV*pv+ov,s,pu,pv);}
static inline float n1(float x,int k,int s){float X=floorf(x),u=x-X;int i=(int)X;u=u*u*(3-2*u);return 2*mixf(hs(i,k,s),hs(i+1,k,s),u)-1;}
static inline void cellpt(int i,int j,float&a,float&b){int I=wr(i,NI),J=wr(j,NJ);a=i+.5f*(j&1)+.5f+.52f*(hs(I,J,101)-.5f);b=j+.5f+.34f*(hs(I,J,102)-.5f);}
struct Sk{float h,e,rm,tone,q;};
static Sk skin(float u,float v,float sg){
 float U=u+4.5f*N(u,v,70,40,111)+.9f*N(u,v,9,8,112),V=v+3.0f*N(u,v,85,45,113)+.75f*N(u,v,10,7,114);
 float a=U/LU+1.f,b=V/LV+1.5f;int j0=(int)floorf(b);float px[15],py[15];int id[15],n=0,m=0;float best=1e9;
 for(int j=j0-1;j<=j0+1;j++){int i0=(int)floorf(a-.5f*(j&1));for(int i=i0-2;i<=i0+2;i++){cellpt(i,j,px[n],py[n]);id[n]=(int)(hu(wr(i,NI),wr(j,NJ),103)&0xffff);float dx=(a-px[n]),dy=b-py[n],d=dx*dx+dy*dy;if(d<best){best=d;m=n;}n++;}}
 const float K=1.5f,ec=expf(-12/K);float acc=ec;for(int q=0;q<n;q++)if(q!=m){float nx=px[q]-px[m],ny=py[q]-py[m];float f=(px[q]+px[m])*.5f*nx+(py[q]+py[m])*.5f*ny-a*nx-b*ny;float g=sqrtf(nx*nx/(LU*LU)+ny*ny/(LV*LV));float e=f/g;if(e<12)acc+=expf(-e/K)-ec;}
 float e=max(0.f,-K*logf(acc));
 float er=e*e/(e+.55f+1.0f*sg);float x=cl(er/9.2f),bq=1-(1-x)*(1-x);float h1=hs(id[m],1,5),h2=hs(id[m],2,5),h3=hs(id[m],3,5);float dome=4.8f*(.86f+.28f*h2)*(.45f*bq+.55f*sqrtf(bq+.0009f)-.0165f);
 float rot=(h1-.5f)*.20f;float cu=(a-px[m])*LU,cv=(b-py[m])*LV;
 float vv=cv-cu*rot-cu*cu*(h2-.5f)*.006f,uu=cu;float pr=.92f+.20f*h2;
 auto L=[&](float x,float y,int s){return n2(x,y,s,1<<20,1<<20);};
 float ph=vv/pr+1.25f*L(uu*(1/12.f)+h1*50,vv*(1/6.f),121)+(.22f+.50f*h3*h3)*L(uu*(1/3.3f),vv*(1/2.5f)+h2*50,122)+.10f*L(uu*(1/1.1f),vv*(1/1.1f),123);
 float f=expf(-2*PI*PI*sg*sg/(pr*pr)*1.15f);float co=.5f+.5f*cosf(2*PI*ph);co=co*sqrtf(co);float rm=sm(.2f,1.9f,e)*(.82f+.18f*L(uu*.2f,vv*.4f,124));
 float h=dome+.34f*rm*(.42f+(co-.42f)*f);return{h,e,rm,h1-.5f,bq};}
// lateral place (um) of vein j of family s at distance u along the petal, and its strength and half width
extern "C" void vein_line(int s,int j,const float*u,int n,float*v,float*st,float*wd){const float P=330;
 for(int k=0;k<n;k++){float q=s?P*1.9f:P,c=(j+.5f+.45f*(hs(j,s,143)-.5f))*q+22*n1(u[k]*(1/420.f)+j*7,j,144+s);if(s)c-=u[k]*.20f+120;v[k]=c-(70*n1(u[k]*(1/900.f),0,141)+16*n1(u[k]*(1/260.f),1,142));
  st[k]=(.55f+.45f*hs(j,s,147))*(s?.6f*sm(-.25f,.35f,n1(u[k]*(1/700.f)+j*3,j,148)):1.f);wd[k]=(s?11.f:15.f)*(1+.5f*hs(j,s,146));}}
// tangent space normal map (rgb8) plus tone and cell edge (a two channel helper picture); du is the pixel size in um, (u0,v0) the corner
extern "C" void bake(float u0,float v0,float du,int n,float strength,uint8_t*nor,uint8_t*aux,int nt){
 float sg=.35f*du;
 #pragma omp parallel for schedule(dynamic,8) num_threads(nt)
 for(int y=0;y<n;y++){float hp,hm;for(int x=0;x<n;x++){float u=u0+(x+.5f)*du,v=v0+(y+.5f)*du;Sk s=skin(u,v,sg);float e=.5f*du;
   float gx=(skin(u+e,v,sg).h-skin(u-e,v,sg).h)/du,gy=(skin(u,v+e,sg).h-skin(u,v-e,sg).h)/du;gx*=strength;gy*=strength;float il=1/sqrtf(1+gx*gx+gy*gy);
   size_t o=((size_t)y*n+x);nor[o*3]=(uint8_t)(127.5f-gx*il*127.f+.5f);nor[o*3+1]=(uint8_t)(127.5f-gy*il*127.f+.5f);nor[o*3+2]=(uint8_t)(127.5f+il*127.f+.5f);
   float ed=expf(-s.e*s.e/6.f);aux[o]=(uint8_t)cl(255*(.42f+.40f*s.tone*(1-ed)+.24f*s.q*(1-ed)-.36f*ed)+.5f,0,255);}(void)hp;(void)hm;}}
