// Rawr Doom: photo game on top of doomgeneric.
// Copyright (C) 2026 Rawr Doom contributors. GPL-2.0-or-later.
// Built on Doom (C) 1993-1996 id Software, Chocolate Doom (C) 2005-2014 Simon Howard, doomgeneric by ozkl.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "doomdef.h"
#include "doomstat.h"
#include "d_event.h"
#include "d_items.h"
#include "d_main.h"
#include "g_game.h"
#include "i_swap.h"
#include "i_video.h"
#include "info.h"
#include "m_random.h"
#include "p_local.h"
#include "p_spec.h"
#include "r_local.h"
#include "s_sound.h"
#include "sounds.h"
#include "st_stuff.h"
#include "v_patch.h"
#include "w_wad.h"
#include "z_zone.h"
#include "doomgeneric.h"
#include "rd_game.h"

extern thinker_t thinkercap;
void P_MobjThinker(mobj_t *mobj);
void P_SetPsprite(player_t *player, int position, statenum_t stnum);
void A_FaceTarget(mobj_t *actor); void A_Fall(mobj_t *actor); void A_ReFire(player_t *player, pspdef_t *psp);
boolean P_CheckMeleeRange(mobj_t *actor);

#define DEG(a) ((a) * (180.0 / 2147483648.0))      // signed angle_t to degrees
static float in_fwd, in_side, in_turn; static int in_focus, in_hold, in_shoot, in_weapon = -1;
static int flash, review, locktics, photos, caught_n, wontics; static unsigned char caught[32];
static mobj_t *locked; static int bump_until, gates, saidtic;
#define NEED 18                                              // dinosaurs for the last gate; also in tools/build_wad.py
static void (*error_fn)(const char *);

// ------------------------------------------------------------------ sounds: queued for the app
static struct { int id, vol, sep; } q[32]; static int qh, qt;
static void snd(int id, int vol, int sep) { int n = (qh + 1) % 32; if (n == qt) return; q[qh].id = id; q[qh].vol = vol; q[qh].sep = sep; qh = n; }
int rd_PollSound(int *v, int *s) { if (qt == qh) return 0; int id = q[qt].id; *v = q[qt].vol; *s = q[qt].sep; qt = (qt + 1) % 32; return id; }
void rd_Sound(int sfx, int volume, int sep)
{
    int id = 0;
    switch (sfx) {
    case sfx_posit1: id = RD_SND_RAWR1; break; case sfx_posit2: id = RD_SND_RAWR2; break; case sfx_posit3: id = RD_SND_RAWR3; break;
    case sfx_bgsit1: id = RD_SND_TRIKE1; break; case sfx_bgsit2: id = RD_SND_TRIKE2; break;
    case sfx_posact: id = RD_SND_RAWR2; volume /= 2; break; case sfx_bgact: id = RD_SND_TRIKE2; volume /= 2; break;
    case sfx_doropn: case sfx_bdopn: id = RD_SND_GATE; break;
    case sfx_itemup: case sfx_wpnup: id = RD_SND_PICKUP; break;
    default: return;
    }
    snd(id, volume, sep);
}
void rd_SetErrorHandler(void (*fn)(const char *)) { error_fn = fn; }
void rd_Fatal(const char *msg) { if (error_fn) error_fn(msg); }

