// One Petal, part "micro": atom to petal skin. Plain C++ and OpenMP, no libraries.
// One world in nanometres, the hero atom at the origin, the lens above it on the z axis looking down.
//   matter   every molecule, lipid, protein and cellulose strand is a surface of equal electron density, kept as a distance grid made from its real atoms
//   skin     the cuticle and the cells are one true relief, traced as a surface, never a shaded picture
//   hero     the pigment molecule itself is a real cloud: its density is marched and lit from within
// Light: one soft key, a soft sky, shadows and one bounce. Lens and shutter are sampled, so blur is real depth of field and real motion.
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#include <memory>
#include <immintrin.h>
#include <omp.h>
using std::min; using std::max; typedef std::vector<float> VF;
static const float PI=3.14159265f;
static inline float cl(float x,float a=0,float b=1){return x<a?a:(x>b?b:x);}
static inline float sm(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static inline float mixf(float a,float b,float t){return a+(b-a)*t;}
struct V{float x,y,z;};
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};} static inline V operator*(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} static inline float len(V a){return sqrtf(dot(a,a));} static inline V nrm(V a){return a*(1/max(len(a),1e-20f));}
static inline V mixv(V a,V b,float t){return a*(1-t)+b*t;}
static inline uint32_t hu(int x,int y,int z){uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*1274126177u;h=(h^(h>>13))*1103515245u;h^=h>>16;h*=0x85ebca6bu;return h^(h>>13);}
static inline float hs(int x,int y,int z){return (hu(x,y,z)&0xffffff)*(1.f/16777216.f);}
static inline float n2(float x,float y,int s){float X=floorf(x),Y=floorf(y),u=x-X,v=y-Y;int i=(int)X,j=(int)Y;u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);
 float a=hs(i,j,s),b=hs(i+1,j,s),c=hs(i,j+1,s),d=hs(i+1,j+1,s);return 2*((a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v)-1;}
static inline float n1(float x,int k,int s){float X=floorf(x),u=x-X;int i=(int)X;u=u*u*(3-2*u);return 2*mixf(hs(i,k,s),hs(i+1,k,s),u)-1;}
static inline float n3(V p,int s){float X=floorf(p.x),Y=floorf(p.y),Z=floorf(p.z),u=p.x-X,v=p.y-Y,w=p.z-Z;int i=(int)X,j=(int)Y,k=(int)Z*57+s*7919;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);
 auto L=[&](int q){return mixf(mixf(hs(i,j,q),hs(i+1,j,q),u),mixf(hs(i,j+1,q),hs(i+1,j+1,q),u),v);};return 2*mixf(L(k),L(k+57),w)-1;}
// ------------------------------------------------------------------ distance grids of molecules
struct Grid{int nx,ny,nz;float vx,ivx;V o,lo,hi;bool per;VF d;
 inline float at(V p)const{float x=(p.x-o.x)*ivx,y=(p.y-o.y)*ivx,z=(p.z-o.z)*ivx;int i,i1;
  if(per){x-=floorf(x/nx)*nx;i=(int)x;if(i>=nx)i=0;i1=i+1==nx?0:i+1;}else{x=cl(x,0,nx-1.001f);i=(int)x;i1=i+1;}
  y=cl(y,0,ny-1.001f);z=cl(z,0,nz-1.001f);int j=(int)y,k=(int)z;x-=i;y-=j;z-=k;if(x>1)x=1;const float*a=&d[((size_t)k*ny+j)*nx],*b=a+nx,*c=a+(size_t)nx*ny,*e=c+nx;
  float p0=a[i]+(a[i1]-a[i])*x,p1=b[i]+(b[i1]-b[i])*x,p2=c[i]+(c[i1]-c[i])*x,p3=e[i]+(e[i1]-e[i])*x;p0+=(p1-p0)*y;p2+=(p3-p2)*y;return p0+(p2-p0)*z;}};
