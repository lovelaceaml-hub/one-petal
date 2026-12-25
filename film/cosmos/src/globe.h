// The whole Earth: real land, sea, ice, clouds and city lights, true Sun direction, air that scatters light, and the faint glow of the upper air at night.
#pragma once
#include "core.h"
#include "city.h"
static double CLA,CLO,SLA0,CLA0; static V3 SUN,MOON;
static const double RA=6471000.; // top of the air
static const double BR[3]={5.802e-6,13.558e-6,33.1e-6},BO[3]={.650e-6,1.881e-6,.085e-6}; static const double BM=3.4e-6,BMA=4.2e-6; static const double HR=8000,HM=1200;
static void dens(double h,double*r,double*m,double*o){*r=exp(-h/HR);*m=exp(-h/HM);*o=max(0.,1-fabs(h-25000)/15000);}
static vector<F3>TL; static const int TN=256,TM=64; // transmittance towards the top of the air: cos angle, height
static bool hitground(double r,double mu){return mu<0&&r*r*(mu*mu-1)+RE*RE>=0;}
static void mktrans(){TL.resize(TN*TM);par(TM,[&](int j,int){double h=pow((j+.5)/TM,2)*(RA-RE),r=RE+h;double mh=-sqrt(max(0.,1-RE*RE/(r*r)));for(int i=0;i<TN;i++){double u=(i+.5)/TN;double mu=mh+(1-mh)*u*u;double b=r*mu,L=-b+sqrt(max(0.,b*b-(r*r-RA*RA)));double s[3]={0,0,0};int n=300;for(int k=0;k<n;k++){double t=(k+.5)/n;t=t*t;double w=2*((k+.5)/n)/n*L,x=t*L,rr=sqrt(r*r+x*x+2*r*mu*x),a,m,o;dens(max(0.,rr-RE),&a,&m,&o);for(int c=0;c<3;c++)s[c]+=w*(a*BR[c]+m*BMA+o*BO[c]);}TL[j*TN+i]={(float)exp(-s[0]),(float)exp(-s[1]),(float)exp(-s[2])};}});}
static inline F3 trans(double r,double mu){double mh=-sqrt(max(0.,1-RE*RE/(r*r)));if(mu<=mh-.0005)return{0,0,0};float u=sqrt(max(0.,(mu-mh)/(1-mh)))*TN-.5f,v=sqrt(max(0.,(r-RE)/(RA-RE)))*TM-.5f;u=cl(u,0,TN-1.01f);v=cl(v,0,TM-1.01f);int i=u,j=v;float a=u-i,b=v-j;const F3*p=&TL[j*TN+i],*q=p+TN;F3 z=mix(mix(p[0],p[1],a),mix(q[0],q[1],a),b);float k=sm(mu-mh,-.0005f,.0045f);return z*k;}
// light that has bounced more than once, a small table over sun height and altitude
static vector<F3>MS; static const int QN=48,QM=24;
static inline double phR(double c){return .0596831*(1+c*c);} static inline double phM(double c){double g=.78;return .1193662*(1-g*g)*(1+c*c)/((2+g*g)*pow(1+g*g-2*g*c,1.5));}
static void mkms(){MS.resize(QN*QM);par(QM,[&](int j,int){double r=RE+(j+.5)/QM*(RA-RE)*.6;for(int i=0;i<QN;i++){double ms=-.32+1.32*(i+.5)/QN;V3 s{sqrt(max(0.,1-ms*ms)),0,ms};double L[3]={0,0,0},F[3]={0,0,0};int nd=64;for(int k=0;k<nd;k++){double z=1-2*(k+.5)/nd,f=k*2.399963,q=sqrt(1-z*z);V3 d{q*cos(f),q*sin(f),z};double b=r*d.z,D=b*b-(r*r-RA*RA),T=-b+sqrt(D);bool g=hitground(r,d.z);if(g)T=-b-sqrt(max(0.,b*b-(r*r-RE*RE)));double op[3]={0,0,0};int n=20;for(int e=0;e<n;e++){double t=(e+.5)/n*T,dt=T/n;V3 p=V3{0,0,r}+d*t;double rr=len(p),a,m,o;dens(max(0.,rr-RE),&a,&m,&o);F3 ts=trans(rr,dot(p,s)/rr);const float*tf=&ts.x;for(int c=0;c<3;c++){double sc=a*BR[c]+m*BM,ex=a*BR[c]+m*BMA+o*BO[c];double tr=exp(-op[c]-ex*dt*.5);L[c]+=tr*sc*tf[c]*dt*.0795775;F[c]+=tr*sc*dt;op[c]+=ex*dt;}}
    if(g){V3 p=V3{0,0,r}+d*T;V3 n=unit(p);F3 ts=trans(RE+1,dot(n,s));const float*tf=&ts.x;for(int c=0;c<3;c++)L[c]+=exp(-op[c])*tf[c]*max(0.,dot(n,s))*.3183*.25;}}
   for(int c=0;c<3;c++){L[c]/=nd;F[c]/=nd;L[c]/=max(.05,1-F[c]);}MS[j*QN+i]={(float)L[0],(float)L[1],(float)L[2]};}});}
