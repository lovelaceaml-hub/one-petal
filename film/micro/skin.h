// The petal surface: cells, folds of the cuticle, wax, a little dust and pollen, as one relief. Micrometres in, micrometres out.
// The cell lattice is the one of film/bloom/skin.cpp, number for number, so both sides of the join show the same cells.
static const int NI=100,NJ=270;static const float LU=47.f,LV=17.4f,TU=NI*LU,TV=NJ*LV;
static inline int wr(int i,int n){i=((i%n)+n)%n;return i>=(n+1)/2?i-n:i;}
static inline float n2w(float x,float y,int s,int pu,int pv){float X=floorf(x),Y=floorf(y),u=x-X,v=y-Y;int i=(int)X,j=(int)Y;u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);
 int i0=wr(i,pu),i1=wr(i+1,pu),j0=wr(j,pv),j1=wr(j+1,pv);float a=hs(i0,j0,s),b=hs(i1,j0,s),c=hs(i0,j1,s),d=hs(i1,j1,s);return 2*((a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v)-1;}
static inline float NW(float u,float v,float lu,float lv,int s){int pu=max(1,(int)lroundf(TU/lu)),pv=max(1,(int)lroundf(TV/lv));return n2w(u/TU*pu,v/TV*pv,s,pu,pv);}
static inline void cellpt(int i,int j,float&a,float&b){int I=wr(i,NI),J=wr(j,NJ);a=i+.5f*(j&1)+.5f+.52f*(hs(I,J,101)-.5f);b=j+.5f+.34f*(hs(I,J,102)-.5f);}
struct Cell{float e,cu,cv,tone;int id;};
static Cell cell(float u,float v){float U=u+4.5f*NW(u,v,70,40,111)+.9f*NW(u,v,9,8,112),W=v+3.0f*NW(u,v,85,45,113)+.75f*NW(u,v,10,7,114);
 float a=U/LU+1.f,b=W/LV+1.5f;int j0=(int)floorf(b);float px[15],py[15];int id[15],n=0,m=0;float best=1e9;
 for(int j=j0-1;j<=j0+1;j++){int i0=(int)floorf(a-.5f*(j&1));for(int i=i0-2;i<=i0+2;i++){cellpt(i,j,px[n],py[n]);id[n]=(int)(hu(wr(i,NI),wr(j,NJ),103)&0xffff);float dx=a-px[n],dy=b-py[n],d=dx*dx+dy*dy;if(d<best){best=d;m=n;}n++;}}
 const float K=1.5f,ec=expf(-12/K);float acc=ec;for(int q=0;q<n;q++)if(q!=m){float nx=px[q]-px[m],ny=py[q]-py[m];float f=(px[q]+px[m])*.5f*nx+(py[q]+py[m])*.5f*ny-a*nx-b*ny,g=sqrtf(nx*nx/(LU*LU)+ny*ny/(LV*LV)),e=f/g;if(e<12)acc+=expf(-e/K)-ec;}
 return{max(0.f,-K*logf(acc)),(a-px[m])*LU,(b-py[m])*LV,hs(id[m],1,5),id[m]};}