static std::vector<std::unique_ptr<Grid>>GR;
extern "C" int micro_grid_clear(){GR.clear();return 0;}
// at: x y z r of every atom (nm). The density of an atom falls off as exp(-distance/k), so -k log(sum) is the distance to the surface of equal density.
extern "C" int micro_grid(const float*at,int n,float vx,float k,float period,int nt){auto G=std::make_unique<Grid>();V lo{1e9f,1e9f,1e9f},hi{-1e9f,-1e9f,-1e9f};float R=0;
 for(int a=0;a<n;a++){const float*q=at+a*4;lo={min(lo.x,q[0]),min(lo.y,q[1]),min(lo.z,q[2])};hi={max(hi.x,q[0]),max(hi.y,q[1]),max(hi.z,q[2])};R=max(R,q[3]);}
 float m=R+1.2f*k+2.5f*vx;lo=lo-V{m,m,m};hi=hi+V{m,m,m};G->per=period>0;if(G->per){lo.x=0;hi.x=period;G->nx=(int)lroundf(period/vx);vx=period/G->nx;}else G->nx=(int)ceilf((hi.x-lo.x)/vx)+1;
 G->ny=(int)ceilf((hi.y-lo.y)/vx)+1;G->nz=(int)ceilf((hi.z-lo.z)/vx)+1;G->vx=vx;G->ivx=1/vx;G->o=lo;G->lo=lo;G->hi=hi;G->d.assign((size_t)G->nx*G->ny*G->nz,0.f);
 const float cut=R+9*k;std::vector<std::vector<int>>bin(G->nz);
 #pragma omp parallel for schedule(dynamic,1) num_threads(nt)
 for(int z=0;z<G->nz;z++){float pz=lo.z+z*vx;for(int a=0;a<n;a++){const float*q=at+a*4;float dz=pz-q[2];if(fabsf(dz)>cut)continue;for(int im=G->per?-1:0;im<=(G->per?1:0);im++){float ax=q[0]+im*period,rr=sqrtf(max(0.f,cut*cut-dz*dz));
   int j0=max(0,(int)ceilf((q[1]-rr-lo.y)/vx)),j1=min(G->ny-1,(int)floorf((q[1]+rr-lo.y)/vx)),i0=max(0,(int)ceilf((ax-rr-lo.x)/vx)),i1=min(G->nx-1,(int)floorf((ax+rr-lo.x)/vx));
   for(int j=j0;j<=j1;j++){float dy=lo.y+j*vx-q[1],s=dy*dy+dz*dz;float*o=&G->d[((size_t)z*G->ny+j)*G->nx];float r=q[3],ik=1/k;
    #pragma omp simd
    for(int i=i0;i<=i1;i++){float dx=lo.x+i*vx-ax;o[i]+=expf((r-sqrtf(s+dx*dx))*ik);}}}}}
 #pragma omp parallel for num_threads(nt)
 for(size_t i=0;i<G->d.size();i++)G->d[i]=G->d[i]>1e-4f?-k*logf(G->d[i]):9.2f*k;
 GR.push_back(std::move(G));return (int)GR.size()-1;}
#pragma pack(push,4)
struct Inst{float R[9];V p;float s;int g,mat,id;float a;};                  // local = R^T (world - p) / s
struct Seg{V a,b,ta,tb;float s0,tw0,tw1;int g,mat,lay,id;};               // one bend of a strand: Hermite curve from a to b
struct Mat{V c,thin;float spec,glow,grain,gs;};                          // body colour, colour of thin edges, shine, light passing through, fine grain and its size
struct Par{int w,h,spp,nt,seed,hspp,ox,oy,ow,oh,clean;                       // size of the whole picture, and the part of it that is made

 float W,D,W1,D1,roll,roll1,df,ap,shut,horW;                             // frame width and lens height in nm now and one frame on, turn, focus, blur as a fraction of the frame, shutter
 V key,keyDir;V skyUp,skyMid,skyLow,fogC,fogE;float fog0,fogL,keySoft,aoR,wrap,fill,sem; // light
 int nLay;float layA[8];                                                  // how solid each layer of the wall is, while it passes the lens
 float aS,zS,sx,sy,contrast,vein,skinPx,relief,pol; V skinC,skinIn,back;    // skin
 V target;float expK,normK,pull;};
