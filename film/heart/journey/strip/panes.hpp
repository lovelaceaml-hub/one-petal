// Survey coordinates in metres. This pass uses the primary visibility
// geometry only. All pattern keys are fixed to the room or the masonry.
constexpr int CORNICE=28;
enum Part{NONE,LAKE_GLASS,BAY_SHADE,BAY_LIGHT,BAY_SILL,PLASTER,ROYAL,COURT,REVEAL,CAP,PITCH,EAVE,HALL,DORMER,ARCADE,DECK};
struct PartInfo { Part type; int index; };
struct Room { V sill,axis; float span,height; unsigned key; V light; };
struct Candidate { V point; int id; };
vector<PartInfo> parts;
vector<Room> bays;
vector<Candidate> pieces;
vector<unsigned> target;
inline bool within(V p,float x0,float x1,float y0,float y1){
    return x0<p.x&&p.x<x1&&y0<p.y&&p.y<y1;
}
inline bool court(int id){return id==182834||id==182836||id==182837||id==182831;}
inline float height(const Tri& t){
    return max({t.p[0].z,t.p[1].z,t.p[2].z})-min({t.p[0].z,t.p[1].z,t.p[2].z});
}
inline bool tint(V c,float r,float g,float b){
    return abs(c.x-r)<.001f&&abs(c.y-g)<.001f&&abs(c.z-b)<.001f;
}
// Real roof caps, cornices and recessed lights along the east frontage.
// Match material slots and pigments from boulevard/landmarks.py and west/architecture.py.
inline Part arcadePart(const Tri& t,V p){
    Part a=NONE;
    int m=int(t.kind);V c=t.color;
    if(within(p,62,166,-84,61)&&p.z<31){
        if(m==COPPER&&p.z>12&&(tint(c,.174f,.203f,.286f)||tint(c,.46f,.362f,.234f))&&
            abs(t.p[0].z-t.p[2].z)<.01f&&abs(t.p[1].z-t.p[2].z)<.01f)a=CAP;
        if((m==STEEL&&(tint(c,.124f,.204f,.31f)||tint(c,.18f,.26f,.36f)))||
            (m==26&&tint(c,.174f,.203f,.286f)))a=PITCH;
        if(m==MARBLE&&tint(c,1.08f,.916f,.73f))a=EAVE;
        if(m==CROWN&&tint(c,1.08f,.916f,.73f))a=HALL;
        if(m==GLASS&&(tint(c,.028f,.046f,.112f)||tint(c,.054f,.051f,.076f))&&p.z>10.f)a=DORMER;
        if(m==WALL&&(int(t.s)==182911||int(t.s)==182910)&&t.h<25.f&&t.k>=0.f)a=ARCADE;
    }
    if(m==ROOF&&int(t.s)==182911&&within(p,93,229,-53,46)&&p.z<9&&p.z>5)a=DECK;
    return a;
}
void ingest(const Tri& t){
    int m=int(t.kind),k=int(t.s);
    V p=(t.p[0]+t.p[1]+t.p[2])/3.f;
    int id=int(geo.size());
    geo.push_back(t);parts.push_back({NONE,-1});
    Part near=arcadePart(t,p);
    if(near!=NONE){
        parts[id]={near,-1};
    }else if(m==WALL&&t.h>52.f&&t.k>=0&&(k==182912||court(k))){
        parts[id].type=k==182912?ROYAL:COURT;
    }else if(within(p,-323.f,-210.f,-60.f,192.f)&&p.z>18.f&&p.z<130.f){
        if(m==GLASS||m==GLOW){
            float h=height(t);
            if(m==GLASS&&h>=2.31f&&h<=2.4f){
                V a=t.p[0],b=t.p[1],c=t.p[2];
                if(abs(a.z-b.z)<.001f&&c.z>a.z&&length(b-a)>2.68f){
                    int room=int(bays.size());
                    unsigned key=hash32(64739u*unsigned(room+1));
                    bays.push_back({a,norm(b-a),length(b-a),h,key,t.color});
                    parts[id]={LAKE_GLASS,room};
                }else if(id>0&&parts[id-1].type==LAKE_GLASS&&t.uv[2].u==0.f){
                    parts[id]=parts[id-1];
                }else pieces.push_back({p,id});
            }else if((m==GLASS&&abs(h-.132f)<.002f)||(m==GLOW&&abs(h-.16f)<.002f))
                pieces.push_back({p,id});
        }else if(m==MARBLE&&p.z>19.f){
            parts[id]={PLASTER,-1};
        }
    }else if(m==CORNICE&&p.z>15.f&&p.z<118.f){
        if(within(p,190.f,326.f,-73.f,60.f))parts[id]={REVEAL,1};
        if(within(p,-406.f,-102.f,275.f,571.f))parts[id]={REVEAL,0};
    }
}
void registerCurtains(){
    // Recessed bays have one glass quad, a curtain clipped to one side, a
    // narrow sill and a valance. Match their centres onto the same plane.
    for(auto& f:pieces){
        float best=.04f;
        const auto& q=geo[f.id];
        Part type=int(q.kind)==GLOW?BAY_LIGHT:(height(q)>.5f?BAY_SHADE:BAY_SILL);
        for(int j=0;j<(int)bays.size();++j){
            const Room& r=bays[j];
            V d=f.point-r.sill;
            if(d.z<0.f||d.z>r.height)continue;
            float along=dot(r.axis,d);
            if(along<0.f||along>r.span)continue;
            float plane=abs(r.axis.x*d.y-r.axis.y*d.x);
            if(plane<best){
                best=plane;
                parts[f.id]={type,j};
            }
        }
    }
    for(unsigned j=0;j<parts.size();j++)if(parts[j].type!=NONE)target.push_back(j);
}
void readShell(string name){
    // Read in chunks to avoid keeping an extra copy of the whole district.
    ifstream f(root+"/"+name,ios::binary);
    if(!f)throw runtime_error("Missing survey mesh");
    vector<Tri> page(4096);
    do{
        f.read((char*)page.data(),page.size()*sizeof(Tri));
        if(f.gcount()%sizeof(Tri))throw runtime_error("Short survey mesh");
        for(size_t i=0;i<f.gcount()/sizeof(Tri);i++){
            auto& t=page[i];
            V a=t.p[0],b=t.p[1],c=t.p[2];
            // Retain the lower buildings and their potential occluders on
            // this block only. Nothing below the original roof cutoff is
            // needed across the boulevard for the tall window pass.
            float top=max({a.z,b.z,c.z});
            if(top<14.f&&(top<1.f||max({a.x,b.x,c.x})<36.f||
               min({a.x,b.x,c.x})>244.f||min({a.y,b.y,c.y})>77.f||
               max({a.y,b.y,c.y})< -150.f))continue;
            if(max({a.x,b.x,c.x})< -440.f||
               min({a.x,b.x,c.x})>346.f||min({a.y,b.y,c.y})>590.f||
               max({a.y,b.y,c.y})< -211.f)continue;
            ingest(t);
        }
    }while(f.good());
}
void surveyScene(){
    geo.reserve(700000);parts.reserve(700000);
    readShell("mesh.bin");readShell("detail3d.bin");
    registerCurtains();
    if(bays.size()<1000||bays.size()>1800)throw runtime_error("Unexpected bay count");
    for(auto t:load<Tree>("trees.bin")){
        if((t.p.z+t.size.z>13.f&&within(t.p,-448.f,352.f,-211.f,604.f))||
           (t.p.z+t.size.z>1.f&&within(t.p,27.f,250.f,-157.f,84.f)))trees.push_back(t);
    }
    dev=rtcNewDevice("threads=1,set_affinity=0");
    if(!dev)throw runtime_error("No device");
    city=rtcNewScene(dev);
    rtcSetSceneFlags(city,RTC_SCENE_FLAG_COMPACT);
    rtcReleaseGeometry(build(geo,city));plant();rtcCommitScene(city);
}
struct Change{
    V gain=V(0), emission=V(0);
    inline void add(const Change& c){gain+=c.gain;emission+=c.emission;}
};
inline Change interior(unsigned key,float existing,float u,float v,float dx,float dy,
                       bool shade,bool sill,bool fixture,float res,float amount){
    // All illumination is keyed to a physical room. Curtains at the glass,
    // a shaded bedside lamp behind it and a back wall at different depths.
    auto vary=[&](unsigned k){return rnd(key+563u*k);};
    float occ=vary(1);
    float curtain=vary(2),style=vary(3);
    float opening=clamp(.24f+.67f*curtain,.18f,.93f);
    float draw=.49f+.23f*(vary(4)-.5f);
    float clear=shade?.06f:smooth(.5f*opening+res,.5f*opening-res,abs(u-draw));
    float pleat=.75f+.25f*cosf(32.11f*u+vary(6)*4.f);
    float diffuseCurtain=(1.f-.39f*clear)*pleat;
    float interior=smooth(.05f,.32f,v)*smooth(.98f,.78f,v);
    float side=smooth(.0f,.18f,u)*smooth(1.f,.82f,u);
    float lampU=(vary(7)>.5f?.735f:.263f)+.085f*(vary(8)-.5f);
    float lampH=.43f+.29f*vary(9);
    float x=u+dx*.32f,y=v+dy*.41f;
    float lamp=gauss((x-lampU)*6.2f)*gauss((y-lampH)*6.7f);
    float wall=.41f+.59f*gauss((u+.81f*dx-lampU)*2.37f)*gauss((v+.72f*dy-.56f)*1.81f);
    float pool=.34f+.66f*interior*(.21f+.79f*side);
    float lit=smooth(.697f,.937f,occ);
    float amber=vary(11);
    V lampColor=mix(V(1.f,.602f,.28f),V(1.f,.928f,.766f),amber);
    if(style>.90f)lampColor=mix(V(.53f,.76f,1.f),V(.89f,.96f,1.f),amber);
    float on=max(lit,existing*.37f)*(.72f+.42f*vary(12));
    float energy=on*(.41f*clear+.39f*diffuseCurtain+.18f)*pool*wall;
    energy+=.36f*on*clear*lamp;
    energy+=.12f*lit*diffuseCurtain*(.42f+.58f*interior);
    float drape=(1.f-clear)*(.08f+.92f*pleat);
    float foldSilhouette=smooth(.53f,.87f,vary(16))*drape*(.41f+.46f*interior);
    float slab=sill?.36f:fixture?.7f:1.f;
    float unlit=.33f+.67f*vary(14);
    V cold=V(.007f,.013f,.026f)*unlit*(.31f+.83f*diffuseCurtain);
    cold+=V(.036f,.033f,.031f)*foldSilhouette;
    V gain=V(-.295f+.224f*unlit+.14f*on)+V(-.027f,.008f,.036f)*(.9f-lit);
    gain+=V(.15f,.133f,.111f)*foldSilhouette;
    gain+=V(.31f,.22f,.10f)*on*clear*pool;
    return {gain*amount,(cold+lampColor*(energy*.558f))*slab*amount};
}