// Folds of the cuticle. Many small wave packets, each nearly in step with its neighbours: where they fall out of step a fold ends or forks, as real ones do.
static float folds(float u,float v,float pr,float jit,float&mag,int s){const float C=2.9f*pr,sg=1.45f*pr;int i0=(int)floorf(u/(C*1.7f)),j0=(int)floorf(v/C);struct Ke{int i,j,s;float pr,cx[27],cy[27],fx[27],fy[27],ph[27];};static thread_local Ke ca[4]={{0,0,-1},{0,0,-1},{0,0,-1},{0,0,-1}};Ke&K=ca[(s/20)&3];float*cx=K.cx,*cy=K.cy,*fx=K.fx,*fy=K.fy,*ph=K.ph;
 if(K.s!=s||K.i!=i0||K.j!=j0||K.pr!=pr){K.i=i0;K.j=j0;K.s=s;K.pr=pr;int n=0;
 for(int j=j0-1;j<=j0+1;j++)for(int i=i0-1;i<=i0+1;i++)for(int k=0;k<3;k++){float x=(i+hs(i,j,s+k*5))*C*1.7f,y=(j+hs(i,j,s+k*5+1))*C;float w=1.9f*n2(x*(1/19.f)/pr,y*(1/9.f)/pr,s+91)+.75f*n2(x*(1/6.5f)/pr,y*(1/3.6f)/pr,s+92),e=.4f*pr;
   float dw=(1.9f*(n2((x+e)*(1/19.f)/pr,y*(1/9.f)/pr,s+91)-n2(x*(1/19.f)/pr,y*(1/9.f)/pr,s+91))+.75f*(n2((x+e)*(1/6.5f)/pr,y*(1/3.6f)/pr,s+92)-n2(x*(1/6.5f)/pr,y*(1/3.6f)/pr,s+92)))/e;
   float t=dw*pr;cx[n]=x;cy[n]=y;float l=1/(pr*sqrtf(1+t*t));fx[n]=t*l;fy[n]=l;ph[n]=y/pr+w+jit*(hs(i,j,s+k*5+2)-.5f);n++;}}
 float S=0,Cc=0,A=0;const float iu=.5f/(sg*sg*2.6f),iv=.5f/(sg*sg),icu=1/(C*C*2.89f),icv=1/(C*C);
 #pragma omp simd reduction(+:S,Cc,A)
 for(int q=0;q<27;q++){float x=u-cx[q],y=v-cy[q],p=max(0.f,1-x*x*icu),q2=max(0.f,1-y*y*icv),w=expf(-x*x*iu-y*y*iv)*p*p*q2*q2,a=2*PI*(ph[q]+x*fx[q]+y*fy[q]);S+=w*sinf(a);Cc+=w*cosf(a);A+=w;}
 float m=sqrtf(S*S+Cc*Cc);mag=m/max(A,1e-6f);return m>1e-9f?Cc/m:0;}
// loose grains: rounded, a little angular, of one size class L
static float grains(float u,float v,float L,float p,int s,float flat){int i0=(int)floorf(u/L),j0=(int)floorf(v/L);float b=0;for(int j=j0-1;j<=j0+1;j++)for(int i=i0-1;i<=i0+1;i++){float on=p-hs(i,j,s);if(on<=0)continue;float x=u-(i+hs(i,j,s+1))*L,y=v-(j+hs(i,j,s+2))*L;
  float a=hs(i,j,s+3)*6.283f,ca=cosf(a),sa=sinf(a),h=hs(i,j,s+4),r=L*(.15f+.25f*h*h)*sm(-.02f,.14f,on)*(on<.02f?on*50.f:1.f),as=1+1.0f*hs(i,j,s+5)*hs(i,j,s+6);float X=(x*ca+y*sa)/(r*as),Y=(y*ca-x*sa)/r;float an=fabsf(X)*.35f+fabsf(Y)*.35f,q=X*X+Y*Y;if(q>1.6f)continue;q=mixf(q,(X*X*X*X+Y*Y*Y*Y)*1.0f+an*.25f,.45f);q*=1+.25f*n2(x/r*1.7f+i*3,y/r*1.7f+j*5,s+7);
  if(q<1)b=max(b,r*flat*(q<.0f?1:sqrtf(1-q))*(.7f+.6f*hs(i,j,s+8)));}return b;}
