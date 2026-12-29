// CPU visibility pass for the original city meshes. No lighting or imported images.
// Render IDs in a two-dimensional multisample buffer with a true perspective
// depth test. A different sample time and subpixel phase is used per exposure.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using std::max;
using std::min;

namespace {
struct Vec {float x, y, z;};
struct Tri {int a, b, c;};
struct Node {float u,v,z;};
struct Raster {
    int width, height;
    std::vector<float> front;
    std::vector<uint8_t> layer;
    std::vector<Node> temp;
    Raster(int w, int h):width(w),height(h),front(size_t(w)*h),layer(size_t(w)*h) {}
    void reset(){
        std::fill(front.begin(),front.end(),0.f);
        std::fill(layer.begin(),layer.end(),0);
    }
    void draw(int id,const double* c, int nv, const Vec* v, int nf, const Tri* f, float dx, float dy){
        float camx=c[0],camy=c[1],camz=c[2], fx=width*.5/c[12];
        float xx=width*.5f+dx,yy=height*.5f+dy;
        temp.resize(nv);
        for(int i=0;i<nv;i++){
            float x=v[i].x-camx,y=v[i].y-camy,z=v[i].z-camz;
            float inv=1.f/(x*float(c[9])+y*float(c[10])+z*float(c[11]));
            temp[i]={xx+fx*inv*(x*float(c[3])+y*float(c[4])+z*float(c[5])),
                     yy-fx*inv*(x*float(c[6])+y*float(c[7])+z*float(c[8])),inv};
        }
        for(int i=0;i<nf;i++){
            const Tri& tri=f[i];
            auto a=temp[tri.a], b=temp[tri.b], d=temp[tri.c];
            // Retained architectural and vessel surfaces are forward-facing
            // throughout their advertised time windows. Discard crossing
            // faces in the unseen terrain behind the camera.
            if(!(a.z>0 && b.z>0 && d.z>0))continue;
            float xl=min(a.u,min(b.u,d.u)), xr=max(a.u,max(b.u,d.u));
            float yt=min(a.v,min(b.v,d.v)), yb=max(a.v,max(b.v,d.v));
            if(xr<.5f || xl>width-.5f || yb<.5f || yt>height-.5f)continue;
            int x0=int(ceilf(max(0.f,xl-.5f))), x1=int(min(width-1.f,xr-.5f));
            int y0=int(ceilf(max(0.f,yt-.5f))), y1=int(min(height-1.f,yb-.5f));
            if(x0>x1||y0>y1)continue;
            float ux=b.u-a.u, uy=b.v-a.v;
            float vx=d.u-a.u, vy=d.v-a.v;
            float cross=ux*vy-uy*vx;
            if(fabsf(cross)<1.e-8f)continue;
            float norm=1.f/cross;
            float off=x0+.5f-a.u;
            for(int y=y0;y<=y1;y++){
                int idx=y*width+x0;
                float t=y+.5f-a.v;
                float rowx=off*vy-t*vx,rowy=t*ux-off*uy;
                for(int x=x0;x<=x1;x++,idx++){
                    float r=(rowx+(x-x0)*vy)*norm;
                    float s=(rowy-(x-x0)*uy)*norm;
                    if((r>=-1.e-6f)&(s>=-1.e-6f)&(r+s<=1.000001f)){
                        float w=a.z+r*(b.z-a.z)+s*(d.z-a.z);
                        if(w>front[idx]){front[idx]=w;layer[idx]=id;}
                    }
                }
            }
        }
    }
};
}
extern "C" void* new_grid(int w,int h){return new Raster(w,h);}
extern "C" void clear_grid(Raster* r){ r->reset(); }
extern "C" void free_grid(Raster* r){delete r;}
extern "C" void draw(Raster* r,int id,const double* c,int nv,const Vec* v,int nf,const Tri* f,float dx,float dy){
    r->draw(id,c,nv,v,nf,f,dx,dy);
}
extern "C" void read_grid(Raster* r,int scale,int count,uint8_t* target){
    int w=r->width,h=r->height,n=(w/scale)*(h/scale);
    // Increment a single aligned row per label instead of scanning each
    // ID across the frame. Target is caller-owned and supports accumulation.
    for(int y=0;y<h;y++){
        int start=y*w, dst=(y/scale)*(w/scale);
        const auto* src=r->layer.data()+start;
        for(int x=0;x<w;x++) {
            int id=src[x];
            if(id>0&&id<=count)target[(id-1)*n+dst+x/scale]++;
        }
    }
}
