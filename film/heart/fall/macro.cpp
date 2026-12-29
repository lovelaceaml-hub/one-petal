// Trace the existing hero mesh and its landing surface at the scale of a
// cherry blossom. The lens and shutter move between rays in each pixel.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <vector>
#include <embree4/rtcore.h>
using namespace std;

namespace {
constexpr float PI = 3.14159265359f;
constexpr float INF = 1e6f;
inline float sq(float a){return a*a;}
inline float sat(float a){return clamp(a, 0.f, 1.f);}
inline float curve(float x,float a,float b){x=sat((x-a)/(b-a));return x*x*(3-2*x);}
struct V {
    float x,y,z;
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator-() const {return {-x,-y,-z};}
    V operator*(float s) const {return {x*s,y*s,z*s};}
    V operator*(V b) const {return {x*b.x,y*b.y,z*b.z};}
    V operator/(float s) const {return *this*(1.f/s);}
    float dot(V b) const {return x*b.x+y*b.y+z*b.z;}
    float len2() const {return dot(*this);}
    V norm() const {return *this*(1.f/sqrtf(max(len2(),1.e-20f)));}
    V cross(V b) const {return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
};
struct M {
    V a,b,c;
    V operator*(V u) const {return {a.dot(u),b.dot(u),c.dot(u)};}
    V transpose(V u) const {return a*u.x + b*u.y + c*u.z;}
};
template<class T> inline T mix(T a,T b,float f){return a+(b-a)*f;}
constexpr V white={1,1,1},sunRGB={1.f,.858f,.68f};
const V sun=V{.80f,-.51f,.73f}.norm();
using U=uint32_t;
using B=uint8_t;
inline U hash32(U x){
    x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; x^=x>>16;
    return x;
}
inline float jitter(U h){return (hash32(h)>>8)*0x1p-24f;}
inline float fract(float a){return a-floorf(a);}
struct Sample {float u,v,t,lx,ly,sx,sy;};
struct I3 {int i,j,k;};
struct Vertex {
    V point,normal,diffuse,transmit;
    float gloss,ao,vein,relief,wind;
    int mat;
};
struct Path {
    M rot,cam;
    V pos,shift;
    float x,y,focus,aperture,sunlight,width,t,tan;
    float flutter[5];
};
static_assert(sizeof(Path)==37*sizeof(float));
static_assert(sizeof(Vertex)==18*sizeof(float));

struct Object {
    RTCDevice device=nullptr;
    RTCScene scene=nullptr;
    RTCGeometry g=nullptr;
    const Vertex* vert=nullptr;
    const I3* tri=nullptr;
    V* points=nullptr;
    int count=0;
    Object(const Vertex* v,int n,const I3* f,int m,int threads):
      vert(v),tri(f),count(n) {
        char conf[64]; snprintf(conf,sizeof(conf),"threads=%d",threads);
        device=rtcNewDevice(conf);
        scene=rtcNewScene(device);
        rtcSetSceneFlags(scene,RTC_SCENE_FLAG_DYNAMIC);
        rtcSetSceneBuildQuality(scene,RTC_BUILD_QUALITY_LOW);
        g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
        rtcSetGeometryBuildQuality(g,RTC_BUILD_QUALITY_REFIT);
        points=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,sizeof(V),n);
        rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,tri,0,sizeof(I3),m);
        for(int i=0;i<n;i++)points[i]=vert[i].point;
        rtcCommitGeometry(g);
        rtcAttachGeometry(scene,g);
        rtcCommitScene(scene);
    }
    ~Object(){rtcReleaseGeometry(g);rtcReleaseScene(scene);rtcReleaseDevice(device);}
    void flex(const Path &p){
        for(int i=0;i<count;++i){
            const auto &v=vert[i];
            if(v.wind==0) continue;
            if(v.mat<5 || v.mat>=24){
                int k=v.mat>=24?v.mat-24:v.mat;
                float force=p.flutter[k]*v.wind;
                points[i]=v.point+V{-.13f, .06f, 1.f}*force;
            }else{
                // The light filaments return slightly later than the petals.
                float a=p.flutter[2]*.33f-p.flutter[4]*.18f;
                points[i]=v.point+V{a,p.flutter[1]*.26f,.08f*a}*v.wind;
            }
        }
        rtcUpdateGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0);
        rtcCommitGeometry(g);
        rtcCommitScene(scene);
    }
    inline int intersect(V o,V d,float tmin,float tmax,float& t,float& u,float& v) const{
        RTCRayHit h;
        h.ray.org_x=o.x; h.ray.org_y=o.y; h.ray.org_z=o.z; h.ray.tnear=tmin;
        h.ray.dir_x=d.x; h.ray.dir_y=d.y; h.ray.dir_z=d.z; h.ray.time=0.f;
        h.ray.mask=~0u; h.ray.id=0; h.ray.flags=0; h.ray.tfar=tmax;
        h.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene,&h);
        if(h.hit.geomID==RTC_INVALID_GEOMETRY_ID) return -1;
        t=h.ray.tfar; u=h.hit.u; v=h.hit.v;
        return int(h.hit.primID);
    }
    V transmittance(V o,V d,float off,float far, int skip=-1) const {
        V light=white;
        float t,u,v;
        for(int j=0;j<4;j++){
            int hit=intersect(o,d,off,far,t,u,v);
            if(hit<0)break;
            int k=vert[tri[hit].i].mat;
            k=k>=24?k-24:k;
            if(k!=skip || t>.23f){
                if(k<5)light=light*V{.42f,.286f,.32f};
                else if(k==10||k==17)light=light*.71f;
                else if(k==11||k==12)light=light*V{.67f,.41f,.125f};
                else if(k==13||k==14)light=light*V{.47f,.5f,.24f};
                else return V{.012f,.007f,.005f};
                if(light.x<.12f)return light;
            }
            // Thin margins are two surfaces but only one sheet of tissue.
            skip=k;
            off=t+(k<5?.09f:.045f);
            if(off>=far)break;
        }
        return light;
    }
    void ambient(float* target,int n,int threads) const {
        // Only the upper hemisphere is sampled here. For translucent sheets
        // mix in a small contribution from the other side during shading.
        #pragma omp parallel for num_threads(threads) schedule(dynamic,1024)
        for(int i=0;i<count;i++){
            const auto &v=vert[i];
            V normal=v.normal;
            if(normal.len2()<.2f){target[i]=1.f; continue;}
            int k=v.mat;
            // The fine hairs and grains have their own profile. They don't
            // use the same broad occlusion kernel as the other pieces.
            if(k==12||k==17){target[i]=1.f;continue;}
            normal=normal.norm();
            V a=normal.cross(fabs(normal.z)<.8f?V{0,0,1}:V{0,1,0}).norm();
            V b=normal.cross(a);
            float phase=jitter(i*1861u)*2*PI;
            float sum=0.f;
            for(int j=0;j<n;j++){
                float q=(j+.5f)/n;
                float angle=2.39996323f*j+phase;
                V d=normal*sqrtf(1.f-q)+(a*cosf(angle)+b*sinf(angle))*sqrtf(q);
                float t,u,w;
                int id=intersect(v.point,d,.016f,9.f,t,u,w);
                if(id<0)continue;
                int m=vert[tri[id].i].mat;
                if((k<5||k>=24) && (m==k||abs(k-m)==24)&&t<.16f) continue;
                sum+=(m<5||m>=24?.63f:(m==17?.19f:1.f))/(1.f+sq(t*.42f));
            }
            target[i]=sat(1.f-sum/n);
        }
    }
};

