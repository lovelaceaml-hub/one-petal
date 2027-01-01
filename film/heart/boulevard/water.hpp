// Launch coordinates come from the visible mechanical arrays in the
// existing 60 cm survey. Positions are local metres, relative to the road.
// The droplets keep their birth speed and direction for the whole flight.
constexpr float poolZ=-3.87f;
struct Nozzle{
    V p,axis;
    float height,phase,beat,bore;
    int mode;
};
vector<Nozzle> bank(){
    vector<Nozzle> q;
    // The long curved line passes between the small satellite rings and
    // the centrepiece. It carries the low crossing streams, then a wave.
    for(int j=0;j<142;j++){
        float u=j/141.f,y=-93.f+245.f*u;
        float t=y-40.f;
        float x=-64.23f+t*(.07718f+t*(.00247f+t*.00000754f));
        float dx=.07718f+t*(.00494f+t*.00002262f);
        V T=norm({dx,1.f,0.f});
        float end=smooth(0.f,.12f,u)*smooth(1.f,.88f,u);
        q.push_back({{x,y,poolZ},T,3.35f+end*4.1f,j*.126f,j%2?-1.f:1.f,.824f,0});
        if(j%3==0){
            float w=cosf(2.f*PI*(u-.15f));
            q.push_back({{x-.86f,y,poolZ},T,11.f+10.6f*end+5.21f*w,
                         u*4.f,77.44f+u*1.39f,.62f,4});
        }
    }
    // A pair of concentric rings at the centre of the lake. The outer
    // crown throws outwards, then turns in. The inner row rises vertically.
    V heart{-82.8f,46.8f,poolZ};
    for(int k=0;k<4;k++){
        int count=k==0?76:k==1?44:24;
        V center=k<2?heart:k==2?V(-51.3f,-5.4f,poolZ):V(-60.4f,97.5f,poolZ);
        float radius=k==0?28.6f:k==1?18.6f:9.23f;
        for(int j=0;j<count;j++){
            float a=2.f*PI*j/count;
            V radial{cosf(a),sinf(a),0.f};
            float pulse=.5f+.5f*cosf(a*6.f);
            if(k==0){
                q.push_back({center+radial*radius,radial,12.7f,a,0.f,1.07f,2});
            }else if(k==1){
                q.push_back({center+radial*radius,radial,35.6f+6.4f*pulse,a,
                             77.76f+.286f*sinf(a*2.f),1.16f,1});
                if(j%4==0)q.push_back({center+radial*12.2f,radial,52.f+3.f*pulse,a,
                                       78.67f+.181f*cosf(a*2.f),1.21f,1});
            }else{
                q.push_back({center+radial*radius,radial,7.1f+.46f*pulse,a,k*1.41f,.869f,3});
                if(j%2==0)q.push_back({center+radial*7.5f,radial,25.64f+2.1f*pulse,a,
                                      k==2?76.52f:77.21f,.72f,4});
            }
        }
    }
    return q;
}

struct Foam{float stream,haze,refl;};