struct HP{float W,cloud,surf,grainK,t,sig,q0,noise,amb,bright;V box0,box1;V deep,rose,peach,cream;int npt;float ptK;};
#pragma pack(pop)
// ------------------------------------------------------------------ the tree over all matter
struct Node{float lo[3];int a;float hi[3];int n;}; // n>0: leaf with n things from a. n=0: children a, a+1
struct Scene{const Inst*I;int nI;const Seg*S;int nS;std::vector<int>ord;std::vector<Node>N;std::vector<V>lo,hi;};
static void segbox(const Seg&s,V&lo,V&hi){const Grid&g=*GR[s.g];const float r=hypotf(max(-g.lo.y,g.hi.y),max(-g.lo.z,g.hi.z))*.95f;lo={1e9f,1e9f,1e9f};hi={-1e9f,-1e9f,-1e9f};V p[4]={s.a,s.a+s.ta*(1/3.f),s.b-s.tb*(1/3.f),s.b};for(auto&q:p){lo={min(lo.x,q.x),min(lo.y,q.y),min(lo.z,q.z)};hi={max(hi.x,q.x),max(hi.y,q.y),max(hi.z,q.z)};}lo=lo-V{r,r,r};hi=hi+V{r,r,r};}
static void build(Scene&S){int n=S.nI+S.nS;S.lo.resize(n);S.hi.resize(n);S.ord.resize(n);std::vector<V>c(n);
 for(int i=0;i<n;i++){S.ord[i]=i;if(i<S.nI){const Inst&q=S.I[i];const Grid&g=*GR[q.g];V m=(g.lo+g.hi)*.5f,h=(g.hi-g.lo)*(.5f*q.s);V w{q.R[0]*m.x+q.R[1]*m.y+q.R[2]*m.z,q.R[3]*m.x+q.R[4]*m.y+q.R[5]*m.z,q.R[6]*m.x+q.R[7]*m.y+q.R[8]*m.z};w=w*q.s+q.p;
   V e{fabsf(q.R[0])*h.x+fabsf(q.R[1])*h.y+fabsf(q.R[2])*h.z,fabsf(q.R[3])*h.x+fabsf(q.R[4])*h.y+fabsf(q.R[5])*h.z,fabsf(q.R[6])*h.x+fabsf(q.R[7])*h.y+fabsf(q.R[8])*h.z};S.lo[i]=w-e;S.hi[i]=w+e;}
  else segbox(S.S[i-S.nI],S.lo[i],S.hi[i]);c[i]=(S.lo[i]+S.hi[i])*.5f;}
 S.N.clear();if(!n)return;S.N.reserve(2*n);S.N.push_back({});struct J{int node,a,b;};std::vector<J>st{{0,0,n}};
 while(!st.empty()){J j=st.back();st.pop_back();V lo{1e30f,1e30f,1e30f},hi=lo*-1,cl0=lo,ch=hi;for(int q=j.a;q<j.b;q++){int i=S.ord[q];lo={min(lo.x,S.lo[i].x),min(lo.y,S.lo[i].y),min(lo.z,S.lo[i].z)};hi={max(hi.x,S.hi[i].x),max(hi.y,S.hi[i].y),max(hi.z,S.hi[i].z)};cl0={min(cl0.x,c[i].x),min(cl0.y,c[i].y),min(cl0.z,c[i].z)};ch={max(ch.x,c[i].x),max(ch.y,c[i].y),max(ch.z,c[i].z)};}
  Node&N=S.N[j.node];N.lo[0]=lo.x;N.lo[1]=lo.y;N.lo[2]=lo.z;N.hi[0]=hi.x;N.hi[1]=hi.y;N.hi[2]=hi.z;int m=j.b-j.a;if(m<=2){N.a=j.a;N.n=m;continue;}
  float bc=1e38f;int bax=-1,bk=0;const int B=12;for(int ax=0;ax<3;ax++){float a0=(&cl0.x)[ax],a1=(&ch.x)[ax];if(a1-a0<1e-6f)continue;int cnt[B]={0};V L[B],H[B];for(int b=0;b<B;b++){L[b]={1e30f,1e30f,1e30f};H[b]=L[b]*-1;}float k=B/(a1-a0);
   for(int q=j.a;q<j.b;q++){int i=S.ord[q],b=min(B-1,(int)(((&c[i].x)[ax]-a0)*k));cnt[b]++;L[b]={min(L[b].x,S.lo[i].x),min(L[b].y,S.lo[i].y),min(L[b].z,S.lo[i].z)};H[b]={max(H[b].x,S.hi[i].x),max(H[b].y,S.hi[i].y),max(H[b].z,S.hi[i].z)};}
   auto ar=[](V a,V b){V d=b-a;return d.x*d.y+d.y*d.z+d.z*d.x;};float ra[B];int rn[B];V l{1e30f,1e30f,1e30f},h=l*-1;int t=0;for(int b=B-1;b>0;b--){t+=cnt[b];if(cnt[b]){l={min(l.x,L[b].x),min(l.y,L[b].y),min(l.z,L[b].z)};h={max(h.x,H[b].x),max(h.y,H[b].y),max(h.z,H[b].z)};}ra[b]=t?ar(l,h):0;rn[b]=t;}
   l={1e30f,1e30f,1e30f};h=l*-1;t=0;for(int b=0;b<B-1;b++){t+=cnt[b];if(cnt[b]){l={min(l.x,L[b].x),min(l.y,L[b].y),min(l.z,L[b].z)};h={max(h.x,H[b].x),max(h.y,H[b].y),max(h.z,H[b].z)};}if(!t||!rn[b+1])continue;float co=t*ar(l,h)+rn[b+1]*ra[b+1];if(co<bc){bc=co;bax=ax;bk=b;}}}
  int mid;if(bax<0)mid=(j.a+j.b)/2;else{float a0=(&cl0.x)[bax],k=B/((&ch.x)[bax]-a0);mid=(int)(std::partition(S.ord.begin()+j.a,S.ord.begin()+j.b,[&](int i){return min(B-1,(int)(((&c[i].x)[bax]-a0)*k))<=bk;})-S.ord.begin());if(mid==j.a||mid==j.b)mid=(j.a+j.b)/2;}
  int ch0=(int)S.N.size();N.a=ch0;N.n=0;S.N.push_back({});S.N.push_back({});st.push_back({ch0,j.a,mid});st.push_back({ch0+1,mid,j.b});}}
