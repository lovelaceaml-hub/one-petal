// Back-project the target depth sample into neighboring calibrated exposures.
// Pixel coordinates refer to centers. Positive view Z points into the picture.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
#include <cstring>
#include <immintrin.h>

namespace {
using Byte=std::uint8_t;
using Code=std::uint16_t;
using std::min;
using std::max;
using std::clamp;
using std::sqrt;

const auto Z=[]{
    std::array<float,65536> table{};
    for(int k=1;k<65535;k++)table[k]=std::exp2((12290.f-k)/3200.f);
    // Infinite sky and the empty foreground search sentinel both have 1/Z = 0.
    return table;
}();
inline float square(float t){return t*t;}
inline float saturate(float t){return clamp(t,0.f,1.f);}
inline float smooth(float t){t=saturate(t);return t*t*(3-2*t);}

// SIMD works on all three channels together. Keep the native 24-bit input stride.
using RGB = float __attribute__((vector_size(16)));
inline RGB mix(RGB a,RGB b,float t){return a+(b-a)*t;}
inline RGB linear(RGB a){return a*a;}
inline RGB gamma(RGB a){return _mm_sqrt_ps(a);}
inline float difference(RGB a,RGB b){
    RGB d=a-b;
    return max({std::abs(d[0]),std::abs(d[1]),std::abs(d[2])});
}
inline RGB unpack(__m128i bytes){return _mm_cvtepi32_ps(_mm_cvtepu8_epi32(bytes));}
inline RGB read(const Byte*p){
    std::uint16_t bg;
    std::memcpy(&bg,p,2);
    return unpack(_mm_cvtsi32_si128(bg+(p[2]<<16)));
}
inline void write(Byte*p,RGB c){
    __m128i v=_mm_cvttps_epi32(c+.5f);
    v=_mm_packus_epi32(v,v);
    v=_mm_packus_epi16(v,v);
    unsigned bytes=_mm_cvtsi128_si32(v);
    p[0]=Byte(bytes);p[1]=Byte(bytes>>8);p[2]=Byte(bytes>>16);
}

struct XY {float x,y;};
inline XY operator+(XY a,XY b){return {a.x+b.x,a.y+b.y};}
inline XY operator-(XY a,XY b){return {a.x-b.x,a.y-b.y};}
inline XY operator*(XY p,float t){return {p.x*t,p.y*t};}
inline float norm2(XY a){return a.x*a.x+a.y*a.y;}

struct Matrix {
    const float* m;
    float row(int r,XY p)const{return m[r]*p.x+m[r+1]*p.y+m[r+2];}
    // Ray in the shutter camera projected onto a fronto-parallel plane
    // in the center camera. The intersection is affine in inverse depth.
    void ray(XY p,XY& infinity,XY& parallax)const{
        float k=1.f/row(8,p);
        XY q={row(0,p)*k,row(4,p)*k};
        infinity=q-p;
        parallax=XY{m[3],m[7]}-q*m[11];
    }
};
struct Frame {
    int w,h; XY center;
    bool inside(XY p)const{return p.x>=0&&p.y>=0&&p.x<=w-1&&p.y<=h-1;}
    int index(XY p)const{return int(p.y+.5f)*w+int(p.x+.5f);}
    RGB filter(const RGB*base,XY p)const{
        int x=min(w-2,int(p.x)),y=min(h-2,int(p.y));
        float u=p.x-x,v=p.y-y;
        const auto* t=base+y*w+x;
        return mix(mix(t[0],t[1],u),mix(t[w],t[w+1],u),v);
    }
};

// A clamped cubic preserves mortar and thin lattice detail. Only use this
// footprint on locally agreeing surfaces. Never extrapolate across the edge.
struct Weights {
    float a,b,c,d;
    explicit Weights(float u){
        float v=1-u;
        // Compensate for the loss of contrast on resampled frames. The
        // center pair keeps the zeroth and first moments exactly intact.
        a=-.94f*u*v*v; d=-.94f*v*u*u;
        b=v-2*a+d; c=u+a-2*d;
    }
    RGB row(const Byte*p)const{
        // Exactly four BGR pixels, even on the bottom right of the image.
        int tail;
        std::memcpy(&tail,p+5,4);
        __m128i s=_mm_loadl_epi64(reinterpret_cast<const __m128i_u*>(p-3));
        s=_mm_insert_epi32(s,tail,2);
        return unpack(s)*a+unpack(_mm_srli_si128(s,3))*b+
               unpack(_mm_srli_si128(s,6))*c+unpack(_mm_srli_si128(s,9))*d;
    }
};
inline RGB guarded(RGB t,RGB a,RGB b,RGB c,RGB d){
    RGB lo=_mm_min_ps(_mm_min_ps(a,b),_mm_min_ps(c,d));
    RGB hi=_mm_max_ps(_mm_max_ps(a,b),_mm_max_ps(c,d));
    return _mm_min_ps(hi+1.5f,_mm_max_ps(lo-1.5f,t));
}
struct Sample {RGB value{};float confidence=0.f;bool inside=false;};
struct Exposure {
    const Byte* color;
    const Code* depth;
    Matrix view;
    const Frame* frame;
    bool long_shutter;

