// Silhouette-only pass using the same mesh flex, lens and shutter as the fall.
// Include the project's renderer locally. No external code is packaged here.
#include "heart/fall/macro.cpp"

namespace {
bool covered(const Object &obj, float x, float y, const Path& k, const Sample& r) {
    float h=(x-k.x)*(2*k.tan), j=(k.y-y)*(2*k.tan*.5625f);
    const float ax=r.lx*.5f*k.aperture, ay=r.ly*.5f*k.aperture;
    const V o=k.pos+k.cam.a*ax+k.cam.c*ay;
    const V d=k.cam.transpose({h-ax/k.focus,1.f,j-ay/k.focus});
    const float len=-o.dot(d)/d.len2();
    if ((o+d*len).len2()>=sq(17.5f)) return false;
    const V start=k.rot.transpose(o), dir=k.rot.transpose(d);
    RTCRay ray;
    ray.org_x=start.x; ray.org_y=start.y; ray.org_z=start.z; ray.tnear=.03f;
    ray.dir_x=dir.x; ray.dir_y=dir.y; ray.dir_z=dir.z; ray.tfar=INF;
    ray.time=0.f; ray.mask=~0u; ray.id=0; ray.flags=0;
    rtcOccluded1(obj.scene, &ray);
    return ray.tfar<0.f;
}
}

extern "C" {
// For conservative candidate edge detection. No lens blur in this pass.
void silhouette(void *ptr, int w, int h, const Path* k, B* out) {
    Object &obj=*static_cast<Object*>(ptr);
    obj.flex(*k);
    const Sample r={};
    for (int j=0;j<h;++j) for (int i=0;i<w;++i)
        out[j*w+i]=255*covered(obj,(i+.5f)/w,(j+.5f)/h,*k,r);
}
// Run the full lens and shutter only along silhouette edges.
void aperture(void *ptr, int w, int h, const Path* shutter, const Sample *samples,
        int count, const B* edge, B* out){
    const Object &obj=*static_cast<Object*>(ptr);
    for (int j=0;j<h;++j) for (int i=0;i<w;++i) {
        if (!edge[j*w+i]) continue;
        int alpha=0;
        U seed=(U)i * 0x9e3779b9u ^ (U)j * 0x2f8445abu;
        U cls=hash32(seed)&63u;
        for (int s=0;s<count;++s) {
            const Sample& r=samples[cls*count+s];
            alpha+=covered(obj,(i+r.u)/w,(j+r.v)/h,shutter[s],r);
        }
        out[j*w+i]=(alpha*255+count/2)/count;
    }
}
}
