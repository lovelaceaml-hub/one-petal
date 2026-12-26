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
// Folds of the cuticle, grown by prep_folds.py: a stack of tiles, one per kind of cell, as weights of a smooth curve through the grown values (cubic B-spline), so they stay smooth at any distance
static struct Folds{int n=0,w=0,h=0;float lx,ly;VF c;
 inline float at(int k,float x,float y)const{float X=x/lx*w,Y=y/ly*h;X-=.5f;Y-=.5f;float fx=floorf(X),fy=floorf(Y);X-=fx;Y-=fy;int i=(int)fx,j=(int)fy;float a[4],b[4];auto W=[](float t,float*q){float s=1-t,t2=t*t;q[0]=s*s*s*(1/6.f);q[1]=(4-6*t2+3*t2*t)*(1/6.f);q[2]=(4-6*s*s+3*s*s*s)*(1/6.f);q[3]=t2*t*(1/6.f);};W(X,a);W(Y,b);
  const float*T=&c[(size_t)k*w*h];float r=0;int I[4];for(int q=0;q<4;q++){int z=(i-1+q)%w;I[q]=z<0?z+w:z;}for(int q=0;q<4;q++){int z=(j-1+q)%h;if(z<0)z+=h;const float*o=T+(size_t)z*w;r+=b[q]*(a[0]*o[I[0]]+a[1]*o[I[1]]+a[2]*o[I[2]]+a[3]*o[I[3]]);}return r;}}FO;
extern "C" void micro_folds(const float*c,int n,int h,int w,float lx,float ly){FO.n=n;FO.w=w;FO.h=h;FO.lx=lx;FO.ly=ly;FO.c.assign(c,c+(size_t)n*w*h);}
// The folds of one cell. Out: height 0 valley to 1 crest. A fold is as tall as it is wide, with a round back and steep sides, and the valley between is a wide trough.
static inline float crest(float q){float x=cl((q+.10f)/1.18f);return .5f*x*x*(3-2*x)+.5f*sinf(PI*.5f*x)*sm(0.f,.30f,x);}
static float cuticle(const Cell&c,float px,float&q0){int k=(int)(hu(c.id,31,7)%(uint32_t)FO.n);float r=(hs(c.id,32,7)-.5f)*.30f,cr=cosf(r),sr=sinf(r),fx=hs(c.id,33,7)<.5f?-1.f:1.f,fy=hs(c.id,34,7)<.5f?-1.f:1.f;int m=px>.14f?min(4,(int)ceilf(px/.13f)):1;float s=0;
 for(int b=0;b<m;b++)for(int a=0;a<m;a++){float x=c.cu+((a+.5f)/m-.5f)*px,y=c.cv+((b+.5f)/m-.5f)*px,X=(x*cr+y*sr)*fx,Y=(y*cr-x*sr)*fy;s+=crest(q0=FO.at(k,X+.5f*FO.lx,Y+.5f*FO.ly));}return s/(m*m);}
// loose grains: rounded, a little angular, of one size class L
static float grains(float u,float v,float L,float p,int s,float flat){int i0=(int)floorf(u/L),j0=(int)floorf(v/L);float b=0;for(int j=j0-1;j<=j0+1;j++)for(int i=i0-1;i<=i0+1;i++){float on=p-hs(i,j,s);if(on<=0)continue;float x=u-(i+hs(i,j,s+1))*L,y=v-(j+hs(i,j,s+2))*L;
  float a=hs(i,j,s+3)*6.283f,ca=cosf(a),sa=sinf(a),h=hs(i,j,s+4),r=L*(.15f+.25f*h*h)*sm(-.02f,.14f,on)*(on<.02f?on*50.f:1.f),as=1+1.0f*hs(i,j,s+5)*hs(i,j,s+6);float X=(x*ca+y*sa)/(r*as),Y=(y*ca-x*sa)/r;float an=fabsf(X)*.35f+fabsf(Y)*.35f,q=X*X+Y*Y;if(q>1.6f)continue;q=mixf(q,(X*X*X*X+Y*Y*Y*Y)*1.0f+an*.25f,.45f);q*=1+.25f*n2(x/r*1.7f+i*3,y/r*1.7f+j*5,s+7);
  if(q<1)b=max(b,r*flat*(q<.0f?1:sqrtf(1-q))*(.7f+.6f*hs(i,j,s+8)));}return b;}
