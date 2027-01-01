// Perspective lens in a Sun-centred local coordinate system. One scene unit is a kiloparsec.
#include "core.h"
#include "webrun.h"
namespace {
constexpr double K=3.0857e19;
constexpr V3 U{.9873546192590871,.08111083818709043,-.13620531471210298};
constexpr V3 V{-.06735021472197845,.9924225360540396,.10276895692990026};
constexpr V3 N{.14350890008682124,-.09229594714904055,.985335807598464};
constexpr V3 home{-8.07656092,-.66348663,1.11415948};
struct Square {
 int n=0;
 vector<F3> p;
 F3 read(float u,float v)const{
    float a=u*n-.5f,b=v*n-.5f;
    if(a<0||b<0||a>=n-1||b>=n-1)return {0,0,0};
    int i=int(a),j=int(b);
    const F3*o=&p[j*n+i];return mix(mix(o[0],o[1],a-i),mix(o[n],o[n+1],a-i),b-j);
 }
};
struct Light {
 vector<Square> levels;
 F3 mean;
 void init(int n,const F3*data){
    double a=0,b=0,c=0;
    for(int i=0;i<n*n;i++){a+=data[i].x;b+=data[i].y;c+=data[i].z;}
    mean=F3{float(a),float(b),float(c)}*(1.f/(n*n));
    levels.clear();
    levels.push_back({n,vector<F3>(data,data+n*n)});
    while(n%2==0&&n>=16){
       const F3*q=levels.back().p.data();
       int m=n/2;
       Square s{m,vector<F3>(m*m)};
       for(int y=0;y<m;y++)for(int x=0;x<m;x++){
           auto *p=q+2*(y*n+x);
           s.p[y*m+x]=(p[0]+p[1]+p[n]+p[n+1])*.25f;
       }
       levels.emplace_back(std::move(s));
       n=m;
    }
 }
 struct Frame {
    const Square *a,*b;float ratio;
    F3 read(float u,float v)const{
       auto c=a->read(u,v);if(a==b||ratio<=0)return c;
       return mix(c,b->read(u,v),ratio);
    }
 };
 Frame mip(float width)const{
    if(levels.empty())return {nullptr,nullptr,0};
    float f=cl(log2f(levels[0].n/std::max(.05f,width)),0,float(levels.size()-1));
    int j=int(f);
    return {&levels[j],&levels[std::min(j+1,int(levels.size())-1)],f-j};
 }
};
Light light[20]; // Blender emitters followed by a fixed molecular gas material.
F3 *rays,*points;
struct Solar{float x,y,z,f,r,g,b,s;};struct Star3{float x,y,z,r,g,b;};
Map<Solar> local,catalogue;
Map<Star3> field;
struct G{float x,y,z,lum,size,angle,aspect;int id;};
vector<G> galaxies;
struct Camera{
 double width,f,h,logm,step;
 V3 eye,velocity;
 void set(double l,double d,double pan,double vpan){
   logm=l; width=pow(10.,l)/K; step=d;
   f=W*(.5/std::tan(28*M_PI/180)); h=width*f/W;
   eye=home*(1-pan)+V3{0.,0.,h};
   velocity=home*(-vpan)+V3{0.,0.,h*d};
 }
}cam;
// The integrated shutter segment remains finite for stars passing close to the lens.
// Residual diffraction is convolved once after accumulation.
inline void ray(float x,float y,float vx,float vy,F3 rgb){
 if(x< -21||x>W+21||y< -21||y>H+21)return;
 float len=sqrtf(vx*vx+vy*vy),extent=.48f*len;
 float blur=extent/sqrtf(1+extent*extent/1170);
 int n=min(40,1+int(blur*1.12f));
 float a=blur/(.0001f+len);
 float dx=vx*a/n,dy=vy*a/n;
 x-=.5f+.5f*(n-1)*dx;y-=.5f+.5f*(n-1)*dy;
 rgb=rgb*(1.f/n);
 for(int k=0;k<n;k++,x+=dx,y+=dy){
    if(x<0||x>=W-1||y<0||y>=H-1)continue;
    int i=int(x),j=int(y);float u=x-i,v=y-j;
    F3 *p=points+j*W+i;
    p[0]=p[0]+rgb*((1-u)*(1-v));p[1]=p[1]+rgb*(u*(1-v));
    p[W]=p[W]+rgb*((1-u)*v);p[W+1]=p[W+1]+rgb*(u*v);
 }
}
inline void star(double x,double y,double dz,F3 rgb,double vz,double vx=0,double vy=0){
    if(fabs(x)>dz*.55||fabs(y)>dz*.32)return;
    float mag=cam.f/dz;
    float dx=x*mag,dy=y*mag;
    ray(W*.5f+dx,H*.5f-dy,-vx*mag-dx*vz/dz,vy*mag+dy*vz/dz,rgb);
}
void bright_stars(){
    if(cam.logm>19.3)return;
    float gain=sm(cam.logm,12.f,13.f)*(1-sm(cam.logm,17.45f,19.3f))*curve(cam.logm,{{14.f,22.f},{17.f,23.f}})*PX*PX*28.8;
    if(!catalogue.p)catalogue=npy<Solar>("stars.npy");
    const double d=cam.h*1000,spread=d*cam.step;
    for(size_t i=0;i<catalogue.n;i++){
       auto &s=catalogue.p[i];
       double z=d-s.z*s.s;
       if(z<=.001)continue;
       double x=s.x*s.s,y=s.y*s.s;
       if(abs(x)>.55*z||abs(y)>.32*z)continue;
       float e=gain*s.f*min(400.,s.s*s.s/(z*z+x*x+y*y));
       if(e>.00008)star(x,y,z,F3{s.r,s.g,s.b}*e,spread);
    }
}
void near_stars(){
    double w=cam.width;
    float l=cam.logm;
    if(l>20.74f||l<15.42f)return;
    if(!local.p)local=npy<Solar>("../stars/solar.npy");
    float f=sm(l,15.42f,17.81f)*(1-sm(l,19.67f,20.74f))*PX*PX;
    const int chunk=145000;
    for(int k=0;k<7;k++){
       int start=k*chunk;
       double size=local.p[start].s,ratio=w/size;
       float d=log2(ratio);if(d< -2.7||d>1.5)continue;
       float a=f*sm(d,-2.7f,-.5f)*(1-sm(d,.1f,1.5f));
       // Activate adjacent cells before the nearest detector edge can see them.
       int ex=ratio>.86?1:0,ey=ratio>1.78?1:0;
       double period=1.33*size;
       int jmax=start+chunk;
       for(int j=start;j<jmax;j++){
          auto&s=local.p[j];
          double z=cam.h-s.z;if(z<=.32*cam.h||z>2.3*cam.h)continue;
          float nz=z/cam.h,energy=a*sm(nz,.32f,.78f)*(1-sm(nz,1.58f,2.3f));
          float power=energy*min(66.f,8.8f*s.f/float(max(.13,ratio*ratio)));
          if(power<.0009f)continue;
          F3 rgb=F3{s.r*.96f,s.g*1.12f,s.b*1.38f}*power;
          for(int i=-ex;i<=ex;i++)for(int j=-ey;j<=ey;j++){
             double dx=s.x+i*period,dy=s.y+j*period;
             if(abs(dx)>.55*z||abs(dy)>.32*z)continue;
             star(dx,dy,z,rgb,cam.h*cam.step);
          }
       }
    }
}
void spiral_stars(){
   float l=cam.logm;if(l<18.32f||l>22.52f)return;
   if(!field.p)field=npy<Star3>("../stars/disc.npy");
   float gain=PX*PX*curve(l,{{18.32f,0.f},{19.7f,9.f},{20.26f,8.f},{20.84f,1.97f},
                   {21.26f,.74f},{21.6f,.31f},{22.01f,.062f},{22.52f,0.f}});
   for(size_t i=0;i<field.n;i++){
       auto&s=field.p[i];
       V3 v=V3{s.x,s.y,s.z}-cam.eye;
       if(-v.z<cam.h*.35||fabs(v.x)>-.55*v.z||fabs(v.y)>-.32*v.z)continue;
       float g=sm(-v.z/cam.h,.35f,.74f);
       float brightness=(s.r+s.g+s.b)/3.f;
       F3 rgb=F3{s.r,s.g,s.b}*(g*gain*min(brightness,8.0f));
       star(v.x,v.y,-v.z,rgb,cam.velocity.z,cam.velocity.x,cam.velocity.y);
   }
}
#include "nebula.h"
struct UV{double x,y;};
// Intersect perspective rays with the same gently warped surface as the Blender model.
UV intersect(V3 eye,double x,double y){
   V3 dir{x,y,-1};
   double u=dot(eye,N),v=dot(dir,N),t=-u/v;
   for(int j=0;j<3;j++){
      V3 p=eye+dir*t;
      double X=dot(p,U),Y=dot(p,V);
      double z=.66*X*Y/270+.041*sin(.63*Y)*cos(.72*X);
      t=(z-u)/v;
   }
   return {eye.x+x*t,eye.y+y*t};
}
void dust(){
    const float l=cam.logm;
    if(l<16.25||l>23.55)return;
    float strength=curve(l,{{16.25f,0},{16.9f,.013f},{17.8f,.055f},{18.5f,.155f},{19.33f,.36f},{20.1f,.59f},
         {20.58f,.77f},{20.95f,.96f},{21.34f,1.f},{22.7f,1.07f},{23.35f,.80f},{23.55f,0.f}});
    double w=cam.width;
    if(w>2100){
       float side=W*38/w;
       F3 rgb=light[0].mean*(side*side*strength);
       ray(W*.5,H*.5,0,0,rgb);
       return;
    }
    double factor=W/w;
    Veil veil;veil.set(factor);
    int sx=w>64?min(W/2,int(23*factor+6)):W/2;
    int sy=min(H/2,sx);
    const int B=10;
    auto outer=light[0].mip(38*factor),inner=light[1].mip(9*factor),nearSun=light[2].mip(1.8*factor);
    float solar=1-sm(l,18.96f,19.55f),central=1-sm(l,19.70f,20.19f);
    auto source=[&](float x,float y){
       float u=x-home.x,v=y-home.y;
       if(solar>=1)return nearSun.read(.5f+u/1.8f,.5f-v/1.8f);
       F3 c;
       if(central<1)c=outer.read(.5f+x/38.f,.5f-y/38.f);else c={0,0,0};
       if(central>0){
         float d=std::max(fabsf(u),fabsf(v));
         c=mix(c,inner.read(.5f+u/9.f,.5f-v/9.f),central*(1-sm(d,3.56f,4.42f)));
       }
       if(solar>0)c=mix(c,nearSun.read(.5f+u/1.8f,.5f-v/1.8f),solar*(1-sm(std::max(fabsf(u),fabsf(v)),.65f,.89f)));
       return c;
    };
    for(int j=H/2-sy;j<H/2+sy;j+=B){
       for(int i=W/2-sx;i<W/2+sx;i+=B){
          struct Ray{float x,y,vx,vy;};
          Ray c[4];
          for(int k=0;k<4;k++){
             double u=(i+(k&1)*B+.5-W*.5)/cam.f,v=(H*.5-j-(k>>1)*B-.5)/cam.f;
             auto a=intersect(cam.eye,u,v);auto b=intersect(cam.eye+cam.velocity*.48,u,v);
             double r=std::hypot((a.x-b.x)*factor,(a.y-b.y)*factor),d=1/std::sqrt(1+r*r/1460.);
             c[k]={float(a.x),float(a.y),float((b.x-a.x)*d),float((b.y-a.y)*d)};
          }
          for(int y=0;y<B&&y+j<H/2+sy;y++){
             float t=float(y)/B;
             auto lerp2=[&](float Ray::*component){return mix(c[0].*component,c[2].*component,t);};
             auto slope=[&](float Ray::*component,float base){return (mix(c[1].*component,c[3].*component,t)-base)/B;};
             float a=lerp2(&Ray::x),b=lerp2(&Ray::y),u=lerp2(&Ray::vx),v=lerp2(&Ray::vy);
             float da=slope(&Ray::x,a),db=slope(&Ray::y,b),du=slope(&Ray::vx,u),dv=slope(&Ray::vy,v);
             F3*dst=rays+(j+y)*W+i;
             for(int x=0;x<B&&x+i<W/2+sx;x++,a+=da,b+=db,u+=du,v+=dv){
                F3 value=source(a,b);
                if(w<500){
                   F3 inside=source(a+u*.20f,b+v*.20f)+source(a-u*.20f,b-v*.20f);
                   F3 edges=source(a+u*.40f,b+v*.40f)+source(a-u*.40f,b-v*.40f);
                   F3 integrated=value*.24f+inside*.21f+edges*.17f;
                   float intensity=1-sm(w,260.f,500.f);
                   value=mix(value,integrated,intensity);
                }
                dst[x]=dst[x]+veil.illuminate(value,a,b,u,v)*strength;
             }
          }
       }
    }
}
// Nearby companions and distant systems are the original, individually tilted
// Blender models. One projected texture becomes an unresolved point continuously.
void system_at(int which,float x,float y,float radius,float angle,float shape,float br,float vx,float vy){
    if(radius<=.008f||x < -radius-6||x>W+radius+6||y< -radius-6||y>H+radius+6||br<=.0001f)return;
    const Light&m=light[which];
    float cover=sm(radius,1.1f,3.6f);
    if(cover<1){
        float energy=4*radius*radius*shape*br*(1-cover);
        if(energy>.0006f)ray(x,y,vx,vy,m.mean*energy);
    }
    if(cover<=0)return;
    auto map=m.mip(2*radius);
    float t=cosf(angle)*.5f/radius,s=sinf(angle)*.5f/radius;
    int x0=max(0,int(x-radius*1.3f-6)),x1=min(W-1,int(x+radius*1.3f+6));
    int y0=max(0,int(y-radius*1.3f-6)),y1=min(H-1,int(y+radius*1.3f+6));
    float len=hypotf(vx,vy),r=.36f/sqrtf(1+.00144f*len*len);
    int taps=max(1,min(8,1+int(len*r*.90f)));
    float du=r*(vx*t+vy*s)/taps,dv=r*(vy*t-vx*s)/(shape*taps);
    br*=cover/taps;
    for(int j=y0;j<=y1;j++){
        F3* row=rays+W*j;
        for(int i=x0;i<=x1;i++){
            float dx=(i-x)+.5f,dy=(j-y)+.5f;
            float u=.5f+dx*t+dy*s-du*.5f*(taps-1),v=.5f+(dy*t-dx*s)/shape-dv*.5f*(taps-1);
            F3 c{};
            for(int k=0;k<taps;k++)c=c+map.read(u+k*du,v+k*dv);
            row[i]=row[i]+c*br;
        }
    }
}
void distant(){
   constexpr double box=107142.857;
   if(galaxies.empty()){
      Map<float> groups;groups.open(DIR+"/gals.f32");Rot rotate(.7,1.15,.35);
      for(size_t i=0;i<groups.n/8;i++){
         const float* g=groups.p+8*i;
         for(int u=0;u<=1;u++)for(int v=0;v<=1;v++)for(int w=-1;w<=0;w++){
            V3 p=rotate(box*(g[0]+u-OA[0]),box*(g[1]+v-OA[1]),box*(g[2]+w-OA[2]));
            if(dot(p,p)<2.86e6||p.z>54000||p.z< -139000)continue;
            if(fabs(p.x)>95000||fabs(p.y)>61000)continue;
            int kind=g[4]>27?8+hh(i,71,12)%2:hh(i,81,12)%12;
            galaxies.push_back({float(p.x),float(p.y),float(p.z),g[3],g[4],g[6],g[7],kind});
         }
      }
   }
   const float l=cam.logm;
   float amp=sm(l,20.53f,21.84f)*(1-sm(l,24.28f,25.07f));
   amp*=curve(l,{{21.f,.88f},{21.8f,1.54f},{22.6f,5.f},{23.2f,10.f},{23.9f,8.2f},{24.4f,5.f},{25.f,4.f}});
   double d0=cam.h*2.4+84000;
   float nz=sm(l,22.5f,23.25f);
   double th=max(cam.width*curve(l,{{23.f,.30f},{24.5f,.14f},{25.3f,.085f}}),12963.+64815.*(1-sm(l,23.35f,24.15f)));
   for(const auto&g:galaxies){
       double d=cam.h-g.z;
       if(d<=.14*cam.h||d>d0+cam.h||fabs(g.x)>d*.55||fabs(g.y)>d*.32)continue;
       float scale=cam.f/d;
       float x=g.x*scale,y=-g.y*scale;
       if(abs(x)>W*.5+32||abs(y)>H*.5+32)continue;
       float rad=g.size*scale;
       float k=amp*g.lum*sm(d/cam.h,.14f,.7f)*(1-sm(-g.z,d0*.37f,d0));
       float ratio=g.z/th;
       k*=mix(1.f,expf(-ratio*ratio),nz);
       if(k*rad*rad<.00019)continue;
       float velocity=cam.velocity.z/d;
       system_at(g.id+7,x+W*.5,y+H*.5,rad,g.angle,g.aspect,k,-x*velocity,-y*velocity);
   }
}
void companions(){
   const V3 members[]={{-1.66,-38.49,-30.91},{-6.095,-31.39,-48.10},{-453.88,600.67,-163.64},{-592.30,513.25,-307.36}};
   const float size[]={.641,.367,1.64,.68};
   float l=cam.logm;
   float amp=sm(l,20.35f,21.0f)*(1-sm(l,23.5f,24.45f));
   for(int k=0;k<4;k++){
       V3 v=members[k]-cam.eye;
       float scale=cam.f/-v.z;
       float x=v.x*scale,y=-v.y*scale;
       float rad=19.f*size[k]*scale;
       float velocity=cam.velocity.z/(-v.z);
       // Keep companions soft and distinct from the nearest main galaxy.
       float strength=amp*(k<2?.68f:1.05f);
       system_at(k+3,W*.5f+x,H*.5f+y,rad,0,1,strength,-x*velocity-cam.velocity.x*scale,-y*velocity+cam.velocity.y*scale);
   }
}
}
extern "C" void start(int width,int height){
 W=width;H=height;PX=W/3840.f; NT=1;DIR="structures";
}
extern "C" void lightmap(int i,int width,const F3 *input){light[i].init(width,input);}
extern "C" void spiral(F3 *a,F3*b,double l,double step,double pan,double vp,int mask){
 rays=a;points=b;
 cam.set(l,step,pan,vp);
 if(mask&1)bright_stars();
 if(mask&2)near_stars();
 if(mask&4){spiral_stars();associations();}
 if(mask&8)dust();
 if((mask&16)&&l>20.35&&l<24.45)companions();
 if((mask&32)&&l>20.53&&l<25.07)distant();
}
