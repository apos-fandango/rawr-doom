// Plays the level without a screen, finding its own way: ./test_play rawr.wad test_level1.txt [OUTDIR every_n_steps]
// LEVEL=2 plays another level. HELP=1 keeps battery and film full (is the level possible at all?). Without it the player is slow and never dodges.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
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
static int W,H,need,first_slot,first_n; static char g[80][100]; static int dist[80][100];
extern thinker_t thinkercap; extern void P_MobjThinker(mobj_t*);
static char big[80][100];                                      // parked cars and the like
static int open_(int x,int y,int lens,int caught){ if(x<0||y<0||x>=W||y>=H) return 0; char c=g[y][x]; return c!='#'&&!big[y][x]&&!(c=='A'&&(first_slot>=0?!lens:caught<first_n))&&!(c=='B'&&caught<need); }
static int roomy(int x,int y,int lens,int caught){ int n=0; for(int a=-1;a<2;a++) for(int b=-1;b<2;b++) n+=!open_(x+a,y+b,lens,caught); return n; }
static void flood(int tx,int ty,int lens,int caught){ static int q[80*100*40][2]; for(int y=0;y<H;y++) for(int x=0;x<W;x++) dist[y][x]=1<<29; int h=0,t=0; q[t][0]=tx;q[t++][1]=ty;dist[ty][tx]=0;
  while(h<t&&t<80*100*39){ int x=q[h][0],y=q[h++][1]; static const int d[4][2]={{1,0},{-1,0},{0,1},{0,-1}}; for(int i=0;i<4;i++){ int a=x+d[i][0],b=y+d[i][1]; if(!open_(a,b,lens,caught)) continue; int c=dist[y][x]+2+roomy(a,b,lens,caught); if(c<dist[b][a]){ dist[b][a]=c; q[t][0]=a;q[t++][1]=b; } } } }