struct Stone {
    const B* data=nullptr;
    int w=0,h=0;
    // Texels store diffuse linear radiance of the entire stone, lit from
    // camera right. Alpha records glints on the reflective grains.
    V sample(float x,float y,float& glint)const{
        float u=(x+118.f)*(w/180.f)-.5f;
        float v=(72.f-y)*(h/180.f)-.5f;
        int i=int(floorf(u)),j=int(floorf(v));
        float su=u-i,sv=v-j;
        int x0=i&(w-1), x1=(i+1)&(w-1);
        int y0=(j&(h-1))*w,y1=((j+1)&(h-1))*w;
        const B *a=data+4*(x0+y0),*b=data+4*(x1+y0),
                *c=data+4*(x0+y1),*d=data+4*(x1+y1);
        auto interp=[&](int k){
            return mix(mix(float(a[k]),float(b[k]),su),mix(float(c[k]),float(d[k]),su),sv)/255.f;
        };
        glint=interp(3);
        return V{interp(0), interp(1), interp(2)};
    }
};

struct Frame {
    const Object &obj;
    const Stone &stone;
    const Path &p;
    const V* lamp;
    static constexpr int N=160;
    array<float,N*N> penumbra{};
    // Trace the local sky on the stone in millimetres. Short rays are
    // dark near contact, grazing ones pick up reflected pink light.
    void bounce(int threads){
        array<float,N*N> tex{};
        if(p.shift.z>48.f)return;
        #pragma omp parallel for num_threads(threads) schedule(dynamic,2)
        for(int y=0;y<N;y++)for(int x=0;x<N;x++){
            V o=p.rot.transpose(V{(x-N*.5f)*.25f,(y-N*.5f)*.25f,-p.shift.z});
            float total=0.;
            for(int j=0;j<24;j++){
                float phi=j*2.39996323f;
                float u=(j+.5f)/24.f;
                V d=p.rot.transpose({sqrtf(u)*cosf(phi),sqrtf(u)*sinf(phi),sqrtf(1-u)});
                float t,a,b;
                if(obj.intersect(o,d,.006f,23.f,t,a,b)>=0)
                    total+=1.f/(1.f+sq(t*.138f));
            }
            tex[y*N+x]=total/24.f;
        }
        // Integrate the visible footprint in the surface itself.
        for(int y=2;y<N-2;++y)for(int x=2;x<N-2;++x){
            float sum=0.f;
            const float w[5]={1,4,6,4,1};
            for(int j=-2;j<=2;++j)for(int i=-2;i<=2;++i)
                sum+=w[i+2]*w[j+2]*tex[(y+j)*N+(x+i)];
            penumbra[y*N+x]=sum/256.f;
        }
    }
    float occlusion(V q) const{
        float u=q.x*4.f+N*.5f,v=q.y*4.f+N*.5f;
        if(u<1.f||v<1.f||u>N-3.f||v>N-3.f)return 0.f;
        int i=int(u),j=int(v);
        const float* a=&penumbra[j*N+i];
        return mix(mix(a[0],a[1],u-i),mix(a[N],a[N+1],u-i),v-j);
    }
    // Right and up vectors in world space for sampling the morning sun.
    V a,b;
    Frame(const Object &o,const Stone &s,const Path &path,const V* glow)
      :obj(o),stone(s),p(path),lamp(glow) {
        a=V{0,0,1}.cross(sun).norm(); b=sun.cross(a);
    }
    V sun_dir(float x,float y)const {
        return sun+(a*x+b*y)*.0184f;
    }
    V bed(V q, const Path& k, float sx, float sy)const {
        float glitter;
        V color=stone.sample(q.x,q.y,glitter);
        V pos=q-k.shift;
        V morning=white;
        // Ray bounds around the whole flower exclude most of this plane.
        V dl=sun_dir(sx,sy);
        float along=-dl.dot(pos);
        if(along>0.f && pos.len2()-sq(along)<sq(18.f))
            morning=obj.transmittance(k.rot.transpose(pos), k.rot.transpose(dl), .003f, along+19.f);
        // Hemispherical sky occlusion and the pink reflection are strongest
        // at the base. The direct shadow above still follows every petal.
        float mask=occlusion(pos);
        float ao=sat(1.f-.21f*expf(-pos.len2()*.0046f)-.88f*mask);
        float base=1.f-.83f*curve(mask,.27f,.93f);
        V sky=V{.27f,.304f,.349f}*ao;
        V fill=V{.204f,.055f,.062f}*(1.f-ao);
        V beam=V{.97f,.827f,.706f}*morning;
        float edge=41.f+q.x*.36f-q.y;
        float bevel=.9f*expf(-sq((edge-1.4f)/1.16f))-.48f*expf(-edge*edge);
        V glossy=sunRGB*morning*(glitter*1.30f+.158f*bevel);
        return (color*(sky+fill+beam)+glossy)*base;
    }
    V flower(int hit, V q, V view, const Path& k,float u,float v, float sx, float sy) const {
        auto ids=obj.tri[hit];
        const auto &va=obj.vert[ids.i],&vb=obj.vert[ids.j],&vc=obj.vert[ids.k];
        float w=1.f-u-v;
        int mat=va.mat;
        auto blend=[w,u,v](auto a,auto b,auto c){return a*w+b*u+c*v;};
        V n=blend(va.normal,vb.normal,vc.normal).norm();
        V r=blend(va.diffuse,vb.diffuse,vc.diffuse);
        V tr=blend(va.transmit,vb.transmit,vc.transmit);
        float ao=blend(va.ao,vb.ao,vc.ao);
        float shine=blend(va.gloss,vb.gloss,vc.gloss);
        bool rim=mat>=24;
        if(rim)mat-=24;
        bool petal=mat<5;
        if(petal){
            float s=k.flutter[mat]*.0094f;
            n=(n-V{q.x*s,q.y*s,0}).norm();
        }
        if(n.dot(view)<0.f)n=-n;
        V norm=k.rot*n;
        V uplight=V{.255f,.293f,.377f};
        V bounce=V{.321f,.242f,.203f};
        float ground=1.f-curve(k.shift.z,6.f,39.f);
        float facing=.5f+.5f*norm.z;
        V sky=mix(bounce*(.58f+.66f*ground),uplight,facing);
        V underside=mix(uplight,bounce*(.57f+.63f*ground),facing);
        V indirect=(r*sky+tr*underside)*(.32f+.68f*ao);
        // A single soft source under the flower carries the colour of the
        // first shot. It wanes naturally as direct sunlight takes over.
        V innerDirection=V{0,0,-7.4f}-q;
        float distance=innerDirection.len2();
        float ni=fabs(n.dot(innerDirection.norm()));
        V inner=V{1.f,.71f,.595f}*(tr*(1.25f+.45f*ni)+r*.13f);
        inner=inner*((145.f/(44.f+distance))*(.54f+.55f*ao));
        V pin=V{.6f,.5f,-3.f}-q;
        float centre=6.6f/(2.f+pin.len2());
        inner=inner+tr*V{1.f,.706f,.438f}*(centre*(.56f+.55f*ao));
        V welcome=(r*V{.46f,.346f,.326f}+tr*V{.149f,.094f,.099f})*(.53f+.47f*ao);
        welcome=welcome*(.88f+.25f*sat(norm.z*.5f+.5f))+inner;
        if(k.sunlight<.99999f){
            // The original Cycles pass determines the local irradiance of
            // the two tiny lamps inside the flower during its release.
            V lampLight=blend(lamp[ids.i],lamp[ids.j],lamp[ids.k]);
            welcome=mix(lampLight,welcome,curve(k.t,.45f,1.68f)*.55f);
        }
        if(k.sunlight<.0001f)return welcome;
        V daylight=sun_dir(sx,sy);
        V d=k.rot.transpose(daylight);
        float inc=n.dot(d), ndv=sat(n.dot(view));
        V att=k.sunlight<.0001f?white:obj.transmittance(q,d,.012f,34.f,mat);
        // Diffusion within a petal softens the projected edge of a neighbor.
        V scattering=petal?mix(att,white,.105f):att;
        V key=inc>=0?r:tr;
        V direct=key*sunRGB*scattering*(1.33f*sqrtf(.032f+inc*inc));
        // Thin organic cuticle. The sun is reflected more strongly at
        // grazing angles. Not all parts share the anther's roughness.
        V h=(view+d).norm();
        float fresnel=.034f+.966f*powf(1.f-sat(view.dot(h)),5.f);
        float gloss=sq(max(.04f,shine));
        float term=sq(max(0.f,n.dot(h)))*(gloss-1.f)+1.f;
        float reflection=gloss/(PI*term*term)*fresnel;
        reflection*=sat(inc*4.f)*.48f/(.52f+ndv);
        V spec=sunRGB*att*min(1.7f,reflection)+
               V{.046f,.055f,.074f}*powf(1.f-ndv,3.f);
        float z=(k.rot*q).z+k.shift.z;
        float contact=.55f+.45f*curve(z,-.2f,3.5f);
        V inSun=(indirect*contact+direct+spec+inner*.078f);
        if(petal){
            // Blush in the transmitted light, strongest inside the cup.
            float blush=1.f-curve(sq(q.x)+sq(q.y),5.f,206.f);
            inSun=inSun*mix(V{1.f,.889f,.912f},V{1.067f,.739f,.804f},blush);
        }
        if(petal){
            float relief=blend(va.relief,vb.relief,vc.relief);
            float vein=blend(va.vein,vb.vein,vc.vein);
            float margin=1.f-curve(relief,.01f,.27f);
            float facing=sat(.52f+.033f*(k.rot*q).x);
            float backlight=sat(.75f-.61f*inc);
            float forward=(.52f+.44f*sat(norm.z)+.28f*backlight)*facing;
            float sunspot=powf(sat(.5f+.5f*norm.x),3.f);
            V tint=V{1.f,.71f,.446f}*(.077f+.18f*backlight);
            V halo=tint*(forward*(.35f+margin*.5f+.24f*sunspot))+
                   V{.079f,.063f,.050f}*(vein*ao);
            inSun=inSun+halo;
            inSun=inSun*(1.f-.075f*(1.f-ao));
        }
        if(mat==12 || mat==11){
            float gloss=powf(sat(n.dot(h)),36.f);
            V glint=V{1.f,.751f,.228f}*att*(1.34f*gloss+.028f);
            inSun=inSun*V{1.121f,1.17f,.94f}+glint;
        }
        return mix(welcome,inSun,k.sunlight);
    }
    float sample(float x,float y,const Path& k, const Sample& r,V& color)const{
        float h=(x-k.x)*(2*k.tan);
        float j=(k.y-y)*(2*k.tan*.5625f);
        float ax=r.lx*.5f*k.aperture, ay=r.ly*.5f*k.aperture;
        V o=k.pos+k.cam.a*ax+k.cam.c*ay;
        V d=k.cam.transpose({h-ax/k.focus,1.f,j-ay/k.focus});
        V so=o+k.shift;
        float tf=d.z<-.001f?-so.z/d.z:INF;
        V shadowPoint={};
        if(tf>0&&tf<500.f){
            shadowPoint=so+d*tf;
            float border=41.f+shadowPoint.x*.36f;
            if(shadowPoint.y>border) tf=INF;
        }else tf=INF;
        float len=-o.dot(d)/d.len2();
        if((o+d*len).len2()<sq(17.5f)){
            V start=k.rot.transpose(o), dir=k.rot.transpose(d);
            float t,u,v;
            int id=obj.intersect(start,dir,.03f,tf,t,u,v);
            if(id>=0){
                color=flower(id,start+dir*t,(-dir).norm(),k,u,v,r.sx,r.sy);
                return 1.f;
            }
        }
        if(tf==INF)return 0.f;
        color=bed(shadowPoint,k,r.sx,r.sy);
        return 1.f;
    }
};
} // namespace

