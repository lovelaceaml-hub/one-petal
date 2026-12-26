// One Petal, cosmos part: from street lamps to the edge of the observable universe, one camera.
// Reads a header and one line per frame on stdin (see render.py), writes raw 8 bit sRGB frames on stdout.
#include "core.h"
static double SPD=8.74e26;
#include "city.h"
#include "globe.h"
#include "space.h"
#if __has_include("galaxy.h")
#include "galaxy.h"
#define HAVE_GAL
#endif
#if __has_include("web.h")
#include "web.h"
#define HAVE_WEB
#endif
// the camera pulls back while the shutter is open: average along the line through the middle of the picture
static void zoomblur(Img&I,float ln,float maxlen){float R=hypotf(W*.5f,H*.5f);if(ln*R<.7f)return;static vector<float>T;T.resize(I.d.size());float a=exp(-ln*.5f);(void)a;
 par(H,[&](int y,int){float*o=&T[(size_t)y*W*3];float vy=y+.5f-H*.5f;for(int x=0;x<W;x++,o+=3){float vx=x+.5f-W*.5f,L=ln*sqrtf(vx*vx+vy*vy);if(L<.45f){memcpy(o,I.at(x,y),12);continue;}int n=min(56,(int)ceilf(L*.9f)+1);__m128 s=_mm_setzero_ps();for(int i=0;i<n;i++){float k=1+ln*((i+.5f)/n-.5f);float u=W*.5f+vx*k-.5f,v=H*.5f+vy*k-.5f;int X=(int)floorf(u),Y=(int)floorf(v);float f=u-X,g=v-Y;X=max(0,min(W-2,X));Y=max(0,min(H-2,Y));const float*p=I.at(X,Y),*q=p+W*3;__m128 F=_mm_set1_ps(f),G=_mm_set1_ps(g);auto l=[](const float*p){return _mm_setr_ps(p[0],p[1],p[2],0);};__m128 t=l(p),b=l(q);t=_mm_add_ps(t,_mm_mul_ps(F,_mm_sub_ps(l(p+3),t)));b=_mm_add_ps(b,_mm_mul_ps(F,_mm_sub_ps(l(q+3),b)));s=_mm_add_ps(s,_mm_add_ps(t,_mm_mul_ps(G,_mm_sub_ps(b,t))));}
   alignas(16) float r[4];_mm_store_ps(r,_mm_mul_ps(s,_mm_set1_ps(1.f/n)));o[0]=r[0];o[1]=r[1];o[2]=r[2];}});I.d.swap(T);}
// light spread by the lens: a tight halo and a very wide faint one, no spikes
static void lens(Img&I,float amt,float cap){int w=I.w/4,h=I.h/4;static vector<float>q,t,a;q.assign((size_t)w*h*3,0);a.assign((size_t)w*h*3,0);t.resize((size_t)w*h*3);
 par(h,[&](int y,int){for(int x=0;x<w;x++)for(int c=0;c<3;c++){float s=0;for(int j=0;j<4;j++)for(int i=0;i<4;i++)s+=min(cap,I.d[(((size_t)y*4+j)*I.w+x*4+i)*3+c]);q[((size_t)y*w+x)*3+c]=s/16;}});
 const float sg[4]={1.1f*PX,3.2f*PX,10.f*PX,34.f*PX},wt[4]={.50f,.27f,.15f,.08f};for(int z=0;z<4;z++){int r=max(1,(int)ceilf(sg[z]*2.6f));vector<float>k(2*r+1);float s=0;for(int i=-r;i<=r;i++)s+=k[i+r]=expf(-i*i/(2*sg[z]*sg[z]));for(auto&v:k)v/=s;par(h,[&](int y,int){vector<float>L((w+2*r)*3);for(int x=-r;x<w+r;x++)memcpy(&L[(x+r)*3],&q[((size_t)y*w+min(w-1,max(0,x)))*3],12);float*o=&t[(size_t)y*w*3];memset(o,0,w*12);for(int i=0;i<=2*r;i++){float g=k[i];const float*p=&L[i*3];for(int x=0;x<w*3;x++)o[x]+=g*p[x];}});par(h,[&](int y,int){float*o=&a[(size_t)y*w*3];for(int i=-r;i<=r;i++){int Y=min(h-1,max(0,y+i));const float*p=&t[(size_t)Y*w*3];float g=k[i+r]*wt[z];for(int x=0;x<w*3;x++)o[x]+=g*p[x];}});}
 par(I.h,[&](int y,int){float fy=min(h-1.001f,max(0.f,(y-1.5f)/4));int Y=fy;fy-=Y;for(int x=0;x<I.w;x++){float fx=min(w-1.001f,max(0.f,(x-1.5f)/4));int X=fx;fx-=X;const float*p=&a[((size_t)Y*w+X)*3];float*o=I.at(x,y);for(int c=0;c<3;c++)o[c]=o[c]*(1-amt)+amt*((p[c]*(1-fx)+p[c+3]*fx)*(1-fy)+(p[w*3+c]*(1-fx)+p[w*3+c+3]*fx)*fy);}});}
