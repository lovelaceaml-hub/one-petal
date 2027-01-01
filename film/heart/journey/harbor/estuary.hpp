// Hudson twilight and night. Square-root colors below use the West display
// scale. Emission, transmission, haze and shutter integration use radiance.
#pragma once
#include "patina.hpp"

static inline V estuarySky(V d,F e,V old,const State&a) {
    F fade=ramp(a.t,61.23f,64.61f);
    if(fade<=0)return old;
    // Blue hour with reflected sodium light low under the two cloud decks.
    F base=g(e*7.6f);
    F cone=g((d.x-.81f)*2.7f);
    F depth=1.f/(.054f+e);
    F x=d.x*depth*1.68f,y=d.y*depth*2.3f+.007f*(a.t-62);
    F fine=haze_noise(x,y)*.55f+haze_noise(x*3.2f,y*2.6f)*.22f;
    F cloud=ramp(fine,-.21f,.76f);
    V atmosphere=V(5,11,26)*(1.f-ramp(e,.18f,.59f))+
                 V(21,10,5)*(base*cone)+V(15,13,11)*(cloud*g((e-.092f)*6.f));
    return mix(old,old*V(.76f,.84f,.92f)+atmosphere,fade);
}

namespace lower_hudson {
inline F stripe(F center,F width,F lo,F hi) {
    return petal_ny::rooms::stripe(center,width,lo,hi);
}
inline V frost(V a,V b,F amount){return mix(a,b,sat(amount));}
inline F patchgrain(V p){
    return haze_noise(p.y*.049f+p.x*.017f,p.z*.032f-p.x*.012f);
}

inline V rooms(V p,V d,V n,F range,F pixel,const State&a,const Mesh&s,
               U tri,F u,F v,bool mirrored) {
    U id=s.id[tri];
    int mat=s.m[tri];
    I f=s.f[tri];
    UV a0=s.uv[f.a],a1=s.uv[f.b],a2=s.uv[f.c];
    F col=a0.u+(a1.u-a0.u)*u+(a2.u-a0.u)*v;
    F flr=a0.v+(a1.v-a0.v)*u+(a2.v-a0.v)*v;
    F span=range*pixel;
    bool tower=id==28;
    bool curve=id==101;
    bool central=id==25 || id==26;
    bool basin=cove(id);
    bool office=mat<=6 || basin;
    bool home=!office;
    bool jersey=(id>=10000);
    // Continuous curved glass across short tessellated facets.
    if(curve && n.x<-.12f && p.z>83.f){
        col=(p.y-2840.5f)*.64f-(p.x-2528.5f)*.04f;
        flr=(p.z-3.f)/3.80f;
    }
    F facing=sat(-dot(n,d));
    F footprint=span/max(.143f,facing);
    F lod=sat((footprint-1.22f)*.31f);
    F px=max(.0015f,min(1.f,footprint*(tower?.31f:.20f)));
    F py=max(.0010f,min(1.f,span*.14f));
    F x=fract(col), y=fract(flr);
    int i=int(floorf(col)),j=int(floorf(flr));
    U seed=petal_ny::rooms::mix(id*84377u+2031u);
    F split=rnd(seed+1);
    U row=seed+U(j)*311407u,stack=seed+U(int(floorf(flr*.258f)))*311407u;
    U bay=row+U(i)*971313u;
    F division=tower?8.3f:(central?11.1f:(office?4.55f+5.3f*split:2.35f));
    U zone=row+U(int(floorf((col+split*7.f)/division)))*103867u;
    U bank=seed+U(int(floorf((col+1.46f)/4.18f)))*63331u;
    F occupancy=F(s.glow[tri])*(1.f/255.f);
    F aspect=.35f+.65f*facing*facing;
    F shadow=sat(.35f-.36f*n.x+.19f*n.y);
    F height=sat((p.z-16.f)*.0088f);
    F dusk=ramp(a.t,55.f,64.f);
    F ready=.047f+.953f*sq(ramp(a.t,54.71f,62.21f));
    F horizontal=rnd(row+71u);
    F cluster=rnd(zone+59u);
    F groups=rnd(stack+19u);
    F open=office?.86f:.626f+.044f*split;
    F vertical=office?.76f:.66f;
    if(tower || central || curve){open=.933f;vertical=.788f;}
    if(basin){open=.826f;vertical=.754f;}
    F through=stripe(x,px,.5f-open*.5f,.5f+open*.5f)*
              stripe(y,py,.54f-vertical*.5f,.54f+vertical*.5f);
    if(mat==6)through=1.f;
    F roll=min(1.f,max(.009f,span*.38f));
    F transom=stripe(y,py,.81f,.846f);
    F upper=.62f+.38f*sat((y-.23f)*1.74f);
    F lit=occupancy;
    if(tower)lit=.607f;
    if(central)lit=id==26?.681f:.619f;
    if(curve)lit=.839f;
    if(basin)lit=id==106?.555f:.493f;
    if(home)lit=lit*.708f;
    if(jersey)lit*=1.01f;
    lit+=.52f*(groups-.5f)+.67f*(horizontal-.5f);
    F active=ramp(lit-cluster,-.076f,.07f);
    if(home)active=mix(active,F(rnd(bay+29u)<sat(lit)),.72f);
    if(office && horizontal>.894f)active=max(active,.84f);
    // Lighting variation exists at room, bay and side of an individual tower.
    // One deep beam can shadow several floors on the same elevation.
    F partition=rnd(bank+1163u);
    F blindCell=rnd(bay+947u);
    if(office && blindCell<.18f)active*=.128f;
    if(office && blindCell>.893f)active=max(active,.38f);
    if(office)active*=.45f+.66f*ramp(partition,.03f,.71f);
    if((basin || tower) && rnd(zone+173u)<.24f)active*=.44f;
    if(office && horizontal<.075f)active*=.19f;
    F whole=.48f+.74f*rnd(row+51u);
    F power=whole*(.504f+.736f*rnd(zone+217u))*(.703f+.474f*rnd(bay+307u));
    power*=.44f+.68f*aspect;
    if(office)power*=.62f+.64f*sq(horizontal);
    if(home)power*=.77f+.59f*rnd(bay+381u);
    if(id==101)power*=1.38f;
    if(id==28)power*=1.17f;
    if(central)power*=1.15f;
    if(basin)power*=.92f;
    if(home)power*=.56f+1.02f*rnd(seed+921u);
    if(office)power*=.72f+1.04f*sq(rnd(bay+227u));
    // Larger suites are divided by an internal column or curtain, which
    // occludes perimeter fixtures along the return of the indirect view.
    F column=stripe(fract(col*.291f+split),.36f*px,.455f,.525f);
    if(office)power*=1.f-column*.72f;
    F brightness=power*active*(.93f+.17f*rnd(bank+69u));
    brightness=mix(brightness,office?.236f:.102f,lod*.41f);
    F rest=1.f-ramp(span,.22f,1.86f);
    F slat=ramp(rnd(zone+29u),.52f,.89f)*(.53f+.38f*rnd(bay+174u));
    F blind=ramp(y,.29f+(.57f*rnd(bay+37u))-.84f*py,
                  .30f+(.57f*rnd(bay+37u))+.84f*py)*slat;
    // Lanterns in staggered bands, two maintenance levels, a bright
    // observation deck. Elevation is shared by all eight tapering faces.
    if(tower) {
        F high=band(p.z,367.1f,10.27f,roll)+band(p.z,407.4f,8.62f,roll);
        F reserve=band(p.z,191.25f,4.94f,roll)+band(p.z,349.7f,2.6f,roll);
        brightness*=1.f-.94f*reserve;
        brightness+=high*(.55f+.19f*horizontal);
    }
    if(central && (p.z>313.f || (id==25 && p.z>291.7f))) brightness*=.137f;
    if(curve && p.z>206.f)brightness*=.087f;
    F roof=basin?(id==27?197.7f:(id==106?181.2f:(id==109?161.f:148.4f))):0.f;
    if(roof && p.z>roof-8.25f)brightness+=.50f;
    if(p.z<11.f)brightness+=.48f;
    // Neutral cool and incandescent light coexist in one tenancy. Preserve
    // each building's color family instead of sampling a random RGB per pane.
    F kelvin=.20f+.71f*rnd(seed+771u);
    if(tower)kelvin=.336f;
    if(curve)kelvin=.773f;
    if(central)kelvin=id==26?.43f:.511f;
    if(basin)kelvin=id==106?.514f:(id==27?.64f:.58f);
    if(home)kelvin=.52f+.387f*rnd(seed+315u);
    kelvin+=.184f*(groups-.5f)+.241f*(rnd(row+813u)-.5f)+.177f*(rnd(zone+116u)-.5f);
    if(home)kelvin+=.365f*(rnd(bay+51u)-.5f);
    if(office)kelvin+=.312f*(rnd(bank+767u)-.5f)+.201f*(rnd(bay+517u)-.5f);
    V hue=frost(V(163,216,255),V(255,164,74),kelvin);
    hue=frost(hue,V(250,237,216),.48f*g((kelvin-.49f)*3.f));
    // Thin skylight and the reflected skyline survive on the dark panes.
    V bounce=reflect(d,n);
    F side=1.f-facing;
    F gloss=(.36f+.75f*sq(side));
    F left=sat(-bounce.x*.49f+.35f*bounce.y+.6f);
    F fire=g((bounce.z+.035f)*8.f)*left;
    V blue=mix(V(21,39,64),V(64,88,124),.23f+.58f*left);
    V skyCol=mix(V(111,94,130),blue,dusk);
    skyCol+=V(125,61,23)*(fire*(1.f-.79f*dusk));
    if(tower)skyCol+=V(31,48,64)*shadow;
    if(central)skyCol+=V(15,33,42)*shadow;
    V film=skyCol*gloss*(.79f+.27f*rnd(bank+399u))*(.55f+.48f*height);
    F lane=sq(sat(.46f+.43f*haze_noise(p.x*.019f-p.y*.008f,p.z*.021f)));
    film+=V(50,29,14)*(lane*fire+.08f);
    if(curve)film+=V(125,89,45)*(.22f+.53f*g((n.y-.14f)*2.67f));
    // Angled warm/cool bands are calculated in the reflected view from the
    // actual facade normals. A surface layer makes the glass slightly wavy.
    F wobble=.0012f*(blindCell-.5f)+.0017f*(x-.5f)*(y-.5f);
    V glassRay=reflect(d,unit(n+V(-n.y,n.x,0)*wobble));
    F diagonal=(glassRay.z*2.13f-.75f*glassRay.x+.35f*glassRay.y);
    F stripeLight=.17f+.77f*g((diagonal-.34f)*6.2f)+.42f*g((diagonal-.447f)*21.f);
    F fold=1.f-.53f*ramp(sq(diagonal-.16f),.01f,.26f);
    F region=.74f+.26f*sat(.51f+.38f*patchgrain(p));
    if(office)film=film*(.74f*region+.28f*fold)+V(62,61,76)*(stripeLight*left*region);
    if(home)film=film*(.47f+.33f*split);
    if(a.night<.99f && jersey){
        F arc=powf(sat(dot(a.sun,glassRay)),10.f);
        film+=V(152,89,58)*(.074f+.51f*arc)*(1.f-a.night);
    }
    F blackout=(1.f-ramp(span,.39f,1.67f))*through;
    if(!mirrored && blackout>.083f && !(id==106 && a.t>68.54f)){
        F bend=.00177f*(rnd(bay+55u)-.5f)+.00091f*(x-.5f);
        V mirroredLight=glint(p,d,unit(n+V(-n.y,n.x,0)*bend),pixel,footprint,id);
        film+=mirroredLight*(blackout*(.34f+.52f*sq(side))*(.92f-.72f*active));
    }
    // Perspective-correct wall, ceiling, desk and rolling blinds are only
    // evaluated close enough to resolve them. All motion comes from the lens.
    F room=.735f+.254f*upper;
    if(!mirrored && rest>.04f && brightness>.016f){
        F invView=1.f/max(.191f,facing);
        F slant=(d.y*n.x-d.x*n.y)*invView;
        F tilt=d.z*invView;
        F nearCol=col+slant*2.41f;
        F back=y+tilt*1.37f;
        F ceiling=ramp(back,.74f,1.07f);
        F divider=stripe(fract(nearCol*.41f),px,.45f,.523f);
        F shade=.33f+.38f*ramp(back,.11f,.78f)+ceiling*.39f;
        F desk=(1.f-ramp(back,.29f,.43f))*.66f;
        F lamp=transom;
        if(tilt>.036f && y<.92f){
            F len=(.92f-y)/tilt;
            lamp+=stripe(fract(len*1.45f),min(1.f,py/tilt),.41f,.54f)*
                  stripe(fract((col+len*slant*1.56f)*.42f),px,.18f,.83f)*ceiling;
        }
        F stripes=stripe(fract(y*25.7f),min(.999f,py*25.7f),.31f,.61f);
        room=mix(room,shade*(1.f-.52f*divider)*(1.f-desk)+lamp*2.51f,rest);
        room*=1.f-blind*(.56f+.23f*stripes)*rest;
    }
    // Distant windows and riser lights are kept grouped before the lens.
    F shadeLevel=.97f-.16f*ramp(sq(diagonal-.31f),.0f,.02f);
    if(tower)shadeLevel*=.68f+.42f*sat(-n.x+.2f*n.y);
    V light=sq(hue)*(max(0.f,room*brightness)*ready*shadeLevel);
    if(jersey && p.z>17.f){
        F warm=.24f+.76f*rnd(zone+714u);
        light+=sq(V(243,177,107))*(warm*.46f*power*sq(horizontal)*ready);
    }
    if(tower || curve || central){
        F crown=band(y,.83f,.044f,py);
        light+=sq(hue)*(ready*crown*(.029f+brightness*.191f));
    }
    V base=s.rgb[tri];
    V cover=base*mix(V(.38f,.29f,.34f),V(.145f,.16f,.211f),dusk)*
            (.69f+.45f*shadow);
    if(basin){
        cover=V(142,124,114)*V(.331f,.27f,.232f)*(.55f+.53f*shadow);
        F grain=clamp(.89f+.14f*patchgrain(p)+.092f*rnd(bay+913u),.7f,1.3f);
        F chamfer=band(x,.09f,.028f,px)*ramp(y,.14f,.87f);
        cover=cover*(grain+.19f*chamfer);
        cover+=V(39,21,9)*g((p.z-21.f)*.029f);
    }
    if(tower || central)cover=mix(cover,film,.48f);
    if(home)cover+=V(32,13,6)*(.15f+.55f*lane+.61f*g((p.z-8.f)*.037f));
    patina::pane(p,n,glassRay,flr,col,brightness,facing,px,id,bay,seed,office,
                 patina::windows*patina::amount(a),film,light);
    V window=sq(film)+light;
    return mix(sq(cover),window,through);
}

inline V fittings(V p,V d,V n,F span,const State& a,const Mesh&s,U tri,U id,int mat){
    V rgb=s.rgb[tri];
    F glow=s.glow[tri]*(1.f/255.f), night=ramp(a.t,56.8f,63.54f);
    F lit=.008f+.992f*ramp(a.t,56.9f,62.84f);
    F face=sat(.52f+n.z*.37f-n.x*.36f+n.y*.29f);
    F eye=sat(-dot(n,d));
    F rake=1-eye;
    F texture=haze_noise(.46f*p.x+.39f*p.z,.68f*p.y-.41f*p.z);
    F patches=haze_noise(.036f*p.x-.054f*p.z,.044f*p.y+.025f*p.z);
    F shade=max(.18f,.79f+.14f*texture+.23f*patches);
    F far=sat(span*.48f);
    bool west=id>=10000 || (id>=801 && id<=803);
    // New Blender material bands use the paint library as a base. No
    // surface is screen aligned, including deck lights, louvres or wires.
    if(mat==14||mat==19){
        F gleam=powf(sat(.63f*n.z-.71f*n.y-.31f*n.x),7.f);
        V cold=mix(V(49,65,83),V(119,137,145),gleam+.32f*sq(rake));
        V warm=V(166,121,71)*g((n.x+.9f)*4.7f);
        V c=(cold+warm*.37f)*(.73f+.23f*texture);
        if(id==606)c=c*(mat==19?.644f:.395f);
        if(id==28)c+=V(63,76,89)*(.57f+.4f*face);
        if(id==101)c=c*V(.65f,.57f,.43f);
        return sq(c);
    }
    if(mat==15 || mat==16 || mat==20) {
        F amp=mat==15?4.39f:(mat==16?2.84f:.92f);
        if(id==28)amp*=.71f;
        return sq(rgb)*(lit*glow*amp*(.79f+.29f*face));
    }
    if(mat==18) {
        F alternate=haze_noise(p.x*.137f,p.y*.14f);
        return sq(rgb)*((.33f+.43f*face+.134f*alternate)*lit);
    }
    if(mat==11 || mat==12) {
        F source=mat==11?13.1f:5.6f;
        if(west)source*=.71f;
        if(id==28)source*=.81f;
        if(mat==12 && p.z>99.f) {
            F pulse=.51f+.72f*sq(sat(.53f+.48f*cosf(a.t*3.75f+3.11f*rnd(id))));
            source*=pulse*2.63f;
        }
        return sq(rgb)*((.012f+lit*glow*source)*(1.f+.54f*far)*(.85f+.14f*texture));
    }
    if(id==28 && p.z>395.f) {
        F z=p.z;
        F bandw=max(.10f,.36f*span);
        if(z>439.f) {
            F ring=band(fract((z-438.2f)/12.1f),.49f,.113f,min(.96f,bandw*.13f));
            V core=mix(V(112,148,189),V(253,230,207),ramp(z,442,532));
            V mast=sq(core)*(.47f+.72f*face)+sq(V(227,229,248))*(2.28f*ring);
            if(z>539.f)mast+=sq(V(235,81,35))*(.63f+.13f*cosf(a.t*3.75f));
            return mast*lit;
        }
        if(z>417.f) {
            F rim=band(z,431.4f,.55f,bandw)+band(z,419.2f,.41f,bandw);
            return sq(V(36,55,79))*(.31f+1.66f*rim);
        }
        if(mat!=4){
            F v=fract((z-399.f)*.236f);
            F row=band(v,.49f,.394f,min(1.f,bandw*.56f));
            F col=band(fract((p.x-p.y)*.416f),.50f,.452f,min(1.f,bandw*.84f));
            return sq(V(217,226,232))*(lit*(.11f+.63f*row*col)*(.72f+.37f*face));
        }
    }
    if(id==295 && mat==13){
        F strip=band(fract(.55f*p.x+.84f*p.y),.5f,.076f,min(.93f,.056f+span*.26f));
        F rib=band(fract((p.z-4.f)*.244f),.5f,.034f,min(.98f,.06f+span*.19f));
        V seed=mix(V(250,184,113),V(143,190,211),ramp(p.z,19,36));
        V atrium=sq(seed)*(lit*(.87f+.163f*patches+.17f*face)*(1.f-.47f*strip-.3f*rib));
        F f=patina::landmarks*patina::amount(a);
        return f<=0.f?atrium:patina::garden(p,d,n,span,atrium,f);
    }
    if(mat==13 && !cove(id)){
        return sq(rgb)*((.093f+.19f*face+lit*glow*1.46f)*shade);
    }
    if(cove(id) && p.z>(id==27?198.4f:(id==106?181.8f:(id==109?161.8f:148.95f)))) {
        F seam=band(fract(.83f*p.x-.72f*p.y),.5f,.075f,min(1.f,.085f+.28f*span));
        V copper=V(45,77,76)*(.57f+.62f*face-.31f*seam+.096f*texture);
        return sq(copper);
    }
    V dust=V(.74f,.64f,.72f)*(.44f+.30f*n.z);
    V wall=mix(dust,V(.138f,.161f,.219f),night);
    V paint=rgb*wall*((.71f+.45f*face)*shade);
    if(cove(id) && (mat==3||mat==4)) {
        paint=mat==3?V(59,49,42):V(40,41,47);
        paint=paint*((.56f+.64f*face)*(.87f+.081f*texture));
    }
    if(id==28 && p.z>61.f && (mat==3||mat==4)){
        paint=V(57,82,106)*(.61f+.72f*face);
    }
    if(id==101 && (mat==3||mat==4)) {
        paint=V(81,68,54)*(.28f+.46f*face);
    }
    if(mat==4)paint+=V(43,55,72)*(sq(rake)*(.61f+.27f*texture));
    if(mat==9)paint+=V(17,24,31)*(.42f+.42f*face);
    if(id==201 && mat==9) {
        F seams=band(fract(p.z*.83f+.31f*p.x),.5f,.046f,min(.95f,.05f+span*.38f));
        paint+=V(52,75,70)*((.75f+.24f*texture-.3f*seams)*face);
        paint+=V(74,43,21)*g((p.z-31.6f)*.83f);
    }
    if(id==805 && mat==0)paint+=V(15,18,7)*(.8f+.32f*patches);
    if(id==804 && mat==3)paint+=V(42,28,13)*lit;
    V result=sq(paint);
    if(p.z<32.f) {
        F low=sq(sat(1.2f-abs(p.z-6.f)/21.4f));
        F pool=sq(sat(.38f+.57f*haze_noise(p.x*.127f,p.y*.099f)));
        F ground=ramp(p.x,1840,2140)*ramp(p.y,1040,1710)*ramp(p.y,4800,3260);
        F diffuse=lit*low*(.067f+.40f*pool)*(ground+(west?.184f:0.f));
        if(mat==10)result+=sq(V(83,106,67))*(diffuse*shade*face);
        else result+=sq(V(248,166,91))*(diffuse*(.27f+.63f*face)*shade);
        if(id==601 || id==602) result+=sq(V(134,155,172))*(.36f+.63f*face);
    }
    return result;
}
} // namespace lower_hudson