// 1 where a fold is flat (its back, or the valley), 0 on its steep side. x,y: way back from here to the middle of a grain, so that a whole grain is decided at once
static float ledge(const Cell&c,float x,float y,float rm){int k=(int)(hu(c.id,31,7)%(uint32_t)FO.n);float r=(hs(c.id,32,7)-.5f)*.30f,cr=cosf(r),sr=sinf(r),fx=hs(c.id,33,7)<.5f?-1.f:1.f,fy=hs(c.id,34,7)<.5f?-1.f:1.f;x=c.cu-x;y=c.cv-y;float f=crest(FO.at(k,(x*cr+y*sr)*fx+.5f*FO.lx,(y*cr-x*sr)*fy+.5f*FO.ly));return 1-sm(.40f,.75f,4*f*(1-f)*rm);}
// loose beads of wax: round, a little flattened and uneven, half sunk in the film. r0: usual radius
static float beads(const Cell&c,float rm,float u,float v,float L,float p,int s,float r0){int i0=(int)floorf(u/L),j0=(int)floorf(v/L);float b=0;for(int j=j0-1;j<=j0+1;j++)for(int i=i0-1;i<=i0+1;i++){float on=p-hs(i,j,s);if(on<=0)continue;float x=u-(i+hs(i,j,s+1))*L,y=v-(j+hs(i,j,s+2))*L,h=hs(i,j,s+3),r=r0*(.45f+1.05f*h*h*h+.35f*h)*sm(0.f,.05f,on);if(x*x+y*y>2.2f*r*r)continue;float fl=ledge(c,x,y,rm);r*=fl;if(fl<.05f||x*x+y*y>2.2f*r*r)continue;
  float a=hs(i,j,s+4)*6.283f,ca=cosf(a),sa=sinf(a),as=1+.45f*hs(i,j,s+5),X=(x*ca+y*sa)/(r*as),Y=(y*ca-x*sa)/r,q=X*X+Y*Y;q*=1+.22f*n2(X*1.3f+i*3,Y*1.3f+j*5,s+6);if(q<1)b=max(b,r*(1.05f*sqrtf(1-q)-.10f)*(1+.05f*n2(X*4.f+i,Y*4.f+j,s+7)));}return max(b,0.f);}
// thin plates of wax on edge, stacked side by side like leaves of a book: neighbours are nearly parallel and never cross
static float plates(const Cell&c,float rm,float u,float v,float L,float p,int s){int i0=(int)floorf(u/L),j0=(int)floorf(v/L);float b=0;for(int j=j0-1;j<=j0+1;j++)for(int i=i0-1;i<=i0+1;i++){if(hs(i,j,s)>p)continue;float cx=(i+hs(i,j,s+1))*L,cy=(j+hs(i,j,s+2))*L,dx=u-cx,dy=v-cy;if(dx*dx+dy*dy>.16f)continue;float fl=ledge(c,dx,dy,rm);if(fl<.05f)continue;int n=1+(int)(hs(i,j,s+3)*3.6f);
  float a=hs(i,j,s+6)*PI,ca=cosf(a),sa=sinf(a),X0=dx*ca+dy*sa,Y0=dy*ca-dx*sa;
  for(int k=0;k<n;k++){int q=i*7+k;float t=.16f*(hs(q,j,s+4)-.5f),l=.05f+.10f*hs(q,j,s+7),X=(X0-.12f*(hs(q,j,s+5)-.5f))/l,Y=Y0-(k-(n-1)*.5f)*.052f-t*X0+.012f*n2(X*1.4f+k,i*3.f+j,s+8),wd=.009f+.007f*hs(q,j,s+9);if(fabsf(X)>1||fabsf(Y)>wd*1.6f)continue;
   float hh=(.045f+.07f*hs(q,j,s+10))*(1+.10f*n2(X*3.f+k,j+.5f,s+11))*sm(1.f,.80f,fabsf(X))*sm(1.5f,.75f,fabsf(Y)/wd);b=max(b,hh*fl);}}return b;}
