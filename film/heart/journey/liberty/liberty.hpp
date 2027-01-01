// Twilight on Liberty Island. Run before the harbor's common aerial perspective
// and lens response, for the camera ray and its reflection in the water.
// Color vectors in this file are square roots of the film's linear exposure.
#pragma once

namespace liberty {
inline V local(V q) {
    constexpr F c=.83819494f, s=.54537075f;
    return V(c*q.x+s*q.y,-s*q.x+c*q.y,q.z);
}
inline F axis(F x,F y) {
    return abs(x)>abs(y)?y:x;
}
inline F line(F x,F w,F footprint) {
    F k=abs(x-roundf(x));
    return ramp(k,w+footprint,max(0.f,w-footprint))*min(1.f,w/max(.001f,footprint));
}
inline F wear(F u,F v,F span) {
    // The wave field is a fixed 512 x 512 array of zero-mean samples.
    F a=haze_noise(.83f*u,.78f*v);
    if(span<.7f) a+=.59f*haze_noise(3.75f*u,2.7f*v)*ramp(span,.70f,.16f);
    if(span<.19f) a+=.47f*haze_noise(11.2f*u,8.3f*v)*ramp(span,.19f,.064f);
    return a;
}
inline F block(F x,F y,F width,F height,F span) {
    F v=y/height;
    F u=x/width+floorf(v)*.42f;
    F row=floorf(v),col=floorf(u);
    F var=rnd(U((int)row)*3229u+U((int)col)*1019u+223u);
    F mortar=max(line(u,.024f/width,.47f*span/width),
                 line(v,.024f/height,.47f*span/height));
    return (1.f+(.18f*var-.090f)*ramp(span,1.55f,.3f))*(1-.25f*mortar);
}
inline V verdigris(V q,V n,V d,V tint,F vis,F lamp,F span,F evening,F metal) {
    F x=q.x,y=q.y,z=q.z;
    F norm=max(0.f,-dot(n,d)), edge=sq(1.f-norm);
    F face=ramp(z,29.f,30.2f)*ramp(z,33.4f,32.4f)*ramp(abs(x-1.28f),1.94f,1.29f);
    F torch=ramp(z,37.15f,41.15f);
    F age=wear(1.54f*x+.66f*y,.54f*z+.13f*y,span);
    F trail=haze_noise(9.5f*x-4.8f*y,.88f*z)+.41f*haze_noise(15.1f*x+6.3f*y,.75f*z);
    F roll=0.f;
    if(z>2.f && z<28.f) {
        F v=(z+.021f*age)/2.15f;
        F u=atan2f(y,x)*2.35f+.5f*floorf(v);
        roll=max(line(v,.009f,.29f*span),line(u,.007f,.28f*span));
    }
    if(z>=31.f && z<39.f && x<-.9f)
        roll=line(z*.52f,.012f,.31f*span);
    F weather=(.045f*age-.075f*sat(trail)-.134f*roll)*ramp(span,.74f,.12f);
    // Matte malachite, grey blue rain shadows and worn copper on the oldest ridges.
    F top=sat(.41f+.59f*n.z);
    V color=mix(V(102,151,133),V(70,125,119),.49f*metal+.22f*sat(-age));
    color=mix(color,V(150,129,98),sat(.26f*age-.31f)*(.18f+.42f*top));
    color=color*tint*(1.f+weather*(1.f-.56f*face));
    // Side rake shapes the rolled robe, with a colder return from the harbor.
    V k=unit(V(-.84f,-.73f,-.53f));
    V b=unit(V(.84f,-.33f,-.48f));
    F key=sat(dot(n,k)), back=sat(dot(n,b));
    F chin=sat(.24f+n.y*(-.46f)+n.z*(-.32f));
    F fold=.24f+.76f*vis;
    F delivery=sq(lamp)*(.72f+.28f*vis);
    F facekey=ramp(1.74f-x,-.58f,1.6f)*.25f;
    F diffuse=(1.f-.25f*torch)*(.43f+.86f*key+.25f*chin+.31f*facekey*face);
    F main=(.08f+.92f*evening)*diffuse*(delivery+.18f*lamp);
    V c=color*V(.375f,.439f,.577f)*((.64f+.36f*top)*fold);
    c+=color*V(1.16f,.97f,.84f)*(.777f*main);
    c+=V(36,87,100)*(back*fold*(.26f+.62f*lamp));
    c+=V(179,185,140)*(powf(sat(dot(n,unit(k-d))),26.f)*lamp*.34f);
    c+=V(255,146,87)*(edge*vis*sat(-n.x)*(.58f-.15f*evening));
    c+=V(124,162,196)*(edge*vis*.24f);
    if(x>4.f && z>16.f && z<26.5f) {
        F tablet=ramp(x,4.13f,6.17f)*ramp(z,16.f,19.2f)*ramp(z,26.5f,25.48f);
        c+=V(28,36,29)*(vis*tablet*evening);
    }
    if(z>42.65f) c+=V(130,90,32)*(top*sat(.35f+.65f*lamp)*evening);
    return c;
}
inline V gilt(V q,V n,V d,F vis,F lamp,F evening) {
    V r=reflect(d,n);
    F band=g((q.z-44.36f)*3.3f);
    F gleam=sq(sat(.8f-.6f*r.z));
    F facing=sat(.6f+.4f*dot(n,V(-.63f,-.47f,-.55f)));
    F lit=(.22f+.78f*evening);
    V c=V(179,104,29)*((.64f+.74f*facing)*(.33f+.67f*vis));
    c+=V(330,226,47)*((lamp+.31f*gleam+.29f*band)*lit);
    c+=V(510,430,231)*(lit*band*gleam*(.26f+.74f*vis));
    return c;
}
inline V aperture(V q,V n,F evening,F span) {
    F x=axis(q.x,q.y),z=q.z;
    if(z>32) {
        F a=atan2f((q.x-1.27f)*.87f,-.93f-q.y);
        F h=z-33.18f-1.02f*cosf(a)+.085f*sinf(a);
        F glass=sat(.41f+.50f*cosf(a*1.65f+.39f));
        F frame=line((h+.013f)*2.f,.053f,span*.7f);
        F row=.75f+.25f*rnd(62u+unsigned(29+int(roundf(a/.104f))));
        return V(47,67,78)+V(314,209,74)*(sq(evening)*row*glass*(1.f-.83f*frame));
    }
    if(z>-12.46f && z<-6.92f) {
        F bay=roundf(x/2.93f);
        F dx=x-2.93f*bay;
        F c=expf(-.86f*sq(dx)-.22f*sq(z+8.09f));
        F w=ramp(abs(dx),1.09f,.71f)*ramp(z,-11.93f,-11.52f);
        F depth=.13f+.22f*ramp(z,-11.75f,-8.12f)+.58f*c;
        V lit=V(173,123,51)*depth+V(137,127,65)*g((z+7.69f)*2.f)*g(dx*2.12f);
        return V(38,38,55)+lit*(w*sq(evening)*(.98f-.065f*bay));
    }
    return V(23,27,31)+V(15,13,11)*(evening*sat(-n.y));
}
inline V masonry(V q,V n,V d,V tint,F vis,F lamp,F span,F evening,int m) {
    F z=q.z;
    F u=abs(n.y)>abs(n.x)?q.x:q.y;
    F along=n.y*q.x-n.x*q.y;
    F grain=wear(.82f*(q.x+.73f*q.y),.97f*z-.59f*q.y,span);
    F top=sat(.53f+.47f*n.z);
    F ambient=(.68f+.32f*top)*(.59f+.41f*vis);
    F inset=0.f;
    F facing=.78f+.22f*sat(-n.y-.67f*n.x);
    V stone=V(175,143,114);
    if(m==5) stone=V(71,78,86);
    if(m==3) stone=V(192,180,161);
    if(m==4) stone=V(147,130,103);
    if(m==7) stone=n.z>.57f?V(161,154,138):V(81,86,88);
    if(m==4) {
        F salt=wear(q.x*2.17f+q.y*3.18f,.373f*z,span);
        stone=stone*block(along,z,1.82f,.67f,span)*(.979f+.083f*salt);
    }
    if(m==3 && z<-28.f && abs(n.z)<.5f)
        stone=stone*block(along,z,1.84f,.67f,span);
    if(m==7 && n.z>.57f)
        stone=stone*block(q.x,q.y,1.57f,1.17f,span);
    stone=stone*tint*(1.f+.069f*grain);
    V c=stone*V(.39f,.42f,.56f)*(ambient*facing);
    F shadow=.38f+.62f*vis;
    F main=sq(.35f+.65f*lamp)*(.12f+.88f*evening)*shadow;
    F bake=lamp*.69f+.52f*main;
    c+=stone*V(1.06f,.875f,.64f)*(bake*(.26f+.46f*evening)*facing);
    // Three recessed lamps in each gallery, shielded by the fluted piers.
    if(m==2 && z<-12.72f && z>-17.91f && abs(u)<5.2f) {
        c+=V(38,34,28)*(ramp(abs(u),5.2f,4.77f)*(.39f+.61f*top));
    }
    if(z>-13.f && z<-6.13f) {
        F x=axis(q.x,q.y);
        F bay=roundf(x/2.93f);
        F dx=x-2.93f*bay;
        F cove=g(dx*.74f)*g((z+8.8f)*.435f);
        if(abs(bay)<1.5f) inset=.28f*cove;
    } else if(z<-28.2f && z>-36.9f && m!=5) {
        F x=axis(q.x,q.y);
        F rail=abs(x)-6.95f;
        inset=.68f*g(rail*.44f)*g((z+34.5f)*.52f);
    } else if(z>=-4.6f && z<-1.13f) {
        inset=.41f*g((z+2.f)*.75f)*(.67f+.33f*cosf(1.63f*u));
    } else if(z<-37.f && m==4) {
        inset=.165f*sq(.50f+.50f*cosf(.24f*along+4.16f))*g((z+42.f)*.32f);
        c=c*(.72f+.28f*ramp(z,-46.91f,-44.73f));
    }
    c+=stone*V(1.36f,.84f,.35f)*(inset*sq(evening)*shadow);
    if(z>-22.5f && z<-16.f && m==2) {
        F face=axis(q.x,q.y);
        F rain=sat(haze_noise(face*3.06f,z*.34f)+.42f*grain);
        c=mix(c,c*V(.40f,.79f,.848f),.51f*rain*g((z+18.97f)*.53f));
    }
    c+=V(95,69,48)*(sat(-n.x)*sat(.22f+n.z)*(.34f+.66f*vis));
    return c;
}
} // namespace liberty