int main(int c,char**v){ FILE*f=fopen(v[2],"r"); if(!f||fscanf(f,"%d %d %d %d %d\n",&W,&H,&need,&first_slot,&first_n)!=5) return 2; for(int y=0;y<H;y++) if(!fgets(g[y],100,f)) return 2; fclose(f);
  if(getenv("SEED")) srand(atoi(getenv("SEED"))); rd_SetErrorHandler(err); rd_Start(v[1]); int LV=getenv("LEVEL")?atoi(getenv("LEVEL")):1; if(getenv("HARD")) rd_SetDifficulty(atoi(getenv("HARD"))); if(LV>1){ rd_StartLevel(LV,0); int g0=gametic; while(gametic<g0+4) rd_Frame(); } rd_state_t s,o={0}; int last=-1,aim=0,stuck=0,lx=0,ly=0,lens=0,phonewait=0; int kinds[2]={0,0};
  for(int t=0;t<35*700;t++){ player_t*p=&players[0]; if(getenv("HELP")&&p->mo){ p->health=p->mo->health=100; p->ammo[0]=50; p->ammo[am_misl]=5; } rd_GetState(&s); int vv,ss; while(rd_PollSound(&vv,&ss));
    float mx=s.x/64.f+W/2.f,my=s.y/64.f+H/2.f; int cx=(int)mx,cy=(int)my; lens=first_slot>=0&&(s.owned>>first_slot&1); float want=s.angle; int go=0;
    if(p->mo&&cx>0&&cy>0&&cx<W&&cy<H){ // goals: a battery when low, the nearest dinosaur, then lens, motor, boat
      if(t%70==0){ memset(big,0,sizeof big); for(thinker_t*th=thinkercap.next;th!=&thinkercap;th=th->next) if(th->function.acp1==(actionf_p1)P_MobjThinker){ mobj_t*m=(mobj_t*)th; if(!(m->flags&MF_SOLID)||(m->flags&MF_COUNTKILL)||m==p->mo||m->radius<30<<16) continue; float X=(m->x>>16)/64.f+W/2.f,Y=(m->y>>16)/64.f+H/2.f,R=(m->radius>>16)/64.f; for(int y=0;y<H;y++) for(int x=0;x<W;x++) if(fabsf(x+.5f-X)<R+.3f&&fabsf(y+.5f-Y)<R+.3f&&(x!=cx||y!=cy)) big[y][x]=1; } }
      flood(cx,cy,lens,s.caught); int best=1<<28,gx=cx,gy=cy;
      for(thinker_t*th=thinkercap.next;th!=&thinkercap;th=th->next) if(th->function.acp1==(actionf_p1)P_MobjThinker){ mobj_t*m=(mobj_t*)th; int x=(m->x>>16)/64.f+W/2.f,y=(m->y>>16)/64.f+H/2.f; if(x<0||y<0||x>=W||y>=H) continue; int d=dist[y][x]; if(d>=1<<28) continue;
        int k=m->info->doomednum,w=1<<28; if((m->flags&MF_COUNTKILL)&&m->health>0) w=d+40; else if((k==2011||k==2012)&&s.battery<60) w=d/3; else if((k==2007||k==2048)&&s.film<8) w=d/3; else if(((k==2010&&p->ammo[am_misl]<10)||(k==2047&&p->ammo[am_cell]<5))&&d<40) w=d; else if(k>=2001&&k<=2006) w=d+30; if(w<best){ best=w; gx=x; gy=y; } }
      if(best>3000&&s.caught>=need){ for(int y=0;y<H;y++) for(int x=0;x<W;x++) if(g[y][x]=='X'&&dist[y][x]<best){ best=dist[y][x]; gx=x; gy=y; } }
      flood(gx,gy,lens,s.caught); int bx=cx,by=cy; for(int k=0;k<4;k++){ int nx=bx,ny=by; for(int a=-1;a<2;a++) for(int b=-1;b<2;b++) if(open_(bx+a,by+b,lens,s.caught)&&(!a||!b||(open_(bx+a,by,lens,s.caught)&&open_(bx,by+b,lens,s.caught)))&&dist[by+b][bx+a]<dist[ny][nx]){ nx=bx+a; ny=by+b; } bx=nx; by=ny; if(k==1) break; }
      want=atan2f(by+.5f-my,bx+.5f-mx)*57.2958f; go=1; }
    float d=want-s.angle; while(d>180)d-=360; while(d<-180)d+=360; float turn=-d*.25f; if(turn>9)turn=9; if(turn<-9)turn=-9;
    if(t%35==0){ if(abs(s.x-lx)+abs(s.y-ly)<14) stuck=14; lx=s.x; ly=s.y; }
    mobj_t*see=NULL; double sd=1e9; static const float RE[7]={210,350,550,1000,470,320,850}; float reach=RE[s.camera]; int around=0; if(p->mo) for(thinker_t*th=thinkercap.next;th!=&thinkercap;th=th->next) if(th->function.acp1==(actionf_p1)P_MobjThinker){ mobj_t*m=(mobj_t*)th; if(!(m->flags&MF_COUNTKILL)||m->health<=0) continue; double e=hypot((m->x-p->mo->x)/65536.,(m->y-p->mo->y)/65536.); if(e<320&&P_CheckSight(p->mo,m)) around++; if(e<reach&&e<sd&&P_CheckSight(p->mo,m)){ see=m; sd=e; } }
    // a person: needs a moment to react, turns unevenly, sometimes lets go too early, backs off when someone is close
    static mobj_t*who; static int react; int R=getenv("REACT")?atoi(getenv("REACT")):16; if(see!=who){ who=see; react=R+rand()%10; aim=0; }
    if(see&&react>0){ react--; rd_Input(0,0,0,0,0); }
    else if(see){ float w=atan2f((see->y-p->mo->y)/65536.f,(see->x-p->mo->x)/65536.f)*57.2958f-s.angle; while(w>180)w-=360; while(w<-180)w+=360; turn=-w*.10f+((rand()%200)-100)*.012f; if(turn>5)turn=5; if(turn<-5)turn=-5; if(s.locked) aim++; else if(aim>0) aim=0; if(aim==R/2||rand()%90==0){ rd_Shoot(); aim=-R; }
      rd_Input(sd<170?-.7f:0, sd<170?(t/60%2?.4f:-.4f):0, turn, 1, s.camera==4&&fabsf(w)<8); }
    else rd_Input(fabsf(d)<60?1.f:.2f, stuck>0?(stuck--,(t/70%2?.9f:-.9f)):0, turn, 0, 0);
    if(s.camera==5&&around>0&&t%40==0) rd_Shoot(); if(around>2&&(s.owned>>5&1)&&p->ammo[am_misl]>0&&s.camera!=5) rd_SelectCamera(5); if(s.camera==5&&(around==0||p->ammo[am_misl]==0)&&t%50==0) rd_SelectCamera(2);
    if(s.camera==6&&p->ammo[am_cell]>0&&around>1&&t%90==0) rd_Shoot(); if(s.camera==3&&t%200==0) rd_SelectCamera(2); if(s.camera==6&&t%300==0) rd_SelectCamera(2);
    if(s.film==0&&s.camera!=0&&s.camera<5) rd_SelectCamera(0); if(s.film>3&&s.camera==0) rd_SelectCamera(2);
    int q; while((q=rd_Frame())==last); last=q; if(c>4&&t%atoi(v[4])==0) save(v[3],t);
    if(c>4&&s.caught!=o.caught&&(s.caught==2||s.caught==9||s.caught==18||s.caught==24||s.caught==28)){ rd_ToggleMap(1); for(int k=0;k<4;k++){ int l=gametic; while(rd_Frame()==l); } save(v[3],90000+s.caught); rd_ToggleMap(0); }
    if(s.caught!=o.caught||s.state!=o.state||s.owned!=o.owned) printf("t=%ds caught %d/%d battery %d film %d camera %d owned %x state %d photos %d at %.0f,%.0f\n",s.seconds,s.caught,s.total,s.battery,s.film,s.camera,s.owned,s.state,s.photos,mx,my);
    o=s; if(s.state){ if(c>4) save(v[3],99999); break; } }
  if(c>4) for(int k=0;k<s.pictures;k++){ char n[300]; snprintf(n,300,"%s/p%02d.ppm",v[3],k); FILE*q=fopen(n,"wb"); fprintf(q,"P6 %d %d 255\n",RD_ALBUM_W,RD_ALBUM_H); const uint32_t*a=rd_Picture(k); for(int i=0;i<RD_ALBUM_W*RD_ALBUM_H;i++){ fputc(a[i]>>16&255,q); fputc(a[i]>>8&255,q); fputc(a[i]&255,q); } fclose(q); }
  for(thinker_t*th=thinkercap.next;th!=&thinkercap;th=th->next) if(th->function.acp1==(actionf_p1)P_MobjThinker){ mobj_t*m=(mobj_t*)th; if((m->flags&MF_COUNTKILL)&&m->health>0) printf("left: %s at %.1f,%.1f\n","dinosaur",(m->x>>16)/64.+W/2.,(m->y>>16)/64.+H/2.); }
  printf("end: caught %d/%d battery %d film %d state %d time %d photos %d at %.1f,%.1f\n",s.caught,s.total,s.battery,s.film,s.state,s.seconds,s.photos,s.x/64.+W/2.,s.y/64.+H/2.); return 0; }
