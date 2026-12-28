// Additional practicals in the survey origin. Linear radiance throughout.
enum Surface { MASONRY=30, PRACTICAL, MIRROR, CLOTH, BORDER, FILAMENT };

inline void addDetails() {
    const auto extensions = load<Tri>("detail3d.bin");
    const auto bulbs = load<Lamp>("practicals.bin");
    if (extensions.empty()) throw runtime_error("Missing 3D set extension");
    geo.insert(geo.end(), extensions.begin(), extensions.end());
    lamps.insert(lamps.end(), bulbs.begin(), bulbs.end());
}

// Gather light from moving sources on a half-metre road grid once per exposure.
// Actual vehicle positions drive the pools. No screen-space trails or cards.
static constexpr int RX=176, RY=2600;
vector<V> roadLight;
void trafficPools(Car* cars, int count) {
    roadLight.assign(RX*RY, V(0));
    for(int i=0;i<count;i++){
        const auto& a=cars[i];
        V p=a.p-offset;
        float dir=a.direction>0?1.f:-1.f;
        float k=.79f+.38f*a.seed;
        float brake=.5f+.5f*cosf(.81f*time_s+float(int(a.seed*130.f)));
        V lamp=a.seed>.44f?V(.78f,.89f,1.f):V(1.f,.79f,.55f);
        int xx=int(2.f*p.x+16), yy=int(2.f*p.y+1100);
        for(int j=max(0,yy-27);j<=min(RY-1,yy+27);j++){
            float along=(j-yy)*.5f*dir;
            float pool=gauss((along-6.12f)*.24f)*smooth(1.67f,3.08f,along);
            float stop=gauss((along+3.08f)*.51f)*smooth(-1.2f,-2.84f,along);
            float spread=.95f+.084f*abs(along);
            for(int b=max(0,xx-8);b<=min(RX-1,xx+8);b++){
                float lateral=abs(b-xx)*.5f;
                float shine=gauss((lateral-.52f)/spread);
                V flux=lamp*(pool*.118f*k)+V(.101f,.00264f,.0004f)*(stop*(.36f+brake));
                roadLight[j*RX+b]+=flux*shine;
            }
        }
    }
}
inline V roadPool(V p){
    float x=2.f*p.x+16.f,y=2.f*p.y+1100.f;
    if(x<0||y<0||x>=RX-1||y>=RY-1)return V(0);
    int i=int(y)*RX+int(x);
    return mix(mix(roadLight[i],roadLight[i+1],fract(x)),
               mix(roadLight[i+RX],roadLight[i+RX+1],fract(x)),fract(y));
}