static float nod(float u,float v,float L,int s){float x=u/L,y=v/L,x1=x,y1=y;x+=.20f*n2(x1*1.9f,y1*1.9f,s+40)+.07f*n2(x1*5.3f,y1*5.3f,s+41);y+=.20f*n2(x1*1.9f+7,y1*1.9f,s+42)+.07f*n2(x1*5.3f+7,y1*5.3f,s+43);int i0=(int)floorf(x),j0=(int)floorf(y);float b=0;for(int j=j0-1;j<=j0+1;j++)for(int i=i0-1;i<=i0+1;i++){uint32_t h=hu(i,j,s);float dx=x-i-.12f-(h&1023)*(.76f/1023),dy=y-j-.12f-((h>>10)&1023)*(.76f/1023),r=.42f+.48f*((h>>20)&1023)*(1.f/1023),q=1-(dx*dx+dy*dy)/(r*r);if(q>0){float e=r*q*sqrtf(q);e*=e;b+=e*e;}}return sqrtf(sqrtf(b+1e-9f))*L;}
struct SkO{float h;uint8_t e,tone,ridge,kind;};
static SkO skin(float u,float v,float px,float relief,float pol){ // px: size of one picture point in um. relief: how high the domes stand
 Cell c=cell(u,v);float er=c.e*c.e/(c.e+.55f),x=cl(er/9.2f),q=1-(1-x)*(1-x);float dome=relief*(.86f+.28f*hs(c.id,2,5))*(.45f*q+.55f*sqrtf(q+.014f)-.065f);
 float h=dome+.5f*n2(u*(1/11.f),v*(1/6.f),131)*sm(0.f,5.f,c.e);float pr=1.08f+.10f*n2(u*(1/60.f),v*(1/40.f),132)*0;float mag,ang=(hs(c.id,14,5)-.5f)*.50f,fu=c.cu*cosf(ang)+c.cv*sinf(ang)+(c.id%97)*31.f,fv=c.cv*cosf(ang)-c.cu*sinf(ang)+(c.id%89)*29.f,co=folds(fu,fv+.05f*n2(u*.9f,v*.9f,133),pr,.70f,mag,300);
 float fd=expf(-2.2f*px*px/(pr*pr)*6);float rm=sm(.15f,2.6f,c.e)*(.80f+.25f*n2(u*.13f,v*.21f,124))*(.35f+.65f*sm(.05f,.45f,mag));
 float am=.40f*(.75f+.5f*hs(c.id,7,5));float cr=.5f+.5f*co;cr=cr*sqrtf(sqrtf(cr+1e-6f));                    // rounded crest, open valley
 // short cross wrinkles that tie neighbouring folds together
 float wr2=0;if(px<.12f){float m2,c2=folds(v*1.0f+.35f*u+17,u*.8f-.1f*v,.62f,1.6f,m2,340);wr2=.026f*(.5f+.5f*c2)*sm(.2f,.7f,m2)*(1-.6f*cr)*expf(-px*px*90);}
 h+=rm*(am*(.40f+(cr-.40f)*fd)+wr2);
 int kind=0;float g=0;const float pa=.5f+.5f*n2(u*.31f+5,v*.37f,151),pb=.5f+.5f*n2(u*.9f,v*1.1f,152);                                   // wax grains, in patches
 float wu=u+.05f*n2(u*6.1f,v*6.7f,153)+.018f*n2(u*17.f,v*19.f,154),wv=v+.05f*n2(u*6.3f+9,v*6.5f,155)+.018f*n2(u*18.f+5,v*17.f,156);        // ragged outlines
 if(px<.16f)g=max(g,grains(wu,wv,.50f,.04f+.22f*pa*pb,400,.55f)*sm(.16f,.05f,px));
 if(px<.06f)g=max(g,grains(wu,wv,.215f,.10f+.70f*pa*pb,1420,.60f)*sm(.06f,.02f,px));
 if(px<.025f)g=max(g,grains(wu,wv,.098f,.10f+.75f*pb*pb,440,.65f)*sm(.025f,.008f,px));
 if(px<.012f)g=max(g,.9f*grains(u,v,.047f,.22f+.35f*pa,460,.65f)*sm(.012f,.004f,px));
 h+=g;float ro=(.60f+.50f*n2(u*2.3f,v*2.9f,157))*(1-.45f*cr*rm)+.25f*sm(0.f,.03f,g);if(g>.006f)kind=3;
 if(px<.12f)h+=.16f*(.5f+.5f*pa)*nod(wu,wv,.31f,469)*sm(.12f,.05f,px);if(px<.045f)h+=.30f*ro*nod(wu,wv,.105f,470)*sm(.045f,.014f,px);if(px<.02f)h+=.42f*ro*nod(wu+3,wv,.041f,471)*sm(.02f,.006f,px);if(px<.008f)h+=.50f*nod(u,v,.0165f,472)*sm(.008f,.0025f,px);if(px<.0032f)h+=.45f*nod(u+u*.1f,v,.0066f,473)*sm(.0032f,.001f,px);
 float l=.45f;for(int o=0;o<9&&l>2.2f*px;o++,l*=.52f)h+=(o<2?.075f:.105f)*l*n2(u/l+o*13,v/l-o*7,160+o)*sm(2.2f,5.f,l/px);                                        // the uneven cuticle itself, down to a few nanometres
 {const float L=21;int i0=(int)floorf(u/L),j0=(int)floorf(v/L);for(int j=j0-1;j<=j0+1;j++)for(int i=i0-1;i<=i0+1;i++)if(hs(i,j,500)<.42f){float dx=u-(i+hs(i,j,501))*L,dy=v-(j+hs(i,j,502))*L;if(fabsf(dx)+fabsf(dy)>7||(i+hs(i,j,501))*(i+hs(i,j,501))*L*L+(j+hs(i,j,502))*(j+hs(i,j,502))*L*L<49)continue; // dust, none on the axis
   float hh=hs(i,j,503),r=.28f+1.5f*hh*hh*hh,ro=hs(i,j,504)*6.3f,X=(dx*cosf(ro)+dy*sinf(ro))/(r*(1+.25f*hs(i,j,505))),Y=(dy*cosf(ro)-dx*sinf(ro))/r,q=X*X+Y*Y;if(q>2.5f)continue;q*=1+.38f*n2(X*1.5f+i*9,Y*1.5f+j*7,1506)+.16f*n2(X*4.3f+i*5,Y*4.3f+j*3,1507);
   if(q<1){float b=r*(1.25f*sqrtf(1-q)+.34f*n2(X*2.6f+i,Y*2.6f+j,507)+.10f*n2(X*8.f+i,Y*8.f+j,508)+.05f*n2(X*19.f,Y*19.f+j,509));if(b>0){h+=b;kind=1;}}}}
 return{h,(uint8_t)cl(c.e*25.f,0,255),(uint8_t)(c.tone*255),(uint8_t)(cr*rm*220),(uint8_t)kind};}
