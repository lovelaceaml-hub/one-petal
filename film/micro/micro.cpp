// One Petal, part "micro": atom to petal skin. Plain C++ and OpenMP, no libraries.
// Every layer sits at its own height z above the hero atom and is filtered by its own blur, so it melts past the lens.
// Units: nanometres for the sap, membrane and cellulose; micrometres for the petal skin. The hero atom is the origin.
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#include <omp.h>
using std::min; using std::max;
static const float PI=3.14159265f;
static inline float cl(float x,float a=0,float b=1){return x<a?a:(x>b?b:x);}
static inline float sm(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static inline float mixf(float a,float b,float t){return a+(b-a)*t;}
static inline uint32_t hu(int x,int y,int z){uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*1274126177u;h=(h^(h>>13))*1103515245u;h^=h>>16;h*=0x85ebca6bu;return h^(h>>13);}
static inline float hs(int x,int y,int z){return (hu(x,y,z)&0xffffff)*(1.f/16777215.f);}
static inline float n2(float x,float y,int s){ // value noise, -1..1
 float X=floorf(x),Y=floorf(y),u=x-X,v=y-Y;int i=(int)X,j=(int)Y;u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);
 float a=hs(i,j,s),b=hs(i+1,j,s),c=hs(i,j+1,s),d=hs(i+1,j+1,s);return 2*((a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v)-1;}
static inline float n1(float x,int k,int s){float X=floorf(x),u=x-X;int i=(int)X;u=u*u*(3-2*u);return 2*mixf(hs(i,k,s),hs(i+1,k,s),u)-1;}
static inline float Phi(float x){return .5f+.5f*tanhf(1.18f*x);} // close to the normal cumulative curve
struct C3{float r,g,b;};
static inline C3 operator*(C3 a,float s){return{a.r*s,a.g*s,a.b*s};} static inline C3 operator+(C3 a,C3 b){return{a.r+b.r,a.g+b.g,a.b+b.b};}
static inline C3 mixc(C3 a,C3 b,float t){return a*(1-t)+b*t;}
static inline float toLin(float c){c/=255.f;return c<=.04045f?c/12.92f:powf((c+.055f)/1.055f,2.4f);}
static inline C3 S3(float r,float g,float b){return{toLin(r),toLin(g),toLin(b)};}
#pragma pack(push,4)
struct Par{int w,h,ss,nt;                       // picture size, supersampling, threads
 float t,W,D,roll;                              // seconds, frame width nm at the hero, camera height nm, turn left to do (rad)
 float df,ap;                                   // focus distance nm, aperture blur as a fraction of frame width
 float heroAmp,heroSig,sapFade,fogL;            // hero brightness, hero cloud width scale, other molecules, sap clarity nm
 float contrast,vein,normTo;                    // petal skin relief, vein strength, pull of the frame mean to the join colour
 float zoomRate,rollRate,noiseAmp;              // per frame change for motion blur; cloud texture
 float zMem,zSurf;int nRope;float zRope[8],aRope[8];
 float bgC[3],bgE[3],glow[3],petal[3],near[3];float expT,expK;          // linear colours
 float zTop;int seed;};
#pragma pack(pop)
// ------------------------------------------------------------------ soft light points
static inline void splat(float*b,int w,int h,float x,float y,float sg,float a){
 float r=3.2f*sg;int x0=max(0,(int)ceilf(x-r)),x1=min(w-1,(int)floorf(x+r)),y0=max(0,(int)ceilf(y-r)),y1=min(h-1,(int)floorf(y+r));if(x0>x1||y0>y1)return;
 float k=-.5f/(sg*sg);static thread_local std::vector<float>ex;ex.resize(x1-x0+1);const float cut=expf(-.5f*3.2f*3.2f);
 for(int i=x0;i<=x1;i++)ex[i-x0]=expf(k*(i-x)*(i-x));
 for(int j=y0;j<=y1;j++){float ey=a*expf(k*(j-y)*(j-y));float*o=b+(size_t)j*w+x0;const float*e=ex.data();int n=x1-x0+1;float c=a*cut;
  #pragma omp simd
  for(int i=0;i<n;i++)o[i]+=max(0.f,ey*e[i]-c);}}
static inline void rotm(float*m,float a,float b,float c){float ca=cosf(a),sa=sinf(a),cb=cosf(b),sb=sinf(b),cc=cosf(c),sc=sinf(c);
 m[0]=ca*cb;m[1]=ca*sb*sc-sa*cc;m[2]=ca*sb*cc+sa*sc;m[3]=sa*cb;m[4]=sa*sb*sc+ca*cc;m[5]=sa*sb*cc-ca*sc;m[6]=-sb;m[7]=cb*sc;m[8]=cb*cc;}
// hero[n*5]: x y z(nm) sigma(nm) amplitude;  at[n*5] same for one plain molecule about its own centre;  clu[n*5] a 10 point stand in
static void sap(const Par&p,const float*hero,int nh,const float*at,int na,const float*clu,int nc,std::vector<C3>&img){
 int w=p.w,h=p.h;size_t N=(size_t)w*h;std::vector<float>H(N,0.f);
 float cr=cosf(p.roll),sr=sinf(p.roll);float K=w*p.D/p.W; // pixels = K * nm / distance
 for(int i=0;i<nh;i++){const float*a=hero+i*5;if(a[4]<=0)continue;float d=p.D-a[2];if(d<=.02f*p.D)continue;float S=K/d,x=(a[0]*cr-a[1]*sr)*S+w*.5f-.5f,y=-(a[0]*sr+a[1]*cr)*S+h*.5f-.5f;
  float s0=a[3]*S,c=p.ap*w*fabsf(p.df/d-1),x0=.45f*max(0.f,3.4f*p.w/640.f-.14f*S),s=sqrtf(s0*s0+c*c+.3f+x0*x0);splat(H.data(),w,h,x,y,s,a[4]*s0*s0/(s*s));}
 std::vector<std::vector<float>>buf(p.nt);
 if(p.sapFade>0){const float sp=4.5f;float zb=-3.2f*p.fogL,R=(p.D-zb)*.56f+4;int J=(int)(R/sp)+1,k0=(int)floorf(zb/sp),k1=(int)ceilf(p.zTop/sp);
  #pragma omp parallel num_threads(p.nt)
  {auto&B=buf[omp_get_thread_num()];B.assign(N*2,0.f);
   #pragma omp for schedule(dynamic,1)
   for(int k=k0;k<=k1;k++)for(int j=-J;j<=J;j++)for(int i=-J;i<=J;i++){
    float x=(i+.5f+.8f*(hs(i,j,k*7+1)-.5f))*sp,y=(j+.5f+.8f*(hs(i,j,k*7+2)-.5f))*sp,z=(k+.5f+.8f*(hs(i,j,k*7+3)-.5f))*sp;
    float q=hs(i,j,k*7+4)*6.283f,q2=hs(i,j,k*7+5)*6.283f;x+=.55f*sinf(p.t*1.1f+q);y+=.55f*sinf(p.t*.9f+q2);z+=.4f*sinf(p.t*.8f+q+q2);
    if(z>p.zTop)continue;float rho=sqrtf(x*x+y*y);if(z>-2.2f&&rho<2.3f)continue;if(z>-6&&z<=-2.2f&&rho<1.4f)continue;
    float d=p.D-z;if(d<.05f*p.D)continue;float S=K/d,X=(x*cr-y*sr)*S+w*.5f-.5f,Y=-(x*sr+y*cr)*S+h*.5f-.5f,c=p.ap*w*fabsf(p.df/d-1),m=1.1f*S+3*c+2;
    if(X<-m||Y<-m||X>w+m||Y>h+m)continue;float A=p.sapFade*sm(.05f,.45f,d/p.D)*expf(-max(0.f,d-p.D)/p.fogL);if(A<.004f)continue;
    float M[9];rotm(M,q+p.t*.25f,(q2-3.14f)*.5f,q*1.7f+p.t*.2f);bool pink=hs(i,j,k*7+6)<.55f;float*b=B.data()+(pink?N:0);
    if(c>1.1f*S){float s0=.42f*S,s=sqrtf(s0*s0+c*c);splat(b,w,h,X,Y,s,A*.9f*s0*s0/(s*s));continue;}
    const float*L=at;int n=na;if(.14f*S<1.9f*w/640.f||c>.16f*S){L=clu;n=nc;}
    for(int a=0;a<n;a++){const float*v=L+a*5;float ax=M[0]*v[0]+M[1]*v[1]+M[2]*v[2],ay=M[3]*v[0]+M[4]*v[1]+M[5]*v[2],az=M[6]*v[0]+M[7]*v[1]+M[8]*v[2];
     float S2=K/max(d-az,.03f*d),xx=((x+ax)*cr-(y+ay)*sr)*S2+w*.5f-.5f,yy=-((x+ax)*sr+(y+ay)*cr)*S2+h*.5f-.5f;
     float s0=v[3]*S2,x0=n==nc?0.f:.55f*max(0.f,3.8f*w/640.f-.14f*S),s=sqrtf(s0*s0+c*c+.3f+x0*x0);splat(b,w,h,xx,yy,s,A*v[4]*s0*s0/(s*s));}}
  }}
 C3 gl{p.glow[0],p.glow[1],p.glow[2]},bc{p.bgC[0],p.bgC[1],p.bgC[2]},be{p.bgE[0],p.bgE[1],p.bgE[2]};
 C3 thin=S3(214,96,112),hot=S3(255,226,206),pk=S3(255,150,176);
 #pragma omp parallel for num_threads(p.nt)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){size_t o=(size_t)y*w+x;float u=(x+.5f)/w-.5f,v=(y+.5f-h*.5f)/w;
  float r=sqrtf(u*u+v*v*1.5f);C3 c=mixc(bc,be,sm(0.f,.62f,r));float hz=n2(u*3.1f+p.t*.10f,v*3.1f+5,31)+.5f*n2(u*6.7f-p.t*.08f,v*6.7f,32);c=c*(1+.10f*hz);
  float w1=0,w2=0;for(auto&B:buf)if(!B.empty()){w1+=B[o];w2+=B[o+N];}
  auto lay=[&](float I,C3 lo,C3 hi){float a=1-expf(-1.5f*I);c=c*(1-.72f*a)+mixc(lo,hi,a)*a;};
  lay(w2*.8f,S3(196,74,110),pk);lay(w1*.8f,thin,gl);
  float I=H[o];if(I>0){float X=u*p.W,Y=v*p.W; // soft smoke inside the cloud, fixed to the molecule
   float g=n2(X*9+p.t*.35f,Y*9-p.t*.2f,41)+.55f*n2(X*21-p.t*.3f,Y*21+p.t*.4f,42)+.3f*n2(X*47,Y*47+p.t*.5f,43);I*=1+p.noiseAmp*g;I*=p.heroAmp;
   float a=1-expf(-1.55f*I);C3 col=mixc(thin,gl,sm(.05f,.72f,a));col=mixc(col,hot,.75f*sm(.70f,1.f,a))*(.90f+.22f*sm(.5f,1.f,a));c=c*(1-.92f*a)+col*a;}
  img[o]=c;}}
