// Sample the nearest actual surface in both original sets. Inverse depth here
// is relative to the camera plane, not the length along the ray.
#define main survey_entry
#ifdef PARIS_LENS
#include "../world/pc/pc.cpp"
#else
#include "../world/wg/wg.cpp"
#endif
#undef main

int main(int ac,char**av) {
    if (ac!=4) return 1;
    int nt=atoi(av[3]);
    string config="set_affinity=0,threads="+to_string(nt);
    dev=rtcNewDevice(config.c_str());
    rtcSetDeviceErrorFunction(dev,[](void*,RTCError c,const char*s){
        fprintf(stderr,"embree %d %s\n",c,s);exit(3);
    },0);
    loadscene(av[1]);
    ifstream in(av[2]);
    int w,h;
    if(!(in>>w>>h) || w<2 || h<2) return 2;
    int frame;
    string path;
    F t;
    while(in>>frame>>path>>t){
        V3 cam[4];
        for(auto& v:cam) if(!(in>>v.x>>v.y>>v.z)) return 3;
        auto start=chrono::steady_clock::now();
        const F pix=2.f*t/w;
        vector<uint16_t> data(size_t(w)*h);
        atomic<int> next(0);
        auto go=[&]{
            for(;;){
                int y=next++;
                if (y>=h)break;
                V3 edge=cam[2]*((h/2-.5f-y)*pix)-cam[3];
                for(int x=0;x<w;x++){
                    V3 d=edge+cam[1]*((x+.5f-w/2)*pix);
                    RTCRayHit r;
                    if(isect(r,cam[0],d,.4f/sqrtf(dot(d,d)),true)) {
                        F z=clampf(r.ray.tfar,.125f,59999.f);
                        // log2 encoding, at most one part in 8,000 in view Z
                        data[size_t(y)*w+x]=uint16_t(12290.f+log2f(z)*3200.f+.5f);
                    }
                }
            }
        };
        vector<thread> threads;
        for(int i=1;i<nt;i++)threads.emplace_back(go);
        go();
        for(auto& th:threads)th.join();
        ofstream f(path+".partial",ios::binary);
        f.write((const char*)data.data(),data.size()*2);
        f.close();
        if(!f || rename((path+".partial").c_str(),path.c_str()))return 4;
        printf("depth %d %.3fs\n",frame,chrono::duration<double>(chrono::steady_clock::now()-start).count());
        fflush(stdout);
    }
    return 0;
}