inline V surfaceLight(V prior,V p,V normal,V ray,const Tri& t, int pass) {
    const int m=int(t.kind);
    float x=p.x,y=p.y,z=p.z;
    V c=prior;
    if(m>=MASONRY){
        float up=sat(.35f-.29f*normal.x-.28f*normal.y+.20f*normal.z);
        float grain=noise(x*.41f+y*.19f,z*1.78f,132);
        if(m==MASONRY){
            c=t.color*V(.77f,.62f,.54f)*(.39f+.73f*up)*(.55f+.72f*grain);
            c+=V(.011f,.013f,.025f)*(1.f-up);
        }else if(m==CLOTH){
            c=t.color*(.315f+.37f*up+.19f*grain);
        }else if(m==PRACTICAL||m==FILAMENT){
            c=t.color*(.82f+.18f*up);
        }else if(m==BORDER){
            float tide=.5f+.5f*sinf(.13f*y+.047f*x-z*.109f+.64f*time_s);
            c=t.color*(.41f+.5f*tide);
        }else{
            float b=tile(int(x*.31f+y*.37f),int(z*.375f),54);
            float close=y<250.f?1.f:0.f;
            float angle=sat(1.f+dot(normal,ray));
            c=V(.011f,.019f,.044f)*(.78f+.62f*b);
            c+=V(1.f,.53f,.23f)*smooth(.71f,.99f,b)*(.28f+.45f*close);
            c+=V(.35f,.024f,.117f)*(1.f-close)*(.14f+.34f*tri(x*.029f));
            if (!pass){
                V r=ray-2.f*normal*dot(ray,normal);
                r.z+=.017f*(b-.5f);
                float distance;
                V reflected=trace(p+normal*.058f,norm(r),distance,.002f,2);
                c+=minv(reflected,2.25f)*(.19f+.44f*sq(angle));
            }
        }
        return c;
    }
    if (m==ROAD) {
        float edge=smooth(32.f,23.f,abs(x-34.f-.008f*y));
        float s=gauss((y-172.f)*.021f);
        c*=V(.68f,.705f,.66f);
        c+=roadPool(p)*(.49f+.61f*noise(x*1.53f,y*.08f,124));
        c+=V(.089f,.006f,.057f)*(edge*s*gauss((x-57.f)*.11f));
        float lane=gauss((abs(x-34.f-.007f*y)-19.f)*.17f);
        c+=V(.034f,.025f,.011f)*lane*(.18f+.81f*tri(y*.031f));
        if(y>-121.f&&y<-83.f&&x>43.f){
            float stripe=smooth(.63f,.72f,tri(x*.41f));
            c+=V(.096f,.089f,.079f)*stripe*gauss((y+115.f)*.47f);
        }
        c+=V(.023f,.034f,.074f)*(edge*gauss((y-252.f)*.019f));
    } else if(m==GROUND&&x<10.f&&x>-175.f&&y>221.f&&y<442.f){
        float court=gauss((y-310.f)*.038f)*gauss((x+31.f)*.022f);
        float ellipse=gauss((sqrtf(sq((x+54.f)/38.f)+sq((y-304.f)/21.f))-1.f)*5.6f);
        c+=V(.074f,.068f,.051f)*ellipse*(.51f+.49f*noise(x*.4f,y*.22f,258));
        float beam=.16f+.77f*sq(noise(x*.101f,y*.127f,341));
        c+=V(.173f,.096f,.031f)*beam*court;
        c+=V(.043f,.028f,.069f)*gauss((y-244.f)*.041f)*noise(x*.08f,y*.13f,440);
    } else if(m==GROUND&&x>42.f&&x<136.f&&y>-138.f&&y<615.f){
        float pools=.12f+.72f*sq(noise(x*.39f+y*.041f,y*.047f,561));
        float canopy=gauss((x-68.f)*.078f);
        c+=V(.194f,.103f,.037f)*(canopy*pools);
        c+=V(.103f,.022f,.128f)*(canopy*pools*gauss((y-172.f)*.011f));
    } else if(m==GLOW){
        if(abs(x-110.f)<42.f&&abs(y+8.f)<42.f&&z>8.f){
            // Gold at the foot first, then up the ironwork, preserving voids.
            float climb=(time_s-70.5f)*26.5f;
            float lit=(.64f*smooth(71.13f,76.7f,time_s)+.36f*smooth(-51.f,41.f,climb-z));
            float wave=gauss((climb-z)*.043f);
            float side=.33f+.57f*sat(-normal.x-normal.y)+.17f*sat(normal.z);
            float beam=sq(tri((z+.82f)*.093f));
            float gap=1.f-.94f*gauss((z-30.f)*.354f)-.79f*gauss((z-56.f)*.63f);
            V bronze=V(.144f,.045f,.011f)*(.32f+.32f*beam);
            V steel=minv(t.color,1.74f)*V(1.23f,.87f,.55f);
            float self=gauss((x-110.f)*.126f)*gauss((y+8.f)*.126f);
            float steelwork=clamp(lum(t.color)*1.42f,.08f,1.f);
            V light=(bronze*steelwork+steel)*side*gap*(.73f+.36f*beam);
            light+=V(.16f,.061f,.021f)*steelwork*self*gap;
            float twinkle=tile(int((x+y)*1.15f),int(z*.6f),198);
            float flash=gauss((fract(time_s*.41f+twinkle)*2.f-1.f)*5.f);
            c=mix(c*1.47f,light,.87f*lit);
            c+=V(1.52f,.92f,.47f)*(.041f*wave+flash*smooth(.931f,.99f,twinkle));
            if(z>157.95f)c=V(.88f,.005f,.003f);
        }else if(x>355.f&&x<600.f&&y>440.f&&y<691.f&&z>42.f){
            float angle=atan2f(z-82.f,y-568.f);
            float cue=.5f+.5f*cosf(angle*2.f-.51f*time_s);
            c=mix(V(.264f,.72f,1.47f),V(1.69f,1.38f,1.33f),cue)*.93f;
        }
    }else if(m==ENAMEL){
        c=c*V(.58f,1.24f,1.49f)+V(.001f,.008f,.041f);
    }else if(m==MARBLE||m==CORNICE||m==STONE){
        if(x>142.f&&x<171.f&&y>-122.f&&y<-85.f){
            float lintel=gauss((z-18.1f)*.31f);
            c*=V(.69f,.8f,.94f)*(.74f+.25f*abs(normal.x)+.18f*lintel);
            c+=V(.021f,.014f,.018f)*tri(z*1.27f);
        }else if(x>120.f&&x<356.f&&y>-90.f&&y<72.f&&z>10.f){
            float gradient=.56f+.51f*gauss((z-43.f)*.031f)+.28f*gauss((z-98.f)*.216f);
            c*=V(.95f,1.16f,1.39f)*gradient;
        }else if(x< -170.f&&y<196.f&&z>18.f){
            float upper=gauss((z-109.f)*.072f);
            c*=V(.82f,.97f,1.04f)*(.75f+.67f*upper);
        }else if(x>-6.f&&x<15.f&&y>-121.f&&y<190.f){
            c=c*1.21f+V(.144f,.085f,.026f)*(.57f+.43f*tri(y*.072f));
        }
    }else if(m==GLASS&&x<-190.f&&y<218.f&&z>17.f){
        c*=V(.83f,.87f,.92f);
        if (!pass && abs(normal.z)<.15f){
            float w=tile(int(y*.3f),int(z*.32f),417);
            V r=ray-2.f*normal*dot(ray,normal);
            r.z+=.024f*(w-.5f);
            float distance;
            V reflected=trace(p+normal*.049f,norm(r),distance,.0025f,2);
            c+=minv(reflected,.99f)*(.09f+.23f*sq(sat(1.f+dot(ray,normal))));
        }
    }else if(m==ROOF&&y<360.f&&z<56.f){
        float d=gauss((x-74.f)*.036f)*gauss((y+41.f)*.016f);
        c+=V(.077f,.038f,.029f)*noise(x*.23f,y*.27f,120)*d;
    }
    return mix(c,prior,morning());
}