// ------------------------------------------------------------------ cellulose: bundles of 3 nm strands
struct Lay{float a;C3 c;};
static inline float ropes(float x,float y,float ang,int id,float sg,float Lx,float Ly,float&light){ // returns cover, light 0..1.4
 float ca=cosf(ang),sa=sinf(ang),u=x*ca+y*sa,v=-x*sa+y*ca,lv=-Lx*sa+Ly*ca;const float B=27.f,P=3.35f;
 v+=9*n1(u*(1/210.f),0,id*17+1)+3*n1(u*(1/70.f),1,id*17+2);int j0=(int)floorf(v/B);float cov=0,lt=0;
 float fb=1/(1+(sg*sg)/(36.f)),fs=expf(-2*PI*PI*sg*sg/(P*P)*.8f);
 float mean=.58f;
 for(int j=j0-1;j<=j0+1;j++){float hb=B*(.21f+.17f*hs(j,3,id*17+3)),cb=(j+.5f+.30f*(hs(j,4,id*17+3)-.5f))*B+4.5f*n1(u*(1/95.f)+j*9.1f,j,id*17+4)+1.4f*n1(u*(1/31.f)+j*5.3f,j,id*17+5);
  float r=v-cb;if(fabsf(r)>hb+3*sg+1)continue;float s=max(sg,.12f);float c=Phi((r+hb)/s)-Phi((r-hb)/s);
  float nb=cl(r/hb,-1,1)*fb;float ph=r/P+u*(1/140.f)*(hs(j,5,id*17+3)>.5f?1:-1)+.22f*n1(u*(1/17.f)+j*3.f,j,id*17+6);float f=ph-floorf(ph)-.5f;int k=(int)floorf(ph);
  float nr=2*f;float round=sqrtf(max(0.f,1-nr*nr*.92f));float tw=sinf(2*PI*(u*(1/4.8f)+nr*.45f+hs(k,j,id)*7))*(1-nr*nr);tw*=expf(-2*PI*PI*sg*sg/(4.8f*4.8f));
  float ny=cl(.55f*nb+.95f*nr*fs,-1.3f,1.3f),nz=sqrtf(max(.08f,1-min(.92f,ny*ny*.62f)));float li=.60f*nz+.62f*lv*ny;
  li=.22f+max(0.f,li)*1.18f;li*=mixf(.86f,.50f+.55f*round,fs);li*=1+.10f*tw*fs;li*=.90f+.20f*hs(k,j,id*17+8)*fs+.10f*(1-fs);
  li*=mixf(1,.72f+.28f*sqrtf(max(0.f,1-nb*nb*.9f)),fb);
  lt=lt*(1-c)+li*c;cov=cov+c*(1-cov);}
 float g=sm(.35f,.9f,sg/B);cov=mixf(cov,mean,g);light=cov>1e-3f?mixf(lt/max(cov,1e-3f),.70f,g):.7f;return cov;}
