// Additional optics and materials for the West boulevard, in linear radiance.
// The building keys are the group numbers in the height survey, never labels.
enum WestSurface { ORBIT=23, POOL, CANOPY, METAL, LANTERN, CORNICE, PATIO };

inline float morning(){
    return smooth(78.18f,82.95f,time_s);
}
inline V nightSky(V d,V dawn){
    float h=max(d.z+.002f,0.f);
    float a=atan2f(d.x,d.y);
    float low=expn(16.5f*h);
    float layer=noise(a*4.5f,h*23.f+6.f,171);
    float cloud=.62f*layer+.29f*noise(14.f*a,h*62.f+layer*2.f,616)+
                .09f*noise(37.f*a,h*133.f+4.f*layer,139);
    V air=V(.00105f,.00353f,.00765f)+V(.0041f,.0116f,.0188f)*expn(h*5.f);
    air+=V(.0171f,.0077f,.0021f)*low*(.32f+1.05f*noise(a*6.88f,.32f,2004));
    air+=V(.0035f,.0014f,.0022f)*sq(cloud);
    return mix(air,dawn,morning());
}

inline V cityAir(V c,V legacy,float t,V d){
    // Preserve the dark land between the valley and the distant mountains.
    float trans=expn(.000112f*t);
    float hot=expn(27.f*abs(d.z));
    V fill=V(.004f,.008f,.013f)+V(.023f,.011f,.013f)*(hot*.355f);
    V night=mix(c,fill,1.f-trans);
    return mix(night,legacy,morning());
}

inline V exosphere(V p,V d,const Tri&t){
    V centre=V(t.k,t.h,t.s)-offset;
    V normal=norm(p-centre);
    // Ripples of mineral blue, slow white cloud and amber scattered
    // light. The projection remains attached to the curved LED casing.
    float t0=.122f*(time_s-70.f);
    float u=atan2f(normal.x,-normal.y)+t0;
    float v=normal.z*.74f;
    float q=.55f*noise(u*2.31f+4.48f,v*3.1f,15)+.24f*noise(4.5f*u,v*7.63f,23);
    float m=.6f*q+.21f*noise(11.6f*u,v*12.2f+q*2.8f,35)
               +.13f*noise(34.f*u,v*34.f,46)+.11f*noise(92.f*u,v*122.f,35);
    float edge=sat(-dot(normal,d));
    float halo=gauss((edge-.11f)*4.6f);
    V s=mix({.004f,.052f,.515f},{.038f,.567f,2.1f},m);
    s=mix(s,V(.74f,1.27f,1.64f),smooth(.46f,.58f,m));
    s=mix(s,V(2.1f,1.35f,.41f),smooth(.541f,.633f,m));
    float flecks=tile(int((u+2.f)*430),int(530.f*v),33);
    s+=V(2.2f,1.03f,.182f)*smooth(.554f,.626f,m)*smooth(.72f,.91f,flecks);
    s+=V(.09f,.84f,1.69f)*halo;
    return s*((.66f+.34f*edge)*(.68f+.63f*flecks));
}

inline V roomLight(int iu,int iz,int seed,float u,float v,float edge){
    // Recessed bay. Different curtain openings per suite but common
    // lighting across connecting rooms and the same floor slab depth.
    float occ=tile(iu/2,iz,seed+119)*.44f+tile(iu,iz,seed+9)*.56f;
    V dark{.00126f,.00266f,.00511f};
    if(occ<.508f)return dark;
    float lit=smooth(.5f,.8f,occ);
    float a=tile(iu,iz,seed+103);
    V warm=mix({1.f,.248f,.062f},{1.f,.67f,.31f},a);
    if(a>.89f)warm=mix({.274f,.61f,1.f},{.90f,.97f,1.f},a);
    float gap=smooth(.325f-.27f*a+edge,.325f-.27f*a-edge,abs(u-.5f));
    float m=.052f+.69f*gap+.14f*tri(u*5.f);
    float valance=.51f+.52f*gauss((v-.62f)*3.6f);
    float glow=gauss((u-.33f-.31f*tile(iu,iz,seed))*8.f)*gauss((v-.72f)*5.f);
    return dark+warm*(lit*(.12f*m*valance+.49f*glow)*(.58f+1.12f*tile(iu,iz,seed+829)));
}