void water(){
#ifdef STRIP_WEST
    if(time_s<69.f||time_s>83.35f)return;
    const float fade=smooth(83.34f,82.24f,time_s);
#else
    if(time_s<72.50f||time_s>83.35f)return;
    const float fade=smooth(72.50f,74.05f,time_s)*smooth(83.34f,82.24f,time_s);
#endif
    auto jets=bank();
    vector<Foam> wet(WIDTH*HEIGHT);
    float resolution=WIDTH/1920.f;
    int nd=0;
    for(const auto&e:jets){
        uint32_t id=++nd;
        bool tall=e.mode==1||e.mode==4;
        const float tint=.84f+.23f*tile(id,45,44);
        float capacity=e.height*(.972f+.058f*tile(id,1,31));
        float spacing=(tall?.00455f:.0056f)/max(.55f,resolution);
#ifdef STRIP_WEST
        spacing*=tall?.335f:.491f;
#endif
        float life=2.13f*sqrtf(2*capacity/9.81f)+.23f;
        int end=int(floorf(time_s/spacing))+2;
        // Small underwater lights stay fixed to each nozzle. Wider filaments
        // mark the concentric arrays between the points of the plumes.
        if(!tall){
            float glow=(.35f+.15f*sq(sinf(.65f*time_s+e.phase)))*fade;
            V T={-e.axis.y,e.axis.x,0};
            float r=e.mode==2?2.32f:1.32f;
            for(int k=0;k<4;k++){
                V dir=e.mode==0?e.axis:T;
                V a=e.p+dir*((k-1.5f)*r*.25f);
                if(e.mode!=0)a+=e.axis*-.86f;
                a.z+=.17f;
                point(a,a,{1.f,.74f,.37f},glow*.69f,.96f);
            }
        }
        for(int j=end;j>end-life/spacing;--j){
            uint32_t seed=hash32(325188221u*id+uint32_t(j)*71777u);
            float lag=.34f+.31f*rnd(seed);
            float born=(j+lag)*spacing;
            float slide=rnd(seed+1);
            const auto &cam=camera[min(NS-1,int(slide*NS))];
            float age=time_s-born+(slide-.5f)*.0178f;
            if(age<=0.f)continue;
            float t=born-76.f;
            float lift,tilt,spin,flow=1.f;
            if(e.mode==0){
                float pulse=.5f+.5f*sinf(t*1.5f-e.phase);
                lift=.34f+.40f*pulse;
#ifdef STRIP_WEST
                // The long row fans out on both sides of the pipe.
                // Tilt is along the normal here, not along the rack.
                tilt=.052f*sinf(.79f*t-e.phase);
                spin=e.beat*(.92f-.27f*pulse);
                lift=.55f+.36f*pulse;
#else
                tilt=e.beat*(.811f-.37f*pulse);
                spin=.046f+.16f*sinf(.79f*t-e.phase);
#endif
            }else if(tall){
                float window=born-e.beat;
                float span=e.mode==1?2.41f:1.74f;
                if(window<-.36f||window>span)continue;
                flow=smooth(-.36f,.16f,window)*smooth(span,span-.6f,window);
                lift=.84f+.155f*smooth(-.31f,.27f,window)-.17f*sq(window/span);
                tilt=.036f*sinf(1.6f*t+e.phase);
                spin=.04f*cosf(.78f*t+.6f*e.phase);
            }else if(e.mode==2){
                float wave=sinf(e.phase*3.f-1.36f*t);
                lift=.75f+.105f*wave+.085f*cosf(.84f*t);
                tilt=.51f*cosf(.87f*t-.81f)+.042f*wave;
                spin=.169f*sinf(.76f*t+.124f*wave);
            }else{
                float pulse=.5f+.5f*sinf(t*1.41f+e.phase*2.f+e.beat);
                lift=.47f+.36f*pulse;
                tilt=.474f*cosf(1.05f*t+e.beat);
                spin=.135f*sinf(1.34f*t);
            }
            float launch=sqrtf(19.62f*capacity*lift);
            // Fine perturbations remain coherent on the liquid thread.
            // The spray starts to separate close to the crest and breaks
            // up under drag on the return, especially over the tall bank.
            float main=age*4.905f/launch;
            float breakup=smooth(.17f,.61f,main);
            float mist=rnd(seed+12);
            bool spray=mist>.817f;
            float jitter=.0012f+.0116f*breakup+(spray?.029f:.0f);
            float v=launch*(1.0f+jitter*(rnd(seed+118)-.5f));
            float t01=age*4.905f/v;
            if(t01>=1.f)continue;
            float z=age*(v-4.905f*age);
            V tangent{-e.axis.y,e.axis.x,0.f};
            V P=e.p+(e.axis*tilt+tangent*spin)*(age*launch*.92f);
            P.z+=z;
            float scatter=.018f+.033f*age+breakup*(.21f+.113f*sq(age));
#ifdef STRIP_WEST
            scatter*=tall?(1.f+.338f*breakup):.942f;
#endif
            if(spray)scatter*=4.13f;
            P+=V(rnd(seed+2)+rnd(seed+3)-1,rnd(seed+4)+rnd(seed+5)-1,
                 rnd(seed+6)+rnd(seed+7)-1)*scatter;
            P.y+=.108f*sq(age);
            P.x-=.062f*sq(age);
            float x,y,d;
            if(!project(cam,P,x,y,d))continue;
            int ix=int(x),iy=int(y);
            if(ix<0||ix>=WIDTH||iy<0||iy>=HEIGHT)continue;
            if(d>depths[iy*WIDTH+ix]+1.1f)continue;
            float scale=.5f*WIDTH/(cam.f*d);
            float opacity=1.f-.68f*t01;
            opacity*=mix(.70f,1.34f,rnd(seed+10));
            float source=expn(z*.33f);
            float fog=tall?mix(1.f,.19f,smooth(.08f,.49f,t01)):mix(1.f,.68f,breakup);
            float energy=flow*opacity*tint*(.75f+.96f*source)*fade*fog;
            float base=scale*scale*e.bore*spacing*v*energy;
            float radius=.047f+.038f*age+.12f*breakup;
            if(tall)radius+=.038f+.023f*age;
#ifdef STRIP_WEST
            if(tall){
                radius+=.053f+.054f*breakup;
                base*=.713f;
            }
            else base*=.858f;
#endif
            auto splat=[&](float cx,float cy,float width,float amp,int mode){
                float sigma=min(mode==0?3.35f:9.5f,max(.55f,width));
                float r2=1.f/(sigma*sigma);
                int r=int(ceilf(2.22f*sigma));
                amp*=r2;
                int xmin=max(0,int(cx)-r),xmax=min(WIDTH-1,int(cx)+r);
                float tx[46];
                for(int a=xmin;a<=xmax;a++)tx[a-xmin]=expn(.5f*r2*sq(a+.5f-cx));
                for(int b=max(0,int(cy)-r);b<=min(HEIGHT-1,int(cy)+r);b++){
                    float w=amp*expn(.5f*r2*sq(b+.5f-cy));
                    Foam* row=&wet[b*WIDTH];
                    for(int a=xmin;a<=xmax;a++){
                        float value=w*tx[a-xmin];
                        if(mode==0)row[a].stream+=value;
                        if(mode==1)row[a].haze+=value;
                        if(mode==2)row[a].refl+=value;
                    }
                }
            };
            splat(x,y,scale*radius,base*(spray?.008f:(tall?.053f:.046f)),0);
            if(j%4==0){
                float cloud=.47f+z*.024f+.22f*age;
                splat(x,y,scale*cloud,base*((tall?.067f:.054f)+.247f*source),1);
                V mirror=P;
                mirror.z=2.f*poolZ-P.z;
                float r=sqrtf(z+.45f);
                mirror.z+=(rnd(seed+13)-.5f)*r*2.24f;
                mirror.y+=(rnd(seed+14)-.5f)*r*.58f;
                if(project(cam,mirror,x,y,d)){
                    splat(x,y,scale*(.21f+age*.22f),base*.114f,2);
                }
            }
        }
    }
    tiles([&](int a,int b){
        const Camera&cm=camera[NS/2];
        for(int y=a;y<b;++y)for(int x=0;x<WIDTH;++x){
            int i=y*WIDTH+x;
            auto&w=wet[i];
            if(w.haze+w.stream+w.refl<1e-5f)continue;
            V&c=film[i];
            if(w.refl>0.f){
                V p=cm.p+ray(cm,x+.5f,y+.5f)*depths[i];
                if(abs(p.z-poolZ)<.43f){
                    float glints=.09f+.71f*noise(p.x*4.66f+time_s*1.5f,p.y*.90f);
#ifdef STRIP_WEST
                    c+=V(.528f,.375f,.148f)*(glints*(1.f-expn(w.refl)));
#else
                    c+=V(1.35f,.661f,.128f)*(glints*(1.f-expn(w.refl)));
#endif
                }
            }
            float foam=1.f-expn(w.stream);
            float air=1.f-expn(.44f*w.haze);
#ifdef STRIP_WEST
            c=mix(c,V(.292f,.284f,.225f),air*.52f);
            c=mix(c,V(1.81f,1.7f,1.23f),foam);
            c+=V(1.06f,.955f,.579f)*(air*.316f+.76f*foam*air);
#else
            c=mix(c,V(.52f,.426f,.327f),air*.51f);
            c=mix(c,V(1.98f,1.45f,.74f),foam);
            c+=V(1.31f,.816f,.29f)*(air*.66f+foam*air);
#endif
        }
    },HEIGHT);
}