inline V litWall(UV uv,V n,V d,V p,const Tri& t,float delta,int pass) {
    V col=frontage(uv,n,d,p,t,delta);
    int k=int(t.s);
    if(t.h<13.f)return col;
    float x=p.x,y=p.y;
    float U=uv.u/3.92f,H=(uv.v-.4f)/3.36f;
    float h=uv.v;
    if(k==182912){
        // Stone piers meet floodlights at the podium. Light falls away
        // up the pilasters before the narrow wash under the cornice.
        float corner=gauss((x-217.f)*.063f)*gauss((y+57.f)*.055f);
        float local=noise((x-y)*.048f,h*.021f,413);
        col*=.69f+.49f*local;
        float group=.5f+.5f*tri(U/6.f);
        float wash=gauss((h-29.f)*.026f)*(.42f+1.21f*group);
        float shadow=.61f+.31f*gauss((h-97.f)*.052f)+.56f*wash-.31f*corner;
        col*=V(.75f,1.24f,1.36f)*shadow;
        float curtain=tile(int(U),int(H),217);
        float glass=stepfield(fract(U),.218f,.035f)*stepfield(fract(H),.189f,.034f);
        col+=V(.009f,.017f,.032f)*glass*(.81f+.66f*curtain);
        col+=V(.57f,.25f,.071f)*glass*smooth(.924f,1.f,curtain);
    }else if(k==182872||k==182874||k==182875||k==182891){
        float box=k==182872?1.f:0.f;
        float strip=gauss((h-13.f)*.084f);
        float tint=.64f+.27f*tri(U*.23f);
        col+=mix(V(.135f,.018f,.067f),V(.152f,.076f,.109f),box)*(strip+.32f)*tint;
        if(box>0.f){
            float pier=sq(tri(uv.u*.094f));
            col*=.63f+.49f*pier;
            col+=V(.22f,.117f,.039f)*gauss((h-22.f)*.092f)*pier;
        }
        col+=V(.012f,.025f,.061f)*(1.f-box)*(.69f+.29f*tri(H));
        col*=V(.82f,1.09f,1.19f)*(.73f+.33f*tri(U*.067f));
        if(!box)col+=V(.18f,.016f,.056f)*sq(tri(H*1.09f));
    }else if(k==182834||k==182836||k==182837||k==182831){
        col*=V(1.07f,1.25f,1.49f);
        col+=V(.038f,.034f,.041f)*(.58f+.29f*tri(U*.46f));
        col+=V(.251f,.148f,.059f)*(gauss((h-15.f)*.139f)+.56f*gauss((t.h-h-8.f)*.172f));
    }else if(k==182908||k==184189){
        float slot=stepfield(fract(uv.u/2.79f),.088f,.048f);
        float slab=gauss((tri((h-.4f)/3.16f)-1.f)*6.f);
        col*=V(.85f,.95f,1.32f);
        col+=V(.015f,.015f,.031f)*slot;
        col+=V(.021f,.018f,.016f)*slab;
        if(!pass&&slot>.05f){
            float curtain=tile(int(U),int(H),900);
            float distance;
            V r=d-2.f*n*dot(d,n);
            r.z+=(curtain-.5f)*.032f;
            col+=minv(trace(p+n*.08f,norm(r),distance,.003f,2),1.f)*(.26f*slot);
        }
    }else if(t.h>42.f && y>350.f){
        float group=tile(int(U),int(H),k);
        V light=mix(V(.069f,.047f,.028f),V(.012f,.036f,.128f),tile(k,9,858));
        col+=light*(.09f+.48f*group);
        col+=V(.364f,.222f,.114f)*smooth(.905f,.99f,group);
    }
    return col;
}

