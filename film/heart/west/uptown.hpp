// Individual floors live in the exterior UV charts. Directional shading
// uses the real facet normal. Units are metres and linear radiance.
#pragma once

static inline F fract(F x){return x-floorf(x);}
static inline F band(F z,F center,F half,F width) {
    F lo=max(z-.5f*width,center-half),hi=min(z+.5f*width,center+half);
    return sat((hi-lo)/width);
}
static inline V manhattanSky(V d,F e,V previous,const State& a) {
    F fade = ramp(a.t,62.16f,64.41f);
    if(fade==0.f) return previous;
    // An altitude-divided ray maps each patch to its cloud deck. Sodium
    // and cool office light are diffused upwards along the east shore.
    F az = atan2f(d.x,d.y);
    F base = expf(-e*6.6f);
    F high = powf(1.f-sat(e*1.53f),2.f);
    V air = mix(V(2,7,22),V(15,37,73),high);
    F dust = base*(.60f+.4f*sq(sinf(az-.12f)));
    air += V(54,34,18)*dust;
    F den = 1.f/(e+.085f);
    F x=cosf(az)*den*3.7f, y=sinf(az)*den*4.5f;
    F advect=.024f*(a.t-62.f);
    F layer = .53f*haze_noise(x*.67f+advect,y*.86f)
            + .24f*haze_noise(2.4f*x+advect,1.7f*y)
            + .15f*haze_noise(4.6f*x+advect,5.1f*y)
            + .08f*haze_noise(11.f*x+advect,10.f*y)
            + .034f*haze_noise(23.f*x+advect,28.f*y);
    F rain = ramp(layer,-.29f,.53f)*(.21f+.61f*sat(1.f-e));
    F spill = g((az-.99f)*1.62f)*g((e-.14f)*5.1f);
    V reflection = V(61,50,53)*(1.f-.66f*e)+V(27,16,10)*spill;
    air = mix(air,reflection,.48f*rain+.09f*spill);
    air += V(8,7,4)*g((e-.007f)*44.f);
    return mix(previous,air,fade);
}

inline bool cove(U id){return id==27 || id==106 || id==109 || id==112;}
static inline V horizonTint(U id,F z){
    switch(id){
        case 28: return V(179,224,253);
        case 25: return V(171,213,223);
        case 26: return V(197,233,243);
        case 27: return V(244,214,146);
        case 106:return V(219,229,208);
        case 109:return V(249,204,139);
        case 112:return V(226,218,172);
        case 101:return V(243,203,127);
        default: return mix(V(248,172,91),V(195,222,243),rnd(id*4735581U+11));
    }
}

// Optical contribution for a secondary ray. No further recursion.
static inline V glint(V p,V d,V n,F pixel,F span,U key) {
    V ray=reflect(d,n);
    V result=V(8,18,33)+V(11,13,21)*sat(ray.z*4.f+.39f);
    RTCRayHit r;
    if (intersect(p+n*.175f,ray,2900,r,false)) {
        const Mesh&s=sets[r.hit.geomID];
        int j=r.hit.primID;
        int mat=s.m[j];
        if (r.hit.geomID==0)return result;
        if(mat>=5 && mat<=8) {
            I face=s.f[j];auto t0=s.uv[face.a],t1=s.uv[face.b],t2=s.uv[face.c];
            F u=r.hit.u,v=r.hit.v,w=1-u-v;
            F cx=t0.u*w+t1.u*u+t2.u*v,cy=t0.v*w+t1.v*u+t2.v*v;
            auto room=petal_ny::window(mat,s.id[j],s.glow[j],cx,cy,
                      min(1.86f,.74f*span+.76f*pixel*r.ray.tfar));
            result=horizonTint(s.id[j],p.z)*sqrtf(room.light*.49f)+V(4,9,19);
        } else if(mat>=11)result=V(s.rgb[j])*.87f;
        else result=V(s.rgb[j])*V(.059f,.086f,.123f);
    }else if(ray.z<.05f){
        result+=V(29,21,12)*g(ray.z*9.f);
    }
    return result;
}

