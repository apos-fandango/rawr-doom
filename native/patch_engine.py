#!/usr/bin/env python3
"""One-time changes made to doomgeneric (e257a09) for Rawr Doom. Kept as a record: native/doom already has them applied."""
import re,sys,os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'doom')
def sub(f,a,b,n=1):
    p=f'{D}/{f}'; s=open(p,encoding='latin-1').read(); assert a in s,(f,a); open(p,'w',encoding='latin-1').write(s.replace(a,b,n))
M='/* RAWR */ '
s=open(D+'/g_game.c',encoding='latin-1').read(); i=s.index('void G_BuildTiccmd (ticcmd_t* cmd, int maketic)'); j=s.index('    memset(cmd, 0, sizeof(ticcmd_t));',i); k=j+len('    memset(cmd, 0, sizeof(ticcmd_t));')
s=s[:k]+'\n    '+M+'rd_BuildTiccmd(cmd); return;\n'+s[k:]; s=s.replace('#include "st_stuff.h"','#include "st_stuff.h"\n#include "../rawr/rd_game.h"',1); open(D+'/g_game.c','w',encoding='latin-1').write(s)
sub('p_switch.c','    episode = 1;\n','    '+M+'switchlist[0] = -1; numswitches = 0; return;   // no switches in our levels\n    episode = 1;\n')
sub('r_things.c','    for (i=0, psp=viewplayer->psprites;','    '+M+'return;                    // the camera is drawn by rd_DrawCamera\n    for (i=0, psp=viewplayer->psprites;')
sub('d_main.c','    if (gamestate != wipegamestate)','    '+M+'wipegamestate = gamestate; // no screen melt\n    if (gamestate != wipegamestate)')
sub('d_main.c','#include "st_stuff.h"','#include "st_stuff.h"\n#include "../rawr/rd_game.h"')
sub('d_main.c','    \tR_RenderPlayerView (&players[displayplayer]);','    \t{ R_RenderPlayerView (&players[displayplayer]); rd_DrawCamera (); }')
sub('i_system.c','    // Shutdown. Here might be other errors.','    { extern void rd_Fatal(const char *); rd_Fatal(msgbuf); }   '+M+'\n\n    // Shutdown. Here might be other errors.')
sub('d_main.c','    DEH_printf("M_Init: Init miscellaneous info.\\n");','    rd_SetupInfo();\n    DEH_printf("M_Init: Init miscellaneous info.\\n");')
sub('p_inter.c','    switch (target->type)\n    {\n      case MT_WOLFSS:','    '+M+'return;                    // dinosaurs drop nothing\n    switch (target->type)\n    {\n      case MT_WOLFSS:')
sub('p_inter.c','int	maxammo[NUMAMMO] = {200, 50, 300, 50};','int	maxammo[NUMAMMO] = {99, 50, 300, 50};')
sub('p_inter.c','int	clipammo[NUMAMMO] = {10, 4, 20, 1};','int	clipammo[NUMAMMO] = {4, 4, 20, 1};')
s=open(D+'/s_sound.c',encoding='latin-1').read(); a='    // kill old sound\n    S_StopSound(origin);\n\n    // try to find a channel'; assert a in s
s=s.replace(a,'    '+M+'rd_Sound(sfx_id, volume, sep); return;    // played by the app\n\n'+a,1).replace('#include "p_local.h"','#include "p_local.h"\n#include "../rawr/rd_game.h"',1); open(D+'/s_sound.c','w',encoding='latin-1').write(s)
for a,b in {'GOTSTIM':'A small battery.','GOTMEDINEED':'A big battery, just in time!','GOTMEDIKIT':'A big battery!','GOTCLIP':'A roll of film!','GOTCLIPBOX':'A box of film!','GOTCHAINGUN':'A motor drive! Hold the shutter.','GOTSHOTGUN':'A wide lens! Catches the whole group.'}.items():
    p=D+'/d_englsh.h'; s=open(p,encoding='latin-1').read(); s,n=re.subn(r'#define %s\t+".*"'%a,'#define %s\t"%s"'%(a,b),s); assert n==1,a; open(p,'w',encoding='latin-1').write(s)
s=open(D+'/s_sound.c',encoding='latin-1').read(); i=s.index('{',s.index('void S_ChangeMusic(int musicnum, int looping)')); j=s.index('    if (musicnum',i)
s=s[:j]+'    '+M+'return;    // no music yet\n'+s[j:]; open(D+'/s_sound.c','w',encoding='latin-1').write(s)
import glob
for f,a,b in(('r_plane.c',r'#define MAXVISPLANES\t128','#define MAXVISPLANES\t2048'),('r_defs.h',r'#define MAXDRAWSEGS\t\t256','#define MAXDRAWSEGS\t\t4096'),('r_things.h',r'#define MAXVISSPRITES  \t128','#define MAXVISSPRITES  \t1024'),('r_bsp.c',r'#define MAXSEGS\t\t32','#define MAXSEGS\t\t512'),('r_plane.c',r'#define MAXOPENINGS\tSCREENWIDTH\*64','#define MAXOPENINGS\tSCREENWIDTH*1024'),('deh_misc.h',r'#define DEH_DEFAULT_INITIAL_BULLETS\s+50','#define DEH_DEFAULT_INITIAL_BULLETS 12')):
    s=open(f'{D}/{f}',encoding='latin-1').read(); s,n=re.subn(a,b.replace('\\','\\\\'),s); assert n==1,(f,a); open(f'{D}/{f}','w',encoding='latin-1').write(s)
