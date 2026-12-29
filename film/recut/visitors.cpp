// Screen and light visibility for the arriving congregation.
// The Cycles depth buffer stores distance on the lens axis, in metres.
// Coordinates here are local to the wall of the building.
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <vector>
using std::max;
using std::min;
using std::vector;

struct Vec {
    float x,y,z;
    Vec operator+(Vec b)const{return {x+b.x,y+b.y,z+b.z};}
    Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
    Vec operator*(float f)const{return {x*f,y*f,z*f};}
    Vec operator*(Vec b)const{return {x*b.x,y*b.y,z*b.z};}
    float dot(Vec b)const{return x*b.x+y*b.y+z*b.z;}
    Vec cross(Vec b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    Vec unit()const{return *this*(1.f/std::sqrt(dot(*this)+1.e-18f));}
};
struct Face {int a,b,c;};
struct RGBA {Vec rgb;float z;};
static inline float sat(float v){return min(1.f,max(0.f,v));}
static inline float ramp(float x){x=sat(x);return x*x*(3.f-2.f*x);}

template<class Draw>
static inline void raster(Vec p,Vec q,Vec r,int W,int H,Draw draw){
    int x0=max(0,int(std::ceil(min(p.x,min(q.x,r.x)))));
    int x1=min(W-1,int(std::floor(max(p.x,max(q.x,r.x)))));
    int y0=max(0,int(std::ceil(min(p.y,min(q.y,r.y)))));
    int y1=min(H-1,int(std::floor(max(p.y,max(q.y,r.y)))));
    if(x1<x0||y1<y0)return;
    Vec a=q-p,b=r-p;
    float det=a.x*b.y-a.y*b.x;
    if(std::abs(det)<1.e-8f)return;
    a=a*(1.f/det);b=b*(1.f/det);
    for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x){
        float u=(x-p.x)*b.y-(y-p.y)*b.x;
        float v=(y-p.y)*a.x-(x-p.x)*a.y;
        float w=1.f-u-v;
        if(min(u,min(v,w))>=-1.e-6f)
            draw(x,y,u,v,w,p.z*w+q.z*u+r.z*v);
    }
}

// The shadow plane has rectangular cells on the parking lot. This keeps the
// shoe contacts sharp and lets the shadow of a head broaden with separation.
struct Map {
    int w,h;
    float rho;
    Vec slope;
    Map(int w,int h,Vec sun):w(w),h(h),rho(w/40.f),slope(sun*(1.f/sun.z)){}
    Vec proj(Vec x)const{
        return {(x.x-slope.x*x.z+20.f)*rho,(x.y-slope.y*x.z+18.f)*rho,x.z};
    }
    void add(float *z,int n,int m,const Vec* vert,const Face* face)const{
        vector<Vec> points(n);
        for(int i=0;i<n;i++)points[i]=proj(vert[i]);
        for(int i=0;i<m;i++){
            auto [a,b,c]=face[i];
            raster(points[a],points[b],points[c],w,h,[&](int x,int y,float,float,float,float d){
                float& item=z[x+w*y];
                item=max(item,d);
            });
        }
    }
    float hit(const float* map,Vec v,float bias,float penumbra)const{
        Vec t=proj(v);
        int u=int(t.x+.5f),k=int(t.y+.5f);
        if(u<7||u>=w-7||k<7||k>=h-7)return 0;
        const float* z=map+k*w+u;
        float c=v.z+bias;
        int d=min(5,max(1,int(penumbra*rho+.5f)));
        float sh=0;
        for(int j=-d;j<=d;j+=d)
            for(int i=-d;i<=d;i+=d)
                sh+=z[j*w+i]>c;
        return sh*(1.f/9.f);
    }
};

extern "C" void cover(int w,int h,Vec* sun,float* z,int n,int m,const Vec* vert,const Face* faces){
    Map(w,h,*sun).add(z,n,m,vert,faces);
}