inline V frontage(UV uv,V n,V d,V p,const Tri&t,float delta){
    int k=int(t.k),seed=int(t.s);
    float h=uv.v;
    bool pa=seed==182912, pal=seed==182834||seed==182836||seed==182837||seed==182831;
    bool hall=seed==182911||seed==182910;
    bool hors=seed==182908||seed==184189;
    bool box=seed==182872;
    bool pinks=seed==182874||seed==182875||seed==182891;
    bool north=seed==182782||seed==182783||seed==182789||seed==182881;
    bool line=box||pinks||north;
    bool golds=seed==184380||seed==184382||seed==184393||seed==184403||seed==182804;
    bool g=k==2||k==3;
    if(k==-1)return t.color*(.051f+.086f*abs(n.x));
    float U=uv.u/(pa?3.92f:pal?4.65f:hors?2.79f:g?3.53f:4.06f);
    float H=(h-.40f)/(pa?3.36f:box?3.7f:pal?3.42f:3.16f);
    int iu=int(floorf(U)),iz=int(floorf(H));
    float u=fract(U),v=fract(H);
    float near=min(.185f,delta*.106f+.008f);
    float fx=stepfield(u,pa?.211f:pal?.166f:hors?.078f:box?.247f:g?.042f:.156f,near);
    float fy=stepfield(v,pa?.178f:pal?.143f:hors?.047f:box?.135f:g?.065f:.121f,near);
    float pane=fx*fy;
    float l=tile(iu,0,seed+68);
    float r=tile(iu,iz,seed+412);
    float rise=t.h-h;
    float bayU=tri(U);
    float top=gauss((rise-1.31f)*.319f);
    float face=clamp(.63f-.28f*n.y-.19f*n.x,.38f,1.03f);
    float beam=.28f+.59f*sq(tri(U/3.f))+.335f*sq(bayU);
    float fall=expn(max(0.f,h-12.f)*.0161f)+.39f*expn(rise*.038f);
    float floorband=gauss((h-13.47f)*.36f);
    float soffit=gauss((rise-6.98f)*.81f);
    V warm(.995f,.362f,.062f);
    V wash=warm;
    if(box)wash=V(1.f,.39f,.224f);
    if(pinks)wash=V(.88f,.013f,.147f);
    if(north)wash=V(.235f,.237f,1.f);
    if(golds)wash=V(1.f,.433f,.074f);
    V glass=V(.0028f,.0048f,.0093f)*(.62f+.61f*sat(1.+d.z)+.53f*l);
    V bounce=V(.002f,.0036f,.0058f)*face;
    if(pa||pal||box||golds||hors){
        float lamp=pa?.637f:pal?.233f:.241f;
        if(hors)lamp=.19f;
        if(box)lamp=.272f;
        float driver=(.41f+.52f*face)*(.44f+.61f*beam);
        float uplight=(.28f+.72f*fall)*driver*lamp;
        if(pa)uplight*=1.09f+.68f*gauss((h-63.f)*.025f);
        if(pa)wash=V(1.f,.231f,.013f);
        if(pal)wash=V(1.f,.34f,.061f);
        if(golds)uplight*=1.75f;
        if(pal)uplight*=.74f+.36f*tri(U/7.f);
        if(hors)uplight*=.55f+.691f*sq(bayU);
        bounce+=wash*(uplight+(.31f*top+.61f*soffit+.52f*floorband)*(.76f+.44f*beam));
        bounce*=.59f+.37f*smooth(.01f,.26f,v)+.115f*tri(U*2.f);
        if(pal||pa)bounce*=.684f+.35f*smooth(.04f,.174f,bayU);
        if(pa)bounce+=V(.19f,.071f,.006f)*gauss((h-43.3f)*1.5f);
        if(hors)glass+=V(.018f,.004f,.009f)*tri(U*.23f);
        if(box)bounce+=V(.661f,.071f,.424f)*gauss((p.x-81.f)*.062f)*(.11f+.76f*sq(tri(U*.18f)));
        if(pa)bounce*=.71f+.27f*noise(uv.u*.13f,h*.043f,17)+.19f*tri(U/4.f);
    }else if(t.h>34.f){
        if(g){
            V reflected=mix(V(.065f,.039f,.028f),V(.025f,.006f,.024f),l);
            glass+=reflected*(.56f+tri(U*.32f))*gauss((d.z+.21f)*4.f);
            glass+=V(.0071f,.0086f,.014f)*(.42f+.44f*tri(H/6.f));
            bounce+=V(.016f,.013f,.011f)*(.81f+.17f*abs(n.y));
        }else{
            bounce+=warm*(.074f*face*fall*(.27f+beam));
        }
        if(line){
            bounce+=wash*(.016f+.048f*fall+.048f*beam+top*.11f);
            glass+=wash*(.011f+.021f*l+.005f*tri(H/3.f));
        }
        if(seed==184379)glass+=V(.38f,.064f,.252f)*(.26f+.81f*tri(U*.13f));
    }else{
        // At street level the illumination comes predominantly from
        // awnings, warm interiors and lights spilling onto the sidewalk.
        V bias=hall?warm:line?wash:palette[abs(seed/3)%7];
        float s=tile(iu/4,2,seed);
        bounce+=bias*((.087f+.153f*s)*beam*fall+top*.205f)*face;
        glass+=bias*(.074f+.237f*r)*smooth(9.f,3.f,h);
        if(hall)bounce+=warm*(.171f+.38f*top)*beam;
        if(line)bounce+=wash*(.37f+.24f*tri(U*.31f));
    }
    V lamp=roomLight(iu,iz,seed,u,v,near);
    glass+=lamp*(pa?.72f:pal?.88f:hors?.69f:1.23f);
    glass*=.54f+.45f*smooth(.015f,.234f,v);
    glass*=1.f-.57f*pulse(.001f,.028f+near*.36f,u-.491f);
    V col=mix(bounce,glass,pane);
    col*=.914f+.102f*r+.04f*tri(H*.254f);
    float led=gauss((rise-.52f)*3.14f);
    if(hors||pa||box||pal||golds||line)
        col+=wash*(.624f*led+.245f*soffit+.16f*floorband);
    if(pal&&h>15.)col*=.53f+.51f*tri(U/3.f);
    if(pa)col*=.88f+.22f*smooth(.041f,.37f,tri(U));
    if(pinks)col*=.31f+.49f*tri(U/4.f);
    if(seed==184379||seed==184380||seed==184382)col*=1.51f;
    return col;
}

