// The pigment molecule as what it is: a cloud of electron density. Valence density of every atom (the core electrons are left out, they would be one hard dot),
// the charge shared in every bond, and the flat electrons above and below the rings. atoms: x y z kind amp nx ny nz (n: normal of the ring plane, 0 if none). bonds: x y z dx dy dz amp
struct El{float a,s,N;};static const El EL[3]={{.0168f,.0178f,1.f},{.0152f,.0160f,1.42f},{.0215f,.060f,.62f}}; // C O H: fall off nm, flat middle nm, height
static inline float shape(const El&e,float r2){float r=sqrtf(r2);return e.N*(r2+e.s*e.s)/(e.s*e.s)*expf(-r/e.a);}
static V ramp(const HP&p,float q){if(q<-1.25f)return mixv(p.deep,p.rose,sm(-2.7f,-1.25f,q));if(q<-.5f)return mixv(p.rose,p.peach,sm(-1.25f,-.5f,q));return mixv(p.peach,p.cream,sm(-.5f,.30f,q));}
struct Cloud{int nx,ny,nz,cx,cy,cz;float vx,cv;V o;VF R,Lt,Am,Tc,Ox;
 inline float rho(V p)const{float x=(p.x-o.x)/vx,y=(p.y-o.y)/vx,z=(p.z-o.z)/vx;if(x<0||y<0||z<0||x>=nx-1.001f||y>=ny-1.001f||z>=nz-1.001f)return 0;int i=(int)x,j=(int)y,k=(int)z;x-=i;y-=j;z-=k;const float*a=&R[((size_t)k*ny+j)*nx+i],*b=a+nx,*c=a+(size_t)nx*ny,*d=c+nx;
  return ((a[0]+(a[1]-a[0])*x)*(1-y)+(b[0]+(b[1]-b[0])*x)*y)*(1-z)+((c[0]+(c[1]-c[0])*x)*(1-y)+(d[0]+(d[1]-d[0])*x)*y)*z;}
 inline float co(const VF&G,V p)const{float x=cl((p.x-o.x)/cv,0,cx-1.001f),y=cl((p.y-o.y)/cv,0,cy-1.001f),z=cl((p.z-o.z)/cv,0,cz-1.001f);int i=(int)x,j=(int)y,k=(int)z;x-=i;y-=j;z-=k;const float*a=&G[((size_t)k*cy+j)*cx+i],*b=a+cx,*c=a+(size_t)cx*cy,*d=c+cx;
  return ((a[0]+(a[1]-a[0])*x)*(1-y)+(b[0]+(b[1]-b[0])*x)*y)*(1-z)+((c[0]+(c[1]-c[0])*x)*(1-y)+(d[0]+(d[1]-d[0])*x)*y)*z;}};