    Sample sample(XY p,float inv)const{
        const float*m=view.m;
        float z=view.row(8,p)+m[11]*inv;
        if(z<.025f)return {};
        float scale=1.f/z;
        XY q={(view.row(0,p)+m[3]*inv)*scale,(view.row(4,p)+m[7]*inv)*scale};
        XY xy=q+frame->center;
        int w=frame->w,h=frame->h;
        float edge=min(min(xy.x,xy.y),min(w-1-xy.x,h-1-xy.y));
        if(edge<=-.75f)return {};
        float x=clamp(xy.x,0.f,float(w-1)),y=clamp(xy.y,0.f,float(h-1));
        int i=min(w-2,int(x)),j=min(h-2,int(y)),offset=j*w+i;
        float u=x-i,v=y-j;
        auto* src=color+3*offset;
        auto* d=depth+offset;
        float expected=inv*scale;
        // Convert the Z discrepancy into approximate lost image alignment.
        // A relative term protects sky silhouettes during a pure rotation.
        float sensitive=square(m[3]-q.x*m[11])+square(m[7]-q.y*m[11])
                        +square(17.f/(expected+.00018f));
        // A sample closer to the camera can hide the intended point.
        // More distant taps retain the fractional coverage of thin ironwork.
        auto error=[&](int k){return sensitive*square(max(0.f,Z[d[k]]-expected));};
        float da=error(0),db=error(1),dc=error(w),dd=error(w+1);
        float border=smooth((edge+.75f)/1.75f);
        RGB a=read(src),b=read(src+3),c=read(src+3*w),e=read(src+3*w+3);
        if(max(max(da,db),max(dc,dd))<.34f&&i>0&&i<w-2&&j>0&&j<h-2){
            Weights l(u),s(v);
            int stride=3*w;
            RGB rgb=l.row(src-stride)*s.a+l.row(src)*s.b+
                    l.row(src+stride)*s.c+l.row(src+2*stride)*s.d;
            RGB result=guarded(rgb,a,b,c,e);
            return {result,border,true};
        }
        RGB full=mix(mix(a,b,u),mix(c,e,u),v);
        auto visibility=[](float r){return smooth((3.02f-r)/2.7f);};
        float wa=(1-u)*(1-v)*visibility(da),wb=u*(1-v)*visibility(db);
        float wc=(1-u)*v*visibility(dc),wd=u*v*visibility(dd);
        float sum=wa+wb+wc+wd;
        if(sum<.0001f)return {full,0.f,true};
        RGB surface=(a*wa+b*wb+c*wc+e*wd)*(1.f/sum);
        // Long exposures already contain fractional foreground coverage.
        float aa=(long_shutter?.68f:.29f)*(.28f+.72f*sum);
        return {mix(surface,full,aa),border*sum,true};
    }
};

struct Camera {
    Frame image;
    const Code* target;
    const Code* nearby;
    const Exposure* source;
    int n;
    float t;
    Byte* kind;