// ------------------------------------------------------------------ who is in the picture
static double diff_deg(mobj_t *from, mobj_t *to) { return DEG((double)(int)(R_PointToAngle2(from->x, from->y, to->x, to->y) - from->angle)); }
static double dist_u(mobj_t *a, mobj_t *b) { return hypot((a->x - b->x) / 65536.0, (a->y - b->y) / 65536.0); }
static double half_deg(mobj_t *m, double d) { return atan2(m->radius / 65536.0, d) * 57.29578; }
static int sharp(void) { return locked && locktics > 9 + dist_u(players[consoleplayer].mo, locked) / 28; }   // the further away, the longer focusing takes
static int is_dino(thinker_t *th) { return th->function.acp1 == (actionf_p1)P_MobjThinker && (((mobj_t *)th)->flags & MF_COUNTKILL) && ((mobj_t *)th)->health > 0; }
static mobj_t *find(mobj_t *me, double maxdeg, double range)
{
    mobj_t *best = NULL; double bs = 1e9;
    for (thinker_t *th = thinkercap.next; th != &thinkercap; th = th->next) {
        if (!is_dino(th)) continue;
        mobj_t *m = (mobj_t *)th; double d = dist_u(me, m), a = fabs(diff_deg(me, m)) - half_deg(m, d);
        if (a < 0) a = 0;
        if (d > range || a > maxdeg) continue;
        double s = a * 12 + d * .25 - (m == locked ? 60 : 0);        // stay with the one in focus
        if (s < bs && P_CheckSight(me, m)) { bs = s; best = m; }
    }
    return best;
}

// ------------------------------------------------------------------ controls
void rd_Input(float f, float s, float turn, int focus, int hold) { in_fwd = f; in_side = s; in_turn += turn; in_focus = focus; in_hold = hold; }
void rd_Shoot(void) { in_shoot = 4; }
static const int slots[4] = { wp_fist, wp_pistol, wp_shotgun, wp_chaingun };
void rd_SelectCamera(int slot) { if (slot >= 0 && slot < 4) in_weapon = slots[slot]; }
void rd_NextCamera(int dir)
{
    player_t *p = &players[consoleplayer]; int cur = p->pendingweapon != wp_nochange ? p->pendingweapon : p->readyweapon, i = 0;
    while (i < 3 && slots[i] != cur) i++;
    for (int k = 0; k < 4; k++) { i = (i + (dir > 0 ? 1 : 3)) % 4; if (p->weaponowned[slots[i]]) break; }
    in_weapon = slots[i];
}
void rd_BuildTiccmd(ticcmd_t *cmd)
{
    player_t *p = &players[consoleplayer]; mobj_t *me = p->mo; double turn = in_turn; in_turn = 0;
    if (gamestate != GS_LEVEL || !me || p->playerstate != PST_LIVE || wontics) { locked = NULL; return; }
    double slow = in_focus ? .5 : 1.0; mobj_t *t = NULL;
    if (in_focus) {
        t = find(me, 24, p->readyweapon == wp_fist ? 220 : p->readyweapon == wp_shotgun ? 360 : 560);
        if (t) { double d = -diff_deg(me, t), pull = d * .2; if (pull > 3.2) pull = 3.2; if (pull < -3.2) pull = -3.2; turn = turn * .6 + pull; }
    }
    int on = t && fabs(diff_deg(me, t)) < 3.0;
    if (on && t == locked) locktics++; else { locktics = 0; }
    locked = on ? t : NULL;
    static int was; int is = sharp(); if (is && !was) snd(RD_SND_LOCK, 6, 128); was = is;
    cmd->forwardmove = (signed char)(in_fwd * 36 * slow); cmd->sidemove = (signed char)(in_side * 32 * slow);
    cmd->angleturn = (short)(-turn * 182.044);
    int burst = p->readyweapon == wp_chaingun;
    if (in_shoot > 0) { cmd->buttons |= BT_ATTACK; in_shoot--; }
    if (burst && in_hold) cmd->buttons |= BT_ATTACK;
    if (in_weapon >= 0) { if (in_weapon != p->readyweapon && p->weaponowned[in_weapon]) cmd->buttons |= BT_CHANGE | (in_weapon << BT_WEAPONSHIFT); in_weapon = -1; }
}