static inline V liberty_detail(V p,V d,F dist,F pixelWidth,const State&a,
                               const RTCRayHit&r,bool reflected,V oldShade) {
    using namespace liberty;
    const Mesh&s=sets[0];
    int id=r.hit.primID;
    int m=s.m[id];
    I f=s.f[id];
    F u=r.hit.u,v=r.hit.v,w=1.f-u-v;
    V n=unit(local(from(s.n[f.a],s.n[f.b],s.n[f.c],u,v)));
    V q=local(p-V(0,0,49.96f));
    V dir=local(d);
    V tint=from(s.rgb[f.a],s.rgb[f.b],s.rgb[f.c],u,v)/200.f;
    F vis=(w*s.ao[f.a]+u*s.ao[f.b]+v*s.ao[f.c])/255.f;
    F lamp=(w*s.glow[f.a]+u*s.glow[f.b]+v*s.glow[f.c])/255.f;
    F span=max(.008f,pixelWidth*dist);
    F evening=.16f+.84f*ramp(a.t,55.3f,60.72f);
    V c;
    if(m==0 || m==8) c=verdigris(q,n,dir,tint,vis,lamp,span,evening,m==8?1.f:0.f);
    else if(m==1) c=gilt(q,n,dir,vis,lamp,evening);
    else if(m==6) c=aperture(q,n,evening,span);
    else c=masonry(q,n,dir,tint,vis,lamp,span,evening,m);
    return mix(oldShade,sq(c),ramp(a.t,53.7f,56.92f));
}