inline V ripples(V prior,V reflected,V p,float f){
    float x=p.x,y=p.y;
    float noise0=noise(.129f*x+.33f*time_s,.642f*y,54);
    float wind=noise(.83f*x-.23f*time_s,2.41f*y,543);
    float ripple=.28f+.44f*noise0+.28f*wind;
    float glimmer=gauss((x-1.1f-.029f*y)*.154f);
    float edge=gauss((x-1.1f-.029f*y)*.063f);
    float dist=hypotf(x+82.8f,y-46.8f);
    float curve=y-40.f;
    float spine= -64.23f+curve*(.07718f+curve*(.00247f+curve*.00000754f));
    float distance=abs(x-spine);
    float rack=smooth(-97.f,-92.f,y)*smooth(157.f,151.f,y);
    float pump=rack*gauss(distance*.258f)+gauss((dist-28.6f)*.57f);
    float phi=atan2f(y-46.8f,x+82.8f);
    float lights=.069f+.61f*sq(tri(phi*7.f))+.13f*sin(3.f*phi+.34f*time_s);
    float rake=smooth(-.39f,.79f,cosf(3.f*phi-1.11f*(time_s-76.f))+.48f*cosf(5.f*phi+.67f*(time_s-76.f)));
    float light=gauss((dist-28.6f)*1.56f)*(.038f+.56f*rake)+gauss((dist-18.6f)*1.38f)*max(.07f,lights)*.18f;
    float shadow=sq(smooth(.22f,.95f,noise(1.33f*x,5.81f*y-.36f*time_s,983)));
    float wake=.42f+.56f*sinf(6.42f*dist+wind*1.5f-2.18f*time_s);
    float scud=(ripple+.12f*wake+.14f*wind);
    float wave=gauss((dist-29.f)*.072f)+rack*gauss(distance*.096f);
    V fine=minv(reflected,2.04f)*(.061f+f*.21f)*(.51f*ripple+.59f*shadow);
    V c=prior*V(.84f,.68f,1.05f)+V(.001f,.002f,.009f)*ripple;
    c+=V(.052f,.063f,.081f)*(wave*scud*scud*(.19f+.91f*shadow));
    float off=gauss((dist-19.f)*.10f);
    c+=V(.034f,.047f,.037f)*off*noise0;
    c+=V(.121f,.096f,.061f)*(pump*(.17f+.84f*scud*scud)*(.38f+.62f*rake));
    c+=V(1.46f,.883f,.248f)*light*(.22f+.58f*scud);
    c+=V(.081f,.024f,.009f)*edge*sq(shadow);
    c+=V(.013f,.009f,.041f)*gauss((x+24.f)*.068f)*shadow;
    c+=V(.141f,.084f,.023f)*glimmer*sq(ripple)+fine;
    return mix(c,prior,morning());
}

