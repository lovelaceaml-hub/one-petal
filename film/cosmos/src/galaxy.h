// The Milky Way and other galaxies.
#pragma once
#include "core.h"
#include "space.h"
#include "webrun.h"
static const double KPC=3.0857e19;
struct HalfPyr{Map<uint16_t>m;int n=0,top=0;vector<size_t>off;void open(const string&f,int N,int lo,size_t start=0){m.open(f);top=N;size_t o=start;for(int a=N;a>=lo;a/=2){off.push_back(o);o+=(size_t)a*a*3;n++;}if(m.n<o){fprintf(stderr,"%s is cut off: make it again\n",f.c_str());exit(2);}}
 inline __m128 tap(int l,float u,float v)const{int a=top>>l;float x=u*a-.5f,y=v*a-.5f;if(x<0||y<0||x>=a-1.01f||y>=a-1.01f)return _mm_setzero_ps();int X=x,Y=y;__m128 f=_mm_set1_ps(x-X),g=_mm_set1_ps(y-Y);const uint16_t*p=m.p+off[l]+((size_t)Y*a+X)*3,*q=p+a*3;auto h=[](const uint16_t*p){uint64_t v;memcpy(&v,p,6);v&=0xffffffffffffull;return _mm_cvtph_ps(_mm_cvtsi64_si128(v));};__m128 t=h(p),b=h(q);t=_mm_add_ps(t,_mm_mul_ps(f,_mm_sub_ps(h(p+3),t)));b=_mm_add_ps(b,_mm_mul_ps(f,_mm_sub_ps(h(q+3),b)));return _mm_add_ps(t,_mm_mul_ps(g,_mm_sub_ps(b,t)));}
 // the same, but smooth: for a coarse level stretched over many pixels, where straight-line steps between its cells would show as edges
 inline F3 soft(float u,float v,int l)const{float h=.5f/(top>>l);__m128 t=_mm_setzero_ps();for(int j=-1;j<2;j++)for(int i=-1;i<2;i++)t=_mm_add_ps(t,_mm_mul_ps(tap(l,u+i*h,v+j*h),_mm_set1_ps((i?.25f:.5f)*(j?.25f:.5f))));alignas(16) float r[4];_mm_store_ps(r,t);return{r[0],r[1],r[2]};}
 inline F3 get(float u,float v,float lod)const{lod=cl(lod,0,n-1.001f);int l=lod;__m128 t=_mm_add_ps(_mm_mul_ps(tap(l,u,v),_mm_set1_ps(1-(lod-l))),_mm_mul_ps(tap(l+1,u,v),_mm_set1_ps(lod-l)));alignas(16) float r[4];_mm_store_ps(r,t);return{r[0],r[1],r[2]};}};
static HalfPyr SPR; static Map<float>MWS; static vector<std::pair<string,float>>SPK; static size_t SPS=0;
// one galaxy picture: centre x y in output pixels, half width s, turned by a, squeezed by q
static void sprite(Img&I,int id,float x,float y,float s,float a,float q,F3 c){float R=s*1.08f;if(x<-R||y<-R||x>W+R||y>H+R||s<.3f)return;HalfPyr P=SPR;for(auto&o:P.off)o+=SPS*id;float lod=log2f(256/max(s,1.f));float ca=cosf(a),sa=sinf(a),ir=.5f/R,iq=1/max(q,.08f);int X0=max(0,(int)floorf(x-R)),X1=min(W-1,(int)ceilf(x+R)),Y0=max(0,(int)floorf(y-R)),Y1=min(H-1,(int)ceilf(y+R));int ss=s<6?3:s<40?2:1;float k=1.f/(ss*ss);
 for(int Y=Y0;Y<=Y1;Y++){Lock l(Y,Y);float*o=I.at(X0,Y);for(int X=X0;X<=X1;X++,o+=3){F3 t{0,0,0};for(int i=0;i<ss*ss;i++){float dx=X+(i%ss+.5f)/ss-x,dy=Y+(i/ss+.5f)/ss-y;float u=(dx*ca+dy*sa)*ir+.5f,v=(-dx*sa+dy*ca)*ir*iq+.5f;if(u<0||v<0||u>1||v>1)continue;t=t+P.get(u,v,lod);}o[0]+=t.x*k*c.x;o[1]+=t.y*k*c.y;o[2]+=t.z*k*c.z;}}}