inline Change glazing(const Hit& hit,V p,V d,float strength){
    PartInfo a=parts[hit.id];
    const auto& r=bays[a.index];
    V q=p-r.sill;
    float u=dot(q,r.axis)/r.span,v=q.z/r.height;
    V n=V(-r.axis.y,r.axis.x,0.f);
    float c=abs(dot(n,d));
    float weight=strength*smooth(.065f,.47f,c);
    float res=clamp(hit.depth*.00084f/r.span,.033f,.197f);
    float dx=dot(d,r.axis)/max(c,.4f)/r.span;
    float dy=d.z/max(c,.4f)/r.height;
    float ex=smooth(.05f,.42f,r.light.x);
    Change result=interior(r.key,ex,u,v,dx,dy,a.type==BAY_SHADE,a.type==BAY_SILL,
                           a.type==BAY_LIGHT,res,weight);
    // Indirect cool light from the water falls away below the heads and
    // the bronze edge, leaving the overhanging slab in shadow.
    float upper=gauss((v-.95f)*5.01f);
    float tread=gauss((v-.12f)*6.7f);
    float gap=gauss((u-.51f)*2.7f);
    result.gain+=V(-.21f*upper-.14f*tread)*weight;
    result.emission+=V(.0023f,.008f,.021f)*(weight*gap*(1.f-upper)*(.41f+.59f*tread));
    return result;
}
inline Change masonry(V p,float strength){
    // Recreate attenuation from the three installed uplight bands on the
    // curved wings. The beam widens as it climbs a pilaster.
    float y=p.y-64.4f;
    float u=(abs(y)-8.4f)/9.17f;
    float h=p.z;
    float wing=smooth(6.f,16.f,abs(y));
    float fall1=abs(h-47.72f),fall2=abs(h-95.4f),fall3=abs(h-122.2f);
    float travel=min({fall1,fall2,fall3});
    int column=int(floorf(u+.5f));
    float center=(u-column)*9.17f;
    float variant=tile(column,y<0?1:2,43248);
    float beam=gauss(center/(.89f+.148f*travel))*expn(.048f*travel);
    float hot=beam*(.5f+.84f*variant);
    float wash=gauss((h-31.f)*.038f)+.75f*gauss((h-102.f)*.083f);
    float zone=.19f*noise(.041f*y+.017f*p.x,.041f*h,901);
    float occlusion=.163f*gauss((h-44.f)*.68f)+.132f*gauss((h-91.6f)*.66f);
    float intensity=-.166f+.047f*wash+zone+.224f*hot-.119f*sat(travel*.064f)-occlusion;
    V gain(intensity);
    gain+=V(-.046f,-.046f,.071f)*(.58f+.69f*sat(travel*.052f));
    gain+=V(.036f,.059f,.09f)*hot;
    float m=strength*wing*smooth(18.f,25.f,h)*smooth(131.f,121.f,h);
    return {gain*m,V(.044f,.033f,.02f)*hot*m};
}
inline Change tower(const Hit& hit,const Tri& t,V p,V d,float rooms,float stone,bool east){
    UV uv=t.uv[0]*(1.f-hit.u-hit.v)+t.uv[1]*hit.u+t.uv[2]*hit.v;
    float h=uv.v;
    if(h<15.f||h>t.h-.23f)return {};
    float step=east?3.92f:4.65f;
    float rise=east?3.36f:3.42f;
    float U=uv.u/step,H=(h-.40f)/rise;
    int iu=int(floorf(U)),iz=int(floorf(H)),id=int(t.s);
    float u=fract(U),v=fract(H);
    float edge=min(.185f,2.f*hit.depth*camera[NS/2].f*.106f/WIDTH+.008f);
    float a=east?.211f:.166f,b=east?.178f:.143f;
    float c=abs(dot(hit.n,d));
    float cover=stepfield(u,a,edge)*stepfield(v,b,edge);
    float top=t.h-h;
    float weight=smooth(15.f,22.f,h)*smooth(.02f,3.3f,top);
    float diameter=1.5f+.11f*min(h,top);
    float pitch=east?7.84f:10.2f;
    float sx=fract(uv.u/pitch+.5f)-.5f;
    float beam=gauss(sx*pitch/diameter);
    float variant=tile(int(floorf(uv.u/pitch+.5f)),0,id+6192);
    float distance=min(abs(h-14.f),1.43f*abs(top-4.8f));
    float intensity=expn(distance*.035f)*(.42f+.61f*beam)*(.62f+.59f*variant);
    float level=.09f*noise(uv.u*.074f,h*.025f,id)-.042f;
    float sh=-.203f+.347f*intensity+level+.054f*sat(c);
    float blue=.09f*smooth(35.f,95.f,h);
    V gain=V(sh)+V(-.035f,.023f,.071f+blue);
    V add=V(.042f,.031f,.021f)*intensity;
    Change change{gain*(weight*stone*(1.f-cover)),add*(weight*stone*(1.f-cover))};
    if(cover>.003f&&rooms>.001f){
        // Preserve the dark centre mullion of each surveyed room.
        V axis=V(-hit.n.y,hit.n.x,0.f);
        if(dot(t.p[1]-t.p[0],axis)<0)axis=-axis;
        float dx=dot(d,axis)/max(c,.42f)/step;
        float dy=d.z/max(c,.42f)/rise;
        float w=smooth(.05f,.41f,c)*weight*cover*rooms;
        w*=1.f-.73f*pulse(.01f,.058f+edge*.63f,u-.491f);
        float occ=.44f*tile(iu/2,iz,id+119)+.56f*tile(iu,iz,id+9);
        unsigned key=hash32(15607u*unsigned(id)+77u*unsigned(iu)+15465863u*unsigned(iz));
        auto room=interior(key,smooth(.52f,.77f,occ),(u-a)/(1.f-2.f*a),(v-b)/(1.f-2.f*b),
                           dx,dy,false,false,false,edge,max(.0f,w));
        room.emission*=east?1.05f:1.01f;
        change.add(room);
    }
    return change;
}
inline Change roofs(const Tri& t,Part a,V p,V d,const Hit& hit){
    V n=dot(hit.n,d)>0.f?-hit.n:hit.n;
    float slope=1.f,edge=20.f,cut=0.f;
    V centre=t.p[2];
    float panel=0.f,run=0.f;
    if(a==CAP){
        // Star fan with the outer edge first. Preserve direction over all four facets.
        V h=t.p[0]-centre,k=p-centre;
        float x=abs(h.x),y=abs(h.y);
        if(min(x,y)<2.f||max(x,y)>22.f)return {};
        edge=min(x-abs(k.x),y-abs(k.y));slope=.7f;
        panel=x>y?k.x:k.y;
        run=x>y?k.y:k.x;
    }else{
        // Folded zinc facing down the slope, rising to the mansard.
        float lo=min({t.p[0].z,t.p[1].z,t.p[2].z});
        float hi=max({t.p[0].z,t.p[1].z,t.p[2].z});
        float grad=max(.19f,sqrtf(max(.0f,1.f-sq(n.z))));
        edge=(p.z-lo)/grad;
        cut=gauss((hi-p.z)/grad*4.f);
        panel=(abs(n.x)>abs(n.y)?p.y:p.x);
        run=edge;
    }
    float rib=panel*.881f;
    float band=tri(rib);
    float weather=noise(.27f*p.x,.26f*p.y,4726);
    float patina=noise(.98f*panel,.35f*run,652);
    float colour=tile((int)floorf(rib),int(p.z*.05f),741);
    // Bound the narrow rolled edge by the projected pixel footprint.
    // Ten rays span an aperture. Quench periodic detail below 3 samples.
    float metres=hit.depth*2.f*camera[NS/2].f/WIDTH;
    V axis=abs(n.x)>abs(n.y)?V(0,1,0):V(1,0,0);
    if(a==CAP)axis=abs(t.p[0].x-centre.x)>abs(t.p[0].y-centre.y)?V(1,0,0):V(0,1,0);
    float foreshorten=dot(axis,d)/max(.13f,-dot(n,d));
    float footprint=.881f*metres*sqrtf(1.f+sq(foreshorten));
    float bandpass=smooth(.45f,.17f,footprint);
    float joint=mix(.17f,gauss(band*3.58f),bandpass);
    float seam=mix(.23f,gauss((band-.36f)*5.43f),bandpass);
    float lap=mix(.15f,gauss(tri(run*.406f)*4.63f),smooth(.5f,.16f,.405f*metres/max(.13f,-dot(n,d))));
    float metal=(.655f+.57f*mix(.5f,colour,bandpass)+.28f*(patina-.5f))*(1.f-.34f*seam-.25f*lap);
    float depth=hit.depth;
    float fall=smooth(455.f,214.f,depth);
    float matte=.42f+.68f*weather+.39f*patina;
    float sky=(.46f+.54f*n.z)*(.7f+.37f*sq(1.f+dot(d,n)));

    V L=V(110.f,-8.f,61.f)-p;
    float r2=dot(L,L);L=norm(L);
    float tower=sat(dot(n,L))*(.37f+.72f*gauss((p.x-110.f)*.021f))/(1.f+r2/5200.f);
    V H=norm(L-d);
    float spec=gauss((1.f-sat(dot(n,H)))*6.f);
    V bounce=V(.181f,.092f,.045f)*tower*(.52f+.59f*spec);
    float balloon=smooth(-26.f,-82.f,p.y)*gauss((p.x-99.f)*.021f);
    V skyFill=V(.016f,.03f,.059f)*(sky*(.49f+.64f*matte));
    V cobalt=V(.009f,.015f,.034f)*balloon*metal;
    float lip=expn(max(0.f,edge)*1.42f);
    float streak=(.28f+.68f*matte)*(.35f+.65f*fall)*joint;
    V glint=V(.082f,.061f,.043f)*(streak*(.56f+.56f*spec));
    V rim=V(.134f,.072f,.029f)*(lip+.23f*cut)*metal;
    V rad=(skyFill*metal+cobalt+bounce*matte+rim+glint)*slope;
    return {V(.16f*(metal-1.f)-.071f*seam),rad};
}
inline Change walls(const Tri& t,Part a,V p,V d,const Hit& hit){
    V n=dot(hit.n,d)>0.f?-hit.n:hit.n;
    UV uv=t.uv[0]*(1.f-hit.u-hit.v)+t.uv[1]*hit.u+t.uv[2]*hit.v;
    if(a==EAVE){
        // Dim the vertical returns and lift the edges facing the sky.
        float rake=.52f+.48f*sat(n.z);
        float shadow=1.f-.27f*max(0.f,n.x)+.08f*n.y;
        float tile=noise(p.x*.68f+p.y*.42f,p.z*.9f,834);
        return {V((.66f+.40f*rake+.17f*(tile-.5f))*shadow-1.f),
                V(.036f,.046f,.077f)*rake*sat(n.z)};
    }
    float u,v,U,Vv,window,shadow=0.f,mullion=0.f;
    unsigned seed;
    if(a==HALL){
        U=uv.u/3.75f;Vv=uv.v/6.45f;u=fract(U);v=fract(Vv);
        float curve=tri(Vv)+sq(tri(U))*.46f;
        window=stepfield(u,.189f,.031f)*smooth(.91f,.64f,curve);
        shadow=stepfield(u,.12f,.052f)*gauss((curve-.91f)*8.f);
        mullion=gauss((v-.58f)*39.f)+.83f*gauss((u-.50f)*29.f);
        seed=58267;
    }else if(a==ARCADE){
        bool g=t.k==2.f||t.k==3.f;
        U=uv.u/(g?3.53f:4.06f);Vv=(uv.v-.40f)/3.16f;
        u=fract(U);v=fract(Vv);
        window=stepfield(u,g?.042f:.156f,.035f)*stepfield(v,g?.065f:.121f,.035f);
        shadow=gauss((v-.88f)*11.f);
        mullion=gauss((v-.67f)*31.f)+.3f*gauss((u-.49f)*31.f);
        seed=182911;
    }else{
        if(abs(n.z)>.05f)return {};
        // Use the same rectangular face centre for both triangles.
        V lo=t.p[0],hi=t.p[0];
        for(V corner:t.p){
            lo=V(min(lo.x,corner.x),min(lo.y,corner.y),min(lo.z,corner.z));
            hi=V(max(hi.x,corner.x),max(hi.y,corner.y),max(hi.z,corner.z));
        }
        V center=(lo+hi)*.5f;
        U=center.x*.364f+center.y*.34f;Vv=center.z*.21f;
        u=uv.u;v=uv.v;
        window=stepfield(u,.042f,.028f)*stepfield(v,.081f,.036f);
        shadow=gauss((v-.93f)*11.f);
        mullion=gauss((v-.60f)*21.f)+.67f*gauss((u-.5f)*17.f);
        seed=41842;
    }
    int x=int(floorf(U)),y=int(floorf(Vv));
    float lit=tile(x,y,seed);
    float scale=.52f+.75f*tile(x,y,seed+388);
    float glass=window*(1.f-.69f*sat(mullion));
    float beam=gauss((p.z-9.4f)*.22f);
    float facade=.71f+.49f*tile(x,99,seed+1);
    float gradient=smooth(.9f,.14f,v);
    float shade=(.12f+.14f*lit)*shadow;
    float lamp=gauss((u-.34f-.28f*tile(x,y,seed+4))*5.f)*gauss((v-.58f)*7.3f);
    float dark=1.f-.64f*gauss((v-.84f)*9.f)-.4f*gauss((u-.21f)*16.f);
    float brush=.42f*gauss((u-.36f)*21.f)+.28f*gauss((u-.65f)*17.f)+.39f;
    float light=smooth(.32f,.88f,lit)*(.26f+.42f*gradient+.79f*lamp+.17f*brush)*dark*scale;
    V colours=mix(V(1.f,.444f,.169f),V(1.f,.813f,.48f),tile(x,y,seed+6));
    if(tile(x,y,seed+5)>.92f)colours=V(.38f,.64f,1.f);
    V emission=colours*(.37f*light*glass);
    V reflection=V(.043f,.074f,.109f)*glass*(.29f+.73f*brush)*scale;
    V beamlight=V(.057f,.034f,.019f)*beam*(1.f-window)*facade;
    float gain=window*(-.16f-.28f*mullion)+((1.f-window)*(facade-.98f))*.67f-shade;
    float power=a==DORMER?.83f:a==ARCADE?.75f:1.f;
    return {V(gain)*power,(emission+reflection+beamlight)*power};
}
inline Change arcadeShade(const Hit& hit,V p,V d,float roofsWeight,float roomsWeight){
    const Tri& t=geo[hit.id];
    Part a=parts[hit.id].type;Change q;
    float weight;
    if(a==CAP||a==PITCH){
        q=roofs(t,a,p,d,hit);weight=roofsWeight;
    }else if(a==DECK){
        float r=hypotf(p.x-171.4f,p.y+6.7f);
        float fall=smooth(47.f,27.f,r);
        float apron=smooth(27.f,30.f,r);
        float diffuse=fall*(.59f+.69f*noise(p.x*.29f,p.y*.24f,778));
        q.emission=V(.026f,.061f,.099f)*diffuse+V(.044f,.021f,.011f)*apron*diffuse;
        weight=roofsWeight;
    }else{
        q=walls(t,a,p,d,hit);weight=roomsWeight;
    }
    q.emission*=weight;q.gain*=weight;
    return q;
}
inline Change shade(const Hit& hit,V p,V d,float rooms,float stone){
    const PartInfo& a=parts[hit.id];
    if(a.type==NONE)return {};
    if(a.type>=CAP)return arcadeShade(hit,p,d,stone,rooms);
    if(a.index>=0&&a.type!=REVEAL)return glazing(hit,p,d,rooms);
    if(a.type==ROYAL||a.type==COURT)return tower(hit,geo[hit.id],p,d,rooms,stone,a.type==ROYAL);
    if(a.type==PLASTER)return masonry(p,stone);
    float h=p.z;
    float k=gauss((h-56.f)*.026f);
    float beam=noise(p.x*.122f+p.y*.131f,h*.008f,2151);
    float m=(.32f+.68f*k)*stone;
    return {V(-.138f-.173f*k+.218f*beam,-.101f-.144f*k+.18f*beam,
              -.034f-.069f*k+.164f*beam)*m,V(.018f,.022f,.035f)*m*beam};
}
constexpr int B=8;
vector<char> projected(int tx,int ty){
    vector<char> active(tx*ty,0);
    // Restrict work to tiles under a selected surface. Include both ends
    // of the physical shutter. Exact per-ray occlusion still follows.
    const auto& a=camera.front();
    const auto& b=camera.back();
    for(auto id:target){
        auto& t=geo[id];
        float x0=1e6f,x1=-1e6f,y0=1e6f,y1=-1e6f;
        bool behind=false;
        for(V p:t.p){
            for(auto cam: {&a,&b}){
                V q=p-cam->p;
                float z=dot(cam->view,q);
                if(z<.1f){behind=true;continue;}
                float scale=WIDTH*.5f/(cam->f*z);
                float x=WIDTH*.5f+scale*dot(cam->right,q);
                float y=HEIGHT*.5f-scale*dot(cam->up,q);
                x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y);
            }
        }
        if(behind)continue;
        int first=max(0,int((x0-2.f)/B)),last=min(tx-1,int((x1+2.f)/B));
        int start=max(0,int((y0-2.f)/B)),stop=min(ty-1,int((y1+2.f)/B));
        if(first>last||start>stop)continue;
        for(int y=start;y<=stop;y++)memset(active.data()+y*tx+first,1,last-first+1);
    }
    return active;
}
static_assert(sizeof(Camera)==13*sizeof(float));
}
extern "C" int survey(const char* path){
    try{
        root=path;surveyScene();
        return int(bays.size());
    }catch(exception& e){fprintf(stderr,"Wall survey: %s\n",e.what());return -1;}
}
extern "C" int relight(unsigned char* screen,int w,int h,const Camera* cams,int count,float rooms,float stone){
    try{
        camera.assign(cams,cams+count);
        WIDTH=w;HEIGHT=h;NS=count;
        int tx=(w+B-1)/B,ty=(h+B-1)/B;
        auto mask=projected(tx,ty);
        // Equal shutter strata and a centred pixel aperture. When the
        // shutter sweeps laterally across several pixels the stratified
        // time samples already integrate horizontal coverage. Keep the
        // vertical samples distributed across the pixel at every speed.
        const float wgt=1.f/count;
        const float speed=length(camera.front().view-camera.back().view)*w/(2.f*camera[count/2].f);
        const float coverage=smooth(4.35f,1.3f,speed);
        constexpr int order[10]={3,8,1,6,9,0,5,2,7,4};
        float X[10],Y[10];
        if(count!=10)return -2;
        for(int j=0;j<10;j++){
            X[j]=.5f+coverage*((order[j]+.5f)*.1f-.5f);
            Y[j]=((j*3)%10+.5f)*.1f;
        }
        for(int y=0;y<h;y++)for(int ix=0;ix<tx;++ix){
            if(!mask[y/B*tx+ix])continue;
            for(int x=ix*B;x<min((ix+1)*B,w);++x){
                Change total;
                for(int n=0;n<count;n++){
                    const auto& c=camera[n];
                    V d=ray(c,x+X[n],y+Y[n]);
                    Hit hit;
                    if(!intersect(city,c.p,d,1150.f,hit)||hit.kind!=0||parts[hit.id].type==NONE)continue;
                    V p=c.p+d*hit.depth;
                    total.add(shade(hit,p,d,rooms,stone));
                }
                int addr=(y*w+x)*3;
                for(int j=0;j<3;j++){
                    float base=screen[addr+2-j];
                    float q=base+wgt*(base*total.gain[j]+(255.f-base)*total.emission[j]);
                    screen[addr+2-j]=(unsigned char)clamp(q+.5f,0.f,255.f);
                }
            }
        }
        return 0;
    }catch(exception&){return -1;}
}
