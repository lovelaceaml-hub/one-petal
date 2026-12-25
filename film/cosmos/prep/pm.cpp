// Gravity run for the web of galaxies. N^3 particles on a G^3 mesh, box side L Mpc/h, growth factor as the clock.
// usage: pm N G L seed steps out.bin [threads]     writes N^3 records of int16 dx,dy,dz (units of S/32767 box) and uint8 fine and wide density, in lattice order
#include <fftw3.h>
#include <omp.h>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstdint>
#include <vector>
#include <random>
#include <algorithm>
#include <string>
typedef long long ll; static int N,G,NT=2; static ll S2; static float*M; static double L;
static double now(){return omp_get_wtime();}
static inline ll id(int x,int y,int z){return ((ll)x*G+y)*S2+z;}
static double T(double k){double q=k/.21;if(q<1e-6)return 1;return log(1+2.34*q)/(2.34*q)*pow(1+3.89*q+pow(16.1*q,2)+pow(5.46*q,3)+pow(6.71*q,4),-.25);}
static double P0(double k){double t=T(k);return pow(k,.96)*t*t;}
static fftwf_plan pf,pb;
static void noise(int seed){
#pragma omp parallel for schedule(dynamic,4)
 for(int x=0;x<G;x++){uint64_t s=seed*1000003ull+x*7919ull+1;auto r=[&]{s^=s<<13;s^=s>>7;s^=s<<17;return s;};for(int i=0;i<20;i++)r();for(int y=0;y<G;y++)for(int z=0;z<G;z+=2){float u=((r()>>11)+1)*(1./9007199254740993.),v=(r()>>11)*(6.283185307179586/9007199254740992.);float a=sqrtf(-2*logf(u));M[id(x,y,z)]=a*cosf(v);if(z+1<G)M[id(x,y,z+1)]=a*sinf(v);}}}