static inline V estuary(V p,V d,F dist,F pixelWidth,const State&a,
                        const RTCRayHit&r,bool reflected,V n) {
    const Mesh& s=sets[r.hit.geomID];
    U tri=r.hit.primID;
    U id=s.id[tri];
    int mat=s.m[tri];
    if(mat>=5 && mat<=8)
        return lower_hudson::rooms(p,d,n,dist,pixelWidth,a,s,tri,r.hit.u,r.hit.v,reflected);
    return lower_hudson::fittings(p,d,n,dist*pixelWidth,a,s,tri,id,mat);
}

inline W slope(const W*,F,F);
static inline V harborWind(V p,V d,V n,F footprint,const State&a){
    F amount=ramp(a.t,56.f,61.7f);
    if(amount<=0)return n;
    F t=a.t-60;
    F crest=haze_noise((p.x+.193f*p.y-1.41f*t)*.0094f,(p.y-1.36f*t)*.0173f);
    F wind=.85f+.28f*sat(crest*.81f+.32f);
    W b=slope(waves[1],(p.x+.37f*p.y-.48f*t)*.77f,(p.y-.65f*t)*1.34f);
    F lobe=(.0031f+.0017f*ramp(footprint,3.f,19.f))*wind;
    V curl=V(n.x*wind*.77f+b.x*lobe,n.y*wind*.81f+b.y*lobe,1.f);
    return unit(mix(n,curl,amount));
}

