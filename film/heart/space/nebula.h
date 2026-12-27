// Small clouds of molecular gas lit by the young stars in the Blender disc.
// Coarse and fine components sit on opposite sides of the warped surface.
struct Cloud {
    Light::Frame tile; float depth,scale,c,s,ox,oy;
    void set(int k,double pixels,float motion){
       double span=.0049*pow(7.,k);
       double theta=k*1.825;
       double height=(k%2?1:-1)*span*(.022+.005*sin(k));
       float z=cl(float(height/cam.h),-.52f,.43f);
       depth=z;
       c=cos(theta)/span;s=sin(theta)/span;
       double center=cl((5.f-k)*.5f);
       ox=(cam.eye.x*depth-home.x*center);
       oy=(cam.eye.y*depth-home.y*center);
       scale=1-depth;
       tile=light[19].mip(float(span*pixels)/sqrtf(1+.015f*motion*motion));
    }
    F3 read(float x,float y)const{
       float u=x*scale+ox,v=y*scale+oy;
       float a=c*u-s*v,b=c*v+s*u;
       float e=1-sm(max(fabsf(a),fabsf(b)),.412f,.498f);
       if(e<=0)return {};
       return tile.read(.5f+a,.5f-b)*e;
    }
};
struct Veil{
    Cloud a,b;float t,strength,nearby;
    void set(double pixels){
        float k=cl(logf(cam.width/.00155f)/logf(7.f),0.f,5.f);
        int first=min(4,int(k));t=sm(k-first,0,1);
        float motion=cl(cam.step*W*.27f,0,25);
        a.set(first,pixels,motion);b.set(first+1,pixels,motion);
        strength=sm(cam.logm,16.15f,18.2f)*(1-sm(cam.logm,21.30f,22.48f));
        nearby=1-sm(cam.logm,19.52f,20.84f);
    }
    F3 sample(float x,float y)const{
        if(t>=.999f)return b.read(x,y);
        if(t<=.001f)return a.read(x,y);
        return mix(a.read(x,y),b.read(x,y),t);
    }
    F3 illuminate(F3 c,float x,float y,float dx,float dy)const{
        float L=.267f*c.x+.614f*c.y+.119f*c.z;
        if(L<.00012f||strength<=0.f)return c;
        F3 gas=sample(x,y);
        float amp=strength*(1-sm(L,.9f,2.3f));
        if(cam.width<67){
            auto pair=sample(x+.32f*dx,y+.32f*dy)+sample(x-.32f*dx,y-.32f*dy);
            gas=mix(gas,pair*.5f,.62f*(1-sm(cam.width,45.f,67.f)));
        }
        // Extinguish blue more quickly in the optically thick lanes.
        float tr=fexp(-1.55f*gas.x);
        F3 scattered=F3{.14f,.54f,1.36f}*(gas.y*(.46f+.44f*nearby))
                    +F3{1.22f,.165f,.455f}*(gas.z*(.61f+.39f*nearby));
        float cool=1-sm(c.x-c.z,.037f,.27f);
        F3 source=c*mix(F3{1.05f,.91f,.77f},F3{.67f,.95f,1.30f},cool);
        F3 dust=source*F3{.15f+.94f*tr,.094f+1.00f*tr,.052f+1.04f*tr*tr};
        dust=dust+scattered*(min(L,.39f)*(.42f+.58f*tr));
        return mix(c,dust,amp);
    }
};
// A young association inherits its position and blue spectrum from its
// parent Blender star. Its other members have their own 3D parallaxes.
vector<Star3> young;
void associations(){
    float l=cam.logm;
    if(l<18.51f||l>22.17f)return;
    if(young.empty()){
        if(!field.p)field=npy<Star3>("../stars/disc.npy");
        Rng g(57208619);
        for(size_t i=0;i<field.n;i++){
           auto&s=field.p[i];
           if(s.b<.52f||s.b<1.25f*s.r)continue;
           int count=3+g.u()%9;
           float z=.0035f+.059f*g.f()*g.f();
           for(int k=0;k<count;k++){
              float h=min(2.3f,.44f*powf(.018f+g.f(),-.56f))*min(1.5f,s.b);
              auto col=(g.f()<.16f?F3{1.00f,.31f,.27f}:F3{.52f,.81f,1.48f})*h;
              young.push_back({s.x+z*g.n(),s.y+z*g.n(),s.z+.64f*z*g.n(),col.x,col.y,col.z});
           }
        }
    }
    float gain=PX*PX*sm(l,18.51f,19.76f)*(1-sm(l,20.25f,22.17f))
          *curve(l,{{19.6f,1.65f},{20.43f,.79f},{20.87f,.34f},{21.4f,.145f}});
    for(const auto&s:young){
        V3 v=V3{s.x,s.y,s.z}-cam.eye;
        if(-v.z<cam.h*.39||fabs(v.x)>-.55*v.z||fabs(v.y)>-.32*v.z)continue;
        float b=sm(-v.z/cam.h,.39f,.79f)*gain;
        star(v.x,v.y,-v.z,F3{s.r,s.g,s.b}*b,cam.velocity.z,cam.velocity.x,cam.velocity.y);
    }
}
