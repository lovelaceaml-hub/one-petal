// Liquid arcs on the lake. The launch time is fixed in world time. Every
// droplet retains its launch angle, velocity and gravity through the shot.
// Emission, spray and specular reflections are separate terms in HDR.
constexpr float poolZ=-3.91f;
struct Nozzle{
    V p,axis;
    float height,phase,beat,bore;
    int mode;
};
vector<Nozzle> bank(){
    vector<Nozzle> q;
    // Back line follows the long curve of the basin. Leave space near
    // the sloping south bank for water to return.
    for(int j=0;j<97;j++){
        float u=j/96.f,y=-82.f+230.f*u;
        float x=-113.5f+46.f*sq(2*u-1.f);
        float angle=.47f*sinf(j*.17f);
        q.push_back({{x,y,poolZ},{cosf(angle),sinf(angle),0},
            17.f+j%2*1.3f,.132f*j,-.11f*j,.92f,0});
        if(j%6==0){
            q.push_back({{x-2.f,y+1.0f,poolZ},{-.27f,.14f,0},
                25.f+31.f*sq(sinf(u*PI)),j*.074f,77.2f+u*1.75f,.85f,1});
        }
    }
    // The three close arrays fan out and turn on alternate beats.
    for(int k=0;k<3;k++){
        int count=k==1?55:40;
        V center=k==0?V(-55,-30,poolZ):k==1?V(-69,41,poolZ):V(-53,112,poolZ);
        for(int j=0;j<count;j++){
            float a=2.f*PI*j/count;
            V side{cosf(a),sinf(a),0};
            float r=k==1?33.f:20.f;
            q.push_back({center+side*r,side,k==1?12.5f:10.f,a+.2f*k,k*1.95f,.86f,2});
        }
    }
    // Leading fans sit low and have stronger lateral throw.
    for(int j=0;j<51;j++){
        float u=j/50.f,y=-69.f+200.f*u;
        float x=-18.4f-14.f*sq(2*u-1);
        q.push_back({{x,y,poolZ},{-.82f,.72f,0},
            6.7f,j*.141f,-j*.18f,.82f,3});
    }
    return q;
}
struct Foam{
    float stream,haze,refl;
};
void water(){
    if(time_s<72.8f || time_s>82.11f)return;
    auto jets=bank();
    vector<Foam> wet(WIDTH*HEIGHT);
    float resolution=WIDTH/1920.f;
    int nd=0;
    for(const auto&e:jets){
        uint32_t id=++nd;
        float small=tile(id,1,31);
        float capacity=e.height*(.963f+.074f*small);
        float dt=.0041f/max(.47f,resolution);
        float life=2.1f*sqrtf(2*capacity/9.81f)+.5f;
        int end=int(floorf(time_s/dt));
        for(int j=end;j>end-life/dt;--j){
            uint32_t seed=hash32(325188221u*id+uint32_t(j)*71777u);
            float lag=(rnd(seed)+.35f)*.4f;
            float born=(j+lag)*dt;
            float slide=rnd(seed+1);
            const auto &cam=camera[min(NS-1,int(slide*NS))];
            float age=time_s-born+(slide-.5f)*.0178f;
            if(age<=0.f)continue;
            float drive=(born-74.2f)*1.27f+e.phase;
            float lift,tilt,spin,flow=1.f;
            if(e.mode==0){
                float wave=.5f+.5f*sinf(drive);
                lift=.21f+.44f*wave;
                tilt=.09f+.31f*sinf(e.beat+born*.97f);
                spin=.18f*cosf(1.26f*drive);
            }else if(e.mode==1){
                float window=born-e.beat;
                if(window<-.93f||window>2.48f)continue;
                flow=smooth(-.9f,-.60f,window)*smooth(2.44f,1.65f,window);
                tilt=.195f*sinf(.54f*drive);
                spin=.073f*cosf(e.phase);
                lift=.97f-.097f*sq(window);
            }else if(e.mode==2){
                tilt=.55f*cosf(.54f*drive);
                spin=.25f*sinf(drive*.76f);
                lift=.29f+.57f*sq(.5f+.5f*cosf(e.beat+drive));
            }else{
                lift=.57f+.22f*cosf(drive);
                spin=.17f+.11f*sinf(.65f*drive);
                tilt=.84f*sinf(.46f*drive);
            }
            float launch=sqrtf(19.62f*capacity*lift);
            float v=launch*(1.0f+.026f*(rnd(seed+118)-.5f));
            float t01=age*4.905f/v;
            if(t01>=1.f)continue;
            float z=age*(v-4.905f*age);
            V tangent{-e.axis.y,e.axis.x,0.f};
            V P=e.p+(e.axis*tilt+tangent*spin)*(age*launch*.92f);
            P.z+=z;
            // Narrow continuous core at takeoff. The water becomes
            // turbulent and the descending stream breaks into fine spray.
            float shatter=rnd(seed+12);
            float outside=shatter>.66f?2.72f:1.f;
            float scatter=(.07f+.244f*age+.124f*sq(age))*outside;
            if(e.mode==1)scatter*=.98f;
            P+=V(rnd(seed+2)+rnd(seed+3)-1,rnd(seed+4)+rnd(seed+5)-1,
                 rnd(seed+6)+rnd(seed+7)-1)*scatter;
            P.y+=.102f*sq(age);
            P.x-=.061f*sq(age);
            float x,y,d;
            if(!project(cam,P,x,y,d))continue;
            int ix=int(x),iy=int(y);
            if(ix<0||ix>=WIDTH||iy<0||iy>=HEIGHT)continue;
            if(d>depths[iy*WIDTH+ix]+1.1f)continue;
            float scale=.5f*WIDTH/(cam.f*d);
            float core=outside>1.1f?.32f:1.f;
            float opacity=.95f-.66f*t01;
            opacity*=mix(.35f,1.39f,rnd(seed+10));
            float source=expn(z*.24f);
            float energy=flow*opacity*core*(.70f+.71f*source)*(e.mode==1?1.27f:.76f);
            float base=scale*scale*e.bore*dt*v*energy*smooth(72.8f,74.2f,time_s);
            float radius=.073f+.095f*age;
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
            splat(x,y,scale*radius,base*.054f,0);
            if(j%4==0){
                float cloud=.61f+z*.0109f+.19f*age;
                splat(x,y,scale*cloud,base*(.236f+.61f*source),1);
                V mirror=P;
                mirror.z=2.f*poolZ-P.z;
                float r=sqrtf(z+.15f);
                mirror.z+=(rnd(seed+13)-.5f)*r*2.83f;
                mirror.y+=(rnd(seed+14)-.5f)*r*.72f;
                if(project(cam,mirror,x,y,d)){
                    splat(x,y,scale*(.18f+age*.18f),base*.22f,2);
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
                    float glints=.27f+.73f*noise(p.x*8.f+time_s*1.5f,p.y*1.92f);
                    c+=V(.671f,.82f,.858f)*(glints*(1.f-expn(w.refl)));
                }
            }
            float foam=1.f-expn(w.stream);
            float air=1.f-expn(.42f*w.haze);
            c=mix(c,V(.27f,.42f,.49f),air*.54f);
            c=mix(c,V(1.54f,1.41f,1.20f),foam);
            c+=V(.65f,1.06f,1.20f)*(air*.66f+foam*air);
        }
    },HEIGHT);
}