// ------------------------------------------------------------------ cameras
static void take(mobj_t *me, mobj_t *m, int dmg) { P_DamageMobj(m, NULL, me, dmg); }
static int film(player_t *p) { if (p->ammo[am_clip] <= 0) { snd(RD_SND_EMPTY, 8, 128); return 0; } p->ammo[am_clip]--; photos++; return 1; }
static void single(player_t *p, double deg, double range)
{
    in_shoot = 0; review = 16; mobj_t *m = locked && dist_u(p->mo, locked) < range ? locked : find(p->mo, deg, range);
    if (m) take(p->mo, m, sharp() ? 40 : 20);          // a focused picture counts double
}
void A_RdPhone(player_t *p, pspdef_t *psp) { photos++; snd(RD_SND_PHONE, 8, 128); single(p, 9, 220); }
void A_RdCamera(player_t *p, pspdef_t *psp)
{
    if (!film(p)) return;
    snd(RD_SND_SHUTTER, 8, 128); flash = 4; p->extralight = 2; P_SetPsprite(p, ps_flash, S_PISTOLFLASH); single(p, 6, 560);
}
void A_RdWide(player_t *p, pspdef_t *psp)
{
    if (!film(p)) return;
    snd(RD_SND_WIDE, 8, 128); in_shoot = 0; review = 20; mobj_t *hit[16]; int n = 0;
    for (thinker_t *th = thinkercap.next; th != &thinkercap && n < 16; th = th->next) {
        if (!is_dino(th)) continue;
        mobj_t *m = (mobj_t *)th; if (dist_u(p->mo, m) < 360 && fabs(diff_deg(p->mo, m)) < 36 && P_CheckSight(p->mo, m)) hit[n++] = m;
    }
    for (int i = 0; i < n; i++) take(p->mo, hit[i], hit[i] == locked && sharp() ? 40 : 20);
   
}
void A_RdBurst(player_t *p, pspdef_t *psp)
{
    if (!film(p)) return;
    snd(RD_SND_BURST, 8, 128); mobj_t *m = locked ? locked : find(p->mo, 7, 480); if (m) take(p->mo, m, sharp() ? 20 : 10);
}