inline V afterdark(V col,V p,V n,V d,UV uv,const Tri&t,float dist,float delta,int pass){
    int m=int(t.kind);
    float day=morning();
    V g=col;
    float x=p.x,y=p.y,z=p.z;
    bool gala=x>58.f&&x<340.f&&y>-152.f&&y<84.f;
    bool north=x>40.f&&x<304.f&&y>76.f&&y<763.f;
    switch(m){
    case ORBIT:return exosphere(p,d,t);
    case METAL:{
        float u=x*n.y-y*n.x;
        float joint=sq(tri(u*1.21f));
        V m=V(.0034f,.0074f,.021f)*(.6f+.45f*joint);
        m+=V(.034f,.047f,.083f)*sq(1.f+dot(n,d));
        return m*texture(p,n);}
    case CANOPY:{
        float f=sat(1.f+dot(n,d));
        float seam=.68f+.32f*tri(y*.643f+x*.133f);
        return t.color*(.47f+f*.27f)*seam+V(.052f,.036f,.04f)*sq(f);}
    case POOL:{
        // The near pool has its own wind direction, a few low recessed
        // fixtures, dark blue lee side and glints of reflected stonework.
        V q{(x-171.4f)*.06072f,(y+6.7f)*.06072f,0.f};
        float r=length(q);
        float a=noise(x*.46f+time_s*.63f,y*1.7f,39);
        float b=noise(x*.76f,y*3.15f+time_s*.84f,483);
        float angle=atan2f(q.y,q.x)+.43f*(a-.5f)+.27f*(b-.5f);
        float light=.19f+.38f*noise(angle*3.4f,r*2.4f,47)+.47f*gauss((r-.945f)*14.52f);
        float shine=gauss((q.y-.16f+.24f*q.x)*4.f)*gauss((q.x+.54f)*1.82f);
        float edge=gauss((r-.913f)*13.f)*smooth(.55f,.96f,a);
        V water=V(.0021f,.043f,.094f)*(.64f+.41f*a);
        water+=V(.014f,.314f,.594f)*(shine*(.74f+.46f*b)+light*light*.56f);
        water+=V(.47f,.216f,.035f)*smooth(.66f,.93f,b)*gauss((q.x-.66f)*4.1f);
        water+=V(.82f,.81f,.78f)*edge;
        return water;}
    case CORNICE:{
        float rake=.37f+.27f*sat(-n.y)+.31f*sat(-n.x)+.18f*sat(-n.z);
        float lintel=.38f+.53f*gauss((z-11.f)*.15f)+.49f*gauss((z-84.f)*.26f);
        V c=t.color*V(1.f,.553f,.224f)*(rake*lintel);
        return c*(.59f+.62f*noise(x*.216f+y*.341f,z*.21f,487))*texture(p,n);}
    case PATIO:{
        return t.color*(.33f+.38f*noise(x*.161f,y*.236f)+.11f*tri(.341f*x));}
    case WALL:{
        return mix(frontage(uv,n,d,p,t,delta),col,day);}
    case WATER:
        if(pass)return col*.16f;
        break;
    case GROUND:{
        g=col*V(.39f,.31f,.334f);
        if(dist<1230.f&&y>36.f&&y<422.f&&x>-235.f&&x<75.f){
            float w=gauss((y-238.f)*.037f)+.37f*gauss((y-172.f)*.016f);
            g+=V(.099f,.043f,.013f)*w*(.12f+.92f*noise(x*.14f,y*.12f,284));
        }
        if(x< -10.f&&y<248.f&&y>-128.f){
            float a=gauss((x+185)*.024f)*gauss((y-54)*.016f)+gauss((x+214)*.023f)*gauss((y-96)*.027f);
            g+=V(.129f,.077f,.021f)*a*(.05f+.815f*sq(noise(x*.24f,y*.176f,8123)));
        }
        if(x<329.f&&x>-388.f&&abs(y-240.f)<22.f){
            float d0=abs(y-240.8f+.008f*(x-38.f));
            float illum=gauss((d0-17.f)*.114f)*(.22f+.89f*sq(tri((x+13.5f)/27.f)));
            g+=V(.109f,.093f,.068f)*(.16f+illum)*(.56f+.69f*noise(x*.096f,y*.24f,2901));
            g+=V(.016f,.057f,.103f)*gauss((x-89.f)*.024f);
        }
        if(x<18.f&&x>-117.f&&y>260.f&&y<462.f){
            float isle=.36f+.74f*noise(x*.22f,y*.17f,2884);
            g+=V(.218f,.105f,.021f)*isle*(.64f*gauss((y-280.f)*.038f)+.51f*gauss((x+22.f)*.084f));
            g+=V(.019f,.127f,.226f)*isle*gauss((y-398.f)*.051f);
        }
        if(dist>9800.f)
            g*=V(.22f,.29f,.38f);
        if(north){
            float l=.009f+.17f*sq(tri(.081f*y))*inv2((x-63.f)*.091f);
            g+=V(1.f,.056f,.23f)*l;
            g+=V(.041f,.021f,.134f)*gauss((x-72.f)*.069f)*noise(y*.16f,x*.27f);
        }
        if(gala){
            float r=hypotf(x-158.f,y+104.f);
            float walkway=smooth(22.f,14.f,r);
            float shine=.41f+.61f*noise(x*.24f,y*.12f);
            float festival=gauss((x-68.f)*.064f)*smooth(-143.f,-108.f,y);
            g+=V(.13f,.047f,.0116f)*(shine*(festival+walkway+.45f*gauss((r-21.f)*.12f)));
            g+=V(.046f,.027f,.018f)*gauss((y+103.f)*.091f)*shine;
            g+=V(.014f,.028f,.139f)*gauss((x-72.f)*.09f)*gauss((y+129.f)*.13f);
        }
        break;}
    case ROAD:{
        float q=abs(x-34.f-.007f*y);
        float pool=gauss((fract((y+500.f-(x>34.f?7.9f:-7.9f))/25.f+.5f)-.5f)*4.71f);
        g=col*V(.484f,.655f,.678f)+V(.0132f,.0194f,.0281f)*pool;
        float stripe=.26f+.7f*noise(x*1.77f,y*.053f,302);
        float curb=gauss((q-20.f)*.163f);
        V tint=V(.061f,.037f,.014f)*gauss((y+40.f)*.016f)+V(.131f,.01f,.031f)*gauss((y-224.f)*.021f);
        g+=tint*(stripe*curb);
        if(y>180.f)g+=V(.08f,.061f,.08f)*stripe*gauss((y-244.f)*.027f);
        g+=V(.034f,.038f,.042f)*gauss((q-14.f)*.127f)*pool;
        if(y>-145.f&&y<-81.f){
            float radius=gauss((y+123.f)*.12f);
            g+=V(.032f,.054f,.14f)*radius*gauss((q-20.f)*.29f);
        }
        break;}
    case ROOF:{
        g*=V(.209f,.194f,.213f);
        if(abs(x-110.f)<58.f&&abs(y+8.f)<55.f){
            g+=V(.057f,.022f,.003f)*(.28f+.7f*noise(x*.13f,y*.23f,344));
        }
        if(gala)g+=V(.025f,.0076f,.002f)*(.46f+.38f*noise(x*.37f,y*.177f,119));
        if(north)g+=V(.048f,.006f,.027f)*(.47f+.47f*noise(x*.125f,y*.074f,43));
        break;}
    case ENAMEL:{
        float u=uv.u;
        float med=gauss((z-38.88f)*.426f);
        float pitch=noise(x*2.f+y*3.f,z*1.12f,1001);
        V blue(.00065f,.029f,.243f);
        float rip=sq(cosf(u*PI));
        g=blue*(.41f+.31f*rip+.24f*pitch)+V(.015f,.08f,.165f)*sq(1.f+dot(n,d));
        if(t.color.x>.6f)g=V(.19f,.012f,.004f)*(.56f+.18f*rip);
        g*=.86f+.13f*med;
        break;}
    case GLOW:{
        // Metalwork in the middle of the frame must keep its unlit edges.
        if(abs(x-110.f)<46.f&&abs(y+8.f)<45.f&&z>9.5f){
            float z0=z+3.18f;
            float deck=gauss((z0-34.f)*.231f)+gauss((z0-60.45f)*.534f)
                     +gauss((z0-140.2f)*.64f);
            float vertical=gauss((z0-94.f)*.045f);
            float side=.67f+.33f*sat(-n.x-n.y);
            float glint=gauss((.55f+n.x+.21f*n.y)*6.1f);
            float rail=gauss((z0-57.f)*.92f)+gauss((z0-33.f)*1.02f);
            V honey=V(.647f,.37f,.178f)*(.19f+.28f*vertical+.52f*deck);
            V lilac=V(.087f,.167f,.345f)*(.334f+.44f*vertical);
            g=col*honey*side+minv(col,.658f)*lilac;
            g+=V(.084f,.105f,.172f)*(.021f+.654f*gauss((z0-85.f)*.019f)+.14f*deck)*side;
            g+=V(.15f,.133f,.31f)*(.085f+vertical*.528f)*glint;
            g*=.23f+.28f*sat(-n.z)+.49f*sq(sat(-n.x-n.y))+.53f*rail;
            g+=V(.346f,.148f,.041f)*expn(abs(z0-27.4f)*.109f)*glint*noise(y*2.4f+z,x*.6f,4937);
            float sparkle=tile(int(4.f*x+2.7f*y),int(z*2.75f),1123);
            g+=V(.744f,.876f,1.45f)*smooth(.955f,1.f,sparkle);
            if(z0>161.2f)g+=V(.641f,.0053f,.002f);
        }else if(abs(x-72.2f)<13.f&&abs(y+129.f)<14.f){
            float trim=.43f+.56f*smooth(40.f,44.f,z);
            float gilt=gauss((z-34.71f)*.62f);
            if(col.z>col.x*2.f)g=col*V(.017f,.46f,.271f);
            else if(col.y<.05f)g=col*V(.86f,.071f,.016f)*trim;
            else g=col*V(.824f,.581f,.011f)*(trim+.19f*gilt);
        }else if(x>355.f&&x<600.f&&y>440.f&&y<691.f&&z>42.f){
            g=V(1.31f,1.54f,1.86f)*(.71f+.300f*noise(y*.44f,z*.74f,831));
        }else if(north){
            g=col*V(.64f,.38f,.56f);
            if(y>300.f&&z>29.f)g*=.57f;
        }else if(gala){
            g=col*V(.786f,.413f,.19f);
            if(x>176.f&&z>12.f)g*=.36f;
            if(y>57.f&&x>86.f)g*=.61f;
            if(y< -68.f&&x>143.f&&x<178.f)g*=1.7f;
        }else if(x<-15.f&&y<254.f)g=col*V(.724f,.44f,.235f);
        else g=col*V(.76f,.49f,.358f);
        break;}
    case COPPER:g=col*V(.347f,.253f,.298f);break;
    case GLASS:{
        g=col*V(.39f,.319f,.408f);
        if(gala&&x<138.f&&y<56.f&&z<23.f){
            float bay=tile(int(y*.2f),int(x*.26f+z*.28f),2115);
            g+=V(.251f,.098f,.019f)*bay*gauss((z-4.f)*.187f);
            g+=V(.37f,.249f,.082f)*gauss((z-1.6f)*.61f);
            g+=V(.021f,.079f,.17f)*sq(tri(y*.259f))*sq(bay);
        }
        if(p.x< -189.f&&p.y<241.f){
            float w=tile(int(floorf(y*.396f)),int(floorf(z*.362f)),28);
            g+=V(.009f,.011f,.018f)*(.42f+.8f*w);
            float u=fract(y*.396f),v=fract(z*.362f);
            float slot=.21f+.79f*stepfield(u,.158f,.058f);
            float inside=.19f+.55f*smooth(.1f,.91f,v)+.28f*tri(u*3.f);
            float lamp=gauss((v-.74f)*9.1f)*gauss((u-.63f)*4.f);
            V warmth=mix(V(1.f,.312f,.092f),V(1.f,.674f,.41f),w);
            g+=warmth*(.318f*slot*inside+.34f*lamp)*smooth(.71f,.94f,w);
            g+=V(.137f,.164f,.234f)*smooth(.871f,.981f,noise(x*.26f+y*.27f,z*.84f,187));
            g+=col*V(.419f,.371f,.341f);
            g+=V(.028f,.0132f,.007f)*tri(y*.837f)*noise(y*.231f,x*.155f,211);
        }
        break;}
    case DECO:{
        g=col*V(1.322f,.81f,.718f);
        if(gala&&y<-27.f){
            float step=gauss((z-3.1f)*.274f)+gauss((z-14.6f)*.182f);
            float patch=.19f+.77f*noise(x*.26f+y*.34f,z*.11f,986);
            g+=V(.184f,.082f,.017f)*(step*patch);
        }
        break;}
    case STEEL:g=col*V(.374f,.303f,.316f);break;
    case MARBLE:{
        float h=gauss((z-13.f)*.107f)+.74f*gauss((z-24.f)*.123f)+.36f*gauss((z-99.f)*.069f);
        float wobble=noise(x*.43f+y*.23f,z*.088f,158);
        g=col*V(.898f,.463f,.214f)*(.38f+.53f*h+.45f*wobble);
        float r=hypotf(x-157.4f,y+104.1f);
        if(r<21.f&&z<32.f){
            float uplight=gauss((y+104.f-9.8f)*.254f)+gauss((y+104.f+9.8f)*.254f);
            float top=gauss((z-21.14f)*.573f);
            g+=V(.914f,.298f,.046f)*(.39f*top+.62f*uplight*expn(z*.13f));
            g*=.54f+.34f*abs(n.x)+.43f*noise(y*1.34f,z*.87f);
        }
        if(x<-30.f&&y<260.f)g*=V(.87f,1.13f,1.42f);
        if(x< -183.f&&y<187.f&&z>16.f){
            float uplight=gauss((z-47.f)*.041f)*(.27f+.54f*sq(tri((y-64.f)*.10888f)));
            float wash=(gauss((z-32.f)*.061f)+gauss((z-102.f)*.046f));
            float edge=expn(abs(z-47.f)*.147f)+expn(abs(z-94.1f)*.134f);
            float variation=.56f+.42f*noise(y*.173f+x*.083f,z*.043f,381);
            g*=V(.96f,.846f,.852f)*(.76f+.65f*variation+.26f*wash);
            g+=V(.498f,.126f,.068f)*(uplight*.438f*variation);
            g+=V(.498f,.374f,.146f)*(edge*.418f*variation);
            g+=V(.145f,.041f,.093f)*gauss((z-27.f)*.061f)*variation;
        }
        break;}
    case CURTAIN:g=col*V(.69f,.474f,.228f)*(.79f+.29f*noise(x*.06f+y*.21f,z*.05f,9213));break;
    case STONE:g=col*V(.36f,.296f,.227f);break;
    case CROWN:g=col*V(.71f,.467f,.274f);break;
    case CAR:{
        float shine=sat(1.+dot(d,n));
        g=col*V(.34f,.33f,.31f)+V(.013f,.022f,.041f)*shine;
        if(!pass&&dist<442.f){
            float dz;
            V reflected=trace(p+.091f*n,d-2.f*n*dot(n,d),dz,.0023f,1);
            g+=minv(reflected,1.27f)*(.113f+.32f*shine*shine);
        }
        break;}
    case GLAZING:g*=.39f;break;
    default:g*=.58f;
    }
    return mix(g,col,day);
}