// Single-scattering approximation in shallow layers of nocturnal haze. The
// field is fixed in world azimuth with only slow advection, independent of
// camera roll and lens. Use the original dawn exposure at the aerial join.
inline V valleyAir(V prior,V direction,float dist,bool sky){
    float day=morning();
    if(day>=1.f||dist<1400.f)return prior;
    float h=max(0.f,direction.z);
    float a=atan2f(direction.x,direction.y);
    if(!sky){
        float depth=smooth(1450.f,13200.f,dist);
        float peak=gauss((h-.018f)*27.f);
        return prior+(1.f-day)*depth*(V(.003f,.006f,.009f)
                   + V(.015f,.009f,.004f)*peak*(.40f+.60f*noise(13.f*a,12.f*h,843)));
    }
    float drift=(time_s-71.f)*.004f;
    float broad=noise(a*3.04f+drift,12.f*h+2.f,815);
    float filaments=noise(16.f*a+drift*4.f,48.f*h+1.7f*broad,531);
    float middle=noise(31.f*a,132.f*h+4.f*filaments+5.f*broad,6352);
    float fog=smooth(.16f,.84f,.56f*broad+.34f*filaments+.10f*middle);
    float blue=expn(6.f*h);
    float horizon=gauss((h-.009f)*17.f);
    float lit=gauss((a-.876f)*3.6f)+.28f*gauss((a-.16f)*5.1f);
    V glow=V(.028f,.014f,.008f)*lit*horizon*(.54f+.58f*fog);
    glow+=V(.002f,.010f,.026f)*blue*(.72f+.37f*fog);
    glow+=V(.004f,.006f,.013f)*fog*gauss((h-.123f)*9.6f);
    return prior+glow*(1.f-day);
}

inline float flowAt(int mode,float phase,float t,uint32_t id){
    // Low throws travel in groups. The outer ring breathes while the two
    // inner ranks build. A jet keeps its launch pressure as it falls.
    if(mode==2){
        float cue=cosf(3.f*phase-1.11f*t)+.48f*cosf(5.f*phase+.67f*t);
        return .018f+1.036f*smooth(-.67f,.48f,cue);
    }
    if(mode==3)return .28f+.78f*smooth(-.9f,.39f,sinf(phase*2.f+t*.89f));
    if(mode==0)return .48f+.57f*smooth(-.9f,.21f,sinf(t*1.61f-.46f*phase));
    return .76f+.35f*tile(id,707,16);
}