static inline float membrane(float x,float y,float sg,float t,float&light){ // packed round lipid heads on a slowly rolling sheet
 const float P=1.05f;x+=.35f*n2(x*.16f,y*.16f,71);y+=.35f*n2(x*.16f+9,y*.16f,72);
 float b=y/(P*.866f);int j0=(int)floorf(b);float best=9,bx=0,by=0;int bi=0,bj=0;
 for(int j=j0;j<=j0+1;j++){float o=(j&1)*.5f;int i0=(int)floorf(x/P-o+.5f);for(int i=i0-1;i<=i0+1;i++){float dx=x-(i+o+.22f*(hs(i,j,73)-.5f))*P,dy=y-(j+.22f*(hs(i,j,74)-.5f))*P*.866f,d=dx*dx+dy*dy;if(d<best){best=d;bx=dx;by=dy;bi=i;bj=j;}}}
 float r=.56f*P,q=sqrtf(best)/r,f=expf(-2*PI*PI*sg*sg/(P*P)*.7f);float nz=sqrtf(max(.12f,1-min(.9f,q*q)));
 float e=.5f,g0=n2(x*.09f+t*.2f,y*.09f,75),gx=(n2((x+e)*.09f+t*.2f,y*.09f,75)-g0)/e,gy=(n2(x*.09f+t*.2f,(y+e)*.09f,75)-g0)/e;
 float wave=(-.55f*gx+.6f*gy)*5.0f;float li=.62f*nz+(-.42f*bx+.46f*by)/r*.75f;light=mixf(.80f,.24f+.92f*max(0.f,li)+.10f*(hs(bi,bj,76)-.5f),f)*(1-.35f*wave);
 return mixf(.50f,.30f+.42f*(1-q*q*.7f),f);}