struct Hit{float t;int prim;V n;V loc;}; // loc: the place in the thing's own coordinates, for its fine grain
static inline float r01(uint32_t&s){s=s*747796405u+2891336453u;uint32_t w=((s>>((s>>28)+4))^s)*277803737u;w=(w>>22)^w;return (w>>8)*(1.f/16777216.f);}
static bool hitInst(const Inst&q,V o,V d,float tmax,Hit&h,bool any){const Grid&g=*GR[q.g];V r=o-q.p;const float*R=q.R;float is=1/q.s;V lo{(R[0]*r.x+R[3]*r.y+R[6]*r.z)*is,(R[1]*r.x+R[4]*r.y+R[7]*r.z)*is,(R[2]*r.x+R[5]*r.y+R[8]*r.z)*is},ld{R[0]*d.x+R[3]*d.y+R[6]*d.z,R[1]*d.x+R[4]*d.y+R[7]*d.z,R[2]*d.x+R[5]*d.y+R[8]*d.z};
 float t0=0,t1=tmax*is;for(int k=0;k<3;k++){float D=(&ld.x)[k],O=(&lo.x)[k],id=1/(fabsf(D)<1e-9f?1e-9f:D),a=((&g.lo.x)[k]-O)*id,b=((&g.hi.x)[k]-O)*id;if(a>b)std::swap(a,b);t0=max(t0,a);t1=min(t1,b);}if(t0>=t1)return false;
 float eps=g.vx*.06f,t=t0,pv=1e9f;for(int i=0;i<70&&t<t1;i++){V p=lo+ld*t;float f=g.at(p);if(f<eps){if(i==0&&t0==0&&f<-.0f)return false;
   if(any)return true;if(f<0&&pv<1e8f){float a=pv/(pv-f);(void)a;t+=f;p=lo+ld*t;}h.t=t*q.s;h.loc=p;float e=g.vx*.9f;V n{g.at(p+V{e,0,0})-g.at(p-V{e,0,0}),g.at(p+V{0,e,0})-g.at(p-V{0,e,0}),g.at(p+V{0,0,e})-g.at(p-V{0,0,e})};n=nrm(n);
   h.n={R[0]*n.x+R[1]*n.y+R[2]*n.z,R[3]*n.x+R[4]*n.y+R[5]*n.z,R[6]*n.x+R[7]*n.y+R[8]*n.z};return true;}
  pv=f;t+=max(f*.92f,g.vx*.12f);}return false;}