int main(int c,char**v){N=atoi(v[1]);G=atoi(v[2]);L=atof(v[3]);int seed=atoi(v[4]),steps=atoi(v[5]);if(c>7)NT=atoi(v[7]);omp_set_num_threads(NT);S2=2*(G/2+1);ll n3=(ll)N*N*N;
 M=(float*)fftwf_malloc(sizeof(float)*G*(size_t)G*S2);struct Q{std::vector<int16_t>d;float s;float get(ll i)const{return d[i]*s;}void set(ll i,float v){uint32_t h=(uint32_t)i*2654435761u^(uint32_t)(v*1e9f);h^=h>>15;h*=2246822519u;h^=h>>13;float q=v/s+(h&65535)/65536.f;d[i]=(int16_t)std::max(-32767.f,std::min(32767.f,floorf(q)));}};Q X,V;X.d.resize(n3*3);V.d.resize(n3*3);X.s=48/L/32767;V.s=70/L/32767;auto PX=[&](ll i,int d){return ((d==0?i/((ll)N*N):d==1?i/N%N:i%N)+.5f)/N+X.get(i*3+d);};
 fftwf_init_threads();fftwf_plan_with_nthreads(NT);double t0=now();pf=fftwf_plan_dft_r2c_3d(G,G,G,M,(fftwf_complex*)M,FFTW_ESTIMATE);pb=fftwf_plan_dft_c2r_3d(G,G,G,(fftwf_complex*)M,M,FFTW_ESTIMATE);
 // amplitude so that the spread in 8 Mpc/h balls is .95 today
 double s8=0;for(double lk=-9;lk<5;lk+=.01){double k=exp(lk),x=8*k,w=3*(sin(x)-x*cos(x))/(x*x*x);s8+=k*k*k*P0(k)*w*w*.01/(2*M_PI*M_PI);}double A=.95*.95/s8;double Vb=L*L*L,g3=(double)G*G*G;
 auto K=[&](int i){return i<=G/2?i:i-G;};
 bool have=false;if(FILE*f=fopen((std::string(v[6])+".part").c_str(),"rb")){have=true;fclose(f);}
 for(int a=0;a<3&&!have;a++){noise(seed);fftwf_execute(pf);
#pragma omp parallel for schedule(dynamic,4)
  for(int x=0;x<G;x++)for(int y=0;y<G;y++){fftwf_complex*q=(fftwf_complex*)(M+id(x,y,0));for(int z=0;z<=G/2;z++){double kx=K(x),ky=K(y),kz=z,k2=kx*kx+ky*ky+kz*kz;if(k2==0){q[z][0]=q[z][1]=0;continue;}double k=sqrt(k2)*2*M_PI/L;double am=sqrt(A*P0(k)*g3/Vb)/g3;double lim=sqrt(k2)/(N/2.);if(lim>1)am=0;double kk=a==0?kx:a==1?ky:kz;double f=am*kk/k2/(2*M_PI);float r=q[z][0],i=q[z][1];q[z][0]=-i*f;q[z][1]=r*f;}} // displacement = i k/k^2 delta, box units
  fftwf_execute(pb);
#pragma omp parallel for
  for(int x=0;x<N;x++)for(int y=0;y<N;y++)for(int z=0;z<N;z++){float p[3]={(x+.5f)*G/N,(y+.5f)*G/N,(z+.5f)*G/N};int I[3];float f[3];for(int d=0;d<3;d++){I[d]=floorf(p[d]);f[d]=p[d]-I[d];I[d]%=G;}float s=0;for(int u=0;u<8;u++){int i=(I[0]+(u&1))%G,j=(I[1]+(u>>1&1))%G,k=(I[2]+(u>>2))%G;s+=M[id(i,j,k)]*((u&1)?f[0]:1-f[0])*((u>>1&1)?f[1]:1-f[1])*((u>>2)?f[2]:1-f[2]);}V.set((((ll)x*N+y)*N+z)*3+a,s);}
  fprintf(stderr,"start field %d %.0f s\n",a,now()-t0);}
 double D=.045,dD=(1-D)/steps;
#pragma omp parallel for
 for(int x=0;x<N;x++)for(ll i=(ll)x*N*N;i<(ll)(x+1)*N*N;i++){for(int d=0;d<3;d++)X.set(i*3+d,D*V.get(i*3+d));}
 auto deposit=[&](float m){
#pragma omp parallel
  {int th=omp_get_thread_num(),nt=omp_get_num_threads(),a=(ll)G*th/nt,b=(ll)G*(th+1)/nt;std::fill(M+id(a,0,0),M+id(b,0,0),0.f);
   for(ll i=0;i<n3;i++){float px=PX(i,0);px-=floorf(px);px*=G;int I=px;if(I>=G)I=0;int I1=I+1==G?0:I+1;bool u=I>=a&&I<b,w=I1>=a&&I1<b;if(!u&&!w)continue;float py=PX(i,1),pz=PX(i,2);py=(py-floorf(py))*G;pz=(pz-floorf(pz))*G;int J=py,Z=pz;if(J>=G)J=0;if(Z>=G)Z=0;float f=px-I,g=py-J,h=pz-Z;if(f<0||f>1)f=0;int J1=J+1==G?0:J+1,Z1=Z+1==G?0:Z+1;
    auto put=[&](int x,float q){M[id(x,J,Z)]+=q*(1-g)*(1-h);M[id(x,J,Z1)]+=q*(1-g)*h;M[id(x,J1,Z)]+=q*g*(1-h);M[id(x,J1,Z1)]+=q*g*h;};if(u)put(I,m*(1-f));if(w)put(I1,m*f);}}};
 float mp=g3/n3;
 std::string ck=std::string(v[6])+".part";int s0=0;if(FILE*f=fopen(ck.c_str(),"rb")){int a[2];if(fread(a,4,2,f)==2&&fread(&D,8,1,f)==1&&fread(X.d.data(),2,n3*3,f)==(size_t)n3*3&&fread(V.d.data(),2,n3*3,f)==(size_t)n3*3){s0=a[0];fprintf(stderr,"going on from step %d D %.3f\n",s0,D);}else{fprintf(stderr,"bad part file\n");exit(5);}fclose(f);}
 for(int s=s0;s<steps;s++){
#pragma omp parallel for
  for(ll i=0;i<n3*3;i++)X.set(i,X.get(i)+V.get(i)*(float)(dD*.5));
  D+=dD*.5;deposit(mp);fftwf_execute(pf);
#pragma omp parallel for schedule(dynamic,4)
  for(int x=0;x<G;x++)for(int y=0;y<G;y++){fftwf_complex*q=(fftwf_complex*)(M+id(x,y,0));double kx=K(x),ky=K(y);auto sc=[&](double k){double a=M_PI*k/G;return k==0?1.:sin(a)/a;};double wx=sc(kx)*sc(ky);for(int z=0;z<=G/2;z++){double k2=kx*kx+ky*ky+(double)z*z;if(k2==0){q[z][0]=q[z][1]=0;continue;}double w=wx*sc(z);w*=w;w=std::max(w,.25);double f=-1/(k2*4*M_PI*M_PI*g3*D)/w/w;q[z][0]*=f;q[z][1]*=f;}}
  fftwf_execute(pb); // potential/D with laplacian = delta, box units
  float kk=1.5/D*dD,ik=1/(1+kk);float c1=G*(2.f/3),c2=-G/12.f;
#pragma omp parallel for schedule(static)
  for(ll i=0;i<n3;i++){float p[3];int I[3];float f[3];for(int d=0;d<3;d++){p[d]=PX(i,d);p[d]=(p[d]-floorf(p[d]))*G;I[d]=p[d];if(I[d]>=G)I[d]=0;f[d]=p[d]-I[d];if(f[d]<0||f[d]>1)f[d]=0;}int ix[6],iy[6],iz[6];for(int e=0;e<6;e++){ix[e]=(I[0]+e-2+G)%G;iy[e]=(I[1]+e-2+G)%G;iz[e]=(I[2]+e-2+G)%G;}
   float gr[3]={0,0,0};for(int u=0;u<8;u++){int a=2+(u&1),b=2+(u>>1&1),q=2+(u>>2);float w=((u&1)?f[0]:1-f[0])*((u>>1&1)?f[1]:1-f[1])*((u>>2)?f[2]:1-f[2]);
     gr[0]+=w*(c1*(M[id(ix[a+1],iy[b],iz[q])]-M[id(ix[a-1],iy[b],iz[q])])+c2*(M[id(ix[a+2],iy[b],iz[q])]-M[id(ix[a-2],iy[b],iz[q])]));
     gr[1]+=w*(c1*(M[id(ix[a],iy[b+1],iz[q])]-M[id(ix[a],iy[b-1],iz[q])])+c2*(M[id(ix[a],iy[b+2],iz[q])]-M[id(ix[a],iy[b-2],iz[q])]));
     const float*r=M+id(ix[a],iy[b],0);gr[2]+=w*(c1*(r[iz[q+1]]-r[iz[q-1]])+c2*(r[iz[q+2]]-r[iz[q-2]]));}
   for(int d=0;d<3;d++)V.set(i*3+d,(V.get(i*3+d)-kk*gr[d])*ik);}
#pragma omp parallel for
  for(ll i=0;i<n3*3;i++)X.set(i,X.get(i)+V.get(i)*(float)(dD*.5));
  D+=dD*.5;if(s%4==0||s==steps-1){double m=0;for(ll i=0;i<n3;i+=997)m+=V.get(i*3)*V.get(i*3);fprintf(stderr,"step %d D %.3f vrms %.5f  %.0f s\n",s,D,sqrt(m/(n3/997)),now()-t0);}
  if(s%8==7){std::string t=ck+".tmp";FILE*f=fopen(t.c_str(),"wb");int a[2]={s+1,N};fwrite(a,4,2,f);fwrite(&D,8,1,f);fwrite(X.d.data(),2,n3*3,f);fwrite(V.d.data(),2,n3*3,f);fclose(f);rename(t.c_str(),ck.c_str());}}
 std::vector<int16_t>().swap(V.d);std::vector<uint8_t>d1(n3),d2(n3);auto samp=[&](std::vector<uint8_t>&o){double mean=0;
#pragma omp parallel for reduction(+:mean)
  for(ll i=0;i<n3;i++){float p[3];int I[3];float f[3];for(int d=0;d<3;d++){p[d]=PX(i,d);p[d]=(p[d]-floorf(p[d]))*G;I[d]=p[d];if(I[d]>=G)I[d]=0;f[d]=p[d]-I[d];}float s=0;for(int u=0;u<8;u++){s+=M[id((I[0]+(u&1))%G,(I[1]+(u>>1&1))%G,(I[2]+(u>>2))%G)]*((u&1)?f[0]:1-f[0])*((u>>1&1)?f[1]:1-f[1])*((u>>2)?f[2]:1-f[2]);}float l=log2f(std::max(s,1e-3f));o[i]=std::min(255.f,std::max(0.f,(l+4)*16));}};  // 16 steps per factor two, 64 is the mean density
 auto smooth=[&](double r){fftwf_execute(pf);
#pragma omp parallel for
  for(int x=0;x<G;x++)for(int y=0;y<G;y++){fftwf_complex*q=(fftwf_complex*)(M+id(x,y,0));double kx=K(x),ky=K(y);for(int z=0;z<=G/2;z++){double k2=(kx*kx+ky*ky+(double)z*z)*4*M_PI*M_PI/(L*L);float f=exp(-k2*r*r/2)/g3;q[z][0]*=f;q[z][1]*=f;}}fftwf_execute(pb);};
 deposit(mp);smooth(L/G*.9);samp(d1);deposit(mp);smooth(std::max(1.5,L/G*2.5));samp(d2);
 double mx=0;for(ll i=0;i<n3;i+=13)for(int d=0;d<3;d++)mx=std::max(mx,(double)fabsf(X.get(i*3+d)));double SC=mx*1.15;fprintf(stderr,"largest shift %.4f box\n",mx);
 FILE*f=fopen(v[6],"wb");double hd[4]={(double)N,L,SC,0};fwrite(hd,8,4,f);std::vector<uint8_t>row((size_t)N*N*8);for(int x=0;x<N;x++){
#pragma omp parallel for
  for(ll j=0;j<(ll)N*N;j++){ll i=(ll)x*N*N+j;int16_t*o=(int16_t*)&row[j*8];for(int d=0;d<3;d++){float w=X.get(i*3+d)/SC*32767;o[d]=std::max(-32767.f,std::min(32767.f,w));}row[j*8+6]=d1[i];row[j*8+7]=d2[i];}fwrite(row.data(),1,row.size(),f);}fclose(f);fprintf(stderr,"done %.0f s\n",now()-t0);}
