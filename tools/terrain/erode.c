/* 산과 호수(3D)의 땅을 굽는다: 융기 + 하천 침식(stream power, 암시적 풀이) + 무너짐. gcc -O2 -o erode erode.c -lm && ./erode out.f32
   N×N float32. 가운데 호수(0)로 물이 모이도록 유출구를 두어 실제 산줄기처럼 갈라진 능선과 골이 생긴다. */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define N 1024
#define SZ 1200.0f
static int P[512]; static float h[N*N], U[N*N], A[N*N], K[N*N]; static int rec[N*N], ord[N*N], nd[N*N], st[N*N], idx[N*N+1], don[N*N]; static float dist_[N*N]; static unsigned char out[N*N];
static float gr(int k,float x,float y){float a=k/256.f*6.2831853f;return cosf(a)*x+sinf(a)*y;}
static float F(float t){return t*t*t*(t*(t*6-15)+10);} static float mx(float a,float b,float k){return a+(b-a)*k;}
static float noise(float x,float y){int X=floorf(x),Y=floorf(y);float u=x-X,v=y-Y;int i=X&255,j=Y&255,a=P[i]+j,b=P[i+1]+j;return 1.5f*mx(mx(gr(P[a],u,v),gr(P[b],u-1,v),F(u)),mx(gr(P[a+1],u,v-1),gr(P[b+1],u-1,v-1),F(u)),F(v));}
static float fbm(float x,float y,int n){float s=0,a=.5f;for(int i=0;i<n;i++){s+=a*noise(x,y);x=x*2.03f+7.1f;y=y*2.03f-3.7f;a*=.5f;}return s;}
static float cl(float v){return v<0?0:v>1?1:v;} static float sm(float a,float b,float v){v=cl((v-a)/(b-a));return v*v*(3-2*v);}
static float shore(float x,float z){float t=atan2f(z,x);return hypotf(x,z)-(104+20*sinf(2*t+.6f)+13*sinf(3*t+2)+9*noise(x*.03f,z*.03f));}
int main(int c,char**v){
  srand(7);for(int i=0;i<256;i++)P[i]=i;for(int i=255;i>0;i--){int j=rand()%(i+1),t=P[i];P[i]=P[j];P[j]=t;}for(int i=0;i<256;i++)P[i+256]=P[i];
  float dx=SZ/N;
  /* 봉우리: x, z, 반지름, 세기 */
  float pk[][4]={{-70,-330,105,1.75f},{70,-400,95,1.35f},{205,-265,90,1.25f},{-235,-215,95,1.25f},{-330,20,110,.95f},{330,-40,110,.95f},{-190,-420,100,1.2f},{260,250,130,.55f},{-250,270,130,.55f},{0,430,150,.45f}};
  for(int j=0;j<N;j++)for(int i=0;i<N;i++){int k=j*N+i;float x=(i+.5f)*dx-SZ/2,z=(j+.5f)*dx-SZ/2,d=shore(x,z),wx=x+34*fbm(x*.008f,z*.008f,3),wz=z+34*fbm(x*.008f+9,z*.008f+4,3);
    out[k]=d<0||i==0||j==0||i==N-1||j==N-1; float u=.22f*sm(0,220,d);
    for(int q=0;q<10;q++){float r=hypotf(wx-pk[q][0],wz-pk[q][1])/pk[q][2];u+=pk[q][3]*expf(-r*r*1.15f)*sm(4,95,d);}
    U[k]=u*(1+.55f*fbm(x*.02f+3,z*.02f,3)); K[k]=1+.9f*fbm(x*.03f+20,z*.03f,3); h[k]=out[k]?(d<0?0:14):2+8*u+3*fbm(x*.05f,z*.05f,4);}
  int D[8][2]={{1,0},{-1,0},{0,1},{0,-1},{1,1},{1,-1},{-1,1},{-1,-1}};
  float dt=1,k0=.045f; int IT=230;
  for(int it=0;it<IT;it++){
    for(int k=0;k<N*N;k++)nd[k]=0;
    for(int j=0;j<N;j++)for(int i=0;i<N;i++){int k=j*N+i;rec[k]=k;dist_[k]=dx;if(out[k])continue;float b=0;for(int q=0;q<8;q++){int n=(j+D[q][1])*N+i+D[q][0];float L=q<4?dx:dx*1.41421f,s=(h[k]-h[n])/L*(1+.12f*(rand()/(float)RAND_MAX));if(s>b){b=s;rec[k]=n;dist_[k]=L;}}}
    for(int k=0;k<N*N;k++)if(rec[k]!=k)nd[rec[k]]++;
    idx[0]=0;for(int k=0;k<N*N;k++)idx[k+1]=idx[k]+nd[k]; memset(nd,0,sizeof nd);
    for(int k=0;k<N*N;k++)if(rec[k]!=k)don[idx[rec[k]]+nd[rec[k]]++]=k;
    int m=0,sp=0;for(int k=0;k<N*N;k++)if(rec[k]==k){st[sp++]=k;while(sp){int q=st[--sp];ord[m++]=q;for(int e=idx[q];e<idx[q+1];e++)st[sp++]=don[e];}}
    for(int k=0;k<N*N;k++)A[k]=dx*dx;for(int e=m-1;e>=0;e--){int q=ord[e];if(rec[q]!=q)A[rec[q]]+=A[q];}
    for(int e=0;e<m;e++){int q=ord[e];if(out[q])continue;if(rec[q]==q){h[q]+=U[q]*dt+.4f;continue;}float f=k0*K[q]*powf(A[q],.42f)*dt/dist_[q];h[q]=(h[q]+U[q]*dt+f*h[rec[q]])/(1+f);}
    /* 무너짐: 너무 가파르면 아래로 */
    float T=1.25f;for(int s=0;s<2;s++)for(int j=1;j<N-1;j++)for(int i=1;i<N-1;i++){int k=j*N+i;if(out[k])continue;for(int q=0;q<8;q++){int n=(j+D[q][1])*N+i+D[q][0];float L=q<4?dx:dx*1.41421f,e=h[k]-h[n]-T*(1+.35f*noise(i*.05f,j*.05f))*L;if(e>0){h[k]-=e*.22f;if(!out[n])h[n]+=e*.22f;}}}
  }
  float M=0;for(int k=0;k<N*N;k++)if(h[k]>M)M=h[k]; fprintf(stderr,"max %f\n",M);
  FILE*f=fopen(v[1],"wb");fwrite(h,4,N*N,f);fclose(f);return 0;}