// ------------------------------------------------------------------ dinosaurs
int rd_Notices(mobj_t *a, mobj_t *p) { return dist_u(a, p) < 620; }
int rd_GivesUp(mobj_t *a)                                       // too far away: back to standing around
{
    if (!a->target || dist_u(a, a->target) < 1150) { return 0; }
    a->target = NULL; a->threshold = 0; a->state = &states[a->info->spawnstate]; a->tics = 10; a->sprite = a->state->sprite; a->frame = a->state->frame; return 1;
}
int rd_Shy(mobj_t *a) { return a->reactiontime > 0; }          // counts down while it walks
void A_RdBump(mobj_t *a)
{
    if (!a->target) return;
    A_FaceTarget(a);
    if (!P_CheckMeleeRange(a) || leveltime < bump_until || wontics) return;
    bump_until = leveltime + 45;                              // one bump at a time
    int big = a->type == MT_SHOTGUY; unsigned an = a->angle >> ANGLETOFINESHIFT; snd(RD_SND_BUMP, 8, 128);
    a->reactiontime = 26; a->movecount = 24; a->movedir = ((a->angle + ANG180 + ANG45 / 2) >> 29) & 7;   // then it backs off
    P_DamageMobj(a->target, a, a, big ? 14 : 8);
    a->target->momx += FixedMul((big ? 14 : 8) * FRACUNIT, finecosine[an]); a->target->momy += FixedMul((big ? 14 : 8) * FRACUNIT, finesine[an]);
}
void A_RdCaught(mobj_t *a)
{
    if (caught_n < 32) caught[caught_n++] = a->type == MT_SHOTGUY;
    snd(RD_SND_CAUGHT, 8, 128); a->flags |= MF_NOGRAVITY;
}
static void st(int s, int sprite, int frame, int tics, actionf_v act, int next) { states[s].sprite = sprite; states[s].frame = frame; states[s].tics = tics; states[s].action.acv = act; states[s].nextstate = next; }
void rd_SetupInfo(void)
{
    sprnames[SPR_POSS] = "DREX"; sprnames[SPR_SPOS] = "DTRI"; sprnames[SPR_TRE2] = "PALM"; sprnames[SPR_SMIT] = "FERN"; sprnames[SPR_ELEC] = "NEST"; sprnames[SPR_COL1] = "BOAT";
    sprnames[SPR_CLIP] = "FILM"; sprnames[SPR_AMMO] = "FBOX"; sprnames[SPR_STIM] = "BATS"; sprnames[SPR_MEDI] = "BATL"; sprnames[SPR_SHOT] = "LENS"; sprnames[SPR_MGUN] = "MOTR";
    static const int first[2] = { S_POSS_STND, S_SPOS_STND }, spr[2] = { SPR_POSS, SPR_SPOS };
    for (int k = 0; k < 2; k++) {
        int o = first[k], atk = o + (S_POSS_ATK1 - S_POSS_STND), die = o + (S_POSS_DIE1 - S_POSS_STND), xd = o + (S_POSS_XDIE1 - S_POSS_STND), run = o + (S_POSS_RUN1 - S_POSS_STND);
        st(atk, spr[k], 4, 9, (actionf_v)A_FaceTarget, atk + 1); st(atk + 1, spr[k], 5, 7, (actionf_v)A_RdBump, atk + 2); st(atk + 2, spr[k], 4, 30, NULL, run);
        for (int r = 0; r < 8; r++) states[run + r].tics = k ? 2 : 3;
        st(die, spr[k], 7 | FF_FULLBRIGHT, 5, (actionf_v)A_RdCaught, die + 1); st(die + 1, spr[k], 8 | FF_FULLBRIGHT, 5, (actionf_v)A_Fall, die + 2); st(die + 2, spr[k], 9 | FF_FULLBRIGHT, 9, NULL, die + 3);
        st(die + 3, spr[k], 10 | FF_FULLBRIGHT, 12, NULL, die + 4); st(die + 4, spr[k], 11 | FF_FULLBRIGHT, 7, NULL, xd); st(xd, spr[k], 12 | FF_FULLBRIGHT, 6, NULL, S_NULL);
        mobjinfo_t *m = &mobjinfo[k ? MT_SHOTGUY : MT_POSSESSED];
        m->missilestate = S_NULL; m->meleestate = atk; m->xdeathstate = die; m->raisestate = S_NULL; m->painsound = 0; m->deathsound = 0; m->attacksound = 0;
        m->spawnhealth = k ? 80 : 40; m->speed = k ? 11 : 9; m->radius = (k ? 26 : 18) * FRACUNIT; m->painchance = 256; m->seesound = k ? sfx_bgsit1 : sfx_posit1; m->activesound = k ? sfx_bgact : sfx_posact;
    }
    for (int i = 0; i < NUMMOBJTYPES; i++) {
        if (mobjinfo[i].doomednum == 47) mobjinfo[i].flags = 0;                                   // ferns: walk through
        if (mobjinfo[i].doomednum == 30) mobjinfo[i].flags = 0;                                   // the boat
        if (mobjinfo[i].doomednum == 54) mobjinfo[i].radius = 14 * FRACUNIT;
        if (mobjinfo[i].doomednum == 48) mobjinfo[i].radius = 24 * FRACUNIT;
    }
    weaponinfo[wp_shotgun].ammo = am_clip; weaponinfo[wp_shotgun].flashstate = S_NULL;
    st(S_PUNCH1, SPR_PUNG, 0, 1, NULL, S_PUNCH2); states[S_PUNCH2].action.acv = (actionf_v)A_RdPhone;
    states[S_PISTOL1].tics = 1; states[S_PISTOL2].action.acv = (actionf_v)A_RdCamera; states[S_PISTOL3].tics = 12;
    states[S_SGUN1].tics = 1; states[S_SGUN2].action.acv = (actionf_v)A_RdWide;
    states[S_CHAIN1].action.acv = states[S_CHAIN2].action.acv = (actionf_v)A_RdBurst;
}