static inline F3 msl(double r,double ms){float u=cl((ms+.32)/1.32*QN-.5,0,QN-1.01f),v=cl((r-RE)/((RA-RE)*.6)*QM-.5,0,QM-1.01f);int i=u,j=v;float a=u-i,b=v-j;const F3*p=&MS[j*QN+i],*q=p+QN;F3 z=mix(mix(p[0],p[1],a),mix(q[0],q[1],a),b);float k=sm(ms,-.32f,-.2f);return z*k;}
// ---- maps, all latitude longitude, west edge -180, top +90 ----
struct Pyr{int w=0,h=0,c=0,n=0;Map<uint8_t>m;vector<size_t>off;void open(const string&f,int W_,int H_,int c_){w=W_;h=H_;c=c_;m.open(DIR+"/"+f);size_t o=0;int a=w,b=h;while(o+(size_t)a*b*c<=m.n&&a>=64){off.push_back(o);o+=(size_t)a*b*c;a/=2;b/=2;n++;}}
 inline void tap(int l,double u,double v,float*o)const{int a=w>>l,b=h>>l;float x=u*a-.5f,y=v*b-.5f;int X=(int)floorf(x),Y=(int)floorf(y);float f=x-X,g=y-Y;int X1=X+1;X=((X%a)+a)%a;X1=((X1%a)+a)%a;int Y1=min(b-1,max(0,Y+1));Y=min(b-1,max(0,Y));const uint8_t*p=m.p+off[l],*q=p+((size_t)Y*a+X)*c,*r=p+((size_t)Y*a+X1)*c,*s=p+((size_t)Y1*a+X)*c,*t=p+((size_t)Y1*a+X1)*c;for(int k=0;k<c;k++)o[k]=(q[k]*(1-f)+r[k]*f)*(1-g)+(s[k]*(1-f)+t[k]*f)*g;}
 inline void get(double u,double v,float lod,float*o)const{lod=cl(lod,0,n-1.001f);int l=lod;float f=lod-l,a[4],b[4];tap(l,u,v,a);tap(l+1,u,v,b);for(int k=0;k<c;k++)o[k]=mix(a[k],b[k],f);}};