inline V promenadeWater(V base,V reflected,float f,V p,V d,float crest){
    float t=p.y-40.f;
    float jet=-64.23f+t*(.07718f+t*(.00247f+t*.00000754f));
    float shore=gauss((p.x-1.91f)*.125f);
    float rays=.001f+.011f*sq(crest);
    V lake=V(.00047f,.00839f,.0076f)*(.56f+.55f*crest)+V(.001f,.005f,.0037f)*gauss((p.x-jet)*.10f);
    float v=noise(p.x*.53f+.23f*time_s,p.y*.13f,3012);
    lake+=V(.083f,.044f,.007f)*shore*v;
    lake+=minv(reflected,2.7f)*(.73f*f+.097f*v+.066f);
    lake+=V(.004f,.011f,.012f)*(.3f+.54f*v);
    lake+=V(.018f,.079f,.037f)*gauss((p.x-jet)*.047f)*(.13f+.34f*v);
    lake+=V(.0032f,.013f,.012f)*(rays+gauss((p.x-jet)*.057f)*(.42f+.58f*v));
    float fountain=smooth(-102.f,-76.f,p.y)*smooth(161.f,141.f,p.y);
    float edge=abs(p.x-jet);
    float refract=(.309f+.63f*noise(p.x*.381f-time_s*.424f,p.y*.63f,284));
    float dist=hypotf(p.x+82.8f,p.y-46.8f);
    float ring=gauss((dist-28.6f)*.23f)+.47f*gauss((dist-18.6f)*.26f);
    float crest0=gauss(edge*.25f)+.36f*gauss(edge*.045f);
    lake+=V(.021f,.086f,.032f)*fountain*(crest0+ring)*refract;
    lake+=V(.002f,.019f,.057f)*gauss((p.x+142.f)*.093f)*refract;
    return mix(lake,base,morning());
}