static inline void curve(const Seg&s,float u,V&c,V&T){float u2=u*u,u3=u2*u;c=s.a*(2*u3-3*u2+1)+s.ta*(u3-2*u2+u)+s.b*(3*u2-2*u3)+s.tb*(u3-u2);T=(s.b-s.a)*(6*u-6*u2)+s.ta*(3*u2-4*u+1)+s.tb*(3*u2-2*u);}
static inline V segloc(const Seg&s,V p,V ch,float il2,V&T,V&N,V&B,float&u){u=dot(p-s.a,ch)*il2;V c;curve(s,u,c,T);float tl=len(T);T=T*(1/tl);u+=dot(p-c,T)/tl;curve(s,u,c,T);T=nrm(T);V q=p-c;N=nrm(cross(V{.13f,.07f,1},T));B=cross(T,N);
 float a=s.tw0+(s.tw1-s.tw0)*u,ca=cosf(a),sa=sinf(a);V n=N*ca+B*sa;B=B*ca-N*sa;N=n;return{s.s0+u*tl+dot(q,T),dot(q,N),dot(q,B)};}
static bool hitSeg(const Seg&s,V o,V d,float tmax,Hit&h,bool any){const Grid&g=*GR[s.g];V ch=s.b-s.a;float l2=dot(ch,ch),il2=1/l2;V m=o-s.a;const float r=hypotf(max(-g.lo.y,g.hi.y),max(-g.lo.z,g.hi.z))*.93f+.03f*sqrtf(l2); // capsule about the chord
 float dc=dot(d,ch)*il2,mc=dot(m,ch)*il2;V dp=d-ch*dc,mp=m-ch*mc;float A=dot(dp,dp),Bq=dot(dp,mp),C=dot(mp,mp)-r*r,t0=0,t1=tmax;if(A>1e-9f){float di=Bq*Bq-A*C;if(di<=0)return false;di=sqrtf(di);t0=max(t0,(-Bq-di)/A);t1=min(t1,(-Bq+di)/A);}else if(C>0)return false;
 {V na=nrm(s.ta),nb=nrm(s.tb);const float tol=.004f;for(int e=0;e<2;e++){float D=e?dot(d,nb):-dot(d,na),M=e?dot(o-s.b,nb)-tol:-dot(m,na)-tol;if(fabsf(D)<1e-9f){if(M>0)return false;continue;}float q=-M/D;if(D>0)t1=min(t1,q);else t0=max(t0,q);}} // both neighbours end at one shared plane, where place, direction and twist are the same
 if(t0>=t1)return false;
 V T,N,B;const float sid=(s.id&1023)*.0061f;float u,t=t0;for(int i=0;i<60&&t<t1;i++){V p=o+d*t,q=segloc(s,p,ch,il2,T,N,B,u);float gd=g.at(q);if(g.per&&g.hi.y>1.9f){float dy=max(0.f,fabsf(q.y)-1.22f),dz=max(0.f,fabsf(q.z)-.72f);gd=.92f*gd+.08f*(sqrtf(dy*dy+dz*dz)-.66f);}float f=gd+.05f*(1.3f*sinf(q.x*.83f+sid*5.f)+sinf(q.x*1.9f+sid)+.8f*sinf(q.x*4.3f+q.y*2.6f+sid*2.f)*cosf(q.z*2.1f+sid*3.f)+.5f*sinf(q.x*9.7f-q.y*5.f+q.z*4.f));float ou=max(0.f,max(g.lo.y-q.y,q.y-g.hi.y))+max(0.f,max(g.lo.z-q.z,q.z-g.hi.z));f+=g.per&&g.hi.y>1.9f?.92f*ou*.7f:ou*.7f;if(f<g.vx*.08f){if(i==0&&t0==0)return false;if(any)return true;if(f<0){t+=f;p=o+d*t;q=segloc(s,p,ch,il2,T,N,B,u);}h.t=t;h.loc=q;float e=g.vx*.9f;
   auto G2=[&](V q){float gd=g.at(q);if(g.per&&g.hi.y>1.9f){float dy=max(0.f,fabsf(q.y)-1.22f),dz=max(0.f,fabsf(q.z)-.72f);gd=.92f*gd+.08f*(sqrtf(dy*dy+dz*dz)-.66f);}return gd;};V n{G2(q+V{e,0,0})-G2(q-V{e,0,0}),G2(q+V{0,e,0})-G2(q-V{0,e,0}),G2(q+V{0,0,e})-G2(q-V{0,0,e})};h.n=nrm(T*n.x+N*n.y+B*n.z);return true;}t+=max(f*.88f,g.vx*.14f);}return false;}