sub('r_segs.c','	    texturecolumn = rw_offset-FixedMul(finetangent[angle],rw_distance);','	    '+M+'if (angle >= FINEANGLES/2) angle = FINEANGLES/2 - 1;   // Doom read past the table here\n	    texturecolumn = rw_offset-FixedMul(finetangent[angle],rw_distance);')
sub('p_enemy.c','    if (actor->info->meleestate\n','    if (actor->info->meleestate && !rd_Shy(actor)   '+M+'\n')
sub('p_enemy.c','#include "p_local.h"','#include "p_local.h"\n#include "../rawr/rd_game.h"\nint rd_Shy(mobj_t *actor);')
# --- second version: dinosaurs only notice you nearby and give up when you are far away
sub('p_enemy.c','	if (!P_CheckSight (actor, player->mo))\n	    continue;		// out of sight','	'+M+'if (!rd_Notices(actor, player->mo)) continue;\n	if (!P_CheckSight (actor, player->mo))\n	    continue;		// out of sight')
sub('p_enemy.c','    if (actor->reactiontime)\n	actor->reactiontime--;','    '+M+'if (rd_GivesUp(actor)) return;\n    if (actor->reactiontime)\n	actor->reactiontime--;')
sub('p_enemy.c','int rd_Shy(mobj_t *actor);','int rd_Shy(mobj_t *actor); int rd_Notices(mobj_t *actor, mobj_t *player); int rd_GivesUp(mobj_t *actor);')
sub('p_pspr.c','    P_NoiseAlert (player->mo, player->mo);','    '+M+'// photos no longer wake every dinosaur on the map')
# --- third version: the map
sub('p_tick.c','    if (paused)\n	return;','    if (paused || rd_MapOpen())   '+M+'// the game waits while you read the map\n	return;')
sub('p_tick.c','#include "p_local.h"','#include "p_local.h"\n#include "../rawr/rd_game.h"')
sub('r_bsp.c','    sub = &subsectors[num];','    '+M+'rd_SawPlace(num);\n    sub = &subsectors[num];')
sub('r_bsp.c','#include "r_local.h"','#include "r_local.h"\n#include "../rawr/rd_game.h"')
# --- fourth version: three levels, zoom, more cameras
sub('d_main.c','    D_IdentifyVersion();\n    InitGameVersion();' if '    D_IdentifyVersion();\n    InitGameVersion();' in open(D+'/d_main.c',encoding='latin-1').read() else '    D_IdentifyVersion();','    D_IdentifyVersion(); gamemode = registered;   '+M+'// all cameras allowed\n'+('    InitGameVersion();' if '    D_IdentifyVersion();\n    InitGameVersion();' in open(D+'/d_main.c',encoding='latin-1').read() else ''))
sub('r_main.c','			    finetangent[FINEANGLES/4+FIELDOFVIEW/2] );','			    finetangent[FINEANGLES/4+FIELDOFVIEW/2] );\n    { extern fixed_t rd_zoomfix; focallength = FixedMul(focallength, rd_zoomfix); }   '+M+'// telephoto')
sub('r_plane.c','basexscale = FixedDiv (finecosine[angle],centerxfrac);','basexscale = FixedDiv (finecosine[angle],projection);   '+M)
sub('r_plane.c','baseyscale = -FixedDiv (finesine[angle],centerxfrac);','baseyscale = -FixedDiv (finesine[angle],projection);')
sub('r_plane.c','dc_iscale = pspriteiscale>>detailshift;','{ extern fixed_t rd_zoomfix; dc_iscale = FixedDiv(pspriteiscale>>detailshift, rd_zoomfix); }   '+M)
sub('p_inter.c','{99, 50, 300, 50}','{99, 50, 6, 12}'); sub('p_inter.c','{4, 4, 20, 1}','{4, 4, 1, 2}')
s=open(D+'/deh_misc.h',encoding='latin-1').read(); s,n=re.subn(r'#define DEH_DEFAULT_BFG_CELLS_PER_SHOT\s+40','#define DEH_DEFAULT_BFG_CELLS_PER_SHOT 1',s); assert n==1; open(D+'/deh_misc.h','w',encoding='latin-1').write(s)
for a,b in {'GOTROCKET':'Flash bulbs!','GOTCELL':'A sheet of film!','GOTPLASMA':'A telephoto lens! Hold to zoom.','GOTLAUNCHER':'A flash gun! Catches everyone around you.','GOTBFG9000':'A view camera! Slow, but it sees everything.'}.items():
    p=D+'/d_englsh.h'; s=open(p,encoding='latin-1').read(); s,n=re.subn(r'#define %s\s+".*"'%a,'#define %s\t"%s"'%(a,b),s); assert n==1,a; open(p,'w',encoding='latin-1').write(s)
