// Work in display-referred RGB at full 16-bit precision between decodes.
// Diffusion, horizontal scattering and local contrast all follow the actual light.
#include <cmath>
#include <cstdint>
#include <vector>
#include <algorithm>
using namespace std;
inline float unit(float x){return min(1.f,max(x,0.f));}
inline uint16_t pack(float x){return uint16_t(65535.f*unit(x)+.5f);}
struct Layer {
    int w,h;
    vector<float> data,copy;
    Layer(int w,int h):w(w),h(h),data(w*h),copy(w*h){}
    static void mean(const float* src,float *dest,int k,int n,int s){
        float c=src[0]*(k+1);
        for(int x=1;x<=k;x++)c+=src[x*s];
        float gain=1.f/(k*2+1);
        for(int x=0;x<n;x++){
            dest[x*s]=c*gain;
            c+=src[min(x+k+1,n-1)*s]-src[max(x-k,0)*s];
        }
    }
    void soften(int x,int y){
        for(int j=0;j<h;j++)mean(&data[w*j],&copy[w*j],x,w,1);
        for(int i=0;i<w;i++)mean(&copy[i],&data[i],y,h,w);
    }
    void read(float* dst,int y)const{
        float fy=max(0.f,(y-1.5f)*.25f);
        int j=min(int(fy),h-2);
        float v=unit(fy-j);
        const float *a=&data[j*w],*b=a+w;
        float prev=a[0]*(1-v)+b[0]*v;
        dst[0]=dst[1]=prev;
        for(int x=1;x<w;x++){
            float q=a[x]*(1-v)+b[x]*v;
            dst[4*x-2]=.875f*prev+.125f*q;dst[4*x-1]=.625f*prev+.375f*q;
            dst[4*x]=.375f*prev+.625f*q;dst[4*x+1]=.125f*prev+.875f*q;prev=q;
        }
        dst[w*4-2]=dst[w*4-1]=prev;
    }
};
template <typename T>
void expose(int w,int h,const T* in,uint16_t* out,const float* p){
    const float k=1.f/float(sizeof(T)==2 ? 65535:255);
    const float scale=1.f/w;
    Layer base(w/4,h/4),hot(w/4,h/4),stripe(w/4,h/4);
    for(int j=0;j<h/4;j++)for(int i=0;i<w/4;i++){
        float lum=0,f=0;
        for(int y=0;y<4;y++){
            auto q=&in[((4*j+y)*w+4*i)*3];
            for(int x=0;x<4;x++,q+=3){
                float l=(.0722f*q[0]+.7152f*q[1]+.2126f*q[2])*k;
                float z=max(l-.675f,0.f);
                lum+=l;
                f+=z*z*9.465f;
            }
        }
        base.data[i+w/4*j]=lum*.0625f;
        hot.data[i+w/4*j]=f*.0625f;
    }
    stripe.data=hot.data;
    for(int i=0;i<3;i++){
        base.soften(6+i,6+i);
        hot.soften(4+i,4+i);
        stripe.soften(19+i*4,1);
    }
    vector<float> b0(w),b1(w),b2(w),rx(w);
    for(int x=0;x<w;x++)rx[x]=powf((2.f*x-w)*scale,2);
    for(int y=0;y<h;y++){
        base.read(b0.data(),y);
        hot.read(b1.data(),y);
        stripe.read(b2.data(),y);
        const float ry=powf((2.f*y-h)*scale*1.26f,2);
        auto o=out+3*y*w;
        auto q=in+3*y*w;
        const float bottom=unit((y-.48f*h)/(h*.57f));
        for(int x=0;x<w;x++,q+=3,o+=3){
            float b=q[0]*k,g=q[1]*k,r=q[2]*k;
            float l=.0722f*b+.7152f*g+.2126f*r;
            float c=4.f*l*(1.f-l),edge=rx[x]+ry;
            // Limited local contrast never grows without bound at a silhouette.
            float delta=l-b0[x];
            float lift=p[0]*c + p[1]*c*(l-.48f)
                 +p[2]*(1.0f-.5f*abs(2*l-1))*delta/(1+5.5f*abs(delta));
            float scene=l+lift;
            float red=unit(l-.3f);
            float dark=unit(.54f-l);
            float latitude=1.f-p[5]*edge*(.38f+.42f*edge)-p[8]*bottom*bottom;
            float sat=1.f+p[3]*(1-.5f*(max(r,max(g,b))-min(r,min(g,b))));
            float warmth=c*(p[6]*(.17f+red)-p[7]*dark);
            float glow=p[4]*(b1[x]+.25f*b2[x])*(1.f-.81f*l);
            float m=latitude;
            o[0]=pack((scene+(b-l)*sat-1.13f*warmth+.76f*glow)*m);
            o[1]=pack((scene+(g-l)*sat+.05f*warmth+.94f*glow)*m);
            o[2]=pack((scene+(r-l)*sat+.94f*warmth+1.18f*glow)*m);
        }
    }
}
extern "C" void finish(int w,int h,int bytes,const void *in,uint16_t* out,const float* p){
    if(bytes==2)expose(w,h,(const uint16_t*)in,out,p);
    else expose(w,h,(const uint8_t*)in,out,p);
}