static V3 gpos(double x,double y,double z){return SK.gc*((x+8.18)*KPC)+SK.l90*(y*KPC)+SK.ngp*(z*KPC);}
// stars between us and the plane while we rise through the disc: cells of many sizes, each star keeps its place
static void volume(float g,V3 cen){if(g<=0)return;V3 gc=SK.gc*(8.18*KPC);cen.z=0;double z0=exp(-LNR*SHUT*.5),z1=exp(LNR*SHUT*.5);float sg=.60f*max(1.f,PX);double h=C.h;int m0=(int)floor(log2(h/PSC/100)),m1=(int)floor(log2(h/PSC/1.6));
 for(int m=m0;m<=m1;m++){double s=pow(2,m)*PSC;float r=log2(h/s);float w=sm(r,.7f,2.7f)*(1-sm(r,4.6f,6.6f));if(w<=0)continue;double zt=min(h*.98,900*PSC),zb=max(-h*2.6,-900*PSC);int za=(int)floor(zb/s),ze=(int)floor(zt/s);
  par(ze-za+1,[&](int j,int){int k=za+j;double zc=(k+.5)*s,d=h-zc;if(d<=0)return;double hx=d*W*.5/C.f+s,hy=d*H*.5/C.f+s;int nx=(int)ceil(hx/s),ny=(int)ceil(hy/s);int ox=(int)floor(cen.x/s),oy=(int)floor(cen.y/s);for(int b=oy-ny;b<=oy+ny+1;b++)for(int a=ox-nx;a<=ox+nx+1;a++){Rng R(((uint64_t)hh(a,b,k,m*977+5)<<20)^hh(b,k,a,m));int n=R.f()<.5f?1:R.f()<.6f?2:3;for(int i=0;i<n;i++){V3 p{(a+R.f())*s,(b+R.f())*s,(k+R.f())*s};float u=R.f(),v=R.f(),t=R.f();double dz=h-p.z;if(dz<h*.03)continue;float pc=fabs(p.z)/PSC;if(t>expf(-pc/300.f))continue;V3 pg=p-gc;p=p-cen;double d2=p.x*p.x+p.y*p.y+dz*dz;float e=g*w*PX*PX*5.2f*(float)(s*s/d2)*9.f*powf(u+.00035f,-1.02f);if(e<.012f*PX*PX)continue;float dk=.34f+1.28f*fbm(p.x/PSC*.035f,p.y/PSC*.035f,p.z/PSC*.018f,4);e*=dk*sqrtf(dk)*.8f+.02f;if(e<.03f*PX*PX)continue;e=min(e,110.f*PX*PX);F3 c=v<.42f?F3{.70f,.84f,1.25f}:v<.75f?F3{1.f,.98f,.94f}:v<.92f?F3{1.2f,.94f,.62f}:F3{1.45f,.76f,.42f};trail(S,p,z0,z1,sg*(1+.12f*cl(log2f(max(1.f,e/(6*PX*PX))),0,2)),c*e);}}});}}