static float veins(float u,float v){float r=0;const float P=330;float vv=v+70*n1(u*(1/900.f),0,141)+16*n1(u*(1/260.f),1,142);
 for(int s=0;s<2;s++){float a=s?vv+u*.20f+120:vv,q=s?P*1.9f:P;int j0=(int)floorf(a/q);for(int j=j0-1;j<=j0+1;j++){float c=(j+.5f+.45f*(hs(j,s,143)-.5f))*q+22*n1(u*(1/420.f)+j*7,j,144+s),d=a-c,wd=(s?11.f:15.f)*(1+.5f*hs(j,s,146));
   float st=(.55f+.45f*hs(j,s,147))*(s?.6f*sm(-.25f,.35f,n1(u*(1/700.f)+j*3,j,148)):1.f);r=max(r,st*expf(-.5f*d*d/(wd*wd)));}}return r;}
// cherry pollen: a grain of 37 x 26 um with three furrows from tip to tip and a finger print of fine ribs, as a distance grid in um
extern "C" int micro_pollen(float vx,int nt){auto G=std::make_unique<Grid>();const float a=18.6f,b=12.9f;V hi{a+1.2f,b+1.2f,b+1.2f};G->per=false;G->vx=vx;G->ivx=1/vx;G->o=G->lo=hi*-1;G->hi=hi;G->nx=(int)ceilf(2*hi.x/vx)+1;G->ny=G->nz=(int)ceilf(2*hi.y/vx)+1;G->d.resize((size_t)G->nx*G->ny*G->nz);
 #pragma omp parallel for schedule(dynamic,2) num_threads(nt)
 for(int k=0;k<G->nz;k++)for(int j=0;j<G->ny;j++)for(int i=0;i<G->nx;i++){V p=G->o+V{i*vx,j*vx,k*vx};float X=p.x/a,q=sqrtf(X*X+(p.y*p.y+p.z*p.z)/(b*b)),rad=hypotf(p.y,p.z),an=atan2f(p.z,p.y),d=(q-1)*b*(.72f+.28f*(1-X*X>0?sqrtf(max(0.f,1-X*X)):0));
  if(d>-3.5f&&d<1.2f){float f=0;for(int c=0;c<3;c++){float t=an-(1.1f+c*2.0944f);t-=2*PI*floorf(t/(2*PI)+.5f);float w=t*max(rad,2.f);f=max(f,expf(-w*w/(1.0f+1.1f*max(0.f,1-X*X)))*sm(.97f,.70f,fabsf(X)));}
   float m,S=an*b*(.55f+.45f*sqrtf(max(0.f,1-X*X))),wv=folds(p.x*.95f+2.5f*n2(an*1.1f+7,X*2.3f,520),S+2.0f*n2(X*2.0f,an*.9f+3,521),.66f,.95f,m,360);d+=2.4f*f-(1-.92f*f)*(.34f*sm(.02f,.3f,m)*(wv*.5f+.5f)-.16f*sm(.45f,.8f,n3(p*2.1f,33))*(1-wv)*.5f+.03f*n3(p*2.3f,31)+.30f*n3(p*.16f,32));}
  G->d[((size_t)k*G->ny+j)*G->nx+i]=d*.8f;}
 GR.push_back(std::move(G));return (int)GR.size()-1;}