extern "C" {
void* create(const Vertex* v,int n,const I3* f,int m,int threads) {
    return new Object(v,n,f,m,threads);
}
void drop(void* ptr){delete static_cast<Object*>(ptr);}
void bake(void* ptr,float* v,int n,int threads){
    static_cast<Object*>(ptr)->ambient(v,n,threads);
}

void trace(void* ptr,int width,int height,int l,int top,int right,int bottom,
           const Path* shutter,const B* base,const V* glow,const Sample* samples,
           int count, float* out,int threads){
    Object &obj=*static_cast<Object*>(ptr);
    const Path& p=shutter[count/2];
    obj.flex(p);
    Stone stone{base,4096,4096};
    Frame frame(obj,stone,p,glow);
    frame.bounce(threads);
    #pragma omp parallel for num_threads(threads) schedule(dynamic,4)
    for(int j=top;j<bottom;++j)for(int i=l;i<right;++i){
        float* dst=out+4*((right-l)*(j-top)+(i-l));
        int alpha=0;
        V sum={};
        U seed=(U)i * 0x9e3779b9u ^ (U)j * 0x2f8445abu;
        U cls=hash32(seed)&63u;
        for(int s=0;s<count;s++){
            const Sample& r=samples[cls*count+s];
            V rgb={};
            float valid=frame.sample((i+r.u)/width,(j+r.v)/height,shutter[s],r,rgb);
            sum=sum+rgb;
            alpha+=(int)valid;
        }
        dst[0]=sum.x/count; dst[1]=sum.y/count; dst[2]=sum.z/count;
        dst[3]=float(alpha)/count;
    }
}
}