static Pyr PL,PC,PN; static float L8[256]; static bool GLB=false; static vector<float>AG; // glow of the upper air by impact height
static const double AGR=RE+95000,AGW=5000;
static float airglow(double b){double u=(b/RE-1.)/.03*2047;if(u<0||u>=2047)return 0;int i=u;float f=u-i;return mix(AG[i],AG[i+1],f);}
static void globeload(){if(GLB)return;GLB=true;PL.open("land.bin",21600,10800,3);PC.open("cloud.bin",21600,10800,2);PN.open("glow.bin",5400,2700,3);for(int i=0;i<256;i++)L8[i]=s2l(i);mktrans();mkms();AG.resize(2048);par(2048,[&](int i,int){double b=RE*(1+.03*i/2047.),R2=RE+130000;if(b>=R2){AG[i]=0;return;}double L=sqrt(R2*R2-b*b);int n=1600;double s=0;for(int j=0;j<n;j++){double t=-L+2*L*(j+.5)/n,z=(sqrt(b*b+t*t)-AGR)/AGW;s+=exp(-z*z)*2*L/n;}AG[i]=s/(AGW*1.7725);});}
static inline void lalo(V3 P,double&la,double&lo){double e=P.x*.819152044+P.y*.573576436,n=-P.x*.573576436+P.y*.819152044;double sl=n*CLA0+P.z*SLA0;la=asin(max(-1.,min(1.,sl)));lo=CLO+atan2(e,P.z*CLA0-n*SLA0);if(lo<-M_PI)lo+=2*M_PI;if(lo>M_PI)lo-=2*M_PI;}
static float RPX=0; // radius of the Earth on screen
static inline float lum(F3 a){return a.x*.27f+a.y*.62f+a.z*.11f;} static inline F3 gray(F3 a,float k){float l=lum(a);return mix(a,F3{l,l,l},k);}
// where the 500 m night map hands over to single lights: 0 near the ground, 1 from orbit
static float overpts(float lw){return sm(lw,5.45f,5.95f);}
// One view ray. Returns light and how much of the far sky it hides.
// The night is a true dark one: on 11 April 2027 the Moon is a 20 percent crescent low over the Pacific, so the night side shows its cities, the thickest cloud tops towards the Moon, and little else.
static F3 earthray(double px,double py,double q,float lw,float sunk,float nk,float&hide){double R0=RE,d=C.h+R0;double n=1/sqrt(px*px+py*py+1);V3 D{px*n,py*n,-n};double b=d*D.z,bb=d*d-b*b;hide=0;F3 o{0,0,0};if(bb>=(RE+130000)*(RE+130000))return o;double imp=sqrt(max(0.,bb));bool g=imp<RE;double ta=-b-sqrt(max(0.,RA*RA-bb)),te=g?-b-sqrt(RE*RE-bb):-b+sqrt(max(0.,RA*RA-bb));if(ta<0)ta=0;V3 O{0,0,d};
 float ck=sm(lw,5.5f,6.25f);  // clouds and air come in while the ground map hands over
 static V3 lm=unit(MOON);
 if(g){hide=1;V3 P=(O+D*te)*(1/RE);float mu=-dot(P,D);double foot=te/C.f/max(mu,.10f)*.8;double la,lo;lalo(P,la,lo);double u=lo/(2*M_PI)+.5,v=.5-la/M_PI;float lod=log2f(max(1.,foot/1855.));
  float ndl=dot(P,SUN),na=1-sm(ndl,-.17f,.02f),far_=overpts(lw);   // city lights go out at sunrise
  if(far_<1){double rho=sqrt(P.x*P.x+P.y*P.y),ang=atan2(rho,P.z),X=rho>0?ang*RE*P.x/rho:0,Y=rho>0?ang*RE*P.y/rho:0;F3 lt{0,0,0};if(groundlight(X,Y,te/C.f,lt))o=lt*((1-far_)*na/256.f);}
  if(ck<=0&&far_<=0)return o;
  float c[4],cl2[2]={0,0};PL.get(u,v,lod,c);F3 al{L8[(int)c[0]],L8[(int)c[1]],L8[(int)c[2]]};PC.get(u,v,lod,cl2);float cv=cl2[0]/255*ck,chh=cl2[1]/255*14000;bool sea=al.z>al.x*1.30f&&al.x<.06f;
  if(cv>.10f){float gl[4];PN.get(u,v,max(0.f,lod-1.2f),gl);F3 bl{gl[0]/255,gl[1]/255,gl[2]/255};bl={bl.x*bl.x*bl.x*.012f,bl.y*bl.y*bl.y*.012f,bl.z*bl.z*bl.z*.012f};o=o+F3{bl.x*1.1f,bl.y*.80f,bl.z*.55f}*(far_*na*.34f*sm(cv,.10f,.75f));} // cloud over a city glows from below, soft and amber
  // the low Moon and the glow of the sky itself
  float mz=dot(P,lm),mo=max(0.f,mz)*sm(mz,-.01f,.15f);float th=sm(cv,.12f,1.f);th=th*th*(.45f+.55f*sm(chh,1000,9000));  // only thick cloud throws much light back
  float ln=sea?.010f:min(.30f,.55f*powf(lum(al),1.15f)+.012f);F3 nl=gray(al*(1/max(lum(al),1e-3f)),.86f)*ln;float rel=1;
  if(mo>0&&th>.004f){V3 t_=unit(lm-P*mz);auto at=[&](double m,float*z){V3 Q=unit(P+t_*(m/RE));double l1,l2;lalo(Q,l1,l2);PC.get(l2/(2*M_PI)+.5,.5-l1/M_PI,max(lod,0.f),z);};float z1[4],z2[4];double st=2300*max(1.,foot/1855);at(st,z1);at(-st,z2);float g1=(z1[1]-z2[1])/255*14000+(z1[0]-z2[0])*11.f;rel=cl(1-g1/(float)(2*st)*2.0f,.18f,2.2f);}
  float gk=far_*(1+5.6f*(1-sm(lw,5.95f,6.80f)));  /* the bare ground takes over exactly as the ground map leaves, as bright as it was there */
  o=o+(nl*((1-min(1.f,th*1.6f))*(.22f+.7f*mo)*gk)+F3{.70f,.80f,.98f}*(th*(.10f+2.5f*mo*rel)*ck))*(nk*(.35f+.65f*na));
  // day
  if(ndl>-.10f&&sunk>0){V3 lS=SUN;F3 T=trans(RE+max(20.f,cv>.3f?chh:20.f),max(-1.f,ndl));T=gray(T,.84f);float dir=max(0.f,ndl);F3 sky=gray(msl(RE+1000,ndl)*3.14159f,.55f);float sh=1;rel=1;if(sea)al=F3{.006f,.012f,.022f}+al*.05f;
   { // cloud height gives shape and shadow under a low Sun
     double sl=sqrt(max(1e-6,1-(double)ndl*ndl));auto at=[&](double m,float*z){double a=m/RE;V3 Q=unit(P+(lS-P*ndl)*(a/sl));double l1,l2;lalo(Q,l1,l2);PC.get(l2/(2*M_PI)+.5,.5-l1/M_PI,max(lod,0.f),z);};float tn=max(.035f,ndl)/sl;float z[4],ff=max(1.f,(float)(foot/1855));
     if(ndl>-.03f){for(int i=1;i<=6;i++){float m=(i*i*.45f+i)*3200.f*ff;at(m,z);float hz=z[1]/255*14000,over=hz-(cv>.25f?chh:0)-m*tn;if(z[0]>25&&over>0)sh=min(sh,1-.72f*cl(z[0]/160.f)*sm(over,0,1800));}
      at(2600*ff,z);float g1=(z[1]-cl2[1])/255*14000+(z[0]-cl2[0])*9.f;rel=cl(1-g1/(2600*ff)*(.75f*sl/max(.10f,ndl+.05f)),.25f,1.9f);}}
   F3 su=T*(dir*sunk*sh),sk=sky*(sunk*.30f),L=al*(su*.98f+sk);if(sea){V3 hv_=unit(lS-D);float s=max(0.,dot(P,hv_));L=L+su*(.12f*powf(s,90));}F3 cw{.75f,.77f,.79f},cL=cw*(su*(rel*1.10f)+sk*1.10f);o=o+mix(L,cL,sm(cv,.04f,.80f)*.98f)*ck;}
 }
 // the air itself
 if(ck>0){int n=0;V3 mid=O+D*max(ta,min(te,-b));double rm=len(mid);float sc=dot(mid,SUN)/rm;V3 pe=O+D*te,pa=O+D*ta;float s1=dot(pe,SUN)/len(pe),s0=dot(pa,SUN)/len(pa);float hi=max(sc,max(s0,s1));double op[3]={0,0,0};
  if(hi>-.33f&&sunk>0){n=g?20:36;if(imp>RE*.985)n=48;double c=dot(D,SUN);double pr=phR(c),pm=phM(c);double L[3]={0,0,0};double Tm=te-ta;for(int i=0;i<n;i++){double t0,t1;if(g){double a=1-pow(max(0.,1-(double)i/n),1.6),b1=1-pow(max(0.,1-(i+1.)/n),1.6);t0=ta+Tm*a;t1=ta+Tm*b1;}else{t0=ta+Tm*i/n;t1=ta+Tm*(i+1)/n;}double t=.5*(t0+t1),dt=t1-t0;V3 p=O+D*t;double r=len(p),a,m,z;dens(max(0.,r-RE),&a,&m,&z);double ms=dot(p,SUN)/r;F3 ts=trans(r,ms),mm=msl(r,ms);const float*tf=&ts.x,*mf=&mm.x;for(int k=0;k<3;k++){double sr=a*BR[k],sm_=m*BM,ex=a*BR[k]+m*BMA+z*BO[k];double tr=exp(-op[k]-ex*dt*.5);L[k]+=tr*dt*((sr*pr+sm_*pm)*tf[k]+(sr+sm_)*mf[k]);op[k]+=ex*dt;}}
   float k=ck*sunk*1.15f;F3 T{(float)exp(-op[0]),(float)exp(-op[1]),(float)exp(-op[2])};T=mix({1,1,1},T,ck);F3 A{(float)L[0]*k,(float)L[1]*k,(float)L[2]*k};float tw=1-sm(sc,-.02f,.16f),lim=sm(imp,RE*.955,RE);A=gray(A,min(.88f,.16f+.62f*tw+.42f*lim))*(1-.35f*lim);o=o*T+A;if(!g)hide=1-T.y;} // twilight keeps a breath of colour, no rainbow edge
  else if(!g){hide=imp<RE+30000?1-sm(imp-RE,6000,30000):0;}else{float mu=max(.08f,(float)sqrt(max(0.,1-bb/(RE*RE))));F3 t{expf(-.06f/mu),expf(-.12f/mu),expf(-.27f/mu)};o=o*mix({1,1,1},t,ck);o=o+F3{.5f,.66f,.9f}*(nk*ck*.004f/mu);}
  // airglow: a thin broken line 95 km up with a dark gap below it
  if(!g){float dk=1-sm(sc,-.30f,-.08f);if(dk>0){float br=fbm(mid.x*1.1e-6f+3,mid.y*1.1e-6f,mid.z*1.1e-6f+9,4);o=o+F3{.74f,.84f,.62f}*(nk*ck*.016f*airglow(imp)*dk*cl(2.4f*(br-.28f),.12f,1.5f));}}}
 return o;}