// packed round grains, caps of spheres that lean on each other, of many sizes. Height 0 to about .5 L
static float nod(float u,float v,float L,int s){float x=u/L,y=v/L,x1=x,y1=y;x+=.10f*n2(x1*1.3f,y1*1.3f,s+40);y+=.10f*n2(x1*1.3f+7,y1*1.3f,s+42);int i0=(int)floorf(x),j0=(int)floorf(y);float b=0;for(int j=j0-1;j<=j0+1;j++)for(int i=i0-1;i<=i0+1;i++){uint32_t h=hu(i,j,s);float dx=x-i-.08f-(h&1023)*(.84f/1023),dy=y-j-.08f-((h>>10)&1023)*(.84f/1023),r=.34f+.46f*((h>>20)&1023)*(1.f/1023),q=1-(dx*dx+dy*dy)/(r*r);if(q>0)b=max(b,r*q*(1.45f-.45f*q));}return b*L*.62f;}
// the same grains as a slope in space, for steep sides that a height alone cannot carry. Returns the push on the slope
static V nod3(V p,float L,int s,float&top){V q=p*(1/L);int i0=(int)floorf(q.x),j0=(int)floorf(q.y),k0=(int)floorf(q.z);float b=0;V g{0,0,0};for(int k=k0-1;k<=k0+1;k++)for(int j=j0-1;j<=j0+1;j++)for(int i=i0-1;i<=i0+1;i++){uint32_t h=hu(i,j,k*131+s);V d{q.x-i-(h&255)*(1.f/255),q.y-j-((h>>8)&255)*(1.f/255),q.z-k-((h>>16)&255)*(1.f/255)};float r=.45f+.45f*(h>>24)*(1.f/255),e=1-dot(d,d)/(r*r);if(e>b){b=e;g=d*(1/r);}}top=sm(0.f,.55f,b);return g*sm(0.f,.25f,b);}
struct SkO{float h;uint8_t e,tone,ridge,kind;};
static SkO skin(float u,float v,float px,float relief,float pol){ // px: size of one picture point in um. relief: how high the domes stand
 Cell c=cell(u,v);float er=c.e*c.e/(c.e+.55f),x=cl(er/9.2f),q=1-(1-x)*(1-x);float dome=relief*(.86f+.28f*hs(c.id,2,5))*(.45f*q+.55f*sqrtf(q+.014f)-.065f);
 float h=dome+.5f*n2(u*(1/11.f),v*(1/6.f),131)*sm(0.f,5.f,c.e);float q0,cr=cuticle(c,px,q0);
 // the folds of a cell run out before the seam, some earlier, some later
 float e2=c.e+1.3f*n2(u*(1/2.6f),v*(1/2.2f),134)+.5f*n2(u*(1/.9f),v*(1/.8f),135);float rm=sm(.35f,2.3f,e2);
 float am=.62f*(.80f+.35f*hs(c.id,7,5))*(.86f+.26f*n2(u*(1/2.1f),v*(1/1.3f),124));
 h+=rm*am*cr;
 // the seam itself: the skin is drawn tight there into faint fine threads
 if(px<.16f){float k=(int)(hu(c.id,36,7)%(uint32_t)FO.n),f=FO.at((int)k,(c.cu*1.0f+3)*4.1f,(c.cv+5)*4.7f)+.6f*FO.at((int)k,(c.cu*.94f-c.cv*.34f+9)*7.f,(c.cv*.94f+c.cu*.34f)*7.f);h+=.028f*f*(1-.75f*rm)*sm(.16f,.06f,px);}
 // Wax. A smooth film with a fine grain of packed nodules 20 to 45 nm wide, thicker on the crests; loose beads of 50 to 200 nm; here and there a few thin plates that stand on edge.
 int kind=0;float g=0;const float top=rm*cr,pa=.5f+.5f*n2(u*.31f+5,v*.37f,151),pb=.5f+.5f*n2(u*.9f,v*1.1f,152),pc=.5f+.5f*n2(u*2.7f,v*2.9f,150);
 h+=.030f*n2(u*(1/.62f),v*(1/.55f),160)*sm(.25f,.10f,px)+.011f*n2(u*(1/.23f),v*(1/.21f),161)*sm(.10f,.04f,px)+.004f*n2(u*(1/.09f),v*(1/.085f),162)*sm(.04f,.015f,px);
 // fine lines of growth that run along the folds, broken and uneven
 if(px<.06f){float w=n2(u*1.1f,v*1.1f,164),al=.45f*u+.22f*v;h+=rm*(.026f*n2(q0*5.5f+1.3f*w,al+2.f*w,163)*sm(.06f,.02f,px)+.009f*n2(q0*15.f+2.6f*w,al*2.3f+3.f*w,165)*sm(.02f,.008f,px));}
 const float hb=h;
 if(px<.045f)h+=.20f*(.30f+.70f*pb)*(.7f+.3f*top)*nod(u+7,v,.135f,473)*sm(.045f,.016f,px);
 if(px<.02f){float am2=(.45f+.75f*pc)*(.85f+.15f*top);h+=.52f*am2*nod(u,v,.055f,470)*sm(.02f,.007f,px);if(px<.009f)h+=.36f*am2*nod(u+3,v,.0255f,471)*sm(.009f,.003f,px);if(px<.004f)h+=.26f*nod(u,v,.0115f,472)*sm(.004f,.0014f,px);}
 if(px<.16f)g=max(g,beads(c,rm,u,v,.62f,.05f+.16f*pa*pb+.06f*top,400,.085f)*sm(.16f,.05f,px));
 if(px<.07f)g=max(g,beads(c,rm,u,v,.27f,.08f+.42f*pa*pc*(.4f+.6f*top),410,.042f)*sm(.07f,.02f,px));
 if(px<.03f)g=max(g,beads(c,rm,u,v,.115f,.10f+.55f*pc*pb,420,.021f)*sm(.03f,.01f,px));
 if(px<.10f)g=max(g,plates(c,rm,u,v,.95f,.40f*pa,430)*sm(.05f,.018f,px));
 if(g>0){float fd=h-hb;h=hb+max(fd,g+.45f*fd);if(g>.006f)kind=3;}  // a bead lies on the film and hides it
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
   float m,S=an*b*(.55f+.45f*sqrtf(max(0.f,1-X*X))),wv=folds(p.x*.95f+2.5f*n2(an*1.1f+7,X*2.3f,520),S+2.0f*n2(X*2.0f,an*.9f+3,521),.52f,1.0f,m,360);d+=2.4f*f-(1-.92f*f)*(.26f*sm(.02f,.3f,m)*(wv*.5f+.5f)-.16f*sm(.45f,.8f,n3(p*2.1f,33))*(1-wv)*.5f+.03f*n3(p*2.3f,31)+.30f*n3(p*.16f,32));}
  G->d[((size_t)k*G->ny+j)*G->nx+i]=d*.8f;}
 GR.push_back(std::move(G));return (int)GR.size()-1;}