// ------------------------------------------------------------------ petal skin, micrometres
struct Sk{float h,e,c,rm,tone;};
static const float LU=47.f,LV=17.4f;
static inline void cellpt(int i,int j,float&a,float&b){a=i+.5f*(j&1)+.5f+.52f*(hs(i,j,101)-.5f);b=j+.5f+.34f*(hs(i,j,102)-.5f);}
static Sk skin(float u,float v,float sg,float st){ // st: how much of the fine wax grain is still seen
 float U=u+4.5f*n2(u*(1/70.f),v*(1/40.f),111)+.9f*n2(u*(1/9.f),v*(1/8.f),112),V=v+3.0f*n2(u*(1/85.f),v*(1/45.f),113)+.75f*n2(u*(1/10.f),v*(1/7.f),114);
 float a=U/LU+.5f+.5f,b=V/LV+.5f+1.f;int j0=(int)floorf(b);float px[15],py[15];int id[15],n=0,m=0;float best=1e9;
 for(int j=j0-1;j<=j0+1;j++){int i0=(int)floorf(a-.5f*(j&1));for(int i=i0-2;i<=i0+2;i++){cellpt(i,j,px[n],py[n]);id[n]=(int)(hu(i,j,103)&0xffff);float dx=(a-px[n])*1.0f,dy=b-py[n],d=dx*dx+dy*dy;if(d<best){best=d;m=n;}n++;}}
 const float K=1.9f,ec=expf(-12/K);float acc=ec;for(int q=0;q<n;q++)if(q!=m){float nx=px[q]-px[m],ny=py[q]-py[m];float f=(px[q]+px[m])*.5f*nx+(py[q]+py[m])*.5f*ny-a*nx-b*ny;float g=sqrtf(nx*nx/(LU*LU)+ny*ny/(LV*LV));float e=f/g;if(e<12)acc+=expf(-e/K)-ec;}
 float e=max(0.f,-K*logf(acc));float se=sqrtf(e*e+sg*sg)*1.f;(void)se;
 float er=e*e/(e+.45f+1.0f*sg);float x=cl(er/9.f);float dome=2.2f*(1-powf(1-x,1.8f));
 float h1=hs(id[m],1,5),h2=hs(id[m],2,5),h3=hs(id[m],3,5);float rot=(h1-.5f)*.20f;float cu=(U/LU+1.f-px[m])*LU,cv=(V/LV+1.5f-py[m])*LV;
 float vv=cv-cu*rot-cu*cu*(h2-.5f)*.006f,uu=cu;float pr=.92f+.20f*h2;
 float ph=vv/pr+1.25f*n2(uu*(1/12.f)+h1*50,vv*(1/6.f),121)+(.22f+.50f*h3*h3)*n2(uu*(1/3.3f),vv*(1/2.5f)+h2*50,122)+.10f*n2(uu*(1/1.1f),vv*(1/1.1f),123);
 float f=expf(-2*PI*PI*sg*sg/(pr*pr)*1.15f);float co=.5f+.5f*cosf(2*PI*ph);co=co*sqrtf(co);float rm=sm(.2f,1.9f,e)*(.82f+.18f*n2(uu*.2f,vv*.4f,124));
 float amp=.34f;float h=dome+amp*rm*(.42f+(co-.42f)*f);
 if(st>.01f){float w1=n2(u*.9f+3,v*1.5f,133),w2=n2(u*2.3f,v*2.6f,134);h+=st*(.0150f*sinf(2*PI*(v*3.1f+1.1f*w1+.25f*w2))+.012f*w2+.0035f*sinf(2*PI*(v*10.7f+3.f*w1+.8f*w2+.4f*n2(u*5.f,v*6.f,135))));}
 return{h,e,(co-.42f)*f*rm,rm,h1-.5f};}