    // Only after optical visibility, outside views and agreeing low-coverage
    // samples have been exhausted do we extend adjacent same-depth surfaces.
    void repair(RGB*c,int index)const{
        int x=index%image.w,y=index/image.w;
        float center=Z[target[index]];
        RGB total{};float weight=0;
        constexpr int dx[]={1,-1,0,0,1,1,-1,-1},dy[]={0,0,1,-1,1,-1,1,-1};
        for(int r:{1,2,3,5,8,13,21,34,55,89}){
            for(int j=0;j<8;j++){
                int u=x+r*dx[j],v=y+r*dy[j];
                if(u<0||v<0||u>=image.w||v>=image.h)continue;
                int k=v*image.w+u;
                if(kind[k]<1||kind[k]>4)continue;
                float z=Z[target[k]];
                float mismatch=(center-z)/((center+z+.00018f)*(.005f+.0022f*r));
                float match=1.f/(1+square(mismatch));
                float w=match*match/(r*r*(1+(j>=4)));
                total=total+c[k]*w;
                weight+=w;
            }
            if(r>=2&&weight>.3f/(r*r))break;
        }
        if(weight>1.e-6f){c[index]=total*(1.f/weight);kind[index]=5;}
        else kind[index]=6;
    }

    // A pixel with its central ray in the sky can contain part of the
    // antenna or lattice. Move that mixed sample with the adjacent contour.
    // The shutter still uses the actual range of the central ray.
    float surface(int k,int x,int y)const{
        if(target[k]||!nearby||nearby[k]==65535)return Z[target[k]];
        Code closest=65535;
        for(int j=max(y-2,0);j<=min(y+2,image.h-1);j++){
            const Code* row=target+j*image.w;
            for(int i=max(x-2,0);i<=min(x+2,image.w-1);i++)
                if(row[i])closest=min(closest,row[i]);
        }
        return Z[closest];
    }