static inline float sigma(const HP&p,float q){return p.cloud*p.sig*powf(10.f,.92f*min(q,.12f))*sm(-3.6f,-2.2f,q)+p.surf*p.sig*(2.6f*sm(p.q0-.06f,p.q0+.05f,q)+9.f*sm(-.40f,-.02f,q)+.09f*powf(10.f,.75f*(min(q,p.q0)-p.q0))*sm(-2.6f,-1.2f,q));}
static void cloud(const Par&P,const HP&p,const float*at,int na,const float*bo,int nb,std::vector<float>&out,VF&pts){int w=P.w,h=P.h,nt=P.nt,ow=P.ow,oh=P.oh;out.assign((size_t)ow*oh*4,0.f);Cloud C;V sz=p.box1-p.box0;C.vx=max(sz.x/560,max(sz.y/420,sz.z/300));C.o=p.box0;C.nx=(int)(sz.x/C.vx)+2;C.ny=(int)(sz.y/C.vx)+2;C.nz=(int)(sz.z/C.vx)+2;C.R.assign((size_t)C.nx*C.ny*C.nz,0.f);
 #pragma omp parallel for schedule(dynamic,1) num_threads(nt)
 for(int k=0;k<C.nz;k++){float z=C.o.z+k*C.vx;for(int a=0;a<na;a++){const float*q=at+a*8;if(q[4]<=0)continue;const El&e=EL[(int)q[3]];const float cut=e.a*11.5f;float dz=z-q[2];if(fabsf(dz)>cut)continue;float rr=sqrtf(cut*cut-dz*dz);int j0=max(0,(int)ceilf((q[1]-rr-C.o.y)/C.vx)),j1=min(C.ny-1,(int)floorf((q[1]+rr-C.o.y)/C.vx)),i0=max(0,(int)ceilf((q[0]-rr-C.o.x)/C.vx)),i1=min(C.nx-1,(int)floorf((q[0]+rr-C.o.x)/C.vx));
   float co=q[3]<1.5f?(1.35f*p.cloud+.10f*p.surf)*q[4]:0;float N=e.N*q[4]/(e.s*e.s),s2=e.s*e.s,ia=1/e.a,be=q[5]*q[5]+q[6]*q[6]+q[7]*q[7]>.5f?.30f:0;for(int j=j0;j<=j1;j++){float dy=C.o.y+j*C.vx-q[1],s=dy*dy+dz*dz,pn=dy*q[6]+dz*q[7];float*o=&C.R[((size_t)k*C.ny+j)*C.nx];
    #pragma omp simd
    for(int i=i0;i<=i1;i++){float dx=C.o.x+i*C.vx-q[0],r2=s+dx*dx,u=pn+dx*q[5];o[i]+=N*(r2+s2)*expf(-sqrtf(r2)*ia)*(1+be*(1.5f*u*u/(r2+2e-4f)-.5f))+co*expf(-r2*(.5f/(.0165f*.0165f)));}}}
  for(int b=0;b<nb;b++){const float*q=bo+b*7;if(q[6]<=0)continue;float dz=z-q[2];if(fabsf(dz)>.13f)continue;int j0=max(0,(int)ceilf((q[1]-.13f-C.o.y)/C.vx)),j1=min(C.ny-1,(int)floorf((q[1]+.13f-C.o.y)/C.vx)),i0=max(0,(int)ceilf((q[0]-.13f-C.o.x)/C.vx)),i1=min(C.nx-1,(int)floorf((q[0]+.13f-C.o.x)/C.vx));for(int j=j0;j<=j1;j++){float dy=C.o.y+j*C.vx-q[1],s=dy*dy+dz*dz,pn=dy*q[4]+dz*q[5];float*o=&C.R[((size_t)k*C.ny+j)*C.nx];
    #pragma omp simd
    for(int i=i0;i<=i1;i++){float dx=C.o.x+i*C.vx-q[0],r2=s+dx*dx,u=pn+dx*q[3];o[i]+=q[6]*(1+.9f*p.cloud)*expf(-(r2-u*u)*(.5f/(.026f*.026f))-u*u*(.5f/(.034f*.034f)));}}}}
 // light inside the cloud on a coarser grid: how much of the key, of the soft sky, and of the way to the lens is left at every place
 C.cv=max(sz.x/110,max(sz.y/84,sz.z/60));C.cx=(int)(sz.x/C.cv)+2;C.cy=(int)(sz.y/C.cv)+2;C.cz=(int)(sz.z/C.cv)+2;size_t cn=(size_t)C.cx*C.cy*C.cz;VF sg(cn);C.Lt.resize(cn);C.Am.resize(cn);C.Tc.resize(cn);C.Ox.resize(cn);
 #pragma omp parallel for num_threads(nt)
 for(int k=0;k<C.cz;k++)for(int j=0;j<C.cy;j++)for(int i=0;i<C.cx;i++){V q=C.o+V{i*C.cv,j*C.cv,k*C.cv};size_t o=((size_t)k*C.cy+j)*C.cx+i;sg[o]=sigma(p,log10f(C.rho(q)+1e-6f));float O=0,S=1e-5f;for(int a=0;a<na;a++){const float*v=at+a*8;V d=q-V{v[0],v[1],v[2]};float r2=dot(d,d);if(r2>.04f)continue;float f=shape(EL[(int)v[3]],r2)*v[4];S+=f;if(v[3]==1)O+=f;}C.Ox[o]=O/S;}
 V dir[9];for(int i=0;i<9;i++){float z=.94f-i*.20f,r=sqrtf(1-z*z),a=i*2.39996f;dir[i]={r*cosf(a),r*sinf(a),z};}
 #pragma omp parallel for schedule(dynamic,1) num_threads(nt)
 for(int k=0;k<C.cz;k++)for(int j=0;j<C.cy;j++)for(int i=0;i<C.cx;i++){V q=C.o+V{i*C.cv,j*C.cv,k*C.cv};auto od=[&](V d){float s=0,st=C.cv*1.1f;for(int n=1;n<34;n++){V x=q+d*(st*(n-.4f));if(x.x<C.o.x||x.y<C.o.y||x.z<C.o.z||x.x>p.box1.x||x.y>p.box1.y||x.z>p.box1.z)break;s+=C.co(sg,x)*st;}return s;};size_t o=((size_t)k*C.cy+j)*C.cx+i;
  C.Lt[o]=expf(-mixf(.62f,.20f,p.surf)*od(P.keyDir));C.Tc[o]=expf(-od({0,0,1}));float a=0,wt=0;for(auto&d:dir){float wd=.55f+.45f*d.z;a+=wd*expf(-mixf(.55f,.22f,p.surf)*od(d));wt+=wd;}C.Am[o]=a/wt;}
 float cr=cosf(P.roll),sr=sinf(P.roll),A=2*P.ap*P.W*P.df/P.D;V hv=nrm(P.keyDir+V{0,0,1});int sp=P.hspp;float st0=C.vx*1.05f;
 #pragma omp parallel for schedule(dynamic,4) num_threads(nt)
 for(int yo=0;yo<oh;yo++)for(int xo=0;xo<ow;xo++){int x=xo+P.ox,y=yo+P.oy;float acc[4]={0,0,0,0};uint32_t rs=hu(x,y,P.seed*131+17);float o1=r01(rs),o2=r01(rs),o3=r01(rs),o4=r01(rs);
  for(int s=0;s<sp;s++){float a1=o1+s*.7548777f,a2=o2+s*.5698403f,a3=o3+s*.8191725f,a4=o4+s*.6710436f;a1-=floorf(a1);a2-=floorf(a2);a3-=floorf(a3);a4-=floorf(a4);float X=((x+a1)/w-.5f)*P.W,Y=-((y+a2)-h*.5f)/w*P.W,Xr=X*cr+Y*sr,Yr=-X*sr+Y*cr;V d{Xr,Yr,-P.D};float lr=A*sqrtf(a3),la=a4*2*PI;V o{lr*cosf(la),lr*sinf(la),P.D};V F{0,0,P.D};F=F+d*(P.df/P.D);d=nrm(F-o);
   float t0=0,t1=1e9f;for(int k=0;k<3;k++){float D=(&d.x)[k],O=(&o.x)[k],id=1/(fabsf(D)<1e-9f?1e-9f:D),a=((&p.box0.x)[k]-O)*id,b=((&p.box1.x)[k]-O)*id;if(a>b)std::swap(a,b);t0=max(t0,a);t1=min(t1,b);}if(t0>=t1)continue;
   float T=1;V c{0,0,0};float t=t0+st0*r01(rs);while(t<t1&&T>.012f){V q=o+d*t;float r=C.rho(q);if(r<1.8e-3f){t+=st0*2.2f;continue;}float lq=log10f(r);float sgm=sigma(p,lq);if(sgm<1e-3f){t+=st0*1.6f;continue;}
     float gn=0;if(p.noise>0){V k=q*46.f+V{p.t*.3f,-p.t*.2f,p.t*.45f};gn=n3(k,3)+.62f*n3(k*2.13f+V{3,p.t*.4f,1},4)+.42f*n3(k*4.41f+V{p.t*.5f,1,7},5)+.30f*n3(k*9.3f+V{1,p.t*.6f,2},6);sgm*=max(.05f,1+p.noise*gn);lq+=.16f*p.noise*gn;}
     float a=1-expf(-sgm*st0);V col=ramp(p,lq);float Li=C.co(C.Lt,q),Am=C.co(C.Am,q),e=C.vx*1.4f;float df=.62f,spx=0;if(p.surf>.01f){V n{C.rho(q+V{e,0,0})-C.rho(q-V{e,0,0}),C.rho(q+V{0,e,0})-C.rho(q-V{0,e,0}),C.rho(q+V{0,0,e})-C.rho(q-V{0,0,e})};n=nrm(n)*-1;float nl=max(0.f,(dot(n,P.keyDir)+.45f)/1.45f);df=mixf(df,nl,p.surf);float rim=1-fabsf(dot(n,d));spx=p.surf*(.10f*powf(max(0.f,dot(n,hv)),36.f)*Li);col=mixv(col,p.cream,p.surf*.42f*rim*rim*rim);}
     float dn=mixf(.30f+1.05f*sm(-1.5f,.05f,lq)+2.3f*sm(-.05f,.40f,lq),1.f+.35f*sm(-.6f,0.f,lq),p.surf)*p.bright;{float ox=C.co(C.Ox,q);col=mixv(col,col*V{1.03f,.76f,.76f},ox);float sh=1-sm(.05f,.75f,df*Li);col=col*V{1.f,1-.27f*sh,1-.15f*sh};}V L=(P.key*(df*Li)+P.skyUp*V{1.12f,.74f,.66f}*(Am*p.amb))*dn;c=c+(col*L+V{spx,spx*.9f,spx*.85f})*(T*a);T*=1-a;t+=st0;}
   acc[0]+=c.x;acc[1]+=c.y;acc[2]+=c.z;acc[3]+=1-T;}
  float*o=&out[((size_t)yo*ow+xo)*4];for(int k=0;k<4;k++)o[k]=acc[k]/sp;}
 // the grain of the quantum world: each point is one place where an electron could be met, drawn at random from the density itself. Points live for about two seconds and come and go softly.
 pts.assign((size_t)ow*oh*3,0.f);if(p.npt>0&&p.ptK>0){struct Tab{float r[513];};Tab tab[3];for(int e=0;e<3;e++){std::vector<double>c(4001,0);float Rm=EL[e].a*11.5f;for(int i=1;i<=4000;i++){float r=Rm*(i-.5f)/4000;c[i]=c[i-1]+r*r*shape(EL[e],r*r);}int k=0;for(int i=0;i<=512;i++){double q=c[4000]*i/512*.9995;while(k<4000&&c[k]<q)k++;tab[e].r[i]=Rm*k/4000;}}
  std::vector<VF>buf(nt);float K=w/P.W*P.D,sc=w/3840.f,E0=p.ptK*sc*sc;const float LT=2.3f;
  #pragma omp parallel num_threads(nt)
  {VF&B=buf[omp_get_thread_num()];B.assign((size_t)ow*oh*3,0.f);
   #pragma omp for schedule(dynamic,1) collapse(2)
   for(int a=0;a<na;a++)for(int ch=0;ch<32;ch++){const float*q=at+a*8;if(q[4]<=0)continue;int e=(int)q[3];float S=K/(P.D-q[2]),X=(q[0]*cr-q[1]*sr)*S,Y=(q[0]*sr+q[1]*cr)*S,m=.2f*S;if(fabsf(X)>w*.5f+m||fabsf(Y)>h*.5f+m)continue;int n=(int)(p.npt*(e==0?1.f:e==1?1.25f:.22f)/32);
    for(int i=0;i<n;i++){int id=ch*200003+i;float life=p.t/LT+hs(id,a,600);int g=(int)floorf(life);life-=g;uint32_t rs=hu(id,a*31+g,601);float en=4*life*(1-life);en*=min(1.f,(n-i)/(.2f*n));float u=r01(rs)*512;int k=min(511,(int)u);float r=mixf(tab[e].r[k],tab[e].r[k+1],u-k),z=2*r01(rs)-1,f=r01(rs)*2*PI,s=sqrtf(1-z*z);V v{r*s*cosf(f),r*s*sinf(f),r*z};
     v=v+V{q[0],q[1],q[2]}+V{r01(rs)-.5f,r01(rs)-.5f,r01(rs)-.5f}*(.010f*life);float d=P.D-v.z;if(d<.1f*P.D)continue;float S2=K/d,x=(v.x*cr-v.y*sr)*S2+w*.5f-.5f-P.ox,y=-(v.x*sr+v.y*cr)*S2+h*.5f-.5f-P.oy,c=P.ap*w*fabsf(P.df/d-1);const bool B1=i%23==0,B2=i%311==0;const float cm=B2?46*sc+2:B1?20*sc+2:9*sc+2;if(c>cm)continue;const float s0=B2?1.9f:B1?1.25f:.85f,ew=B2?46.f:B1?6.5f:1.f;float sg=sqrtf(c*c*(B2?.45f:1.f)+max(.30f,s0*s0*sc*sc)),R=2.6f*sg;  // most points are fine; a few stand out, and out of focus they open to soft discs
     int x0=(int)ceilf(x-R),x1=(int)floorf(x+R),y0=(int)ceilf(y-R),y1=(int)floorf(y+R);x0=max(x0,0);y0=max(y0,0);x1=min(x1,ow-1);y1=min(y1,oh-1);if(x0>x1||y0>y1)continue;
     float rh=C.rho(v),lq=log10f(rh+1e-6f),Tr=C.co(C.Tc,v);float br=E0*ew*en*q[4]*(.35f+.65f*Tr)*sm(cm,cm*.45f,c)*(.5f+1.0f*r01(rs))/(2*PI*sg*sg);br*=sm(.0005f,.007f,r);V col=ramp(p,lq+.15f+.35f*(r01(rs)-.5f))*br;float k2=-.5f/(sg*sg);
     for(int yy=y0;yy<=y1;yy++){float ey=expf(k2*(yy-y)*(yy-y));float*o=&B[((size_t)yy*ow+x0)*3];for(int xx=x0;xx<=x1;xx++,o+=3){float g2=ey*expf(k2*(xx-x)*(xx-x));o[0]+=col.x*g2;o[1]+=col.y*g2;o[2]+=col.z*g2;}}}}}
  #pragma omp parallel for num_threads(nt)
  for(size_t i=0;i<(size_t)ow*oh;i++)for(auto&B:buf)if(!B.empty())for(int k=0;k<3;k++)pts[i*3+k]+=B[i*3+k];}}