static float veins(float u,float v){ // faint threads along the petal, a few of them joining
 float r=0;const float P=330;float vv=v+70*n1(u*(1/900.f),0,141)+16*n1(u*(1/260.f),1,142);
 for(int s=0;s<2;s++){float a=s?vv+u*.20f+120:vv;float q=s?P*1.9f:P;int j0=(int)floorf(a/q);for(int j=j0-1;j<=j0+1;j++){float c=(j+.5f+.45f*(hs(j,s,143)-.5f))*q+22*n1(u*(1/420.f)+j*7,j,144+s);float d=a-c,wd=(s?11.f:15.f)*(1+.5f*hs(j,s,146));
   float st=(.55f+.45f*hs(j,s,147))*(s?.6f*sm(-.25f,.35f,n1(u*(1/700.f)+j*3,j,148)):1.f);r=max(r,st*expf(-.5f*d*d/(wd*wd)));}}
 return r;}
// ------------------------------------------------------------------ the frame
extern "C" void micro_cells(const float*uv,int n,int*id,float*e){for(int i=0;i<n;i++){Sk s=skin(uv[2*i],uv[2*i+1],.3f,0);id[i]=(int)((s.tone+.5f)*16777215.f);e[i]=s.e;}} // for the size check only
extern "C" int micro_par_size(){return (int)sizeof(Par);}
extern "C" void micro_render(const Par*pp,const float*hero,int nh,const float*at,int na,const float*clu,int nc,uint8_t*out,double*meanOut){
 const Par&p=*pp;int w=p.w,h=p.h,ss=p.ss,w2=w*ss,h2=h*ss;size_t N=(size_t)w*h;std::vector<C3>base(N),img(N),im2(N);std::vector<float>rate(N,1.f);
 float dS=p.D-p.zSurf,relS=dS/p.D;bool skinOn=dS>0;float aS=skinOn?sm(0.f,.62f,relS):0;bool below=aS<.995f;
 bool anyBelow=below;float topRope=0;for(int i=0;i<p.nRope;i++)if(p.zRope[i]<p.D)topRope=p.zRope[i];
 if(anyBelow&&p.zRope[2]*1.9f>p.D)sap(p,hero,nh,at,na,clu,nc,base);else std::fill(base.begin(),base.end(),S3(196,120,142));(void)topRope;
 float cr=cosf(p.roll),sr=sinf(p.roll);const float Lx=-.55f,Ly=.60f,Lz=.72f;
 auto blurNm=[&](float d){float px=p.W*d/p.D/w2;float c=p.ap*(p.W*d/p.D)*fabsf(p.df/d-1);return sqrtf(c*c+.20f*px*px);}; // blur size measured on that layer
 // petal skin as a height map on the fine grid, then lit
 std::vector<C3>sk;if(skinOn){int GW=w2+2,GH=h2+2;std::vector<Sk>G((size_t)GW*GH);std::vector<float>vn((size_t)GW*GH,0.f);float fw=p.W*dS/p.D*1e-3f,px=fw/w2,sg=blurNm(dS)*1e-3f; // um
  float sx=1.6f,sy=.8f,grain=expf(-fw*fw/7.f)*expf(-sg*sg/.004f); // the hero cell sits under the lens
  #pragma omp parallel for schedule(dynamic,4) num_threads(p.nt)
  for(int y=0;y<GH;y++)for(int x=0;x<GW;x++){float X=(x-.5f-w2*.5f)*px,Y=-(y-.5f-h2*.5f)*px;const float A=(35-90)*PI/180;float r=p.roll;float ca=cosf(A+r),sa=sinf(A+r);float u=X*ca+Y*sa+sx,v=-X*sa+Y*ca+sy;
   size_t o=(size_t)y*GW+x;G[o]=skin(u,v,sg,grain);if(p.vein>0)vn[o]=veins(u,v)*p.vein;}
  sk.resize((size_t)w2*h2);double mr=0,mg=0,mb=0;float ip=.5f/px;C3 pt{p.petal[0],p.petal[1],p.petal[2]},pc{p.near[0],p.near[1],p.near[2]};(void)pc;float k=p.contrast;
  #pragma omp parallel for reduction(+:mr,mg,mb) num_threads(p.nt)
  for(int y=0;y<h2;y++)for(int x=0;x<w2;x++){size_t o=(size_t)(y+1)*GW+x+1;const Sk&s=G[o];float gx=(G[o+1].h-G[o-1].h)*ip,gy=(G[o-GW].h-G[o+GW].h)*ip;gx*=k;gy*=k;
   float il=1/sqrtf(1+gx*gx+gy*gy);float nd=(-gx*Lx-gy*Ly+Lz)*il;float li=.40f+.60f*max(0.f,nd/Lz*.86f+.14f);li=li>1?1+(li-1)*.55f:li;
   li*=1-k*.30f*expf(-s.e*s.e/(1.1f+.4f*sg*sg));li*=1+k*.62f*min(0.f,s.c);float hz=(-gx*(-.33f)-gy*.36f+.87f)*il;float sp=powf(max(0.f,hz),22.f)*.16f;
   li*=1+.05f*k*s.tone;float V=vn[o];
   C3 c{pc.r*powf(li,.62f),pc.g*powf(li,1.40f),pc.b*powf(li,1.08f)};float pk=k*.15f*(1-.9f*sm(0,3.0f,s.e));c.g*=1-pk*.55f;c.b*=1-pk*.28f;
   c.r*=1-.02f*V;c.g*=1-.130f*V;c.b*=1-.085f*V;c.r+=sp*k*.5f;c.g+=sp*k*.55f;c.b+=sp*k*.55f;
   sk[(size_t)y*w2+x]=c;mr+=c.r;mg+=c.g;mb+=c.b;}
  double nn=(double)w2*h2;float q=p.normTo;float a=mixf(1,(float)(pt.r*nn/mr),q),b=mixf(1,(float)(pt.g*nn/mg),q),c=mixf(1,(float)(pt.b*nn/mb),q);
  if(q>0)for(auto&s:sk){s.r*=a;s.g*=b;s.b*=c;}}
 C3 hi=S3(255,226,222),lo=S3(142,52,86),fog=S3(204,124,148),mhi=S3(255,216,214),mlo=S3(178,82,112);
 #pragma omp parallel for schedule(dynamic,4) num_threads(p.nt)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){C3 acc{0,0,0};float ra=0;
  for(int sy=0;sy<ss;sy++)for(int sx=0;sx<ss;sx++){float X=((x*ss+sx+.5f)/w2-.5f)*p.W,Y=-((y*ss+sy+.5f)-h2*.5f)/w2*p.W;float T=1;C3 C{0,0,0};float R=0;
   if(aS>0){C=C+sk[(size_t)(y*ss+sy)*w2+x*ss+sx]*aS;T=1-aS;R+=aS*min(2.f,1/relS);}
   if(T>.004f){float Xr=X*cr+Y*sr,Yr=-X*sr+Y*cr,lx=Lx*cr+Ly*sr,ly=-Lx*sr+Ly*cr; // screen to world
    float zPrev=p.D;for(int i=p.nRope-1;i>=0&&T>.01f;i--){float z=p.zRope[i],d=p.D-z;if(d<=0)continue;float f=d/p.D,al=sm(0.f,.30f,f);float sg=blurNm(d);
      float dep=expf(-max(0.f,(f-.35f))*1.9f);
      float li,cv=ropes(Xr*f,Yr*f,p.aRope[i],i*2+3,sg,lx,ly,li),occ=1; // the layer above leaves a soft shadow
      if(i+1<p.nRope&&p.zRope[i+1]<p.D){float z1=p.zRope[i+1],off=min(26.f,.18f*(z1-z)),l2,up=ropes(Xr*f-lx*off,Yr*f-ly*off,p.aRope[i+1],i*2+5,sg+.30f*off,lx,ly,l2);occ=1-.60f*up*sm(0.f,.25f,(p.D-z1)/p.D);}
      C3 c=mixc(lo,hi,cl(li*occ,0,1.05f));c=mixc(fog*.72f,c,dep);float a=cv*al;C=C+c*(T*a);R+=T*a*min(2.f,1/f);T*=1-a;if(T<.01f)break;
      float ge=.10f*al;C=C+fog*(.62f*T*ge);R+=T*ge;T*=1-ge;(void)zPrev;}
    if(T>.01f){float d=p.D-p.zMem;if(d>0){float f=d/p.D,li,a=membrane(Xr*f,Yr*f,blurNm(d),p.t,li)*sm(0.f,.42f,f);C=C+mixc(mlo,mhi,cl(li,0,1.05f))*(T*a);R+=T*a*min(2.f,1/f);T*=1-a;}}
    C=C+base[(size_t)y*w+x]*T;R+=T;}
   acc=acc+C;ra+=R;}
  float k=1.f/(ss*ss);img[(size_t)y*w+x]=acc*k;rate[(size_t)y*w+x]=min(ra*k,3.5f);}
 // steady exposure while the layers pass, so nothing flickers
 if(p.expK>0){double L=0;for(size_t i=0;i<N;i++)L+=.2126*img[i].r+.7152*img[i].g+.0722*img[i].b;float g=powf((float)(p.expT*N/L),p.expK);for(auto&c:img)c=c*g;}
 // half a frame of open shutter: a smooth smear along the zoom and the turn
 #pragma omp parallel for schedule(dynamic,4) num_threads(p.nt)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){size_t o=(size_t)y*w+x;float X=x+.5f-w*.5f,Y=y+.5f-h*.5f;float z=p.zoomRate*rate[o],q=p.rollRate;float L=.5f*sqrtf(X*X+Y*Y)*sqrtf(z*z+q*q);int n=2*(int)cl(L*.7f,0,14);if(n<1){im2[o]=img[o];continue;}
  C3 s{0,0,0};int cnt=0;for(int i=0;i<=n;i++){float f=(i/(float)n-.5f)*.42f,e=1+z*f,a=q*f;float xx=(X-Y*a)*e+w*.5f-.5f,yy=(Y+X*a)*e+h*.5f-.5f;if(xx<0||yy<0||xx>w-1.001f||yy>h-1.001f){if(f!=0)continue;xx=cl(xx,0,w-1.001f);yy=cl(yy,0,h-1.001f);}int xi=(int)xx,yi=(int)yy;float u=xx-xi,v=yy-yi;const C3*c=&img[(size_t)yi*w+xi];
   s=s+mixc(mixc(c[0],c[1],u),mixc(c[w],c[w+1],u),v);cnt++;}im2[o]=s*(1.f/max(1,cnt));}
 double m[3]={0,0,0};
 #pragma omp parallel for reduction(+:m[:3]) num_threads(p.nt)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){size_t o=(size_t)y*w+x;const float*c=&im2[o].r;float dt=hs(x,y,p.seed)+hs(x,y,p.seed+7777)-1;for(int q=0;q<3;q++){float v=max(0.f,c[q]);v=v<.80f?v:.80f+.20f*(1-expf(-(v-.80f)/.20f));
   v=v<=.0031308f?12.92f*v:1.055f*powf(v,1/2.4f)-.055f;v=cl(v*255+.5f+.5f*dt,0,255);out[o*3+q]=(uint8_t)v;m[q]+=out[o*3+q];}}
 for(int q=0;q<3;q++)meanOut[q]=m[q]/N;}