    void gather(RGB*colors)const{
        if(n==1){
            auto* src=source[0].color;
            for(int i=0;i<image.w*image.h;i++){colors[i]=read(src+3*i);kind[i]=7;}
            return;
        }
        std::vector<int> missing;
        float phase=.54f*t+.46f*smooth(t);
        for(int y=0,k=0;y<image.h;y++)for(int x=0;x<image.w;x++,k++){
            XY p=XY{float(x),float(y)}-image.center;
            float inv=surface(k,x,y);
            Sample a=source[0].sample(p,inv),b=source[1].sample(p,inv);
            float ca=a.confidence,cb=b.confidence;
            float wa=(1-phase)*ca*(.4f+.6f*ca),wb=phase*cb*(.4f+.6f*cb);
            RGB sum=a.value*wa+b.value*wb;
            float weight=wa+wb;
            int tag=(ca>.08f&&cb>.08f)?1:2;
            if(max(ca,cb)<.45f){
                float rescue=.55f*(1-smooth(max(ca,cb)/.45f));
                for(int j=2;j<n;j++){
                    Sample other=source[j].sample(p,inv);
                    float w=rescue*other.confidence*other.confidence;
                    sum=sum+other.value*w;weight+=w;
                    if(w>.0075f)tag=3;
                }
            }
            if(weight>.014f){
                colors[k]=sum*(1.f/weight);kind[k]=Byte(tag);continue;
            }
            if(a.inside&&b.inside){
                colors[k]=mix(a.value,b.value,phase);
                if(difference(a.value,b.value)<9.f){kind[k]=4;continue;}
            } else if(a.inside||b.inside){
                colors[k]=a.inside?a.value:b.value;
            } else {
                colors[k]=read(source[phase>.5f].color+3*k);
            }
            kind[k]=0;
            missing.push_back(k);
        }
        for(int k:missing)repair(colors,k);
    }
};

// Fit the two actual shutter endpoints and the exact central observation.
// Only shorten the exposure if the resulting displacement exceeds the cap.
struct Arc{
    XY d,c;
    float half;
    void fit(XY left,XY right,float cap){
        d=(right-left)*.5f;
        c=(right+left)*.5f;
        float d2=norm2(d);
        float s=1.f/sqrt(sqrt(1+square(d2*4/(cap*cap))));
        d=d*s;
        c=c*(s*s);
        half=sqrt(d2)*s;
    }
    XY at(XY p,float t)const{return p+d*t+c*(t*t);}
};

void integrate(const Camera&cam,RGB*image,const Matrix*ray,float cap,Byte* out,float*length){
    const Frame& frame=cam.image;
    const auto*z=cam.target;
    for(int i=0;i<frame.w*frame.h;i++)image[i]=linear(image[i]);
    for(int y=0,k=0;y<frame.h;y++)for(int x=0;x<frame.w;x++,k++){
        XY center{float(x),float(y)},p=center-frame.center;
        XY lo,hi,j0,j1;
        ray[0].ray(p,lo,j0);ray[1].ray(p,hi,j1);
        float inv=Z[z[k]],nearZ=Z[cam.nearby[k]];
        Arc track,front;
        track.fit(lo+j0*inv,hi+j1*inv,cap);
        if(length)length[k]=track.half*2;
        // Distinct near and far rays can cross at a brick or treetop edge.
        // Observe the nearer one if it covers this point during the exposure.
        bool layers=nearZ>inv&&norm2(j0-j1)*square(nearZ-inv)>.98f;
        float farthest=track.half;
        if(layers){
            front.fit(lo+j0*nearZ,hi+j1*nearZ,cap);
            layers=norm2(front.d-track.d)>.23f;
            if(layers)farthest=max(farthest,front.half);
        }
        RGB total=image[k];float mass=1.f;
        float slots=farthest/.856f;
        if(slots>.5f){
            float slope=layers?1.f/(nearZ-inv):0.f;
            auto sample=[&](float t,float w){
                XY a=track.at(center,t);
                if(!frame.inside(a))return;
                RGB v=frame.filter(image,a);
                if(layers){
                    XY b=front.at(center,t);
                    if(frame.inside(b)){
                        float za=Z[z[frame.index(a)]],zb=Z[z[frame.index(b)]];
                        float coverage=smooth(((max(za,zb)-inv)*slope-.125f)*1.38f);
                        if(coverage>0)v=mix(v,frame.filter(image,b),coverage);
                    }
                }
                total=total+v*w;mass+=w;
            };
            // Fractional end bins avoid a discontinuity at each new tap.
            for(float u=.5f;u<slots;u+=1.f){
                float w=min(1.f,slots-u);
                float t=(u+.5f*w)/slots;
                sample(t,w);sample(-t,w);
            }
        }
        write(out+3*k,gamma(total*(1.f/mass)));
    }
}
}

extern "C" int reconstruct(int w,int h,const Code* z,const Code* foreground,
             const Byte** input,const Code** depths,const float* matrices,int count,
             float fraction,int long_shutter,const float* rays,float cap,
             Byte* dest,Byte* labels,float* length){
    if(w<4||h<4||count<1||count>4||cap<1||cap>32||(rays&&!foreground))return 1;
    try{
        Frame frame{w,h,{(w-1)*.5f,(h-1)*.5f}};
        Exposure source[4];
        for(int i=0;i<count;i++)source[i]={input[i],depths[i],{matrices+12*i},&frame,bool(long_shutter)};
        Camera c{frame,z,foreground,source,count,fraction,labels};
        std::vector<RGB> light(size_t(w)*h);
        c.gather(light.data());
        if(rays){
            const Matrix interval[]={{rays},{rays+12}};
            integrate(c,light.data(),interval,cap,dest,length);
        }else for(int i=0;i<w*h;i++)write(dest+3*i,light[i]);
        return 0;
    }catch(...){return 2;}
}