extern "C" float micro_height(float u,float v,float relief){return skin(u,v,.05f,relief,0).h-skin(1.6f,.8f,.0002f,relief,0).h;}
extern "C" void micro_cells(const float*uv,int n,int*id,float*e){for(int i=0;i<n;i++){Cell s=cell(uv[2*i],uv[2*i+1]);id[i]=s.id;e[i]=s.e;}} // for the size check only
// ------------------------------------------------------------------ the relief as a grid that turns with the picture; heights in grid steps, with a pyramid of the highest points
struct Field{int w,h;float px,x0,y0,cr,sr,ca,sa,su,sv,h0,top;VF H;std::vector<uint8_t>A;std::vector<VF>M;std::vector<int>mw,mh;
 inline float at(float x,float y)const{x=cl(x,0,w-1.001f);y=cl(y,0,h-1.001f);int i=(int)x,j=(int)y;x-=i;y-=j;const float*a=&H[(size_t)j*w+i],*b=a+w;return (a[0]+(a[1]-a[0])*x)*(1-y)+(b[0]+(b[1]-b[0])*x)*y;}
 void uv(float gx,float gy,float&u,float&v)const{float X=(x0+gx*px)*1e-3f,Y=(y0+gy*px)*1e-3f;u=X*ca+Y*sa+su;v=-X*sa+Y*ca+sv;}
 void make(const Par&p,float xa,float ya,float xb,float yb,float step,int nt){px=step;w=(int)((xb-xa)/px)+2;h=(int)((yb-ya)/px)+2;x0=xa;y0=ya;cr=cosf(p.roll);sr=sinf(p.roll);float A0=(35-90)*PI/180+p.roll;ca=cosf(A0);sa=sinf(A0);su=p.sx;sv=p.sy;H.resize((size_t)w*h);A.resize((size_t)w*h*4);
  float pu=px*1e-3f,sc=1/pu;h0=0;h0=skin(su,sv,.0002f,p.relief,0).h;float tp=-1e9f;
  #pragma omp parallel for schedule(dynamic,8) num_threads(nt) reduction(max:tp)
  for(int j=0;j<h;j++)for(int i=0;i<w;i++){float u,v;uv(i,j,u,v);SkO s=skin(u,v,p.skinPx*1e-3f,p.relief,p.pol);size_t o=(size_t)j*w+i;H[o]=(s.h-h0)*sc;tp=max(tp,H[o]);uint8_t*q=&A[o*4];q[0]=s.e;q[1]=s.tone;q[2]=s.ridge;q[3]=s.kind;}
  top=tp+.01f;M.clear();mw.clear();mh.clear();int W=w-1,Q=h-1;M.emplace_back((size_t)W*Q);mw.push_back(W);mh.push_back(Q);
  #pragma omp parallel for num_threads(nt)
  for(int j=0;j<Q;j++)for(int i=0;i<W;i++){const float*a=&H[(size_t)j*w+i];M[0][(size_t)j*W+i]=max(max(a[0],a[1]),max(a[w],a[w+1]));}
  while(W>1||Q>1){int W2=(W+1)/2,Q2=(Q+1)/2;const VF&S=M.back();VF D((size_t)W2*Q2);for(int j=0;j<Q2;j++)for(int i=0;i<W2;i++){int i1=min(2*i+1,W-1),j1=min(2*j+1,Q-1);D[(size_t)j*W2+i]=max(max(S[(size_t)2*j*W+2*i],S[(size_t)2*j*W+i1]),max(S[(size_t)j1*W+2*i],S[(size_t)j1*W+i1]));}M.push_back(std::move(D));W=W2;Q=Q2;mw.push_back(W);mh.push_back(Q);}}
 V toG(V o,float zS)const{return{(o.x*cr-o.y*sr-x0)/px,(o.x*sr+o.y*cr-y0)/px,(o.z-zS)/px};} V dirG(V d)const{return{d.x*cr-d.y*sr,d.x*sr+d.y*cr,d.z};} V dirW(V d)const{return{d.x*cr+d.y*sr,-d.x*sr+d.y*cr,d.z};}
 bool hit(V o,V d,float tmax,float&th)const{float t=0;if(o.z>top){if(d.z>=0)return false;t=(top-o.z)/d.z;}float ix=1/(fabsf(d.x)<1e-9f?1e-9f:d.x),iy=1/(fabsf(d.y)<1e-9f?1e-9f:d.y);int L=min(3,(int)M.size()-1);const float W=w-1,Q=h-1;
  if(L<(int)M.size()-1&&t>0)L=min((int)M.size()-1,5);
  for(int it=0;it<900;it++){if(t>tmax)return false;float x=o.x+d.x*t,y=o.y+d.y*t,z=o.z+d.z*t;if(x<0||y<0||x>=W||y>=Q||(z>top&&d.z>=0))return false;int i=(int)x>>L,j=(int)y>>L;float s=(float)(1<<L);
   float tx=((d.x>0?(i+1)*s:i*s)-o.x)*ix,ty=((d.y>0?(j+1)*s:j*s)-o.y)*iy,te=max(min(tx,ty),t)+3e-4f;float ze=o.z+d.z*te;
   if(min(z,ze)>M[L][(size_t)j*mw[L]+i]){t=te;if(L<(int)M.size()-1&&L<9)L++;continue;}if(L>0){L--;continue;}
   float f0=z-at(x,y);if(f0<=0){th=t;return true;}float f1=ze-at(o.x+d.x*te,o.y+d.y*te);if(f1<=0){float a=t+(te-t)*f0/(f0-f1);th=a;return true;}t=te;if(L<2)L++;}
  return false;}
 V normal(float x,float y)const{float e=.75f;float gx=(at(x+e,y)-at(x-e,y))/(2*e),gy=(at(x,y+e)-at(x,y-e))/(2*e);return nrm({-gx,-gy,1});}};