// ---- cities from orbit: every lit 500 m cell of the NASA night map is a light of its own (in the Southwest on its real roads), so the map grid never shows ----
struct CityP{float x,y,z,f;uint8_t r,g,b,a;}; static Map<CityP>CP;
static void citypoints(float gain){float k=overpts(C.lw);if(k<=0||RPX>0&&RPX<3)return;if(!CP.p)CP.open(DIR+"/city.bin");globeload();float ck=sm(C.lw,5.5f,6.25f);ll n=CP.n;int J=128;double d=C.h+RE;
 par(J,[&](int j,int){for(ll i=j;i<n;i+=J){const CityP&c=CP.p[i];double dz=d-c.z*RE;V3 v{-c.x*RE,-c.y*RE,dz};double l=len(v);float mu=(v.x*c.x+v.y*c.y+v.z*c.z)/l;if(mu<.03f)continue;double q=C.f/dz;float x=W*.5f+c.x*RE*q,y=H*.5f-c.y*RE*q;if(x<-9||y<-9||x>W+9||y>H+9)continue;V3 P{c.x,c.y,c.z};float na=1-sm(dot(P,SUN),-.17f,.02f);if(na<=0)continue;
   double la,lo;lalo(P,la,lo);float z[2];PC.get(lo/(2*M_PI)+.5,.5-la/M_PI,max(0.f,log2f(1/(q*1855.))),z);float cv=z[0]/255*ck,t=expf(-5.f*sm(cv,.06f,.85f));float e=256*gain*k*na*t*c.f*(float)(q*q)*.138f*(.35f+.65f*mu)*powf(mu,.25f);float am=.10f/max(mu,.08f)*ck;F3 col{c.r/100.f*expf(-am*.5f),c.g/100.f*expf(-am),c.b/100.f*expf(-am*2.2f)};float s=.60f*max(1.f,PX),fp=(float)(170*q);s=sqrtf(s*s+fp*fp);spot(M,x,y,s,col*e);}});}