static inline V harborWater(V d,V out,F west,bool city) {
    // Keep the key-light reflection intact. Limit radiance from tiny pin
    // lights on the far bank before temporal averaging to avoid hot dots.
    F peak=max(out.x,max(out.y,out.z));
    F knee=mix(68000.f,124000.f,west);
    if(city && peak>knee){
        F excess=peak-knee;
        out=out*((knee+excess/(1.f+excess/(.78f*knee)))/peak);
    }
    if(west<=0)return out;
    F flight=.67f+.33f*sat(-d.z*8.f);
    V body=sq(V(10,24,35))*flight;
    V o=out*V(.92f,1.f,1.05f)+body;
    return mix(out,clip(o,216000.f),west);
}

static inline V harborPane(V inside,V reflected,F window,F frame,V lead,U cell,F x,F y,F width){
    // Double seal with a small secondary reflection, kept under the
    // compositing mask. The window geometry itself still owns coverage.
    F coating=haze_noise(.334f*x+.2f*(cell%10009U),.455f*y);
    F rim=g((abs(x)-.941f)*17.f)+g((abs(y)-1.531f)*14.f);
    F joint=min(1.038f-abs(x),1.63f-abs(y));
    F bead=band(joint,.0185f,.0037f,width);
    F gasket=band(joint,.044f,.017f,width);
    V film=reflected*(.94f+.072f*coating-.136f*rim)+inside*(1.f-.21f*rim);
    film+=sq(V(137,144,152))*(.41f*bead);
    film=film*(1.f-.38f*gasket);
    return mix(sq(V(38,42,48)),film,window)+sq(lead)*frame;
}