static inline V suite(V p,V d,V n,V paint,F col,F flr,F footprint,F pix,
                      U id,int mat,F light,bool reflected){
    // Fine structure is sampled through a subpixel shutter. Keep surrounding
    // offices and the main floor relief alive long after desk detail is gone.
    bool metal=mat<=6, panel=mat==6, basin=cove(id), spire=id==28;
    U seed=petal_ny::rooms::mix(id*40889117U+7U);
    F tenant=rnd(seed+13U), aspect=sat(-dot(d,n));
    F jac=footprint/max(.18f,aspect);
    F px=max(.006f,jac*.17f), fy=min(.98f,px*.285f),fx=min(.98f,px*.50f);
    F u=fract(col), v=fract(flr);
    int row=int(floorf(flr)), bay=int(floorf(col));
    U storey=seed+U(row)*1332083U;
    U zone=storey+U(int(floorf((col+tenant*5)/(metal||basin?2.4f+5.5f*tenant:1.9f))))*178117U;
    U slab=seed+U(int(floorf((flr+.62f)/(1.92f+3.1f*tenant))))*8393U;
    U window=storey+U(bay)*330889U;
    F fen=metal?.463f:(basin?.394f:.282f+.051f*tenant);
    F ht=metal?.411f:(basin?.356f:.322f);
    F opening=band(u,.5f,fen,fx)*band(v,.54f,ht,fy);
    if(panel)opening=1.;
    if(metal && !panel && tenant>.58f)
        opening*=1-.76f*band(u,.5f,.014f,fx);
    F roof=spire ? 0.f : id==27 ? 201.f : id==106 ? 184.f :
                 id==109 ? 165.f : id==112 ? 152.f : 0.f;
    F warm=rnd(zone+51);
    // Different floors have continuous tenancies, changing light output,
    // blinds and fixture runs, with the brighter floors grouped in stacks.
    F occ=light*.93f+.53f*(rnd(slab)-.52f)+.72f*(rnd(storey+5)-.55f);
    if(spire)occ=.65f+.51f*(rnd(slab)-.48f)+.64f*(rnd(storey+57)-.42f);
    if(basin)occ+=.117f;
    if(id==101 || id==26 || id==25)occ+=.19f;
    if(p.z<13)occ+=.26f;
    F lit=rnd(zone+1) < sat(occ) ? 1.f:0.f;
    F independent=rnd(window+34);
    if(independent<(metal||basin?.202f:.35f))lit=rnd(window+51)<sat(occ);
    F power=(.16f+1.45f*sq(rnd(zone+81)))*(.45f+1.24f*rnd(storey+73));
    power*=.74f+.55f*rnd(window+8);
    if(spire)power*=1.04f;
    if(basin)power*=1.07f;
    V hue=horizonTint(id,p.z);
    if(id>160 || !metal)hue=mix(hue,V(255,171,87),basin?.14f:.37f);
    if(tenant>.84f && !basin && !spire)hue=mix(hue,V(144,197,239),.76f);
    V tubes=mix(hue,warm<.61f?V(162,223,244):V(255,164,66),.11f+.51f*sq(rnd(storey+81)));
    if(spire)tubes=mix(tubes,V(147,213,255),.68f);
    if(id==101)tubes=mix(tubes,V(255,178,64),.77f);
    F transmission=.73f+.49f*aspect*aspect;
    F incoming=(.48f+.5f*sat(n.z*.72f+n.x*.34f-n.y*.25f+.44f));
    V base=paint*V(.139f,.153f,.175f)*incoming;
    if(basin)base+=V(21,14,7)*sat(1.6f-n.z)*g((p.z-13.f)*.044f);
    V coating=(V(5,12,26)+V(11,16,23)*sat(.59f-3.f*d.z))*(.57f+.56f*tenant);
    F weight=(1.-ramp(jac,.85f,1.78f))*opening;
    if(!reflected && weight>.035f) {
        F scale=.34f+.47f*sq(1.f-aspect);
        F flex=(.0022f*(rnd(window+116)-.5f)+.00074f*(u-.5f));
        V mirrored=glint(p,d,unit(n+V(-n.y,n.x,0)*flex),pix,jac,id);
        coating+=mirrored*(scale*weight*(1.f-.68f*lit));
    }
    F fade = 1.f-ramp(px,.17f,.69f);
    F rooms=1.f;
    if(lit>.01f) {
        // Project the view through a finite room with a ceiling and far wall.
        // The luminaires run into depth, so they slide behind the mullions.
        F tangent = (d.y*n.x-d.x*n.y)/max(.16f,aspect);
        F tilt = d.z/max(.16f,aspect);
        F farU=col+2.76f*tangent;
        F farV=v+tilt*1.35f;
        F ceiling=ramp(farV,.72f,.98f);
        F divider=band(fract(farU*.45f),.5f,.033f,fx*.76f);
        F fixture=band(v,.856f,.035f,fy);
        if(tilt>.01f && v<.925f) {
            F h=(.925f-v)/tilt;
            F rayU=col+h*tangent*1.74f;
            F lightStrip=band(fract(h*1.58f),.27f,.078f,min(1.f,fy*.9f/tilt));
            fixture+=lightStrip*band(fract(rayU*.515f),.5f,.244f,fx)*ceiling;
        }
        F slats=band(fract(v*23.f),.44f,.16f,min(.99f,fy*23.f));
        F shade=1.f-ramp(rnd(window+52),.57f,.94f)*
                   ramp(v, .185f+.69f*rnd(window+39)-fy,.21f+.69f*rnd(window+39)+fy)*(.63f+.24f*slats);
        F desks=sat((.36f+.137f*rnd(window+61)-farV)/(.04f+fy));
        F silhouette=band(fract(farU*1.7f),.3f,.14f,fx)*band(farV,.43f,.145f,fy);
        F back=ramp(farV,-.05f,.43f)*ramp(farV,1.31f,.79f);
        F wall=(.21f+.32f*back+.35f*ceiling+.20f*v)*(1.f-.55f*divider);
        rooms=mix(.75f,shade*(wall*(1.f-.65f*desks-.27f*silhouette)+
                    fixture*(1.6f+1.45f*rnd(zone+79))),fade);
    }
    V emit=sq(tubes)*(transmission*lit*power*rooms);
    // Bright mechanical and observation levels and the dark maintenance band.
    if(spire) {
        if(p.z>395.f)emit=emit*.34f+sq(V(180,219,241))*(.17f+.79f*band(v,.72f,.11f,fy));
        if((p.z>359.f && p.z<380.f)||(p.z>185.f && p.z<197.f))emit=emit*.026f;
        emit+=sq(V(132,203,244))*(.11f*band(v,.873f,.025f,fy));
    }
    if(roof && p.z>roof-9.6f && p.z<roof-2.f)
        emit+=sq(V(201,223,228))*(.36f+.91f*band(v,.79f,.088f,fy));
    if(p.z<10.f && p.z>4.f)emit+=sq(V(235,166,76))*(.4f+.3f*rnd(window));
    return mix(sq(base),sq(coating)+emit,opening);
}

