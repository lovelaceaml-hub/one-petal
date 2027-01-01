// Linear-light glare and restrained film roll-off. No spikes or starburst filter.
#include "core.h"
extern "C" void color(float *a,float *light,unsigned short *q,int w,int h,float l,float exposure,float message){
    const int sw=w/4,sh=h/4;
    static float toe[65539];static bool once=false;
    if(!once){
        for(int i=0;i<=65536;i++){
            float p=i/65536.f;
            toe[i]=(p<=.0031308f?p*12.92f:1.055f*powf(p,1/2.4f)-.055f)*65535;
        }
        once=true;
    }
    float fold=sm(l,15.5f,18.f)*(1-sm(l,27.25f,28.65f));
    float disk=sm(l,16.2f,19.2f)*(1-sm(l,22.15f,23.6f));
    float web=sm(l,23.25f,25.88f)*(1-sm(l,27.5f,28.95f));
    float endpoints=sm(l,15.15f,17.f)*(1-sm(l,27.80f,29.09f));
    float black[]={s2l(7),s2l(9),s2l(16)},glow[]={s2l(255),s2l(196),s2l(170)};
    const float radius=max(6.f*w/1920, w*.3f*8.74f*powf(10,26-l));
    float warm=powf(sm(l,27.99f,28.89f),1.5f);
    for(int y=0;y<h;y++){
        float v=cl((y-1.5f)/4,0,sh-1.001f);int j=v;v-=j;
        float dy=y+.5f-h*.5f;
        for(int x=0;x<w;x++,a+=3,q+=3){
            float u=cl((x-1.5f)/4,0,sw-1.001f);int i=u;u-=i;
            const float *s=light+(j*sw+i)*3;
            float r[3];
            float dx=x+.5f-w*.5f;
            float mx=dx/w,my=dy/h;
            float d=mx*mx+my*my*.78f;
            float e=exposure*(1.f-endpoints*.33f*d);
            if(message>0)e*=1.f-.60f*message*fexp(-(mx*mx*16+my*my*30));
            for(int k=0;k<3;k++){
                const float*b=s+k;
                float a0=mix(b[0],b[3],u),a1=mix(b[3*sw],b[3*sw+3],u);
                float g=mix(a0,a1,v);
                r[k]=(a[k]*.873f+g*(.127f+.041f*fold))*e;
            }
            // Preserve warm cores. Keep the blue spiral arms distinct in dark dust.
            float lum=.26f*r[0]+.62f*r[1]+.12f*r[2];
            float sat=1+.23f*disk+.13f*web;
            r[0]=max(0.f,(lum+(r[0]-lum)*sat)*(1+.04f*disk));
            r[1]=max(0.f,(lum+(r[1]-lum)*sat)*(1+.035f*web));
            r[2]=max(0.f,(lum+(r[2]-lum)*sat)*(1+.113f*disk+.045f*web));
            float sat0=.42f*sm(lum,.78f,5.5f);
            float t=warm>0?warm*fexp(-.69314718f*(dx*dx+dy*dy)/(radius*radius)):0;
            for(int k=0;k<3;k++){
                float p=mix(r[k],lum,sat0);
                float intensity=1-fexp(-p);
                if(p>1.f)intensity=.63212056f+.36787944f*(1-1/p);
                float z=mix(black[k],1.f,intensity);
                z=mix(z,glow[k],t);
                z=cl(z*65536,0,65535);int b=z;
                q[k]=(unsigned short)cl(.5f+mix(toe[b],toe[b+1],z-b),0.f,65535.f);
            }
        }
    }
}
