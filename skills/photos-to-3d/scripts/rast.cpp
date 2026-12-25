// z-buffer rasteriser. uvz: n*3 (pixel x, pixel y, depth>0). out: depth (inf empty), face id, bary
#include <cmath>
#include <algorithm>
#include <limits>
extern "C" void rast(const double*P,const int*F,int nf,int W,int H,float*D,int*I,float*B){
  for(long i=0;i<(long)W*H;i++){D[i]=std::numeric_limits<float>::infinity();I[i]=-1;}
  for(int f=0;f<nf;f++){ const double*a=P+3*F[3*f],*b=P+3*F[3*f+1],*c=P+3*F[3*f+2]; if(a[2]<=1e-3||b[2]<=1e-3||c[2]<=1e-3) continue;
    int x0=std::max(0,(int)std::ceil(std::min({a[0],b[0],c[0]})-.5)),x1=std::min(W-1,(int)std::floor(std::max({a[0],b[0],c[0]})-.5)),y0=std::max(0,(int)std::ceil(std::min({a[1],b[1],c[1]})-.5)),y1=std::min(H-1,(int)std::floor(std::max({a[1],b[1],c[1]})-.5));
    double A=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); if(std::fabs(A)<1e-12) continue;
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){ double px=x+.5,py=y+.5; double w1=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))/A,w2=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))/A,w0=1-w1-w2; if(w0<0||w1<0||w2<0) continue;
      double iz=w0/a[2]+w1/b[2]+w2/c[2],z=1/iz; long k=(long)y*W+x; if(z<D[k]){D[k]=z;I[k]=f;B[3*k]=w0/a[2]*z;B[3*k+1]=w1/b[2]*z;B[3*k+2]=w2/c[2]*z;} } } }