static Map<float>GL;
// The lens pass takes the emissive Cycles render and two 3D populations
// exported by Blender. No sky photographs or galaxy image files are read.
static string stellar_dir(){
 const char*path=getenv("ONE_PETAL_GALAXIES");
 if(!path||!*path){fprintf(stderr,"Missing the original Blender galaxy pass\n");exit(2);}
 return path;
}
static Map<float>LocalStars;
static void star_fields(V3 cen,float lw,double z0,double z1){
 const float unit=PX*PX;
 if(lw<20.85f){
  if(!LocalStars.p)LocalStars.open(stellar_dir()+"/local.f32");
  const float w=C.W/KPC;
  float ramp=sm(lw,16.85f,19.1f)*(1-sm(lw,20.27f,20.94f));
  // The populations have different depths. Integrate rays as a narrow line
  // over the shutter interval instead of hitting tiny particles at random.
  par(32,[&](int j,int){
   for(ll i=j;i<LocalStars.n/8;i+=32){
    const float*p=LocalStars.p+8*i;
    float ratio=w/p[7], d=log2f(ratio);
    if(d<=-1.50f||d>=2.0f)continue;
    float a=ramp*sm(d,-1.50f,0.f)*(1-sm(d,.50f,2.0f));
    float e=min(140.f,31.f*p[3]/max(.11f,ratio*ratio))*a*unit;
    if(e<.002f)continue;
    V3 v=V3{p[0]*KPC,p[1]*KPC,p[2]*KPC}-cen;
    float r=1.08f+.18f*cl(e/unit*.1f);
    int extent=ratio>.80f?(ratio>2.90f?2:1):0;
    for(int ix=-extent;ix<=extent;ix++)for(int iy=-extent;iy<=extent;iy++){
     V3 P=v+V3{ix*1.33*p[7]*KPC,iy*1.33*p[7]*KPC,0};
     double dz=C.h-P.z;if(dz<C.h*.34)continue;
     if(fabs(P.x)>dz*.54||fabs(P.y)>dz*.31)continue;
     float g=sm(dz/C.h,.34f,.76f)*(1-sm(dz/C.h,1.65f,2.2f));
     trail(M,P,z0,z1,r*PX,F3{p[4],p[5],p[6]}*(g*e));
    }
   }
  });
 }
 if(lw<=18.8f||lw>=22.75f)return;
 if(!MWS.p)MWS.open(stellar_dir()+"/cloud.f32");
 float flux=curve(lw,{{18.8f,0.f},{19.6f,16.f},{20.23f,13.f},{20.63f,7.f},{21.04f,1.84f},
                       {21.37f,.82f},{21.7f,.20f},{22.2f,.018f},{22.75f,0.f}});
 par(64,[&](int j,int){
  for(ll i=j;i<MWS.n/7;i+=64){
   const float*p=MWS.p+i*7;float e=p[3]*flux*unit;
   if(e<.0015f*unit)break;
   V3 P=gpos(p[0],p[1],p[2])-cen;
   double dz=C.h-P.z;
   if(dz<C.h*.35||fabs(P.x)>dz*.54||fabs(P.y)>dz*.31)continue;
   float g=sm(dz/C.h,.35f,.75f);
   float rad=(1.10f+.25f*cl(log2f(1+e/unit)*.24f))*PX;
   trail(M,P,z0,z1,rad,F3{p[4],p[5],p[6]}*(g*e));
  }
 });
}
static void cycles_plate(float exposure) {
 char file[64];snprintf(file,sizeof file,"/disc-%05d.f16",C.fr);
 string path=stellar_dir()+file;
 int w=W,h=H;
 FILE*f=fopen(path.c_str(),"rb");
 int wh[2]={};
 if(!f||fread(wh,4,2,f)!=2||wh[0]<=0||wh[1]<=0||wh[0]>W||wh[1]>H||
    W%wh[0]||H%wh[1]||W/wh[0]!=H/wh[1]){fprintf(stderr,"Missing or mismatched Blender frame %d\n",C.fr);exit(2);}
 w=wh[0];h=wh[1];int k=W/w;
 vector<uint16_t>pixels((size_t)w*h*3+4);
 if(fread(pixels.data(),6,(size_t)w*h,f)!=(size_t)w*h||fgetc(f)!=EOF){fprintf(stderr,"Truncated Blender layer\n");exit(2);}
 fclose(f);
 par(h,[&](int y,int){
  auto*src=pixels.data()+(size_t)y*w*3;
  for(int x=0;x<w;x++){
   uint64_t bits;memcpy(&bits,src+3*x,8);
   alignas(16) float xyz[4];_mm_store_ps(xyz,_mm_cvtph_ps(_mm_cvtsi64_si128(bits)));
   for(int j=0;j<k;j++){
    float*dst=M.at(x*k,y*k+j);
    for(int i=0;i<k;i++)for(int ch=0;ch<3;ch++)*dst++=xyz[ch]*exposure;
   }
  }
 });
}
static void load_groups(){
 if(SPR.n)return;
 string base=stellar_dir();
 for(int a=512;a>=16;a/=2)SPS+=(size_t)a*a*3;
 SPR.open(base+"/systems.f16",512,16);
 FILE*f=fopen((base+"/systems.txt").c_str(),"r");char k[16];float a;
 while(f&&fscanf(f,"%15s%f",k,&a)==2)SPK.push_back({k,a});
 if(f)fclose(f);
 if(SPK.size()!=12||SPR.m.n!=SPK.size()*SPS){fprintf(stderr,"Incomplete galaxy models\n");exit(2);}
}
static void galaxy(){
 float lw=C.lw;if(lw<16.2f||lw>25.4f)return;
 double z0=exp(-LNR*SHUT*.5),z1=exp(LNR*SHUT*.5);
 V3 cen=SK.gc*(8.18*KPC*sm(lw,20.35f,21.3f));
 volume(1.05f*sm(lw,16.2f,18.3f)*sm(lw,16.2f,18.3f)*(1-sm(lw,19.35f,20.1f)),cen);
 if(lw<=16.85f||lw>=25.15f)return;
 float ex=curve(lw,{{16.85f,0},{17.25f,.006f},{17.6f,.021f},{18.f,.062f},{18.7f,.19f},{19.4f,.56f},
                    {20.1f,.94f},{20.55f,1.00f},{21.05f,.99f},{21.45f,1.01f},{22.5f,1.1f},{23.6f,1.5f},{24.9f,0.f}});
 if(lw<24.90f)cycles_plate(ex);
 star_fields(cen,lw,z0,z1);
 if(lw>20.60f)load_groups();
 // the other galaxies: true places in the gravity run, true sizes, one way of drawing at every distance. As the run itself fades in, only the slab it shows keeps its galaxies
 float ga=sm(lw,20.6f,22.2f)*(1-sm(lw,24.5f,25.15f));if(ga>0){if(!GL.p)GL.open(DIR+"/gals.f32");double L=107.142857e3*KPC;static Rot Q(.7,1.15,.35);double O[3]={OA[0],OA[1],OA[2]};ll n=GL.n/8;double hz=C.h;double far_=max(hz*2.4,3.4e24);int NT_=min(6,(int)ceil((far_+hz)*.62/L+.5));float gg=ga*curve(lw,{{21.f,.55f},{21.8f,1.2f},{22.6f,6.f},{23.2f,14.f},{23.8f,11.f},{24.4f,6.f},{25.f,5.f}});float slab=sm(lw,22.7f,23.3f);double th=thA(lw)*1.1;
  par(64,[&](int j,int){for(ll i=j;i<n;i+=64){const float*g=GL.p+i*8;int nT=g[4]>16?NT_:g[4]>8?min(NT_,4):min(NT_,2);for(int a=-nT;a<=nT;a++)for(int b=-nT;b<=nT;b++)for(int c=-nT;c<=nT;c++){V3 p=Q((g[0]+a-O[0])*L,(g[1]+b-O[1])*L,(g[2]+c-O[2])*L);double d=C.h-p.z;if(d<C.h*.12||d>far_+hz)continue;double r2=dot(p,p);if(r2<pow(2.6e22,2)*4)continue;double q=C.f/d;float x=W*.5f+p.x*q,y=H*.5f-p.y*q;if(x<-300*PX||y<-300*PX||x>W+300*PX||y>H+300*PX)continue;float s=g[4]*KPC*q;float f=1-sm(d,(far_+hz)*.50f,(far_+hz));float zt=p.z/th;f*=mix(1.f,fexp(-zt*zt),slab);float br=gg*f*g[3]*sm(d/C.h,.12f,.42f);if(br*s*s<.0008f*PX*PX)continue;
     int kd=g[4]>27?8+hh(i,71,12)%2:hh(i,81,12)%12;if(s>.95f*max(PX,.5f)){double q0=C.f/(C.h*z0-p.z),q1=C.f/(C.h*z1-p.z);float dx=p.x*(q1-q0),dy=p.y*(q1-q0),l=hypotf(dx,dy);int m=min(40,1+(int)(l/(s*.30f+.35f)));for(int e=0;e<m;e++){float t=(e+.5f)/m-.5f;sprite(M,kd,x+dx*t,y-dy*t,s,g[6],g[7],F3{1,1,1}*(br/m));}}
     else{char k=SPK[kd].first[0];float t=k=='G'||k=='E'||k=='L'?.75f+.25f*hs((int)i,3,9):.55f*hs((int)i,3,9);float am=SPK[kd].second*4.2f;trail(M,p,z0,z1,sqrtf(.31f*max(1.f,PX*PX)+s*s*.10f),F3{mix(.86f,1.16f,t),mix(.95f,.92f,t),mix(1.16f,.62f,t)}*(br*am*s*s*g[7]));}}}});}
}