int main(int c,char**v){DIR=v[1];W=atoi(v[2]);H=atoi(v[3]);NT=atoi(v[4]);PX=W/3840.f;string opt=c>5?v[5]:"";VERB=opt.find('v')!=string::npos;bool draft=opt.find('d')!=string::npos;
 {FILE*f=stdin;auto r=[&](V3&d){if(fscanf(f,"%lf%lf%lf",&d.x,&d.y,&d.z)!=3)exit(3);};r(SUN);r(MOON);r(SK.gc);r(SK.l90);r(SK.ngp);r(SK.m31);r(SK.m33);r(SK.lmc);r(SK.smc);for(auto&p:SK.pl){if(fscanf(f,"%lf%lf",&p.a,&p.e)!=2)exit(3);r(p.P);r(p.Q);r(p.pos);}SUN=unit(SUN);}
 double hd[14];for(double&x:hd)if(scanf("%lf",&x)!=1)return 4;CLA=hd[0]*M_PI/180;CLO=hd[1]*M_PI/180;SLA0=sin(CLA);CLA0=cos(CLA);NIGHT={s2l(hd[2]),s2l(hd[3]),s2l(hd[4])};STREET={s2l(hd[5]),s2l(hd[6]),s2l(hd[7])};GLOW={s2l(hd[8]),s2l(hd[9]),s2l(hd[10])};SPD=hd[11];float dotf=hd[12],tanh_=hd[13];
 locks();M.set(W,H);S.set(W,H);OCC.assign((size_t)W*H,0);vector<uint8_t>out((size_t)W*H*3);C.f=W/(2*tanh_);
 int fr;double t,w,w0,w1,sf;while(scanf("%d%lf%lf%lf%lf%lf",&fr,&t,&w,&w0,&w1,&sf)==6){double T0=now();C.t=t;C.W=w;C.h=w/(2*tanh_);C.lw=log10(w);C.fr=fr;C.sf=sf;LNR=log(w1/w0);float lw=C.lw;CEN={0,0,0};RPX=0;
  M.zero();S.zero();par(H,[&](int y,int){memset(&OCC[(size_t)y*W],0,4*W);});
  float R=hypotf(1920,1080),cap=curve(lw,{{3.0f,8.f},{4.6f,7.5f},{5.5f,7.5f},{6.5f,7.f},{7.5f,7.f},{13.f,7.f},{16.f,5.f},{18.f,4.f},{21.6f,4.f},{26.f,3.5f}});SHUT=min(.5,(double)cap/max(1e-6f,R*LNR));
  float ex=powf(10,curve(lw,{{2.4f,1.47f},{2.9f,1.44f},{3.3f,1.48f},{3.9f,1.66f},{4.2f,1.78f},{4.75f,1.92f},{5.2f,1.98f},{5.7f,2.14f},{6.3f,2.56f},{6.9f,2.80f},{7.4f,2.86f},{8.f,2.86f}}))*1e-2f; // exposure of the night side
  static float exs=getenv("EXP")?atof(getenv("EXP")):1;ex*=exs;
  if(lw<9.9f){globe(ex);if(!LP.p&&lw<6.2f)LP=npy<Lamp>("lamps.npy");double q=C.W/W;float lg=1-cl(log2(q/.25)-9);if(lg>0)lamps(ex*lg);}
  double T1=now();
  if(lw<9.9f)zoomblur(M,LNR*SHUT,0);
  float sg=sm(lw,5.9f,6.7f)*(1-sm(lw,17.6f,18.9f))*curve(lw,{{6.5f,1.5f},{8.5f,4.f},{10.f,14.f},{14.f,22.f},{17.f,20.f}});stars(sg);solar();
#ifdef HAVE_GAL
  galaxy();
#endif
#ifdef HAVE_WEB
  web();
#endif
  par(H,[&](int y,int){float*m=M.at(0,y),*s=S.at(0,y);const float*o=&OCC[(size_t)y*W];for(int x=0;x<W;x++)for(int k=0;k<3;k++)m[x*3+k]+=s[x*3+k]*(1-o[x]);});
  double T2=now();
  if(lw<4.1f){float k=1-sm(lw,2.7f,4.1f),r=1+.05f*k,g=1-.02f*k,b=1-.12f*k;par(H,[&](int y,int){float*o=M.at(0,y);for(int x=0;x<W;x++,o+=3){o[0]*=r;o[1]*=g;o[2]*=b;}});}   /* the shot before is balanced warmer, so this one starts at its white and settles within a second */
  float calm=sm(t,67.45f,67.95f)*(1-sm(log10(sf),-.12f,-.75f));if(calm>0)par(H,[&](int y,int){for(int x=0;x<W;x++){float X=x+.5f-W*.5f,Y=y+.5f-H*.5f;float dk=1-.50f*calm*fexp(-(powf(fabsf(X)/(W*.30f),2.2f)+powf(fabsf(Y)/(H*.26f),2.2f)));float*o=M.at(x,y);o[0]*=dk;o[1]*=dk;o[2]*=dk;}});
  lens(M,curve(lw,{{3.f,.055f},{4.5f,.075f},{6.f,.09f},{8.f,.09f},{12.f,.13f},{21.f,.12f},{26.f,.14f}}),14);
  float fl=mix(.12f,1.f,sm(lw,3.2f,4.6f));      // the film's own darkest blue comes in as the ground becomes a map of lights; close to the streets the shadows are as dark as in the shot before
  float da=1-sm(log10(sf),-1.95f,-1.05f);da=powf(da,1.5f);float dr=max((float)sf*.60f,dotf)*W*.5f; // the last point: glow colour, gaussian edge, half strength at its radius
  par(H,[&](int y,int){Rng g(y*7919ull+fr*104729ull+13);for(int x=0;x<W;x++){float*a=M.at(x,y);float q=0;if(da>0){float X=x+.5f-W*.5f,Y=y+.5f-H*.5f,z=(X*X+Y*Y)/(dr*dr);q=z<16?da*expf(-.693147f*z):0;}const float*N=&NIGHT.x,*Q=&GLOW.x;float gr=(g.f()+g.f()+g.f()-1.5f)*1.15f;float mx=max(a[0],max(a[1],a[2]));float ds=.55f*sm(mx,.9f,7.f),lu=(a[0]*.3f+a[1]*.55f+a[2]*.15f)*1.05f; // very bright light burns out to white, as film and sensors do
    for(int k=0;k<3;k++){float z=mix(a[k],lu,ds);z=1-expf(-z);float n0=N[k]*fl;z=n0+(1-n0)*z;z=z*(1-q)+Q[k]*q;z=z<=.0031308f?z*12.92f:1.055f*powf(z,1/2.4f)-.055f;float vv=z*255+gr*(1+1.5f*z*(1-z))+(g.f()-.5f)*.6f;out[((size_t)y*W+x)*3+k]=(uint8_t)cl(vv+.5f,0,255);}}});
  if(fwrite(out.data(),1,out.size(),stdout)!=out.size())return 5;fflush(stdout);if(VERB)fprintf(stderr,"f %d t %.3f lw %.2f shut %.3f ground %.2f sky %.2f all %.2f s\n",fr,t,lw,SHUT,T1-T0,T2-T1,now()-T0);(void)draft;}
}
