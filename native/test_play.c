// Plays the level without a screen: ./test_play rawr.wad OUTDIR
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include "doomdef.h"
#include "doomstat.h"
#include "p_local.h"
#include "doomgeneric.h"
#include "rawr/rd_game.h"
static uint32_t now; void DG_Init(void){} void DG_DrawFrame(void){} void DG_SleepMs(uint32_t m){ now+=m; } uint32_t DG_GetTicksMs(void){ return now; }
int DG_GetKey(int*p,unsigned char*k){ return 0; } void DG_SetWindowTitle(const char*t){}
static void err(const char*m){ fprintf(stderr,"FATAL %s\n",m); }
static void save(const char*d,int n){ char f[300]; snprintf(f,300,"%s/f%05d.ppm",d,n); FILE*o=fopen(f,"wb"); fprintf(o,"P6 320 200 255\n"); for(int i=0;i<64000;i++){ uint32_t c=DG_ScreenBuffer[i]; fputc(c>>16&255,o); fputc(c>>8&255,o); fputc(c&255,o);} fclose(o); }
// waypoints in map cells (see tools/build_wad.py)
static const float wp[][2]={{23,8},{22.5,13},{17,17},{9,16.5},{9.5,25},{13,30.5},{22,31},{31,30.5},{36.5,27},{38,21},{38,15},{35,17},{28,17},{22,17},{23,24},{23,33},{31,30},{37,26},{38,18},{34,17},{22,17},{9,17}};
int main(int c,char**v){ rd_SetErrorHandler(err); rd_Start(v[1]); int w=0,nw=sizeof wp/sizeof*wp; rd_state_t s,o={0}; int stuck=0,lx=0,ly=0,aim=0,snds=0;
  int last=-1; for(int t=0;t<35*900;t++){ if(getenv("GOD")&&players[0].mo){ players[0].health=100; players[0].mo->health=100; players[0].ammo[0]=50; } rd_GetState(&s); int vv,ss,id; while((id=rd_PollSound(&vv,&ss))) snds++;
    float tx=wp[w][0]*64-23*64, ty=wp[w][1]*64-19*64, dx=tx-s.x, dy=ty-s.y, want=atan2f(dy,dx)*57.2958f, d=want-s.angle; while(d>180)d-=360; while(d<-180)d+=360;
    if(hypotf(dx,dy)<60){ w=(w+1)%nw; } float turn=-d*.25f; if(turn>9)turn=9; if(turn<-9)turn=-9;
    if(t%35==0){ if(abs(s.x-lx)+abs(s.y-ly)<12) stuck=20; lx=s.x; ly=s.y; }
    int focus=(t%50)<26; if(s.locked){ turn=0; aim++; } else aim=0; int fire=aim%14==11; if(fire) rd_Shoot();
    rd_Input(s.locked?0:.9f, stuck>0?(stuck--,.9f):0, focus?turn*.5f:turn, focus, s.camera==3&&s.locked);
    if(t==35*200) rd_SelectCamera(2); if(t==35*260) rd_SelectCamera(3); if(t==35*330) rd_SelectCamera(0); if(t==35*400) rd_SelectCamera(1);
    int g; while((g=rd_Frame())==last); last=g; static int near_=0; if(s.caught!=o.caught) near_=45; if(near_>0){ near_--; if(c>4) save(v[4],t); } if(c>2&&(t%atoi(v[3])==0||s.caught!=o.caught)) save(v[2],t);
    if(s.caught!=o.caught||s.state!=o.state||s.owned!=o.owned) printf("t=%ds caught %d/%d battery %d film %d camera %d owned %x state %d photos %d wp %d\n",t/35,s.caught,s.total,s.battery,s.film,s.camera,s.owned,s.state,s.photos,w);
    o=s; if(s.state) break; }
  extern thinker_t thinkercap; extern void P_MobjThinker(mobj_t*); printf("me %.1f %.1f angle %d wp %d\n",s.x/64.+23,s.y/64.+19,s.angle,w);
  for(thinker_t*th=thinkercap.next;th!=&thinkercap;th=th->next) if(th->function.acp1==(actionf_p1)P_MobjThinker){ mobj_t*m=(mobj_t*)th; double x=m->x/65536./64+23,y=m->y/65536./64+19; if((m->flags&MF_COUNTKILL)) printf("dino type %d at %.1f %.1f awake %d\n",m->type,x,y,m->target!=0); else if((m->flags&MF_SOLID)&&hypot(x-s.x/64.-23,y-s.y/64.-19)<1.6) printf("solid type %d at %.1f %.1f r %d\n",m->type,x,y,m->radius>>16); }
  printf("end: caught %d/%d battery %d film %d state %d time %d sounds %d\n",s.caught,s.total,s.battery,s.film,s.state,s.seconds,snds); return 0; }
