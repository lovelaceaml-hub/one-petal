// The last field from the matter simulation. Coordinates use the radius of
// the original Omniverse. The heart is a luminous volume in 3D object space.
#include "core.h"
#include "webrun.h"
namespace {
constexpr float PI=3.14159265f;
constexpr int NLEV=6, PROFILE=4096;
constexpr int STRIDE=7;
struct Particle {float x,y,z,m,density,lod,rim,tx,ty,tz;};
struct Knot {float x,y,z,m,color;};
vector<Particle> cells[32*32];
vector<Knot> sparks;
float rho0;
float profile[PROFILE+2];
// Radial coordinates of an open, tapering heart. Cubics specify only its
// large-scale cross section, never a painted edge on the final picture.
void carve(){
   float old=0,r=.475f;
   auto segment=[&](V3 p,V3 b,V3 c,V3 q){
      for(int k=1;k<=6144;k++){
         double t=k/6144.,s=1.-t;
         V3 v=p*(s*s*s)+b*(3*s*s*t)+c*(3*s*t*t)+q*(t*t*t);
         float angle=atan2(v.x,v.y)*PROFILE/PI,ext=len(v);
         for(int i=ceilf(old);i<=angle&&i<=PROFILE;i++)
            profile[i]=mix(r,ext,(i-old)/max(.0001f,angle-old));
         old=angle;r=ext;
      }
   };
   V3 a{0,.475,0},b{.506,.824,0},c{.986,.355,0},d{0,-.852,0};
   segment(a,{.116,.688,0},{.292,.824,0},b);
   segment(b,{.795,.824,0},{.986,.611,0},c);
   segment(c,{.986,-.145,0},{.424,-.423,0},d);
   profile[PROFILE]=profile[PROFILE+1]=.852f;
}
inline float contour(float x,float y){
   float angle=atan2f(fabsf(x),y)*(PROFILE/PI);
   int i=int(angle);return mix(profile[i],profile[i+1],angle-i);
}
unsigned long populate(){
   // Reuse the run, origin, orientation and scale of the previous camera's
   // outermost layer (Q9 in web.h). The original simulation is read-only.
   DIR="structures"; NT=1;carve();
   WebRun sim;if(!sim.open("webB.bin"))return 0;
   constexpr double radius=4.37e26;
   const double scale=sim.L*20/radius;
   Rot rot(.4,1.05,2.6);
   vector<V3> offset;
   for(int x=-2;x<=2;x++)for(int y=-2;y<=2;y++)for(int z=-2;z<=2;z++){
      V3 o=rot((x+.5-.62)*scale,(y+.5-.21)*scale,(z+.5-.55)*scale);
      if(abs(o.z)>1.39||hypot(o.x,o.y)>2.47)continue;
      offset.push_back(o);
   }
   int n=sim.N;
   rho0=pow(n/scale,3.)/STRIDE;
   float ds=sim.SC/32767.;
   unsigned long count=0;
   for(int i=0;i<n;i++)for(int j=0;j<n;j++)for(int k=0;k<n;k++){
      // Each retained emitter is persistent. Shutter position and lens
      // distance never influence sampling, even in the finest filaments.
      unsigned seed=h32((i*n+j)*n+k+13741);
      if(seed%STRIDE)continue;
      const int16_t* p=sim.at(i,j,k);
      V3 v=rot(((i+.5)/n-.5+p[0]*ds)*scale,
               ((j+.5)/n-.5+p[1]*ds)*scale,
               ((k+.5)/n-.5+p[2]*ds)*scale);
      float fine=unsigned(p[3])&255,wide=(unsigned(p[3])>>8)&255;
      float dc=.55f*fine+.45f*wide;
      // Use the local deformation gradient of the matter lattice to
      // resolve more than an isotropic point in the long, thin filaments.
      // Its principal axis is obtained from the three cell tangents.
      auto tangent=[&](int a,int b,int c){
          auto p0=sim.at((i+n-a)%n,(j+n-b)%n,(k+n-c)%n);
          auto p1=sim.at((i+a)%n,(j+b)%n,(k+c)%n);
          return rot((a/double(n)+.5*(p1[0]-p0[0])*ds)*scale,
                     (b/double(n)+.5*(p1[1]-p0[1])*ds)*scale,
                     (c/double(n)+.5*(p1[2]-p0[2])*ds)*scale);
      };
      V3 t0=tangent(1,0,0),t1=tangent(0,1,0),t2=tangent(0,0,1);
      V3 axis=dot(t0,t0)>dot(t1,t1)?t0:t1;
      if(dot(t2,t2)>dot(axis,axis))axis=t2;
      V3 principal=t0*dot(t0,axis)+t1*dot(t1,axis)+t2*dot(t2,axis);
      double amplitude=min(.006f,float(.53*len(axis)));
      principal=principal*(amplitude*(1-.94*sm(fine,84,164))/max(1.e-18,len(principal)));
      int tile=0;
      for(const auto&o:offset){
         tile++;
         float z=v.z+o.z;if(fabsf(z)>.32f)continue;
         float x=v.x+o.x,y=v.y+o.y;
         float r2=x*x+y*y;if(r2>1.62f)continue;
         float boundary=contour(x,y);
         float u=sqrtf(r2/(boundary*boundary)+1.9f*z*z);
         if(u>1.36f)continue;
         float turbulent=0;
         if(u>.7f){
            turbulent=sm(u,.7f,.885f)*(.79f*(fbm(12*x,12*y,10*z,4,.63f)-.568f)
                            +.26f*(fbm(36*x,36*y,51*z,3,.59f)-.484f));
            u+=.142f*turbulent;
         }
         unsigned h=h32(seed+tile*0x9E3779B1u);
         float chance=(h>>8)*(1.f/16777216.f);
         if(chance<.00135f&&dc>79.f){
            // A few resolved stellar knots emerge from the simulation,
            // including loose particles outside the main gas envelope.
            float power=cl((dc-65.f)/78.f,.18f,1.42f);
            float rad=power*(.72f+1.9f*sm(u,.63f,.97f))*(1-sm(u,1.f,1.36f));
            float s=max(.00015f,chance/.00135f);
            if(rad>.005f)sparks.push_back({x,y,z,min(6.2f,rad*.14f*powf(s,-.68f)),(h&255)/255.f});
         }
         if(u>1.159f)continue;
         // Compress the outermost knots a little toward the surface so
         // individual threads reveal the shape. Interior positions remain
         // those of the gravity run, including their full z coordinates.
         float edge=(u-.953f)*13.2f;
         float veil=1-sm(u,.922f,1.066f);
         float rim=fexp(-edge*edge);
         float strand=(1-sm(u,.975f,1.156f))*sm(dc,72.f,158.f);
         float m=veil*(1.f+rim*(1.12f+2.5f*turbulent))+.085f*strand;
         if(m<.0003f)continue;
         float bend=1-.032f*sm(u,.72f,.914f)*edge/sqrtf(1.f+edge*edge);
         float glow=.62f*rim+.38f*sm(u,.58f,.99f);
         int block=int(cl(16+13*x,0,31))+32*int(cl(16+13*y,0,31));
         float lod=(68.f-fine)/45.f;
         cells[block].push_back({x*bend,y*bend,z,m,dc,lod,glow,
            float(principal.x),float(principal.y),float(principal.z)});
         ++count;
      }
   }
   munmap(reinterpret_cast<char*>(sim.m.p)-32,sim.m.b);
   return count;
}
inline void splat(F3* p,int w,int h,float x,float y,F3 v){
    x+=.5f*(w-1); y+=.5f*(h-1);
    if(x<0||x>=w-1||y<0||y>=h-1)return;
    int i=x,j=y;
    float a=x-i,b=y-j;
    p+=i+w*j;
    p[0]=p[0]+v*((1-a)*(1-b));p[1]=p[1]+v*(a*(1-b));
    p[w]=p[w]+v*((1-a)*b);p[w+1]=p[w+1]+v*(a*b);
}
inline F3 thermal(float d,float rim,float love){
    static const F3 cm[]={{.012f,.018f,.060f},{.050f,.046f,.205f},{.230f,.105f,.450f},
                {.600f,.215f,.480f},{.96f,.430f,.330f},{1.f,.700f,.430f},{1.f,.90f,.77f}};
    float u=cl((d-40.f)/112.f*6.f,0.f,5.999f);
    int i=u;
    F3 c=mix(cm[i],cm[i+1],u-i);
    float amber=sm(d,56.f,129.f);
    F3 skin=mix(F3{1.56f,.27f,.48f},F3{1.62f,1.08f,.50f},amber);
    return c+skin*(rim*(.48f+.16f*love));
}
inline F3 read(const F3* p,int stride,float x,float y){
   int i=x,j=y;float a=x-i,b=y-j;
   p+=i+j*stride;
   return mix(mix(p[0],p[1],a),mix(p[stride],p[stride+1],a),b);
}
}
extern "C" unsigned long initialize(){
   static unsigned long count=populate();return count;
}
extern "C" unsigned long knots(){return sparks.size();}
extern "C" void matter(F3** levels,F3* bright,int w,int /*height*/,int sw,int sh,
                       float logm,float radius,float sec){
    float focus=w*(.5f/tanf(28*PI/180)),distance=focus/radius;
    float angle=sm(sec,134.22f,139.68f)*.050f;
    float ca=cosf(angle),sa=sinf(angle);
    float thick=.056f+.047f*sm(logm,26.60f,27.32f);
    float inv=-1.f/(thick*thick);
    float unit=1.f/(rho0*thick*sqrtf(PI));
    float lod0=log2f(max(.00001f,radius*.00363f));
    for(auto&bucket:cells)for(const auto&s:bucket){
        float z=-s.x*sa+s.z*ca;
        float depth=distance-z;if(depth<.25f*distance)continue;
        float mag=focus/depth;
        float x=(s.x*ca+s.z*sa)*mag,y=-s.y*mag;
        if(fabsf(x)>=sw*.5f||fabsf(y)>=sh*.5f)continue;
        float fz=s.z*s.z*inv;if(fz< -6.3f)continue;
        float mass=s.m*unit*fexp(fz)*(mag*mag);
        float lod=cl(s.lod+lod0,0.f,NLEV-1.0001f);
        int k=lod;float blend=lod-k;
        float d=1.f/(1<<k);
        F3 flux{mass,mass*s.density,mass*s.rim};
        float zs=(ca*s.tz-sa*s.tx)/depth;
        float dx=(s.tx*ca+s.tz*sa)*mag+x*zs,dy=-s.ty*mag+y*zs;
        auto deposit=[&](int l,float scale,float wgt){
           float xx=x*scale,yy=y*scale,a=dx*scale,b=dy*scale;
           float side=.27f*sm(a*a+b*b,.02f,.33f);
           auto emit=[&](float u,float weight){
              splat(levels[l],sw>>l,sh>>l,xx+u*a,yy+u*b,flux*(scale*scale*wgt*weight));
           };
           emit(0,1-2*side);
           if(side>0){emit(1,side);emit(-1,side);}
        };
        deposit(k,d,1-blend);
        if(blend>.0001f)deposit(k+1,.5f*d,blend);
    }
    float visible=sm(logm,26.69f,27.12f)*(1-sm(logm,27.43f,27.93f));
    for(auto&s:sparks){
        float z=-s.x*sa+s.z*ca,mag=focus/(distance-z);
        float x=(s.x*ca+s.z*sa)*mag,y=-s.y*mag;
        float strength=s.m*visible*cl(radius*radius*4.1e-6f,.01f,1.5f);
        F3 light=mix(F3{1.50f,.75f,.42f},F3{.68f,.89f,1.4f},s.color);
        splat(bright,sw,sh,x,y,light*(strength*.96f));
    }
}
extern "C" void gas(F3* grid,const F3* bright,int sw,int sh,float logm,float sec){
    float love=sm(sec,134.75f,136.55f)*(1-sm(sec,136.65f,138.47f));
    float detail=sm(logm,26.6f,27.17f);
    float gain=mix(.209f,.271f,detail);
    float lift=sm(logm,27.52f,28.29f);
    for(int i=0;i<sw*sh;i++){
       F3 p=grid[i];float m=p.x;
       if(m<.00001f){grid[i]=bright[i];continue;}
       float d=p.y/m,rim=p.z/m;
       float b=gain*powf(m,1.218f)*exp2f((d-64.f)*.021f)*1.35f;
       if(b>.35f){float t=1.9f*log1pf((b-.35f)/1.9f);b=.35f+t/(1+.58f*t);}
       auto c=thermal(d,rim,love);
       c=mix(c,F3{1.4f,.68f,.46f},lift*.58f);
       grid[i]=c*(b*(1+.14f*detail+.11f*love*rim))+bright[i];
    }
}
extern "C" void expose(const F3* grid,const F3* halo,uint16_t* target,
                  int w,int h,int sw,int sh,float logm,float step,float sec,float radius){
    static float lut[65538];static bool once=false;
    if(!once){
        for(int i=0;i<=65536;i++){
            float p=i/65536.f;
            lut[i]=(p<=.0031308f?p*12.92f:1.055f*powf(p,1/2.4f)-.055f)*65535;
        }
        once=true;
    }
    float attenuation=sm(sec,134.41f,134.98f)*(1-sm(sec,137.48f,138.12f));
    float melt=sm(logm,28.16f,28.97f);
    float dark[]={s2l(7),s2l(9),s2l(16)};
    float core[]={252.25f,194.65f,169.f};
    float sigma2=.255f*radius*radius+50.f*(w/1920.f)*(w/1920.f);
    float ivory=sm(logm,27.45f,28.53f);
    for(int y=0;y<h;y++)for(int x=0;x<w;x++,target+=3){
        float dx=x+.5f-w*.5f,dy=y+.5f-h*.5f;
        float tx=dx+.5f*(sw-1),ty=dy+.5f*(sh-1);
        float r2=dx*dx+dy*dy;
        float gauss=melt>0?fexp(-.5f*r2/sigma2):0;
        F3 c{};
        if(melt<1){
            float shutter=step*.37f;
            float v=1/sqrtf(1+shutter*shutter*r2/78.f);
            float u=shutter*v;
            c=grid[int(ty)*sw+int(tx)];
            if(u*u*r2>.21f){
              auto pair=[&](float a){return read(grid,sw,tx+dx*a,ty+dy*a)+read(grid,sw,tx-dx*a,ty-dy*a);};
              c=c*.24f+pair(u*.20f)*.21f+pair(u*.40f)*.17f;
            }
            auto blur=read(halo,sw/4,(tx-1.5f)*.25f,(ty-1.5f)*.25f);
            c=c*.87f+blur*.18f;
            float a=dx/w,b=dy/h+.02f;
            float letter=attenuation*.78f*fexp(-(a*a*13+b*b*52));
            float atten=(1-letter)*(1-.25f*(a*a+.71f*b*b));
            float lum=.27f*c.x+.625f*c.y+.105f*c.z;
            c=mix(F3{lum,lum,lum},c,1.14f-.28f*sm(lum,.68f,2.8f))*atten;
            c=c*F3{1+.24f*ivory,1.f,1.045f-.095f*ivory};
        }
        float rgb[]={c.x,c.y,c.z};
        for(int k=0;k<3;k++){
            float a=max(0.f,rgb[k]);
            float brightness=a>1?1.f-.36787944f/a:1-fexp(-a);
            int p=(int)cl(mix(dark[k],1.f,brightness)*65536.f,0.f,65535.f);
            float point=mix(float(7+(k==1?2:k==2?9:0)),core[k],gauss)*257.f;
            target[k]=(uint16_t)cl(mix(lut[p],point,melt)+.5f,0.f,65535.f);
        }
    }
}