static bool trace(const Scene&S,const Par&P,V o,V d,float tmax,Hit&h,uint32_t rs,bool any){if(S.N.empty())return false;V id{1/(fabsf(d.x)<1e-9f?1e-9f:d.x),1/(fabsf(d.y)<1e-9f?1e-9f:d.y),1/(fabsf(d.z)<1e-9f?1e-9f:d.z)};
 __m128 O=_mm_setr_ps(o.x,o.y,o.z,0),Dv=_mm_setr_ps(id.x,id.y,id.z,1);auto box=[&](const Node&n,float tm){__m128 a=_mm_mul_ps(_mm_sub_ps(_mm_loadu_ps(n.lo),O),Dv),b=_mm_mul_ps(_mm_sub_ps(_mm_loadu_ps(n.hi),O),Dv),mn=_mm_min_ps(a,b),mx=_mm_max_ps(a,b);
  alignas(16)float l[4],u[4];_mm_store_ps(l,mn);_mm_store_ps(u,mx);float t0=max(0.f,max(l[0],max(l[1],l[2]))),t1=min(tm,min(u[0],min(u[1],u[2])));return t0<=t1?t0:1e30f;};
 h.t=tmax;h.prim=-1;int st[64],sp=0;float sd[64];st[0]=0;sd[0]=box(S.N[0],tmax);sp=sd[0]<1e29f;while(sp){--sp;if(sd[sp]>h.t)continue;const Node&n=S.N[st[sp]];
  if(n.n){for(int q=n.a;q<n.a+n.n;q++){int i=S.ord[q];Hit k;bool ok;if(i<S.nI){const Inst&I=S.I[i];if(I.a<.999f&&(hu(I.id,(int)rs,5)&0xffff)*(1.f/65536)>=I.a)continue;ok=hitInst(I,o,d,h.t,k,any);}else{const Seg&s=S.S[i-S.nI];float a=P.layA[s.lay];if(a<.999f&&(hu(s.lay,(int)rs,9)&0xffff)*(1.f/65536)>=a)continue;ok=hitSeg(s,o,d,h.t,k,any);}
    if(ok){if(any)return true;if(k.t<h.t){h=k;h.prim=i;}}}continue;}
  float a=box(S.N[n.a],h.t),b=box(S.N[n.a+1],h.t);int x=n.a,y=n.a+1;if(a>b){std::swap(a,b);std::swap(x,y);}if(b<1e29f){st[sp]=y;sd[sp++]=b;}if(a<1e29f){st[sp]=x;sd[sp++]=a;}}
 return h.prim>=0;}
#include "skin.h"
#include "cloud.h"
#include "light.h"