static void globe(float gainNight){float lw=C.lw;double d=C.h+RE;RPX=lw>6?RE/sqrt(d*d-RE*RE)*C.f:0;if(overpts(lw)<1)for(int k=0;k<NLV;k++)level(k);if(lw>5.4f)globeload();float sunk=curve(lw,{{5.5f,0},{6.3f,.0030f},{7.2f,.0028f}}),nk=curve(lw,{{5.5f,.00010f},{6.3f,.000056f},{6.9f,.000046f},{7.3f,.000026f}});static float nkm=getenv("NK")?atof(getenv("NK")):1,skm=getenv("SK")?atof(getenv("SK")):1;nk*=nkm;sunk*=skm;
 float m=lw>6.4f?RPX*1.03f+6:1e9f;int y0=max(0,(int)(H/2-m)),y1=min(H,(int)(H/2+m)+1),x0=max(0,(int)(W/2-m)),x1=min(W,(int)(W/2+m)+1);int ss=RPX>0&&RPX<700*PX?(RPX<160*PX?4:2):1;double q=C.W/W;
 par(y1-y0,[&](int j,int){int y=y0+j;float*o=M.at(x0,y);float*oc=&OCC[(size_t)y*W+x0];for(int x=x0;x<x1;x++,o+=3,oc++){F3 a{0,0,0};float hd=0;int s2=ss;if(ss==1&&RPX>0){float r=hypotf(x+.5f-W*.5f,y+.5f-H*.5f);if(fabsf(r-RPX)<RPX*.02f)s2=3;}for(int s=0;s<s2*s2;s++){double px=(x+(s%s2+.5)/s2-W*.5)/C.f,py=-(y+(s/s2+.5)/s2-H*.5)/C.f;float h;F3 z=earthray(px,py,q,lw,sunk,nk,h);a=a+z;hd+=h;}float k=1.f/(s2*s2);o[0]+=a.x*k*256*gainNight;o[1]+=a.y*k*256*gainNight;o[2]+=a.z*k*256*gainNight;*oc=max(*oc,hd*k);}});
 citypoints(gainNight);}