// ------------------------------------------------------------------ drawing
static void blit(patch_t *p, int x, int y, int bottom)
{
    int w = SHORT(p->width);
    for (int c = 0; c < w; c++) {
        int X = x + c; if (X < 0 || X >= 320) continue;
        column_t *col = (column_t *)((byte *)p + LONG(p->columnofs[c]));
        while (col->topdelta != 0xff) {
            byte *s = (byte *)col + 3; int Y = y + col->topdelta;
            for (int i = 0; i < col->length; i++, Y++) if (Y >= 0 && Y < bottom) I_VideoBuffer[Y * 320 + X] = s[i];
            col = (column_t *)((byte *)col + col->length + 4);
        }
    }
}
static void pic(const char *n, int x, int y) { blit(W_CacheLumpName((char *)n, PU_CACHE), x, y, 200); }
static void px(int x, int y, int c, int x0, int y0, int x1, int y1) { if (x >= x0 && x < x1 && y >= y0 && y < y1 && y < 168) I_VideoBuffer[y * 320 + x] = c; }
static byte scene[320 * 168], shot[90 * 48];
void rd_DrawCamera(void)
{
    player_t *p = &players[consoleplayer]; pspdef_t *w = &p->psprites[ps_weapon];
    if (!p->mo || p->playerstate != PST_LIVE || !w->state) return;
    static const struct { const char *lump; int lx, ly, lw, lh, cw, ch; } cam[4] = {
        { "CAMPHON", 35, 50, 90, 48, 120, 64 }, { "CAMNORM", 50, 64, 70, 44, 104, 65 }, { "CAMWIDE", 50, 64, 70, 44, 264, 166 }, { "CAMBRST", 50, 64, 70, 44, 104, 65 } };
    int k = p->readyweapon == wp_fist ? 0 : p->readyweapon == wp_shotgun ? 2 : p->readyweapon == wp_chaingun ? 3 : 1;
    int bx = (w->sx >> FRACBITS) - 1, by = (w->sy >> FRACBITS) - 32; if (by < 20) { bx /= 2; by /= 2; }
    if (in_focus) { bx = 0; if (by < 20) by = -4; }
    int kick = (k == 3 && w->state == &states[S_CHAIN2]) ? 2 : 0, ox = 75 + bx, oy = 61 + by + kick;
    memcpy(scene, I_VideoBuffer, sizeof scene);
    blit(W_CacheLumpName((char *)(k == 1 && flash >= 3 ? "CAMNFLS" : k == 3 && w->state != &states[S_CHAIN1] && w->state != &states[S_CHAIN2] ? "CAMBRSI" : cam[k].lump), PU_CACHE), ox, oy, 168);
    int lw = cam[k].lw, lh = cam[k].lh, X0 = ox + cam[k].lx, Y0 = oy + cam[k].ly; double cw = cam[k].cw, ch = cam[k].ch;
    if (in_focus && k != 2) { cw *= .8; ch *= .8; }
    double cx = 160, cy = k == 2 ? 84 : 92, x0 = cx - cw / 2, y0 = cy - ch / 2; if (y0 + ch > 168) y0 = 168 - ch;
    int fresh = review <= 0;          // after a photo the screen holds the picture just taken
    for (int y = 0; y < lh; y++) for (int x = 0; x < lw; x++) {
        int sx = (int)(x0 + (x + .5) * cw / lw), sy = (int)(y0 + (y + .5) * ch / lh); if (sx < 0) sx = 0; if (sx > 319) sx = 319; if (sy < 0) sy = 0; if (sy > 167) sy = 167;
        if (fresh) shot[y * 90 + x] = scene[sy * 320 + sx];
        px(X0 + x, Y0 + y, shot[y * 90 + x], 0, 0, 320, 168);
    }
    if (review > 0) { for (int x = 0; x < lw; x++) { px(X0 + x, Y0, 8, 0, 0, 320, 168); px(X0 + x, Y0 + lh - 1, 8, 0, 0, 320, 168); } for (int y = 0; y < lh; y++) { px(X0, Y0 + y, 8, 0, 0, 320, 168); px(X0 + lw - 1, Y0 + y, 8, 0, 0, 320, 168); } return; }
    // focus brackets follow the dinosaurs in the frame: orange = in the picture, green = in focus
    int n = 0;
    for (thinker_t *th = thinkercap.next; th != &thinkercap && n < 6; th = th->next) {
        if (!is_dino(th)) continue;
        mobj_t *m = (mobj_t *)th; double d = dist_u(p->mo, m), a = diff_deg(p->mo, m);
        if (d > (k == 0 ? 220 : k == 2 ? 360 : k == 3 ? 480 : 560) || fabs(a) > (k == 2 ? 36 : 12 + half_deg(m, d)) || !P_CheckSight(p->mo, m)) continue;
        double dep = d * cos(a / 57.29578), sc = 160 / (dep < 16 ? 16 : dep), mx = 160 - tan(a / 57.29578) * 160, zz = (m->z - p->viewz) / 65536.0, h = m->type == MT_SHOTGUY ? 56 : 58;
        double fy = 84 - zz * sc, ty = fy - h * sc, hw = 24 * sc;
        int L = X0 + (int)((mx - hw - x0) * lw / cw), R = X0 + (int)((mx + hw - x0) * lw / cw), U = Y0 + (int)((ty - y0) * lh / ch), B = Y0 + (int)((fy - y0) * lh / ch);
        if (R < X0 + 4 || L > X0 + lw - 4) continue;
        if (L < X0 + 1) L = X0 + 1; if (R > X0 + lw - 2) R = X0 + lw - 2; if (U < Y0 + 1) U = Y0 + 1; if (B > Y0 + lh - 2) B = Y0 + lh - 2; if (B > 166) B = 166; if (R - L < 5 || B - U < 5) continue;
        int c = m == locked && sharp() ? 2 : 1, s = (R - L) / 4; if (s < 2) s = 2; if (s > 6) s = 6; n++;
        for (int i = 0; i < s; i++) { px(L + i, U, c, X0, Y0, X0 + lw, Y0 + lh); px(R - i, U, c, X0, Y0, X0 + lw, Y0 + lh); px(L + i, B, c, X0, Y0, X0 + lw, Y0 + lh); px(R - i, B, c, X0, Y0, X0 + lw, Y0 + lh);
            px(L, U + i, c, X0, Y0, X0 + lw, Y0 + lh); px(R, U + i, c, X0, Y0, X0 + lw, Y0 + lh); px(L, B - i, c, X0, Y0, X0 + lw, Y0 + lh); px(R, B - i, c, X0, Y0, X0 + lw, Y0 + lh); }
    }
}
static int num(const char *f, int v, int x, int y, int adv, int digits)
{
    char b[12], n[12]; snprintf(b, sizeof b, digits == 2 ? "%02d" : "%d", v); for (char *c = b; *c; c++) { snprintf(n, sizeof n, f, *c - '0'); pic(n, x, y); x += adv; } return x;
}
// ------------------------------------------------------------------ gates and the way out
static void say(char *s) { if (leveltime - saidtic < 70 && saidtic) return; saidtic = leveltime; players[consoleplayer].message = s; snd(RD_SND_EMPTY, 6, 128); }
static void check_gates(player_t *p)
{
    static char text[64];
    if (!p->mo || p->playerstate != PST_LIVE || wontics) return;
    if (p->mo->subsector->sector->tag == 3) { wontics = 1; snd(RD_SND_WON, 8, 128); return; }
    for (int g = 1; g <= 2; g++) {
        if (gates & g) continue;
        double best = 1e9;                                      // distance to the middle of the gate
        for (int i = 0; i < numsectors; i++) if (sectors[i].tag == g) best = hypot((sectors[i].soundorg.x - p->mo->x) / 65536.0, (sectors[i].soundorg.y - p->mo->y) / 65536.0);
        if (best > 170) continue;
        int left = NEED - caught_n;
        if (g == 1 ? !p->weaponowned[wp_shotgun] : left > 0) {
            if (g == 1) say("THIS GATE WANTS A WIDE LENS."); else { snprintf(text, sizeof text, left == 1 ? "CATCH ONE MORE DINOSAUR." : "CATCH %d MORE DINOSAURS.", left); say(text); }
            continue;
        }
        line_t l; memset(&l, 0, sizeof l); l.tag = g; EV_DoDoor(&l, vld_open); gates |= g; p->message = g == 1 ? "THE GATE OPENS!" : "THE WAY TO THE BOAT IS OPEN!";
    }
}
static int pal_now = -1;
void ST_Init(void) {}
void ST_Start(void) { flash = review = 0; pal_now = -1; }
boolean ST_Responder(event_t *ev) { return false; }
void ST_Ticker(void)
{
    if (leveltime == 1) { caught_n = photos = wontics = bump_until = gates = saidtic = 0; locked = NULL; }
    if (flash > 0) flash--; if (review > 0) review--;
    if (wontics) wontics++; else check_gates(&players[consoleplayer]);
}
void ST_Drawer(boolean full, boolean refresh)
{
    player_t *p = &players[consoleplayer]; pic("STBAR", 0, 168);
    num("BIGN%d", p->ammo[am_clip] > 99 ? 99 : p->ammo[am_clip], 12, 168, 14, 2);
    int hp = p->health < 0 ? 0 : p->health > 100 ? 100 : p->health, w = (hp * 39 + 99) / 100, c = hp > 50 ? 4 : hp > 25 ? 5 : 6;
    for (int y = 186; y < 195; y++) for (int x = 0; x < w; x++) I_VideoBuffer[y * 320 + 70 + x] = c;
    for (int i = 0, s = caught_n > 6 ? caught_n - 6 : 0; s + i < caught_n && i < 6; i++) pic(caught[s + i] ? "THMTRI" : "THMREX", 122 + i * 23, 175);
    int x = num("SMLN%d", caught_n, 276, 186, 7, 1); pic("SMLSLA", x, 186); num("SMLN%d", totalkills, x + 7, 186, 7, 1);
    int pal = 0; if (p->damagecount) { pal = (p->damagecount + 5) >> 2; if (pal > 8) pal = 8; } else if (p->bonuscount) pal = 13;
    if (flash > 0) pal = 8 + flash - (flash > 3);
    if (pal != pal_now) { pal_now = pal; I_SetPalette((byte *)W_CacheLumpName("PLAYPAL", PU_CACHE) + pal * 768); }
}

