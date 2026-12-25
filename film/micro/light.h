// The light and the picture. Every point of the frame sends out spp rays through the lens; each hit gets the key with a soft shadow, the sky or one bounce, and the light that comes through from behind.
struct World{const Par&P;const Scene&S;const Field*F;const Mat*M;V kx,ky;
 V sky(V d)const{float u=d.z;return u>0?mixv(P.skyMid,P.skyUp,sqrtf(u)):mixv(P.skyMid,P.skyLow,sqrtf(-u));}
 bool shadow(V o,V d,float tmax,uint32_t rs)const{Hit h;if(trace(S,P,o,d,tmax,h,rs,true))return true;if(F&&(P.aS>.999f||(hu(77,(int)rs,9)&0xffff)*(1.f/65536)<P.aS)){float t;return F->hit(F->toG(o,P.zS),F->dirG(d),tmax/F->px,t);}return false;}
 V keyRay(float a,float b)const{float r=P.keySoft*sqrtf(a),f=b*2*PI;return nrm(P.keyDir+kx*(r*cosf(f))+ky*(r*sinf(f)));}};
static inline void basis(V n,V&a,V&b){a=nrm(cross(fabsf(n.z)<.9f?V{0,0,1}:V{1,0,0},n));b=cross(n,a);}
static inline V cosray(V n,float a,float b){V x,y;basis(n,x,y);float r=sqrtf(a),f=b*2*PI;return nrm(x*(r*cosf(f))+y*(r*sinf(f))+n*sqrtf(max(0.f,1-a)));}
struct Surf{V p,n,c,thin;float spec,glow;bool skin;float dist;V emit;};
static void matSurf(const World&W,const Hit&h,V o,V d,Surf&s,bool fine){const Scene&S=W.S;int m,id;if(h.prim<S.nI){m=S.I[h.prim].mat;id=S.I[h.prim].id;}else{const Seg&q=S.S[h.prim-S.nI];m=q.mat;id=q.id;}const Mat&M=W.M[m];s.p=o+d*h.t;s.n=h.n;s.skin=false;s.dist=h.t;s.emit={0,0,0};
 float v=hs(id,3,71)-.5f,v2=hs(id,4,71)-.5f;s.c=M.c*(1+.20f*v);s.c.y*=1+.07f*v2;s.c.z*=1+.05f*v2;s.thin=M.thin;s.spec=M.spec;s.glow=M.glow;
 if(fine&&M.grain>0&&h.t*W.P.W/(W.P.D*W.P.w)<M.gs*.7f){V q=h.loc*(1/M.gs);float g=n3(q,id&15)+.6f*n3(q*2.2f,(id&15)+3)+.4f*n3(q*4.7f,(id&15)+5);s.c=s.c*(1+M.grain*g);float e=.35f;V b{n3(q*2.2f+V{e,0,0},1)-n3(q*2.2f-V{e,0,0},1),n3(q*2.2f+V{0,e,0},1)-n3(q*2.2f-V{0,e,0},1),n3(q*2.2f+V{0,0,e},1)-n3(q*2.2f-V{0,0,e},1)};s.n=nrm(s.n+b*(M.grain*.55f));if(dot(s.n,d)>0)s.n=nrm(s.n-d*(1.02f*dot(s.n,d)));}}
