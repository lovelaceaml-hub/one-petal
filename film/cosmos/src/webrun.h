// The gravity runs, read from disk, and how they are turned towards the camera.
#pragma once
#include "core.h"
struct WebRun{Map<int16_t>m;int N=0;double L=0,SC=0;static const int BS=8;vector<float>bb;bool ok=false;   // record: 3 shifts, then fine and wide density in one word
 bool open(const char*n){if(ok)return true;string f=DIR+"/"+n;if(!fsize(f))return false;Map<double>h;h.open(f);N=(int)h[0];L=h[1]/.7*3.0857e22;SC=h[2];m.open(f,32);int nb=N/BS;bb.resize((size_t)nb*nb*nb*4);
  par(nb,[&](int X,int){for(int Y=0;Y<nb;Y++)for(int Z=0;Z<nb;Z++){double lo[3]={9,9,9},hi[3]={-9,-9,-9};for(int a=0;a<=BS;a++)for(int b=0;b<=BS;b++)for(int c=0;c<=BS;c++){int g[3]={X*BS+a,Y*BS+b,Z*BS+c};const int16_t*p=at(g[0]%N,g[1]%N,g[2]%N);for(int d=0;d<3;d++){double v=(g[d]+.5)/N+p[d]*SC/32767;lo[d]=min(lo[d],v);hi[d]=max(hi[d],v);}}float*o=&bb[(((size_t)X*nb+Y)*nb+Z)*4];double r=0;for(int d=0;d<3;d++){o[d]=.5*(lo[d]+hi[d]);r+=pow(.5*(hi[d]-lo[d]),2);}o[3]=sqrt(r);}});return ok=true;}
 inline const int16_t*at(int x,int y,int z)const{return m.p+(((size_t)x*N+y)*N+z)*4;}};
static WebRun WA,WBB;
struct Rot{double m[9];Rot(double a,double b,double c){double ca=cos(a),sa=sin(a),cb=cos(b),sb=sin(b),cc=cos(c),sc=sin(c);double q[9]={ca*cc-sa*cb*sc,-ca*sc-sa*cb*cc,sa*sb,sa*cc+ca*cb*sc,-sa*sc+ca*cb*cc,-ca*sb,sb*sc,sb*cc,cb};memcpy(m,q,72);}V3 operator()(double x,double y,double z)const{return{m[0]*x+m[1]*y+m[2]*z,m[3]*x+m[4]*y+m[5]*z,m[6]*x+m[7]*y+m[8]*z};}};
static double OA[3]={.9526,.9186,.1203},OB[3]={.52,.33,.71};   // which point of each run sits in the middle of the picture
// half depth of the slice of space that is shown while the smaller run is in the picture. The single galaxies and the glow of the web use the same one, so the glow comes up exactly where the galaxies stand
static double thA(float lw){return max(C.W*curve(lw,{{23.f,.30f},{24.5f,.14f},{25.3f,.085f}}),(double)4e23+2.0e24*(1-sm(lw,23.35f,24.15f)));}