// ------------------------------------------------------------------ app side
void rd_GetState(rd_state_t *s)
{
    player_t *p = &players[consoleplayer]; memset(s, 0, sizeof *s); if (gamestate != GS_LEVEL || !p->mo) return;
    s->caught = caught_n; s->total = totalkills; s->battery = p->health; s->film = p->ammo[am_clip]; s->seconds = leveltime / TICRATE; s->photos = photos; s->locked = sharp();
    int cur = p->pendingweapon != wp_nochange ? p->pendingweapon : p->readyweapon;
    for (int i = 0; i < 4; i++) { if (p->weaponowned[slots[i]]) s->owned |= 1 << i; if (slots[i] == cur) s->camera = i; }
    s->state = p->playerstate != PST_LIVE ? 1 : wontics > 20 ? 2 : 0; s->x = p->mo->x >> 16; s->y = p->mo->y >> 16; s->angle = (int)DEG((double)(int)p->mo->angle);
}
void rd_Restart(void) { G_DeferedInitNew(sk_medium, 1, 1); }
void rd_Start(const char *wad)
{
    static char path[1024]; static char *argv[] = { "rawrdoom", "-iwad", path, "-warp", "1", "1", "-skill", "3", "-nogui", NULL }; static int started;
    if (started) return; started = 1; snprintf(path, sizeof path, "%s", wad); doomgeneric_Create(9, argv);
}
int rd_Frame(void) { doomgeneric_Tick(); return gametic; }
