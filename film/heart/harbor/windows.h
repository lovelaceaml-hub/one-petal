#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

// Facade coordinates have one bay per U and one storey per V. Unit pixel
// width is the approximate width of one pixel on a frontal plane in metres.
// Use a larger width at oblique angles. All sampling stays in object space.
namespace petal_ny {
struct Window {
    float cover;   // 0 opaque wall, 1 glass
    float warm;    // 0 cool white, 1 warm interior
    float light;   // illuminated fraction, including coverage
};

namespace rooms {
inline std::uint32_t mix(std::uint32_t x) {
    x ^= x>>16; x *= 0x7feb352du; x ^= x>>15; x *= 0x846ca68bu;
    return x^(x>>16);
}
inline float rnd(std::uint32_t x) {
    return float(mix(x)>>8)*(1.f/16777216.f);
}
inline float sat(float x) { return std::clamp(x,0.f,1.f); }
// Integrated rectangular pulse at the edges of a pixel footprint.
inline float area(float a,float b,float lo,float hi) {
    return std::max(0.f,std::min(b,hi)-std::max(a,lo));
}
inline float stripe(float center,float width,float lo,float hi) {
    float a=center-.5f*width,b=a+width;
    float coverage=area(a,b,lo,hi);
    if (a<0.f) coverage+=area(a,b,lo-1.f,hi-1.f);
    if (b>1.f) coverage+=area(a,b,lo+1.f,hi+1.f);
    return coverage/width;
}
}

inline Window window(int material,std::uint32_t id,int glow,
                     float u,float v,float world_pixel_span) {
    using namespace rooms;
    if (material<5 || material>8) return {0.f,0.f,0.f};
    const bool pane=material==6, office=material==5 || pane;
    auto seed=mix(id*0x49f4e72du+7u);
    float b0=rnd(seed), b1=rnd(seed+1u);
    float px=std::max(.002f,world_pixel_span);
    float fw=std::min(1.f,px*(office?.47f:.41f));
    float fh=std::min(1.f,px*.269f);
    float U=std::floor(u), V=std::floor(v);
    float x=u-U, y=v-V;
    float border=office?.020f+.027f*b0:
                 (material==7?.218f:.166f)+.061f*b1;
    float sill=office?.068f+.12f*b1:.155f+.09f*b0;
    float head=office?.856f+.116f*b0:.82f+.086f*b1;
    float cover=1.f;
    if (!pane) {
        float glass=stripe(x,fw,border,1.f-border);
        if (office && b1>.32f)
            glass-=stripe(x,fw,.491f,.509f)*.90f;
        float clear=stripe(y,fh,sill,head);
        if (b0>.58f)
            clear-=stripe(y,fh,head-.153f,head-.139f)*.82f;
        cover=sat(glass*clear);
    }
    if (cover<=.0001f) return {0.f,.5f,0.f};
    // Adjacent bays often share a suite and a color temperature. Their
    // blinds, interior exposure and occasional dark office vary separately.
    auto row=seed+std::uint32_t(int(V))*0x86b5419du;
    int suite=int(std::floor((U+3.f*b0)/(office?2.f+float(seed%4):2.f)));
    auto zone=row+std::uint32_t(suite)*0x4a726fd9u;
    auto cell=row+std::uint32_t(int(U))*0x32d153c5u;
    float density=glow*(1.f/255.f);
    float occupied=sat(density+(rnd(row+11u)-.5f)*(office?.62f:.30f));
    float lit=rnd(zone+182u)<occupied ? 1.f:.0f;
    if (rnd(cell+4u)<.18f)
        lit=rnd(cell+2u)<occupied ? 1.f:.0f;
    float fill=.39f+.65f*rnd(zone+2u);
    float entrance=(V>=0.f && V<2.f && id!=28u) ? 1.20f:1.f;
    float blind=rnd(cell+89u);
    float left=1.f-.27f*sat((blind-.46f)*4.f);
    float shade=1.f-.31f*sat((y-.64f)*5.f)*sat(1.f-fh*1.9f);
    float intensity=lit*fill*entrance*left*shade*(.62f+.64f*rnd(cell+5u));
    float warm=sat((office?.19f:.47f)+.33f*(b0-.5f)+.44f*rnd(zone+17u)
                   +.20f*(rnd(cell+30u)-.50f));
    // On the close pass, a half-drawn shade, high ceiling fixtures and
    // silhouettes below desk height break up the lit rectangles. Ramp out
    // detail before the slats or the fixtures become smaller than a pixel.
    float near=sat((.68f-px)*2.4f);
    if (near>0.f && lit>0.f && !pane) {
        float p=(x-border)/(1.f-2.f*border), q=(y-sill)/(head-sill);
        float dw=fw/(1.f-2.f*border), dh=fh/(head-sill);
        float line=.39f+.54f*rnd(zone+78u);
        float blindPart=sat(.5f+(q-line)/dh)*sat((blind-.56f)*7.f);
        float ceiling=area(q-.5f*dh,q+.5f*dh,.76f,.86f)/dh;
        float bar=area(p-.5f*dw,p+.5f*dw,.17f,.86f)/dw;
        float sillGlow=sat(1.02f-.86f*q);
        float desk=.06f+.26f*rnd(cell+382u);
        float occlusion=sat(.5f+(desk-q)/dh)*sat((rnd(cell+117u)-.31f)*3.f);
        float divider=area(p-.5f*dw,p+.5f*dw,.26f,.36f)/dw;
        float screen=sat((rnd(cell+68u)-.54f)*5.f)*divider*sat(1.6f-q*2.5f);
        float room=.82f+.35f*sillGlow+.46f*ceiling*bar;
        room*=1.f-.55f*blindPart;
        room*=1.f-.53f*occlusion;
        room*=1.f-.51f*screen;
        intensity*=1.f+near*(room-1.f);
        warm=sat(warm+.072f*near*(q-ceiling*bar));
    }
    // At subpixel scale, retain broad floor variations while individual
    // suites converge to their average luminance instead of sparkling.
    float blend=sat((px-.56f)*.40f);
    float far=sat((px-2.6f)*.23f);
    float mean=.56f*(occupied+(density-occupied)*far);
    intensity+=(mean-intensity)*blend;
    warm+=((office?.42f:.71f)-warm)*blend;
    return {cover,warm,cover*intensity};
}
}