extern "C" void light(int W,int H,const Vec *camera,const float *depth,
                 int sw,int sh,const float *building,int n,int m,
                 const Vec *positions,const Face *f,const Vec *pigment,
                 int ss,Vec *base){
    Vec eye=camera[0],right=camera[1],up=camera[2],forward=camera[3],sun=camera[4].unit();
    float lens=camera[5].x;
    Map lm(sw,sh,sun);
    vector<float> moving(sw*sh,-100.f);
    lm.add(moving.data(),n,m,positions,f);
    vector<Vec> points(n),norms(n);
    int x0=W,y0=H,x1=0,y1=0;
    for(int j=0;j<n;j++){
        Vec v=positions[j]-eye;
        float d=v.dot(forward);
        Vec p={W*.5f+lens*v.dot(right)/d,H*.5f-lens*v.dot(up)/d,d};
        x0=min(x0,int(p.x)); x1=max(x1,int(p.x));
        y0=min(y0,int(p.y)); y1=max(y1,int(p.y));
        points[j]=p;
    }
    for(int i=0;i<m;i++){
        auto [a,b,c]=f[i];
        Vec d=(positions[b]-positions[a]).cross(positions[c]-positions[a]).unit();
        norms[a]=norms[a]+d;norms[b]=norms[b]+d;norms[c]=norms[c]+d;
    }
    for(Vec& a:norms)a=a.unit();
    x0=max(0,x0-2);x1=min(W,x1+3);
    y0=max(0,y0-2);y1=min(H,y1+3);
    if(x0>=x1||y0>=y1)return;
    int w=ss*(x1-x0),h=ss*(y1-y0);
    for(Vec& p:points){
        p.x=(p.x-x0)*ss-.5f;p.y=(p.y-y0)*ss-.5f;
    }
    vector<RGBA> fg(w*h,RGBA{{},1.e6f});
    for(int i=0;i<m;i++){
        auto [a,b,c]=f[i];
        raster(points[a],points[b],points[c],w,h,[&](int x,int y,float u,float v,float t,float d){
            RGBA& px=fg[x+y*w];
            if(d>=px.z||d>depth[x0+x/ss+(y0+y/ss)*W]+.044f)return;
            Vec p=positions[a]*t+positions[b]*u+positions[c]*v;
            Vec N=(norms[a]*t+norms[b]*u+norms[c]*v).unit();
            Vec V=(eye-p).unit();
            if(N.dot(V)<0)N=N*(-1.f);
            // Skylight, bounce from the warm paving and the low morning sun.
            float cover=lm.hit(building,p,.038f,.024f);
            float self=lm.hit(moving.data(),p,.036f,.012f);
            float beam=(1.f-cover)*(1.f-.90f*self);
            float k=sat(.50f+.50f*N.z);
            float lit=max(0.f,N.dot(sun));
            float floor=ramp((.30f-p.z)*2.8f);
            float hall=ramp((p.y+2.75f)*.47f)*sat((8.f-std::abs(p.x))*.85f);
            float contact=(1.f-.25f*floor)*(1.f-.17f*self)*(1.f-.10f*cover);
            Vec amb=(Vec{.34f,.319f,.316f}*(1.f-k)+Vec{.47f,.646f,.884f}*k)*contact;
            amb=amb*(1.f-.64f*hall)+Vec{.070f,.042f,.014f}*hall;
            Vec direct=Vec{1.58f,1.38f,1.12f}*(lit*beam);
            float rim=1.f-N.dot(V);
            float shine=(.026f*std::pow(max(0.f,N.dot((sun+V).unit())),24.f)
                        +.035f*rim*rim*rim)*beam;
            Vec col=pigment[i]*(amb+direct)+Vec{1.f,.89f,.74f}*shine;
            px={col,d};
        });
    }
    int left=max(0,x0-int(lens*.135f)),rightmost=min(W,x1+int(lens*.044f));
    int top=max(0,y0-int(lens*.02f)),bottom=min(H,y1+int(lens*.018f));
    float step=1.f/(ss*ss);
    for(int y=top;y<bottom;y++){
        Vec r=forward+up*((H*.5f-.5f-y)/lens);
        for(int x=left;x<rightmost;x++){
            int at=x+y*W;float d=depth[at];
            Vec b=base[at];
            if(d>17.f&&d<45.f){
                Vec q=eye+(r+right*((x+.5f-W*.5f)/lens))*d;
                if(q.z<2.25f&&q.y<.1f){
                    float occ=lm.hit(moving.data(),q,.018f,.016f);
                    if(occ>.001f || lm.hit(moving.data(),q,.03f,.043f)>.0f){
                        float z=lm.proj(q).x,k=lm.proj(q).y;
                        int u=int(k+.5f)*sw+int(z+.5f);
                        float pen=sat((moving[u]-q.z)*.65f);
                        float blur=lm.hit(moving.data(),q,.015f,.042f);
                        float cloth=.35f*occ+.65f*blur;
                        if(occ>=.99f)cloth+=.10f*(1.f-pen);
                        float pre=lm.hit(building,q,.064f,.024f);
                        float dark=cloth*(1.f-.77f*pre);
                        b=b*(Vec{1,1,1}-Vec{.606f,.516f,.401f}*dark);
                    }
                }
            }
            if(x>=x0&&x<x1&&y>=y0&&y<y1){
                Vec sum={};
                int count=0;
                for(int j=0;j<ss;j++){
                    auto ptr=&fg[((y-y0)*ss+j)*w+(x-x0)*ss];
                    for(int i=0;i<ss;i++)if(ptr[i].z<1.e5f){
                        count++;sum=sum+ptr[i].rgb;
                    }
                }
                if(count)b=b*(1.f-count*step)+sum*step;
            }
            base[at]=b;
        }
    }
}