static void skinSurf(const World&W,V og,V dg,float t,Surf&s,bool full){const Field&F=*W.F;const Par&P=W.P;V g=og+dg*t;V n=F.normal(g.x,g.y);s.n=F.dirW(n);s.skin=true;s.dist=t*F.px;int i=(int)cl(g.x+.5f,0,F.w-1),j=(int)cl(g.y+.5f,0,F.h-1);const uint8_t*a=&F.A[((size_t)j*F.w+i)*4];float tone=a[1]/255.f-.5f,rd=a[2]/255.f,e=a[0]/25.f;s.spec=.055f;s.emit={0,0,0};
 s.c=P.skinC*(1+.07f*tone);s.thin=P.skinC;s.glow=.25f;if(a[3]==1){s.c={.80f,.58f,.55f};s.glow=.15f;return;}if(a[3]==2){s.c={.93f,.80f,.55f};s.thin={1.f,.90f,.70f};s.glow=.35f;s.spec=.02f;return;}
 if(a[3]==3){s.c=s.c*V{1.03f,1.005f,.955f};s.spec=.085f;}if(!full)return;float u,v;F.uv(g.x,g.y,u,v);
 // what lies under the clear cuticle: light from below comes up through the sap with its pigment; seen through the bent ray, so the inside shifts against the surface
 float depth=5.5f;V r=dg;float bend=.62f;float gx=-n.x*.25f+r.x*bend,gy=-n.y*.25f+r.y*bend;float X=gx*depth,Y=gy*depth,du=X*F.ca+Y*F.sa,dv=-X*F.sa+Y*F.ca;Cell c=cell(u+du,v+dv);float in=sm(.4f,4.2f,c.e);
 float path=in*(6.f+1.15f*min(c.e,8.f)),dn=.75f+.5f*hs(c.id,8,5);V ab{expf(-path*P.skinIn.x*dn),expf(-path*P.skinIn.y*dn),expf(-path*P.skinIn.z*dn)};
 float k=1;{float x0=(hs(c.id,11,5)-.5f)*16,y0=(hs(c.id,12,5)-.5f)*5,dx=c.cu-x0,dy=c.cv-y0,q=sqrtf(dx*dx/9.5f+dy*dy/6.8f);k*=1-.13f*sm(1.3f,.6f,q)*in-.05f*expf(-(q-.35f)*(q-.35f)*22)*in;                                       // the nucleus, pressed to the wall by the vacuole
  const float L=4.3f;int i0=(int)floorf(c.cu/L),j0=(int)floorf(c.cv/L);for(int b=j0-1;b<=j0+1;b++)for(int a2=i0-1;a2<=i0+1;a2++)if(hs(a2,b,c.id+900)<.40f){float x=c.cu-(a2+hs(a2,b,c.id+901))*L,y=c.cv-(b+hs(a2,b,c.id+902))*L,R=.55f+.5f*hs(a2,b,c.id+903);k*=1-.26f*in*expf(-powf((x*x+y*y*1.7f)/(R*R),1.6f));} // colourless plastids
  float st=n2(c.cu*.16f+c.id%91,c.cv*.5f,905)+.6f*n2(c.cu*.42f,c.cv*1.0f+c.id%77,906);k*=1-.20f*in*expf(-st*st*30);k*=1+.06f*n2(c.cu*.9f+c.id%53,c.cv*.9f,907);}                         // thin strands of living cell across the vacuole
 float wall=1-.24f*sm(1.5f,.2f,c.e);s.emit=P.back*ab*(k*wall*(.86f+.14f*n.z)*(1-.10f*rd));if(P.vein>0){float vn=veins(u,v)*P.vein;s.emit=s.emit*V{1-.02f*vn,1-.150f*vn,1-.095f*vn};s.c=s.c*V{1-.02f*vn,1-.150f*vn,1-.095f*vn};}}
