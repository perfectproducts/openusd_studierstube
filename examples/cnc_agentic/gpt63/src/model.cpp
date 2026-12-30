#include "fmi2Functions.h"
#include <algorithm>
#include <vector>
#include <cmath>
using namespace std;
struct Model {
 double v[14]={0,0,8,600,0,0,8,0,100,150,24,0.5,4,0};
 vector<float> field;
 int nx,ny,nz;
 void init(){
  double h=v[11];
  nx=ceil(v[8]/h)+4;ny=ceil(v[9]/h)+4;nz=ceil(v[10]/h)+4;
  field.resize(size_t(nx)*ny*nz);
  for(int k=0;k<nz;k++)for(int j=0;j<ny;j++)for(int i=0;i<nx;i++)
    field[(k*ny+j)*nx+i]=max({abs((i-1.5)*h-v[8]/2)-v[8]/2,abs((j-1.5)*h-v[9]/2)-v[9]/2,abs((k-1.5)*h-v[10]/2)-v[10]/2});
 }
 void cut(){
  double h=v[11],r=v[12],dx=v[0]-v[4],dy=v[1]-v[5],dz=v[2]-v[6],q=dx*dx+dy*dy;
  // Sweep a vertical half-infinite flat mill. For ramps intersect the
  // XY disk interval with the path, then evaluate the lowest tip.
  for(int j=max(0,int((min(v[1],v[5])+v[9]/2-r)/h));j<min(double(ny),(max(v[1],v[5])+v[9]/2+r)/h+4);j++)
  for(int i=max(0,int((min(v[0],v[4])+v[8]/2-r)/h));i<min(double(nx),(max(v[0],v[4])+v[8]/2+r)/h+4);i++){
    double x=(i-1.5)*h-v[8]/2-v[4],y=(j-1.5)*h-v[9]/2-v[5];
    double t=q?(x*dx+y*dy)/q:0,u=clamp(t,0.,1.);
    double radial=hypot(x-u*dx,y-u*dy)-r;
    if(radial>h*1.5)continue;
    double tip=min(v[2],v[6]);
    if(q && dz){
     double a=sqrt(max(0.,(r*r-x*x-y*y)/q+t*t));
     tip=v[6]+dz*clamp(t+(dz<0?a:-a),0.,1.);
    }
    for(int k=nz-1;k>=0;k--){
     double depth=(k-1.5)*h-v[10]-tip;
     if(depth < -2*h)break;
     float &f=field[(k*ny+j)*nx+i];
     float g=max(f,float(min(-radial,depth)));
     if(f<0 && g>=0)v[7]+=h*h*h;
     f=g;
    }
  }
 }
};
extern "C" __declspec(dllexport) float* grid(void*c){return ((Model*)c)->field.data();}
#define M ((Model*)c)
#define V (M->v)
const char* fmi2GetVersion(){return "2.0";}
const char* fmi2GetTypesPlatform(){return "default";}
void* fmi2Instantiate(const char*,fmi2Type,const char*,const char*,const fmi2CallbackFunctions*,int,int){return new Model;}
void fmi2FreeInstance(void*c){delete M;}
fmi2Status fmi2Reset(void*c){*M=Model();return fmi2OK;}
fmi2Status fmi2SetReal(void*c,const unsigned int a[],size_t n,const double b[]){
 for(size_t i=0;i<n;i++){if(a[i]>=14||!isfinite(b[i]))return fmi2Error;V[a[i]]=b[i];}return fmi2OK;}
fmi2Status fmi2GetReal(void*c,const unsigned int a[],size_t n,double b[]){
 for(size_t i=0;i<n;i++){if(a[i]>=14)return fmi2Error;b[i]=V[a[i]];}return fmi2OK;}
fmi2Status fmi2ExitInitializationMode(void*c){
#ifdef MILL
 if(min({V[8],V[9],V[10],V[11]})<=0||(V[8]/V[11]+5)*(V[9]/V[11]+5)*(V[10]/V[11]+5)>150000000)return fmi2Error;
 M->init();
#endif
 return fmi2OK;}
fmi2Status fmi2DoStep(void*c,double,double dt,int){
#ifdef MILL
 if(M->field.empty()||V[12]<=0)return fmi2Error;
 if(V[3]>0)M->cut();
 copy(V,V+3,V+4);
#else
 double d=hypot(V[0]-V[4],V[1]-V[5],V[2]-V[6]);
 if(V[3]<=0||dt<=0||abs(V[0])>400||abs(V[1])>255||abs(V[2])>237.5)return fmi2Error;
 double ratio=d?min(1.,dt*V[3]/(60*d)):1.;
 for(int i=0;i<3;i++)V[i+4]+=ratio*(V[i]-V[i+4]);
 V[7]=d*(1-ratio);
#endif
 return fmi2OK;}
#include "stubs.inc"