extern "C" float micro_height(float u,float v,float relief){return skin(u,v,.05f,relief,0).h-skin(1.6f,.8f,.0002f,relief,0).h;}
extern "C" void micro_cells(const float*uv,int n,int*id,float*e){for(int i=0;i<n;i++){Cell s=cell(uv[2*i],uv[2*i+1]);id[i]=s.id;e[i]=s.e;}} // for the size check only
// ------------------------------------------------------------------ the relief as a grid that turns with the picture; heights in grid steps, with a pyramid of the highest points
struct Field{int w,h;float px,x0,y0,cr,sr,ca,sa,su,sv,h0,top;VF H;std::vector<uint8_t>A;std::vector<VF>M;std::vector<int>mw,mh;
 inline float at(float x,float y)const{x=cl(x,0,w-1.001f);y=cl(y,0,h-1.001f);int i=(int)x,j=(int)y;x-=i;y-=j;const float*a=&H[(size_t)j*w+i],*b=a+w;return (a[0]+(a[1]-a[0])*x)*(1-y)+(b[0]+(b[1]-b[0])*x)*y;}
 void uv(float gx,float gy,float&u,float&v)const{float X=(x0+gx*px)*1e-3f,Y=(y0+gy*px)*1e-3f;u=X*ca+Y*sa+su;v=-X*sa+Y*ca+sv;}
 // At first contact the camera footprint is microscopic and the shadow
 // margin is large. Keep the exact height grid. On very large fields, look
 // up the four material bytes only where a ray lands, and derive the first
 // level of the shadow tree from its four heights instead of caching it.
 float baseMax(int i,int j)const{
  const float* a=&H[(size_t)j*w+i];
  return max(max(a[0],a[1]),max(a[w],a[w+1]));
 }
 float bound(int level,int i,int j)const{
  if(level==0 && M[0].empty())return baseMax(i,j);
  return M[level][(size_t)j*mw[level]+i];
 }
 const uint8_t* surface(const Par&p,int i,int j,uint8_t* scratch)const{
  if(!A.empty())return &A[((size_t)j*w+i)*4];
  float u,v;uv(i,j,u,v);
  SkO s=skin(u,v,p.skinPx*1e-3f,p.relief,p.pol);
  scratch[0]=s.e;scratch[1]=s.tone;scratch[2]=s.ridge;scratch[3]=s.kind;
  return scratch;
 }
 void make(const Par&p,float xa,float ya,float xb,float yb,float step,int nt,size_t cacheLimit=400000000){
  px=step;w=(int)((xb-xa)/px)+2;h=(int)((yb-ya)/px)+2;x0=xa;y0=ya;cr=cosf(p.roll);sr=sinf(p.roll);float A0=(35-90)*PI/180+p.roll;ca=cosf(A0);sa=sinf(A0);su=p.sx;sv=p.sy;
  size_t count=(size_t)w*h;
  bool cache=count<=cacheLimit;
  H.resize(count); A.resize(cache ? count*4 : 0);
  float pu=px*1e-3f,sc=1/pu;h0=0;h0=skin(su,sv,.0002f,p.relief,0).h;float tp=-1e9f;
  #pragma omp parallel for schedule(dynamic,8) num_threads(nt) reduction(max:tp)
  for(int j=0;j<h;j++)for(int i=0;i<w;i++){float u,v;uv(i,j,u,v);SkO s=skin(u,v,p.skinPx*1e-3f,p.relief,p.pol);size_t o=(size_t)j*w+i;H[o]=(s.h-h0)*sc;tp=max(tp,H[o]);if(cache){uint8_t*q=&A[o*4];q[0]=s.e;q[1]=s.tone;q[2]=s.ridge;q[3]=s.kind;}}
  top=tp+.01f;M.clear();mw.clear();mh.clear();int W=w-1,Q=h-1;
  M.emplace_back(cache ? (size_t)W*Q : 0);mw.push_back(W);mh.push_back(Q);
  if(cache){
   #pragma omp parallel for num_threads(nt)
   for(int j=0;j<Q;j++)for(int i=0;i<W;i++)M[0][(size_t)j*W+i]=baseMax(i,j);
  }
  while(W>1||Q>1){
   int W2=(W+1)/2,Q2=(Q+1)/2,level=(int)M.size()-1;
   VF D((size_t)W2*Q2);
   #pragma omp parallel for num_threads(nt) if(Q2>128)
   for(int j=0;j<Q2;j++)for(int i=0;i<W2;i++){
    int x=2*i,y=2*j,x1=min(x+1,W-1),y1=min(y+1,Q-1);
    D[(size_t)j*W2+i]=max(max(bound(level,x,y),bound(level,x1,y)),max(bound(level,x,y1),bound(level,x1,y1)));
   }
   M.push_back(std::move(D));W=W2;Q=Q2;mw.push_back(W);mh.push_back(Q);
  }
 }
 V toG(V o,float zS)const{return{(o.x*cr-o.y*sr-x0)/px,(o.x*sr+o.y*cr-y0)/px,(o.z-zS)/px};} V dirG(V d)const{return{d.x*cr-d.y*sr,d.x*sr+d.y*cr,d.z};} V dirW(V d)const{return{d.x*cr+d.y*sr,-d.x*sr+d.y*cr,d.z};}
 bool hit(V o,V d,float tmax,float&th)const{float T0=0;if(o.z>top){if(d.z>=0)return false;T0=(top-o.z)/d.z;o=o+d*T0;o.z=top;tmax-=T0;} // start at the highest point: short ways keep their precision
  float t=0,ix=1/(fabsf(d.x)<1e-9f?1e-9f:d.x),iy=1/(fabsf(d.y)<1e-9f?1e-9f:d.y);const float W=w-1,Q=h-1,nx=d.x>0?6e-4f:-6e-4f,ny=d.y>0?6e-4f:-6e-4f;int L=min((int)M.size()-1,T0>0?5:3);
  for(int it=0;it<900;it++){if(t>tmax)return false;float x=o.x+d.x*t,y=o.y+d.y*t,z=o.z+d.z*t;if(x<0||y<0||x>=W||y>=Q||(z>top&&d.z>=0))return false;int i=(int)cl(x+nx,0,W-.01f)>>L,j=(int)cl(y+ny,0,Q-.01f)>>L;float s=(float)(1<<L); // a ray at a border already counts to the next field, or a nearly upright one would never get across
   float tx=((d.x>0?(i+1)*s:i*s)-o.x)*ix,ty=((d.y>0?(j+1)*s:j*s)-o.y)*iy,te=max(min(tx,ty),t)+3e-4f;float ze=o.z+d.z*te;
   if(min(z,ze)>bound(L,i,j)){t=te;if(L<(int)M.size()-1&&L<9)L++;continue;}if(L>0){L--;continue;}
   float f0=z-at(x,y);if(f0<=0){th=T0+t;return true;}float f1=ze-at(o.x+d.x*te,o.y+d.y*te);if(f1<=0){float a=t+(te-t)*f0/(f0-f1);th=T0+a;return true;}t=te;if(L<2)L++;}
  return false;}
 V normal(float x,float y)const{float e=.75f;float gx=(at(x+e,y)-at(x-e,y))/(2*e),gy=(at(x,y+e)-at(x,y-e))/(2*e);return nrm({-gx,-gy,1});}};
