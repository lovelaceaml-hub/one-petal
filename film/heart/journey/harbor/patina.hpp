// Late-light pass for Journey. All positions in the common ENU set.
// Fade only in the lower Manhattan interval, evaluated within the shutter.
#pragma once
namespace patina {
constexpr F windows=.72f;
constexpr F landmarks=.80f;
inline F amount(const State& a) {
    F frame=a.t*24.f;
    return ramp(frame,1536.f,1563.f)*ramp(frame,1681.f,1652.f);
}

// The lower bank of the Winter Garden faces the cove. Look through the
// curved glass to brighter patches at the lobby's rear. Keep the vaulted
// skylight cooler, with a weak interior bounce in the first few bays.
inline V garden(V p,V d,V n,F span,V original,F f){
    V u(.925289f,-.379264f,0),v(-u.y,u.x,0);
    V q=p-V(2438.2f,2653.8f,0);
    F r=dot(q,u),s=dot(q,v),h=p.z;
    F ray=dot(d,v)/max(.4f,dot(d,u));
    F step=s+ray*(9.f-r);
    F fall=.46f+.54f*g(step*.053f);
    F arch=g((abs(step)-7.4f)*.351f);
    F width=clamp(span*.41f,.035f,1.f);
    F structure=band(fract(step*.205f),.5f,.064f,width);
    F grain=.81f+.26f*sat(.59f+.44f*haze_noise(s*.39f,h*.24f));
    F face=sat(-dot(n,d));
    F top=ramp(h,20.84f,24.f);
    F canopy=ramp(r,-1.98f,.35f)*top;
    F louvres=band(fract(.119f*r+.275f),.5f,.058f,width*.6f);
    F downlight=g((h-6.1f)*.77f)+.67f*g((h-19.62f)*1.27f);
    F strip=.61f+.39f*g((abs(s)-8.f)*.204f);
    V warmth=sq(V(229,163,93))*((.133f+.31f*fall+.2f*arch)*grain*(.45f+.58f*face));
    warmth=warmth*((1.f-.76f*structure)*(.38f+.53f*g((h-12.f)*.098f)));
    warmth+=sq(V(255,204,130))*((.39f+.44f*face)*strip*downlight);
    V skylight=mix(sq(V(67,96,124)),sq(V(119,157,173)),sat(.24f+.64f*n.z));
    skylight=skylight*((.61f+.29f*grain)*(1.f-.62f*louvres));
    skylight+=sq(V(237,183,128))*(.21f*g((h-24.f)*.155f)*fall);
    // Distinct color response on the radial front and over the crown.
    V body=mix(warmth+sq(V(46,65,82))*(.65f+.34f*abs(n.y)),
               skylight*(.54f+.35f*canopy)+warmth*.46f,top);
    V result=original*.12f+body*.97f;
    return mix(original,result,f);
}

// The existing two opposing fans have real cylindrical ribs. Separate
// upward returns from inward shadow and let the skylight read in between.
inline V station(V p,V d,V n,F span,V base,const Mesh&s,U tri,const State& a){
    F f=landmarks*amount(a);
    if(f<=0.f || s.id[tri]!=414)return base;
    V q=p-V(2800.6f,2473.1f,0);
    F x=.872745f*q.x-.488177f*q.y;
    F y=.488177f*q.x+.872745f*q.y;
    F roof=ramp(p.z,19.f,39.f);
    F face=sat(-dot(n,d)),side=sat(.42f-.50f*n.x+.31f*n.y+.39f*n.z);
    F root=g((abs(y)-3.2f)*.18f);
    F center=g(x*.0205f);
    F rib=.22f+.62f*side+.23f*sq(1.f-face);
    F shadow=.42f+.43f*roof+.21f*ramp(abs(y),3.f,19.f);
    F seam=band(fract((x+.34f*p.z)*.192f),.5f,.141f,min(1.f,.19f*span+.064f));
    V cool=sq(V(164,184,207))*(rib*shadow*(.87f-.54f*seam));
    V warm=sq(V(246,188,136))*((.14f+.32f*center)*root);
    V target=cool+warm;
    if(s.rgb[tri].x<200)target=sq(V(54,83,114))*(.66f+face)+warm;
    if(s.m[tri]==11)target=sq(V(255,233,194))*(.77f+.44f*center);
    return mix(base,base*.069f+target*.84f,f);
}

// Use the existing facade normals, room coordinates, family, exposure and
// lateral angle. Keep coherent sheets of reflected light across dark rooms.
inline void pane(V p,V n,V ray,F flr,F col,F lit,F facing,F width,U id,
                 U bay,U seed,bool office,F f,V& film,V& light) {
    if(f<=0 || id>=10000 || p.x<1800.f)return;
    F vertical=sat((p.z-14.f)*.0056f);
    F bank=rnd(seed+15943u);
    U block=U(int(floorf((flr+2.57f*bank)*.326f)))*53191u+
            U(int(floorf((col+4.13f*bank)*.171f)))*89443u+seed;
    F tenants=rnd(block+7413u);
    F blind=rnd(bay+4983u);
    F western=sat(-n.x);
    F elevation=sat(.37f+.50f*western+.21f*n.y);
    F bayline=.28f+.72f*ramp(tenants,.01f,.51f);
    F gaussian=.63f+.48f*ramp(blind,.12f,.87f);
    F deep=1.f-.39f*sat((1.f-facing)*1.45f);
    F returnLight=.72f+.30f*elevation;
    F gain=(.53f+.55f*rnd(seed+911u))*bayline*gaussian*deep*returnLight;
    F variation=.85f+.25f*tenants;
    F glass=(.52f+.48f*vertical)*(.87f+.13f*blind);
    // Long vertical reflection seen only on the correct face. Changing
    // ray direction carries that highlight as the camera moves forward.
    F colWave=.00088f*(p.x-p.y)+.00119f*p.z;
    F ridge=ray.y*.83f-.49f*ray.x+.23f*ray.z+.41f*colWave;
    F cool=g((ridge-.86f)*7.3f);
    F amber=g((ridge-.436f)*9.f);
    F streak=g((ridge-.798f)*23.f)+.48f*g((ridge-.76f)*52.f);
    F glow=(.62f+.44f*elevation)*sat(.35f+.88f*vertical);
    V coat=V(39,58,83)*((.45f*cool+.32f*streak)*glow);
    coat+=V(66,40,26)*(.53f*amber*glow);
    F retention=.66f+.19f*bank;
    if(!office){
        gain*=.86f+.38f*rnd(bay+417u);
        retention=.65f+.15f*bank;
        coat=coat*.34f;
    }
    if(cove(id)){
        gain*=id==27?1.12f:id==106?.94f:id==109?.82f:.75f;
        F turn=ramp(western,.58f,.97f);
        gain*=.59f+.52f*turn;
        F baseShadow=ramp(p.z,26.f,82.f);
        F patch=g((.015f*p.z+.028f*(p.y-2589.f)+ray.z*1.7f-2.27f)*1.65f);
        coat+=V(47,69,99)*((.35f+.44f*patch)*baseShadow*turn);
        coat+=V(67,42,27)*(.68f*g((p.z-29.f)*.053f)*turn);
        retention=.61f+.12f*turn;
        // Keep a full exposure on the crown and around the occupied lobby.
        gain=mix(gain,.91f,.73f*g((p.z-10.f)*.081f));
    }
    if(id==101){
        // The bowed glass faces across the river. Roll the sky reflection
        // continuously across surveyed facets instead of coloring the wall.
        F local=clamp((p.y-2842.5f)*.013f,-.77f,.77f);
        F broad=g((local-.18f+.26f*ray.y+.00093f*(p.z-130.f))*3.2f);
        F highlight=g((local-.17f+.26f*ray.y+.00093f*(p.z-130.f))*11.3f);
        F upper=ramp(p.z,67.f,116.f)*ramp(p.z,231.f,207.f);
        F warm=upper*western*(.55f*broad+.42f*highlight);
        F pool=g((p.z-151.f)*.056f);
        gain*=.62f+1.02f*pool;
        coat=V(115,79,40)*(warm*.93f)+V(39,62,76)*(.39f*upper+.37f*cool);
        retention=.58f+.25f*pool;
    }
    if(id==25 || id==26){
        F surface=ramp(western,.52f,.88f);
        F side=ramp(n.y,-.54f,.33f);
        F litFace=id==25?surface:side;
        gain*=.6f+.48f*litFace;
        F panel=g((p.z-(id==26?224.f:147.f))*.018f)*litFace;
        F sky=.36f+.64f*ramp(p.z,60.f,203.f);
        V dawn=id==26?V(79,95,106):V(57,78,99);
        coat=coat*.71f+dawn*(sky*(.12f+.43f*litFace+.42f*panel));
        retention=.51f+.27f*litFace;
    }
    if(id==28){
        // Keep one triangular side distinctly blue, the adjacent plane in
        // deeper shadow, and the lower service section behind reflected sky.
        F center=ramp(western,.916f,.948f)*ramp(-n.y,.11f,.26f);
        F left=ramp(n.y,.17f,.44f);
        F edge=ramp(-n.y,.63f,.87f);
        F height=ramp(p.z,74.f,238.f);
        F glassTop=ramp(p.z,401.f,317.f);
        F veil=(.39f+.61f*height)*(.4f+.6f*glassTop);
        F horizon=g((p.z-273.f)*.0126f+.45f*ray.z);
        F glint=veil*center*(.56f+.48f*horizon);
        F service=g((p.z-363.f)*.092f);
        gain=(.39f+.25f*edge+.06f*left)*bayline*gaussian;
        gain*=1.f-.46f*service;
        gain*=1.f-.55f*center;
        retention=.52f+.13f*left;
        coat=V(64,101,142)*(glint*.93f)+V(33,65,109)*(left*veil*.65f)
             +V(80,89,101)*(edge*height*.44f)+V(35,43,62)*(.18f+.35f*cool);
    }
    F glazier=(.71f+.27f*variation)*(.56f+.5f*glass);
    V reflection=film*retention+coat*(glazier*(1.f-.28f*sat(lit)));
    // A few unshaded panes retain the original brighter output. Others
    // fall back together in coherent tenancy groups.
    F clear=ramp(blind,.893f,.985f)*ramp(tenants,.26f,.72f);
    gain=mix(gain,1.37f,clear*(id==28?.53f:.86f));
    gain=mix(gain,1.f,.44f*ramp(width,.41f,1.05f));
    F tint=rnd(block+1435u)-.5f;
    V color=V(1.f+.34f*tint,1.f+.11f*tint,1.f-.39f*tint);
    light=mix(light,light*color*gain,f);
    film=mix(film,reflection,f);
}
} // namespace patina