static inline V liberty_garden(V p,V d,F dist,F pixelWidth,const State&a,
                               const RTCRayHit&r,bool reflected,V n,V oldShade) {
    using namespace liberty;
    const Mesh&s=sets[2];
    int tri=r.hit.primID;
    int m=s.m[tri];
    F span=pixelWidth*dist;
    F evening=ramp(a.t,55.77f,60.30f);
    if(m==11) return oldShade*(.42f+2.27f*evening);
    if(m>=12) return oldShade*.42f;
    V tint=s.rgb[tri];
    F top=sat(.5f+.5f*n.z);
    F glow=1.f+.18f*sat(-.73f*n.x+.55f*n.y);
    F variation=wear(p.x*.65f+.44f*p.y,p.z+.43f*p.y,span);
    V c=tint*V(.44f,.46f,.60f)*((.48f+.49f*top)*(1.f+.09f*variation)*glow);
    if(m==1 && s.id[tri]==18) {
        auto triFace=s.f[tri];
        auto uv=[&](int i){return V(s.uv[i].u,s.uv[i].v,0);};
        V delta=from(uv(triFace.a),uv(triFace.b),uv(triFace.c),r.hit.u,r.hit.v);
        c+=V(82,56,29)*(evening*sq(sat(1.f-dot(delta,delta)*.108f)));
    }
    if(m==10) {
        if(p.z>3.22f) {
            F edge=sq(1.f-abs(dot(n,d)));
            F coarse=haze_noise(p.x*1.57f+p.y*.38f,p.z*1.7f+p.y*.86f);
            F detail=haze_noise(p.x*6.33f-p.y*1.38f,p.z*5.89f+p.y*4.23f);
            F leaves=.42f*coarse+.32f*detail*ramp(span,.57f,.13f);
            F warm=sat(dot(n,a.sun)*.46f+.19f*n.z+.09f+.25f*leaves);
            c=c*(.93f+.36f*leaves);
            if(s.id[tri]>=59) c+=V(25,32,13)*sat(.29f+leaves);
            c+=V(57,34,13)*(warm*(.41f+.59f*edge));
        } else {
            F grass=haze_noise(p.x*3.71f,p.y*4.1f);
            c=c*(.76f+.14f*grass+.27f*ramp(sqrtf(p.x*p.x+p.y*p.y),49.f,60.f));
        }
    }
    if(m==1) {
        c=c*(1.f-.052f*line(p.x*.88f+p.y*.59f,.03f,span*.51f));
    }
    if(m==2 && abs(n.z)<.3f) {
        F x=p.x*n.y-p.y*n.x;
        c=c*block(x,p.z,2.f,.63f,span)*(.60f+.40f*ramp(p.z,.32f,1.61f));
    }
    return mix(oldShade,sq(c),ramp(a.t,54.31f,57.03f));
}