static inline float perm(int i,uint32_t h,int spp,float g){int k=(spp&(spp-1))?i:(int)((i^(h&(spp-1))));return k*g;}
extern "C" int micro_par_size(int k){return k==0?(int)sizeof(Par):k==1?(int)sizeof(HP):k==2?(int)sizeof(Inst):k==3?(int)sizeof(Seg):(int)sizeof(Mat);}
extern "C" void micro_render(const Par*pp,const HP*hp,const float*at,int na,const float*bo,int nb,const Inst*I,int nI,const Seg*Sg,int nS,const Mat*M,float*img,double*info){
 const Par&P=*pp;int w=P.w,h=P.h;double c0=omp_get_wtime();Scene S;S.I=I;S.nI=nI;S.S=Sg;S.nS=nS;build(S);double c1=omp_get_wtime();std::unique_ptr<Field>F;float asp=(float)h/w;
 if(P.aS>0){float dS=max(P.D,P.D1)-P.zS,rl=P.relief*1.3e3f+1500,mx=min(rl*.52f,dS*.35f),my=min(rl*.40f,dS*.35f),Ws=dS*P.W/P.D*1.03f;F.reset(new Field);F->make(P,((float)P.ox/w-.5f)*Ws-mx,-((float)(P.oy+P.oh)/h-.5f)*Ws*asp-my,((float)(P.ox+P.ow)/w-.5f)*Ws+mx,-((float)P.oy/h-.5f)*Ws*asp+my,P.skinPx,P.nt);}
 double c2=omp_get_wtime();VF H;if(hp->bright>0){cloud(P,*hp,at,na,bo,nb,H);if(hp->grainK<1)for(auto&v:H)v*=hp->grainK;}double c3=omp_get_wtime();
 World W{P,S,F.get(),M,{},{}};basis(P.keyDir,W.kx,W.ky);const int spp=P.spp;VF B((size_t)P.ow*P.oh*10);const float g1=.7548776662f,g2=.5698402910f;V hvec=nrm(P.keyDir+V{0,0,1});(void)hvec;
 #pragma omp parallel for schedule(dynamic,2) num_threads(P.nt)
 for(int yo=0;yo<P.oh;yo++)for(int xo=0;xo<P.ow;xo++){int x=xo+P.ox,y=yo+P.oy;V acc{0,0,0};uint32_t rs=hu(x,y,P.seed*977+3);float o[12];for(int q=0;q<12;q++){o[q]=(x&8191)*.7548776662f+(y&8191)*.5698402910f*(q&1?-1.f:1.f)+hs(q,P.seed,811)+(q>>1)*.381966f*((x*(1+q)+y*(q+3))&7);o[q]+=.45f*r01(rs);o[q]-=floorf(o[q]);}uint32_t hh[6];for(auto&q:hh)q=hu(x&3,y&3,(int)(&q-hh)*7+1);double sm1=0,sm2=0;V fa{0,0,0},fn{0,0,0};
  size_t pi=(size_t)yo*P.ow+xo;float ha=H.empty()?0:H[pi*4+3];int ns=ha>.995f?max(1,spp/8):spp;
  for(int s=0;s<ns;s++){if(s==4&&ns>=8&&sm2*.25-sm1*sm1*.0625<.0009*sm1*sm1*.0625+.00002){ns=4;break;}auto D2=[&](int k,float&a,float&b){float q=perm(s,hh[k],spp,1.f);a=o[2*k]+q*g1;b=o[2*k+1]+q*g2;a-=floorf(a);b-=floorf(b);};float a,b,c,d,e,f,g,k,m,q2,r,r2;a=.5f+s*g1;b=.5f+s*g2;a-=floorf(a);b-=floorf(b);a=(a-.5f)*1.5f+.5f;b=(b-.5f)*1.5f+.5f;D2(1,c,d);D2(2,e,f);D2(3,g,k);D2(4,m,q2);D2(5,r,r2);uint32_t ry=hu(x,y,s*613+P.seed*7+5)>>4;ry=(ry&~0xffffu)|(uint32_t)(f*65535.f);
   float tt=(e-.5f)*P.shut,WW=P.W*powf(P.W1/P.W,tt),DD=P.D*powf(P.D1/P.D,tt),ro=P.roll+(P.roll1-P.roll)*tt,cr=cosf(ro),sr=sinf(ro);float X=((x+a)/w-.5f)*WW,Y=-((y+b)-h*.5f)/w*WW;V dir{X*cr+Y*sr,-X*sr+Y*cr,-DD};float df=P.df*DD/P.D,A=2*P.ap*WW*df/DD,lr=A*sqrtf(c),la=d*2*PI;V O{lr*cosf(la),lr*sinf(la),DD};V T=V{0,0,DD}+dir*(df/DD);dir=nrm(T-O);
   float vg=cl(hypotf((x+.5f)/w-.5f,((y+.5f)-h*.5f)/w*1.2f)/.62f);V fog=mixv(P.fogC,P.fogE,vg*vg*(3-2*vg));Hit ht;bool hit=trace(S,P,O,dir,1e9f,ht,ry,false);Surf sf;float ts=1e30f;bool sk=false;V og,dg;
   if(F&&(P.aS>.999f||(hu(77,(int)ry,9)&0xffff)*(1.f/65536)<P.aS)){og=F->toG(O,P.zS);dg=F->dirG(dir);if(F->hit(og,dg,(hit?ht.t:1e30f)/F->px,ts))sk=true;}
   auto put=[&](V c,V al,V nn){acc=acc+c;fa=fa+al;fn=fn+nn;float q=(c.x+c.y+c.z)/(al.x+al.y+al.z+.06f);sm1+=q;sm2+=(double)q*q;};if(!hit&&!sk){put(fog,fog,dir*-1);continue;}if(sk){skinSurf(W,og,dg,ts,sf,true);sf.p=O+dir*(ts*F->px);}else matSurf(W,ht,O,dir,sf,true);
   float dist=sf.dist,tr=expf(-max(0.f,dist-P.fog0)/P.fogL);if(tr<.012f){put(fog,fog,dir*-1);continue;}
   float eps=sf.skin?F->px*.6f:max(.012f,dist*2.5e-5f);if(!sf.skin&&ht.prim<S.nI)eps=max(eps,.2f*GR[I[ht.prim].g]->vx*I[ht.prim].s);V n=sf.n,po=sf.p+n*eps;V L=W.keyRay(g,k);float nl=dot(n,L),wr=P.wrap,li=max(0.f,(nl+wr)/(1+wr)),sh=0;if(li>0){V ps=nl>0?po:po+n*(eps*1.0f);sh=nl>-.0f||!sf.skin?(W.shadow(ps,nl>.02f?L:nrm(L+n*(.03f-nl)),P.aoR*2.2f,ry)?0.f:1.f):0;}
   V ed=cosray(n,m,q2),E;Hit h2;float t2;bool b1=trace(S,P,po,ed,P.aoR,h2,ry,false);bool b2=false;V og2,dg2;if(F&&P.aS>.5f){og2=F->toG(po,P.zS);dg2=F->dirG(ed);b2=F->hit(og2,dg2,(b1?h2.t:P.aoR)/F->px,t2);}
   if(b2){Surf z;skinSurf(W,og2,dg2,t2,z,false);V pz=po+ed*(t2*F->px)+z.n*eps;float zl=max(0.f,(dot(z.n,P.keyDir)+wr)/(1+wr));if(zl>0){zl*=W.shadow(pz,P.keyDir,P.aoR*2,ry)?0.f:1.f;}E=z.c*(P.key*zl+W.sky(z.n)*.55f)+P.back*(.35f);}
   else if(b1){Surf z;matSurf(W,h2,po,ed,z,false);float zl=max(0.f,(dot(z.n,P.keyDir)+wr)/(1+wr));if(zl>0){if(s&1)zl*=.5f;else zl*=W.shadow(z.p+z.n*eps,P.keyDir,P.aoR*1.5f,ry)?0.f:1.f;}E=z.c*(P.key*zl+W.sky(z.n)*.55f);}
   else E=W.sky(ed);
   float nv=max(0.f,-dot(n,dir)),rim=1-nv;rim*=rim;V body=mixv(sf.c,sf.thin,cl(sf.glow*rim*1.6f));V LL=P.key*(li*sh)+E;V col=body*LL;{float q=cl((LL.x+LL.y+LL.z)*(sf.skin?.27f:.30f),.08f,1.3f);col=sf.skin?col*V{powf(q,-.12f),powf(q,.42f),powf(q,.16f)}:col*V{powf(q,-.08f),powf(q,.16f),powf(q,.04f)};}
   col=col+sf.thin*P.key*(sf.glow*.20f*rim*(.35f+.65f*sh));                                  // thin edges let the key through
   if(sf.spec>0){V hv=nrm(L-dir);float sp=powf(max(0.f,dot(n,hv)),26.f)*sf.spec*3.2f*sh+sf.spec*.35f*rim*rim;col=col+P.key*sp;}
   if(sf.skin)col=col*.74f+sf.emit;put(col*tr+fog*(1-tr),(sf.skin?body*.74f+sf.emit:body)*tr+fog*(1-tr),n);}
  float ik=1.f/ns;acc=acc*ik;fa=fa*ik;fn=fn*ik;float var=ns>1?(float)max(0.,(sm2*ik-sm1*ik*sm1*ik)/(ns-1)):1.f;float*b=&B[pi*10];b[0]=acc.x/(fa.x+.02f);b[1]=acc.y/(fa.y+.02f);b[2]=acc.z/(fa.z+.02f);b[3]=fa.x;b[4]=fa.y;b[5]=fa.z;b[6]=fn.x;b[7]=fn.y;b[8]=fn.z;b[9]=var;}
 // what is left of the sampling noise is evened out only among points that agree in colour, slope and light; fine relief and grain stay
 int ow=P.ow,oh=P.oh;{const int a=1;VF Q(B);
  #pragma omp parallel for num_threads(P.nt)
  for(int y=1;y<oh-1;y++)for(int x=1;x<ow-1;x++){size_t p=((size_t)y*ow+x)*10;for(int k=0;k<6;k++){float v[8];int n=0;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)if(i||j)v[n++]=B[p+((ptrdiff_t)j*ow+i)*10+k];std::sort(v,v+8);Q[p+k]=cl(B[p+k],v[a],v[7-a]);}}
  B.swap(Q);} // a lone point far from all its neighbours is chance, not detail
 for(int pass=0;pass<P.clean;pass++){VF Q(B.size());int st=1+pass;
  #pragma omp parallel for schedule(dynamic,8) num_threads(P.nt)
  for(int y=0;y<oh;y++)for(int x=0;x<ow;x++){const float*p=&B[((size_t)y*ow+x)*10];float*o=&Q[((size_t)y*ow+x)*10];float v=0,vw=0;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){int X=min(max(x+i,0),ow-1),Y=min(max(y+j,0),oh-1);v+=B[((size_t)Y*ow+X)*10+9];vw++;}v/=vw;float ks=1.f/(2.2f*2.2f*v*2+1e-5f);float s[6]={0,0,0,0,0,0},w=0,w2=0;float la=p[3]+p[4]+p[5];
   for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){int X=x+i*st,Y=y+j*st;if(X<0||Y<0||X>=ow||Y>=oh)continue;const float*q=&B[((size_t)Y*ow+X)*10];float dc=0,dn=0,da=0;for(int k=0;k<3;k++){float a=q[k]-p[k];dc+=a*a;a=q[6+k]-p[6+k];dn+=a*a;a=q[3+k]-p[3+k];da+=a*a;}
    float e=dc*ks*.33f+dn*22.f+da*(9.f/(la*la*.02f+.0004f))*.06f+(i*i+j*j)*.16f;if(e>8)continue;float wt=expf(-e);w+=wt;w2+=wt*wt*q[9];for(int k=0;k<6;k++)s[k]+=wt*q[k];}
   for(int k=0;k<6;k++)o[k]=s[k]/w;for(int k=0;k<3;k++)o[3+k]=mixf(p[3+k],o[3+k],.75f);o[6]=p[6];o[7]=p[7];o[8]=p[8];o[9]=w2/(w*w);}
  B.swap(Q);}
 #pragma omp parallel for num_threads(P.nt)
 for(size_t i=0;i<(size_t)ow*oh;i++){const float*b=&B[i*10];float c[3];for(int k=0;k<3;k++)c[k]=b[k]*(b[3+k]+.02f);if(!H.empty()){const float*q=&H[i*4];for(int k=0;k<3;k++)c[k]=c[k]*(1-q[3])+q[k];}for(int k=0;k<3;k++)img[i*3+k]=c[k];}
 double c4=omp_get_wtime();info[0]=c1-c0;info[1]=c2-c1;info[2]=c3-c2;info[3]=c4-c3;info[4]=(double)S.N.size();}
