// Rawr Doom: the photo game on top of doomgeneric. GPL-2.0-or-later, see LICENSE.
#ifndef RD_GAME_H
#define RD_GAME_H
#include <stdint.h>

// called by the engine
#ifdef __D_STATE__
void rd_BuildTiccmd(ticcmd_t *cmd);
#endif
void rd_SetupInfo(void);
void rd_DrawCamera(void);
void rd_Sound(int sfx, int volume, int sep);
void rd_Fatal(const char *msg);
int rd_MapOpen(void);
void rd_SawPlace(int subsector);
// called by the app
typedef struct { int caught, total, battery, film, camera, owned, state, seconds, locked, photos, x, y, angle, map; } rd_state_t; // state: 0 playing, 1 battery empty, 2 reached the boat
enum { RD_SND_SHUTTER=1, RD_SND_PHONE, RD_SND_WIDE, RD_SND_BURST, RD_SND_RAWR1, RD_SND_RAWR2, RD_SND_RAWR3, RD_SND_TRIKE1, RD_SND_TRIKE2, RD_SND_CAUGHT, RD_SND_BUMP, RD_SND_PICKUP, RD_SND_EMPTY, RD_SND_WON, RD_SND_LOCK, RD_SND_GATE, RD_SND_RAWR4, RD_SND_PAPER };
void rd_Start(const char *wad);
void rd_Input(float forward, float side, float turn_degrees, int focus, int fire_held);
void rd_Shoot(void);                 // one photo
void rd_NextCamera(int dir);
void rd_SelectCamera(int slot);      // 0 phone, 1 camera, 2 wide, 3 burst
void rd_ToggleMap(int open);          // 1 open, 0 close, -1 switch
void rd_Restart(void);
int  rd_Frame(void);                 // runs the game up to now, draws into DG_ScreenBuffer, returns the game step
void rd_GetState(rd_state_t *s);
int  rd_PollSound(int *volume, int *sep);
void rd_SetErrorHandler(void (*fn)(const char *));
#endif