static inline V detail(V p,V d,V n,U id,int mat,V paint,F light,F width,V initial){
    // Include light pools on the promenade, rooftop equipment and brick
    // parapets. All coordinates stay on the original survey.
    F x=p.x,y=p.y,z=p.z;
    F rise = ramp(z,0,14);
    F nearWest=ramp(x,1660,2080)*ramp(y,1420,1790)*ramp(y,4000,3000);
    F face=.22f+.78f*sat(-n.x*.58f+n.z*.44f-.21f*n.y+.51f);
    F a=haze_noise(.77f*x+.421f*z,y*.851f+z*.28f);
    F b=haze_noise(.061f*x+.031f*z,y*.063f-.051f*z);
    V shade=initial*V(.38f,.41f,.46f)*(.75f+.22f*a+.23f*b)*face;
    if(mat==11 || mat==12) {
        F gain=(mat==11?8.7f:4.7f)*(.42f+.73f*light)*(.85f+.24f*b);
        if(z<17 && id==0 && mat==11)gain*=1.58f;
        if(id==28)gain=20;
        return initial*max(.25f,gain);
    }
    if(mat==13){
        if(id==295) {
            F corner=(1.f-.81f*sat(n.z));
            F dot=fract(1.6f*(x+y)+z*.11f);
            F ribs=1-.67f*band(dot,.5f,.08f,min(.65f,.12f+width*.36f));
            F s=sin(1.51f*z+.41f*x);
            return initial*V(1.48f,1.31f,1.03f)*((.61f+.29f*b+.21f*s) *ribs*(.51f+corner));
        }
        if(cove(id)) {
            F roof=id==27?201.f:id==106?184.8f:id==109?165.f:152.f;
            F lip=g((z-roof-1.f)*.38f);
            F seams=band(fract(.81f*(x-y)),.5f,.07f,min(.9f,.06f+.5f*width));
            return sq(V(59,100,94))*((.125f+.46f*lip+.33f*face)*(.82f+.27f*a-.32f*seams))+
                        sq(V(181,215,227))*g((z-roof-.11f)*1.1f);
        }
        return initial*(.74f+.51f*sq(sat(.55f+.36f*b)));
    }
    if (z<24.f) {
        F spot = sq(sat(.41f+.64f*haze_noise(x*.098f,y*.094f)));
        F fill = .081f+.25f*spot;
        F lightpools = fill*sq(sat(1.29f-abs(z-4.6f)/16.f));
        F falloff=nearWest*(1.-.6f*rise);
        V poolLight = mix(V(249,156,69),V(247,223,163),sat(.34f+b*.27f));
        if(mat==10)shade += sq(V(61,73,36))*(lightpools*falloff*(.61f+a*.28f));
        else if(mat==2)shade+=sq(poolLight)*(.11f*lightpools*falloff*face);
        else shade+=sq(poolLight)*(lightpools*falloff*(mat==1?.15f:.38f)*face);
        if(mat==0 || mat==1) {
            F deck=sat(1.34f-z*.082f);
            shade+=sq(V(235,183,122))*(.066f*sq(b)*deck*nearWest);
        }
    }
    if(cove(id) || (id>0 && id<170)){
        F vertical=ramp(abs(n.z),.58f,.13f);
        F step=.73f+.26f*rnd(U(floorf(z*.53f))*1531U+id*23U);
        shade+=sq(V(47,41,33))*(step*face*vertical*expf(-z*.021f));
        if(mat==4)shade+=sq(V(75,92,108))*
              (step*sq(1-abs(dot(d,n)))*(.29f+.17f*b));
    }
    if(mat==9) {
        F sky=1.f-ramp(abs(n.z),.79f,.35f);
        F path=band(fract((x+y*.27f)*.3f),.5f,.011f,min(.98f,.02f+width*.1f));
        shade+=sq(V(33,40,49))*(sky*(.7f+.34f*a+.38f*b+.28f*path));
    }
    return shade;
}
static inline V lantern(V p,V d,V n,U id,int material,V shade,F footprint,F t){
    F z=p.z;
    if(id==28&&z>398.f){
        F face=sat(.64f-.47f*n.x-.24f*n.y);
        F width=max(.06f,footprint*.38f);
        if (z>442.f){
            F lamp = band(fract((z-436.5f)*.0805f),.11f,.124f,min(.98f,width*.09f));
            F top = ramp(z,472,526);
            V wash=mix(V(58,101,151),V(146,189,245),top);
            shade+=sq(wash)*(.38f+1.3f*face)+sq(V(208,226,255))*(lamp*4.7f);
            if(z>541.)shade+=sq(V(491,116,41))*(1.9f+.34f*cosf(t*4.3f));
        } else if(z>416.f) {
            // Dark radio platform against the observation levels.
            F rim=band(z,431.4f,.51f,width)+band(z,419.5f,.54f,width);
            shade=shade*.16f+sq(V(71,128,175))*(.12f+rim*.17f);
        } else if(material!=4){
            F row=fract((z-399.f)*.236f);
            F u=fract((p.x-p.y)*.416f);
            F bars=band(row,.54f,.383f,min(1.f,width*.56f));
            F pier=band(u,.5f,.425f,min(1.f,width*.84f));
            F shadeLine=.78f+.24f*rnd(5307U*U(int(z*.236f)));
            shade=shade*.25f+sq(V(146,212,245))*((.05f+.94f*bars*face)*pier*shadeLine);
            if(material==3)shade=shade*.33f;
        }
    }
    return shade;
}
