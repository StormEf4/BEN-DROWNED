/**
 * BEN DROWNED: Chaos Mode's people and monsters (BEN_CHAOS, DECISIONS D20).
 *
 * In Chaos Mode every NPC and every enemy in Termina is wrong, all the time, wherever you go. Hooked into the game's
 * own actor update and draw (z_actor.c), so it reaches every one of them without touching any of their code:
 *  - What they are: every NPC's own model is resculpted, each kind its own way (tools/ben/chaos/npcs.py says how; it's
 *    done to the ROM's own meshes as the hack is built, and only with Chaos Mode on). None of that is here.
 *  - How they hold themselves: too tall and too thin, with a film of rot over them, in one of four colours (blood,
 *    char, drowned, corpse), pulsing slowly.
 *  - The people: everyone has a habit of their own, and nobody shares one: ben_chaos_people.inc is all of them, and
 *    how one's made. It's only a pose, put on as they're drawn over the game's own animation (BenPose: turned, bent at
 *    the waist, the head turned, moved or swollen, the arms held out, every joint slithering or shaking), so where the
 *    game thinks they are and which way they face isn't touched: the pirates and the palace guards can still be
 *    sneaked past. A few of them really do come closer while you can't see them. Get one of those right behind you
 *    and it grabs you: a scream, a red flash, half a heart (never the last), and when you turn round it's back where
 *    it belongs. What the game files with the people but isn't anybody (the lottery shop, the gongs, the gold
 *    skulltulas) has no habit, and is left where it is: only the look of it changes.
 *  - The monsters' bodies (Ben_ChaosLimb, hooked into every skeleton the game draws, z_skelanime.c and z_sub_s.c):
 *    everything above the waist far too long, and the neck snapped so the head lies on the shoulder, or cocked, or
 *    swollen half as big again. The head is whichever joint is nearest to where it looks from (its focus), found as
 *    it's drawn and used from the next frame on. They lean and sway, each by its own amount; every so often a spasm
 *    wrenches them about for a few frames, each joint on its own; and (Screen flashes on) once in a long while they're
 *    hanging upside down for a frame.
 *  - What the monsters do: while you can't see them they close in. While you can, they stop dead now and then and just
 *    watch you, and now and then they're suddenly much closer than they were, with a groan.
 * Nobody goes further than a little way from where they belong (people less than monsters), so whoever the game needs
 * you to find is still about where they should be. Nobody goes anywhere while you're talking, in a cutscene, going
 * through a door or playing a minigame, or if it's them you're talking to or have Z-targeted, or on BEN's own file.
 * In a cutscene they stand the way the game has them. None of it can kill Link. BEN and the visitors from other
 * stories are left as they are: they're bad enough already.
 */

#include "ben/ben.h"
#include "global.h"
#include "z64speed_meter.h"

#define CHAOS_PERSON_LEASH 450.0f   // nobody goes further than this from where they belong
#define CHAOS_MONSTER_CHANCE 0.025f // a monster out of sight: this likely, each frame (~2 s)
#define CHAOS_MONSTER_STEP 90.0f
#define CHAOS_MONSTER_NEAREST 150.0f
#define CHAOS_MONSTER_LEASH 900.0f
#define CHAOS_LUNGE_CHANCE 0.004f // a monster in plain view, between these: this likely it's suddenly closer (~12 s)
#define CHAOS_LUNGE_NEAR 220.0f
#define CHAOS_LUNGE_FAR 600.0f
#define CHAOS_LUNGE 110.0f
#define CHAOS_STARE_CHANCE 0.006f  // a monster in plain view: this likely it stops dead and watches you (~8 s)
#define CHAOS_STARE 8              // for this long
#define CHAOS_STARE_RANGE 12       // plus up to this much more
#define CHAOS_GRAB_DIST 75.0f      // a person this close behind you
#define CHAOS_GRAB_HIGH 50.0f      // and about level with you
#define CHAOS_GRAB_CHANCE 0.02f    // grabs you, this likely each frame
#define CHAOS_GRAB_WAIT 400        // and then nobody can for this long (20 s)
#define CHAOS_GRAB_DAMAGE 0x08     // half a heart
#define CHAOS_FLASH 3              // the red flash lasts this long (Screen flashes on)
#define CHAOS_STEP_HIGHEST 60.0f   // a step can go this far up or down, no more
#define CHAOS_TINT_FAR 1400        // the rot: lower is stronger (the game's hit flash goes 1700-4500)
#define CHAOS_TINT_FAR_PEOPLE 2800 // less on the people, not to hide what's been done to them
#define CHAOS_TINT_PULSE 300       // and it pulses this much either way
#define CHAOS_STRETCH_Y 1.15f      // too tall
#define CHAOS_STRETCH_XZ 0.9f      // and too thin
#define CHAOS_LEAN 0x400           // leaning up to this far
#define CHAOS_SWAY 0x200           // swaying this much more
#define CHAOS_SPASM_EVERY 70       // a spasm at least this often
#define CHAOS_SPASM_RANGE 120      // plus up to this much (each one its own)
#define CHAOS_SPASM 6              // lasting this long
#define CHAOS_SPASM_ROLL 0x2400    // wrenched this far
#define CHAOS_SPASM_PITCH 0x1800
#define CHAOS_HANG_EVERY 467 // upside down for a moment, once in this long (Screen flashes on)
#define CHAOS_HANG 2
#define CHAOS_LONG 1.45f // every bone that starts above this (of its height) is this much longer
#define CHAOS_LONG_FROM 0.5f
#define CHAOS_LIMB_SPASM 0x1800 // in a spasm each joint jerks up to half this far, on its own
#define CHAOS_HEAD_ABOVE 0.1f   // the head: the joint nearest its focus, no more than this (of its height) above it
#define CHAOS_HEAD_COCK 0x1400  // cocked up to this far, either way
#define CHAOS_HEAD_SNAP 0x3800  // the neck snapped
#define CHAOS_HEAD_SWELL 1.6f   // swollen
#define CHAOS_HEADS 32          // whose head is which, remembered for this many of them

typedef enum BenChaosHead {
    /* 0 */ CHAOS_HEAD_COCKED, // all people
    /* 1 */ CHAOS_HEAD_SNAPPED,
    /* 2 */ CHAOS_HEAD_SWOLLEN
} BenChaosHead;

typedef struct BenChaosHeadEntry {
    /* 0x0 */ Actor* actor;
    /* 0x4 */ s16 limb;
} BenChaosHeadEntry;

/**
 * How one of the people is standing, over whatever its own animation is doing. (The s16s first, then the f32s:
 * Ben_ChaosEase goes through them in one go.)
 */
typedef struct BenPose {
    /* 0x00 */ Vec3s turn;  // the whole of them, about their feet
    /* 0x06 */ Vec3s head;  // about the neck
    /* 0x0C */ Vec3s waist; // everything above it
    /* 0x12 */ s16 shake;   // every joint, at random, up to this far (not eased)
    /* 0x14 */ s16 wave;    // every joint, one after the other (not eased)
    /* 0x18 */ Vec3f at;    // seen this far from where they are
    /* 0x24 */ Vec3f size;
    /* 0x30 */ Vec3f headAt; // the head, off its neck (in 60ths of how tall they are)
    /* 0x3C */ f32 headSize;
    /* 0x40 */ f32 gap;       // every bone this much further from the last
    /* 0x44 */ f32 reach[2];  // each arm (right, left): how much of it is held as `arm` says
    /* 0x4C */ Vec3f arm[2];  // to the elbow: out to its own side, up, forwards
    /* 0x64 */ Vec3f fore[2]; // and from it
} BenPose;                    // size = 0x7C

#define POSE_ANGLES 9
#define POSE_REALS 25

/**
 * Which of a skeleton's joints is what (as Ben_ChaosLimb counts them, from 1; 0 for none). The head is the joint that
 * all of it hangs from, not only the part with the face on: a hat, a veil or an eye on a joint of its own has to go
 * with it.
 */
typedef struct BenBones {
    /* 0x0 */ s16 object;
    /* 0x2 */ u8 head;
    /* 0x3 */ u8 waist;
    /* 0x4 */ u8 arms[2][3]; // right, left: shoulder, elbow, hand
    /* 0xA */ s16 tall;      // in the model's units
} BenBones;                  // size = 0xC

struct BenHabit;

/**
 * What one of the people has on its mind, from frame to frame.
 */
typedef struct BenMind {
    /* 0x000 */ Actor* actor;
    /* 0x004 */ PlayState* play;
    /* 0x008 */ struct BenHabit* habit;
    /* 0x00C */ BenBones* bones;
    /* 0x010 */ s32 used; // the last frame anything was asked of it
    /* 0x014 */ s16 id;
    /* 0x016 */ s16 object;
    // For its habit to read
    /* 0x018 */ s32 t;       // frames, from a different start for each of them
    /* 0x01C */ u32 hash;    // its own number, the same every time you come back
    /* 0x020 */ f32 dist;    // to you
    /* 0x024 */ f32 tall;    // how tall it is
    /* 0x028 */ s16 yaw;     // you, from the way it's facing
    /* 0x02A */ s16 watched; // how long it's been in sight, or 0
    /* 0x02C */ s16 alone;   // how long it hasn't, or 0
    /* 0x02E */ u8 seen;     // it's in sight
    /* 0x02F */ u8 free;     // nothing else has you (Ben_ChaosBusy)
    /* 0x030 */ u8 moves;    // and it may go somewhere
                             // For its habit to use as it likes
    /* 0x032 */ s16 timer;   // (counts down)
    /* 0x034 */ s16 mode;
    /* 0x036 */ s16 spin;
    /* 0x038 */ f32 a;
    // For its habit to set
    /* 0x03C */ f32 ease; // how quickly it goes from one pose to the next (1: at once)
    /* 0x040 */ f32 waveSpeed;
    /* 0x044 */ f32 wavePhase;
    // What it has that the others with its habit don't
    /* 0x048 */ s16 tic;
    // How it's being drawn
    /* 0x04A */ s16 facing; // the way the game had it, last frame
    /* 0x04C */ BenPose pose;
    /* 0x0C8 */ Vec3f bone[2][2]; // which way each arm's two bones lie in their own joints' space, as last seen
} BenMind;                        // size = 0xF8

typedef void (*HabitFunc)(BenMind* h, BenPose* p);

#define CHAOS_MINDS 40

static BenMind sChaosMinds[CHAOS_MINDS];
static s32 sChaosClock = 0; // frames, whatever the scene

// The one of the people being drawn (or NULL), the frame it's in, and that the other way
static BenMind* sChaosMind = NULL;
static MtxF sChaosBody;
static MtxF sChaosBodyInv;
static MtxF sChaosArm[2]; // the last arm bone drawn on each side

static s16 sChaosGrabWait = 0;
static s16 sChaosFlash = 0;

static BenChaosHeadEntry sChaosHeads[CHAOS_HEADS];
static s32 sChaosHeadNext = 0;

// The one being drawn: its skeleton's joints go through Ben_ChaosLimb
static Actor* sChaosDrawing = NULL;
static f32 sChaosHeight;      // how tall it is (to its focus)
static s32 sChaosSpasm;       // in a spasm this frame
static s32 sChaosHeadLimb;    // its head, as found last frame (-1: not yet)
static s32 sChaosNearest;     // this frame's: the joint nearest its focus
static f32 sChaosNearestDist; // (squared)

// What they've rotted to: blood, char, drowned, corpse
static Color_RGB8 sChaosRot[] = {
    { 70, 0, 4 },
    { 8, 6, 10 },
    { 24, 46, 64 },
    { 80, 86, 60 },
};

/**
 * Each one's own number, so each has its own lean, colour and spasms, and keeps them.
 */
static u32 Ben_ChaosHash(Actor* actor) {
    return ((u32)actor >> 4) * 2654435761u;
}

/**
 * And one that's still the same when you come back: from who it is and where it belongs.
 */
static u32 Ben_ChaosWho(Actor* actor) {
    u32 who = ((u32)(u16)actor->id << 16) | (u16)actor->params;

    who = (who * 2654435761u) ^ (u32)(s32)actor->home.pos.x;
    who = (who * 2654435761u) ^ (u32)(s32)actor->home.pos.z;
    return (who * 2654435761u) ^ (who >> 15);
}

static s32 Ben_ChaosHeadKind(Actor* actor) {
    if (actor->category == ACTORCAT_NPC) {
        return CHAOS_HEAD_COCKED;
    }
    return (Ben_ChaosHash(actor) >> 24) % 3;
}

static s32 Ben_ChaosSpasming(Actor* actor, s32 frame) {
    u32 hash = Ben_ChaosHash(actor);
    s32 every = CHAOS_SPASM_EVERY + ((hash >> 8) % CHAOS_SPASM_RANGE);

    return ((frame + (hash >> 16)) % every) < CHAOS_SPASM;
}

static s32 Ben_ChaosAffects(Actor* actor) {
    if ((actor->category != ACTORCAT_NPC) && (actor->category != ACTORCAT_ENEMY) && (actor->id != ACTOR_EN_HG) &&
        (actor->id != ACTOR_EN_INVADEPOH) && (actor->id != ACTOR_EN_INVADEPOH_DEMO)) {
        return false; // (Pamela's father, and Romani and her cows at night, are people the game counts as scenery)
    }
    if ((actor->id >= ACTOR_EN_BEN) && (actor->id <= ACTOR_EN_BEN_SLEEP)) {
        return false; // BEN, and the visitors
    }
    return (gSaveContext.gameMode == GAMEMODE_NORMAL) && !(BEN_BOOT_SAVE && Ben_IsBootFile());
}

/**
 * Whether something else has Link: a conversation, a cutscene, a door, a minigame, a song.
 */
static s32 Ben_ChaosBusy(PlayState* play) {
    Player* player = GET_PLAYER(play);
    s32 i;

    if ((play->msgCtx.msgMode != MSGMODE_NONE) || (play->csCtx.state != CS_STATE_IDLE) ||
        (play->transitionTrigger != TRANS_TRIGGER_OFF) || (play->transitionMode != TRANS_MODE_OFF) ||
        (player->stateFlags1 & (PLAYER_STATE1_TALKING | PLAYER_STATE1_DEAD)) ||
        (player->csAction != PLAYER_CSACTION_NONE) || Ben_IsMelodyPlaying()) {
        return true;
    }
    for (i = 0; i < TIMER_ID_MAX; i++) {
        if ((i != TIMER_ID_MOON_CRASH) && (i != TIMER_ID_ENV_HAZARD) &&
            (gSaveContext.timerStates[i] != TIMER_STATE_OFF)) {
            return true;
        }
    }
    return false;
}

/**
 * Whether it's on screen (as of the last frame drawn).
 */
static s32 Ben_ChaosInView(Actor* actor) {
    f32 invW = (actor->projectedW > 1.0f) ? (1.0f / actor->projectedW) : 1.0f;

    return (actor->projectedPos.z > 0.0f) && (fabsf(actor->projectedPos.x * invW) < 1.1f) &&
           (fabsf(actor->projectedPos.y * invW) < 1.1f);
}

/**
 * Puts it at `to`, if there's ground there, nothing between there and `from`, and it isn't further from where it
 * belongs than `leash`. Returns true if it went.
 */
static s32 Ben_ChaosPut(PlayState* play, Actor* actor, Vec3f* from, Vec3f* to, f32 leash) {
    Vec3f a = *from;
    Vec3f b = *to;
    Vec3f hitPos;
    CollisionPoly* poly;
    s32 bgId;
    f32 floorY;

    if (Math_Vec3f_DistXZ(&b, &actor->home.pos) > leash) {
        return false;
    }
    a.y += 40.0f;
    b.y += 40.0f;
    if (BgCheck_EntityLineTest1(&play->colCtx, &a, &b, &hitPos, &poly, true, false, false, true, &bgId)) {
        return false; // a wall
    }
    b.y += 40.0f;
    floorY = BgCheck_EntityRaycastFloor3(&play->colCtx, &poly, &bgId, &b);
    if ((floorY == BGCHECK_Y_MIN) || (fabsf(floorY - to->y) > CHAOS_STEP_HIGHEST)) {
        return false; // a drop, a ledge or water
    }
    b.y = floorY;
    actor->world.pos = b;
    actor->prevPos = b;
    return true;
}

/**
 * Moves it `step` that way.
 */
static s32 Ben_ChaosStep(PlayState* play, Actor* actor, s16 yaw, f32 step, f32 leash) {
    Vec3f to = actor->world.pos;

    to.x += Math_SinS(yaw) * step;
    to.z += Math_CosS(yaw) * step;
    return Ben_ChaosPut(play, actor, &actor->world.pos, &to, leash);
}

/**
 * Moves it up to `step` towards you, no nearer than `nearest`.
 */
static s32 Ben_ChaosCloser(PlayState* play, Actor* actor, f32 step, f32 nearest, f32 leash) {
    step = CLAMP_MAX(step, actor->xzDistToPlayer - nearest);
    return (step >= 10.0f) && Ben_ChaosStep(play, actor, actor->yawTowardsPlayer, step, leash);
}

/**
 * A person right behind you has you.
 */
static void Ben_ChaosGrab(PlayState* play, Actor* actor) {
    Player* player = GET_PLAYER(play);

    Actor_PlaySfx(actor, NA_SE_EN_HALF_REDEAD_SCREAME);
    if (gSaveContext.save.saveInfo.playerData.health > 0x10) {
        gSaveContext.save.saveInfo.playerData.health =
            CLAMP_MIN(gSaveContext.save.saveInfo.playerData.health - CHAOS_GRAB_DAMAGE, 0x10);
    }
    Player_PlaySfx(player, NA_SE_VO_LI_DAMAGE_S + player->ageProperties->voiceSfxIdOffset);
    func_800B8D98(play, actor, 8.0f, actor->yawTowardsPlayer, 6.0f); // thrown away from it
    Rumble_Request(0.0f, 255, 20, 150);
    if (BEN_FLASHES) {
        Play_FillScreen(play, true, 120, 0, 0, 160);
        sChaosFlash = CHAOS_FLASH;
    }
    // and when you turn round, it's back where it belongs
    actor->world.pos = actor->home.pos;
    actor->prevPos = actor->home.pos;
    sChaosGrabWait = CHAOS_GRAB_WAIT;
}

#include "ben_chaos_people.inc"

static BenBones sChaosBones[] = {
    { OBJECT_AH, 7, 2, { { 5, 6, 0 }, { 3, 4, 0 } }, 6909 },
    { OBJECT_AHG, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 6091 },
    { OBJECT_AL, 16, 2, { { 5, 6, 7 }, { 8, 9, 10 } }, 6265 },
    { OBJECT_AN1, 9, 2, { { 6, 7, 8 }, { 3, 4, 5 } }, 6449 },
    { OBJECT_AND, 17, 2, { { 7, 8, 9 }, { 4, 5, 6 } }, 6840 },
    { OBJECT_ANI, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 6110 },
    { OBJECT_AOB, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 7433 },
    { OBJECT_AZ, 5, 4, { { 0, 0, 0 }, { 0, 0, 0 } }, 5950 },
    { OBJECT_BAI, 9, 8, { { 16, 18, 19 }, { 10, 12, 13 } }, 7867 },
    { OBJECT_BAL, 22, 4, { { 10, 12, 13 }, { 17, 19, 20 } }, 5485 },
    { OBJECT_BBA, 7, 5, { { 14, 16, 17 }, { 10, 12, 13 } }, 4778 },
    { OBJECT_BG, 5, 4, { { 10, 12, 13 }, { 6, 8, 9 } }, 6619 },
    { OBJECT_BJI, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 5945 },
    { OBJECT_BJT, 6, 1, { { 0, 0, 0 }, { 0, 0, 0 } }, 2082 },
    { OBJECT_BOJ, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 6158 },
    { OBJECT_CNE, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 6307 },
    { OBJECT_COW, 2, 1, { { 0, 0, 0 }, { 0, 0, 0 } }, 7096 },
    { OBJECT_CS, 17, 8, { { 12, 13, 15 }, { 9, 10, 11 } }, 3246 },
    { OBJECT_DAI, 10, 9, { { 13, 14, 15 }, { 16, 17, 18 } }, 5292 },
    { OBJECT_DAIKU, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 7386 },
    { OBJECT_DNJ, 9, 9, { { 10, 11, 12 }, { 22, 23, 24 } }, 7425 },
    { OBJECT_DNK, 2, 1, { { 0, 0, 0 }, { 0, 0, 0 } }, 4566 },
    { OBJECT_DNO, 9, 9, { { 10, 13, 16 }, { 23, 26, 29 } }, 5524 },
    { OBJECT_DNQ, 12, 4, { { 8, 9, 10 }, { 5, 6, 7 } }, 5849 },
    { OBJECT_DNS, 2, 1, { { 0, 0, 0 }, { 0, 0, 0 } }, 8093 },
    { OBJECT_DNT, 9, 1, { { 13, 14, 15 }, { 18, 19, 20 } }, 7278 },
    { OBJECT_DOG, 4, 3, { { 0, 0, 0 }, { 0, 0, 0 } }, 3797 },
    { OBJECT_DS2N, 18, 11, { { 15, 16, 17 }, { 12, 13, 14 } }, 6995 },
    { OBJECT_DT, 12, 2, { { 7, 8, 9 }, { 4, 5, 6 } }, 8281 },
    { OBJECT_FISH, 8, 1, { { 5, 6, 7 }, { 2, 3, 4 } }, 7807 },
    { OBJECT_FR, 3, 2, { { 13, 14, 15 }, { 10, 11, 12 } }, 1377 },
    { OBJECT_FSN, 15, 8, { { 9, 10, 11 }, { 12, 13, 14 } }, 6698 },
    { OBJECT_FU, 14, 8, { { 11, 12, 13 }, { 9, 10, 0 } }, 7363 },
    { OBJECT_GE1, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 6193 },
    { OBJECT_GELDB, 3, 2, { { 7, 8, 10 }, { 12, 13, 15 } }, 7307 },
    { OBJECT_GG, 4, 2, { { 7, 8, 9 }, { 11, 12, 13 } }, 9799 },
    { OBJECT_GIANT, 1, 1, { { 13, 14, 15 }, { 9, 10, 11 } }, 8037 },
    { OBJECT_GK, 17, 9, { { 13, 14, 15 }, { 10, 11, 12 } }, 5964 },
    { OBJECT_GLA, 3, 2, { { 12, 13, 14 }, { 7, 8, 10 } }, 5665 },
    { OBJECT_HARFGIBUD, 10, 3, { { 7, 8, 9 }, { 4, 5, 6 } }, 6583 },
    { OBJECT_HS, 8, 1, { { 5, 6, 7 }, { 2, 3, 4 } }, 5903 },
    { OBJECT_IKN_DEMO, 1, 1, { { 0, 0, 0 }, { 0, 0, 0 } }, 1520 },
    { OBJECT_IN, 16, 9, { { 13, 14, 15 }, { 10, 11, 12 } }, 6302 },
    { OBJECT_IN2, 16, 9, { { 13, 14, 15 }, { 10, 11, 12 } }, 6965 },
    { OBJECT_JG, 17, 4, { { 12, 13, 15 }, { 6, 7, 9 } }, 8896 },
    { OBJECT_JS, 12, 5, { { 9, 10, 11 }, { 6, 7, 8 } }, 4916 },
    { OBJECT_KA, 4, 3, { { 12, 14, 15 }, { 18, 20, 21 } }, 7651 },
    { OBJECT_KBT, 9, 8, { { 16, 17, 19 }, { 12, 14, 15 } }, 1920 },
    { OBJECT_KGY, 11, 10, { { 19, 21, 22 }, { 14, 16, 17 } }, 13010 },
    { OBJECT_KITAN, 3, 2, { { 0, 0, 0 }, { 0, 0, 0 } }, 3674 },
    { OBJECT_MA1, 14, 13, { { 20, 21, 22 }, { 17, 18, 19 } }, 4504 },
    { OBJECT_MA2, 9, 2, { { 6, 7, 8 }, { 3, 4, 5 } }, 6010 },
    { OBJECT_MK, 11, 9, { { 6, 7, 8 }, { 3, 4, 5 } }, 5105 },
    { OBJECT_MM, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 7064 },
    { OBJECT_MNK, 3, 2, { { 8, 9, 10 }, { 11, 12, 13 } }, 2122 },
    { OBJECT_MS, 5, 1, { { 0, 0, 0 }, { 2, 3, 4 } }, 2868 },
    { OBJECT_MU, 9, 1, { { 12, 14, 15 }, { 16, 18, 19 } }, 6579 },
    { OBJECT_NB, 5, 4, { { 0, 0, 0 }, { 0, 0, 0 } }, 4979 },
    { OBJECT_OF1D_MAP, 17, 10, { { 14, 15, 16 }, { 11, 12, 13 } }, 3441 },
    { OBJECT_OB, 10, 3, { { 7, 8, 9 }, { 4, 5, 6 } }, 4411 },
    { OBJECT_OSN, 11, 3, { { 7, 8, 9 }, { 4, 5, 6 } }, 7974 },
    { OBJECT_OT, 3, 2, { { 0, 0, 0 }, { 0, 0, 0 } }, 1045 },
    { OBJECT_OWL, 3, 2, { { 0, 0, 0 }, { 0, 0, 0 } }, 3567 },
    { OBJECT_PAMERA, 9, 2, { { 6, 7, 8 }, { 3, 4, 5 } }, 3133 },
    { OBJECT_PS, 7, 2, { { 0, 0, 0 }, { 0, 0, 0 } }, 7723 },
    { OBJECT_RSN, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 5977 },
    { OBJECT_RU2, 21, 10, { { 16, 17, 18 }, { 11, 12, 13 } }, 6226 },
    { OBJECT_RZ, 11, 10, { { 17, 18, 19 }, { 14, 15, 16 } }, 6587 },
    { OBJECT_SDN, 16, 9, { { 13, 14, 15 }, { 10, 11, 12 } }, 7448 },
    { OBJECT_SHN, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 9801 },
    { OBJECT_SKB, 11, 10, { { 13, 14, 15 }, { 16, 17, 18 } }, 5365 },
    { OBJECT_SSH, 5, 2, { { 0, 0, 0 }, { 0, 0, 0 } }, 1836 },
    { OBJECT_STH, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 5149 },
    { OBJECT_STK, 17, 9, { { 13, 14, 15 }, { 10, 11, 12 } }, 3992 },
    { OBJECT_TAB, 9, 8, { { 16, 18, 19 }, { 10, 12, 13 } }, 6152 },
    { OBJECT_TEST3, 11, 10, { { 17, 18, 19 }, { 14, 15, 16 } }, 1480 },
    { OBJECT_TK, 16, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 5538 },
    { OBJECT_TORYO, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 6667 },
    { OBJECT_TRO, 1, 1, { { 0, 0, 0 }, { 0, 0, 0 } }, 1412 },
    { OBJECT_TRT, 21, 8, { { 0, 0, 0 }, { 0, 0, 0 } }, 7776 },
    { OBJECT_TRU, 21, 8, { { 0, 0, 0 }, { 0, 0, 0 } }, 7776 },
    { OBJECT_TSN, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 6891 },
    { OBJECT_UM, 13, 12, { { 18, 19, 20 }, { 15, 16, 17 } }, 12244 },
    { OBJECT_YB, 11, 10, { { 17, 18, 19 }, { 14, 15, 16 } }, 6733 },
    { OBJECT_ZL1, 17, 10, { { 14, 15, 16 }, { 11, 12, 13 } }, 4659 },
    { OBJECT_ZM, 11, 10, { { 15, 16, 17 }, { 12, 13, 14 } }, 3766 },
    { OBJECT_ZO, 15, 8, { { 12, 13, 14 }, { 9, 10, 11 } }, 6591 },
    { OBJECT_ZOB, 9, 8, { { 15, 16, 17 }, { 18, 19, 21 } }, 6278 },
    { OBJECT_ZOD, 3, 2, { { 7, 8, 9 }, { 4, 5, 6 } }, 7926 },
    { OBJECT_ZOG, 9, 8, { { 18, 19, 20 }, { 13, 14, 16 } }, 6383 },
    { OBJECT_ZOS, 9, 8, { { 15, 16, 17 }, { 12, 13, 14 } }, 5372 },
    { OBJECT_ZOV, 12, 11, { { 13, 14, 15 }, { 18, 19, 20 } }, 6202 },
};

static void Ben_ChaosNeutral(BenPose* pose) {
    bzero(pose, sizeof(BenPose));
    pose->size.x = pose->size.y = pose->size.z = 1.0f;
    pose->headSize = 1.0f;
    pose->gap = 1.0f;
}

/**
 * One of the people's mind, or NULL if it isn't one of the people.
 */
static BenMind* Ben_ChaosMind(PlayState* play, Actor* actor) {
    BenMind* mind = NULL;
    BenMind* oldest = &sChaosMinds[0];
    s32 taken = 0;
    s16 object = (actor->objectSlot >= 0) ? play->objectCtx.slots[actor->objectSlot].id : 0;
    s32 i;

    for (i = 0; i < CHAOS_MINDS; i++) {
        if ((sChaosMinds[i].actor == actor) && (sChaosMinds[i].id == actor->id) &&
            ((sChaosClock - sChaosMinds[i].used) < 40)) {
            mind = &sChaosMinds[i];
            break;
        }
        if (sChaosMinds[i].used < oldest->used) {
            oldest = &sChaosMinds[i];
        }
    }
    if (mind != NULL) {
        mind->used = sChaosClock;
        if ((mind->habit != NULL) || (mind->object == object)) {
            return (mind->habit != NULL) ? mind : NULL;
        }
        // Some only say which object is theirs once they've started
    }
    if ((object <= 0) || (actor->init != NULL)) {
        return NULL; // not here yet
    }
    if (mind == NULL) {
        mind = oldest;
    }
    bzero(mind, sizeof(BenMind));
    mind->actor = actor;
    mind->id = actor->id;
    mind->object = object;
    mind->used = sChaosClock;
    mind->hash = Ben_ChaosWho(actor);
    mind->facing = actor->shape.rot.y;
    Ben_ChaosNeutral(&mind->pose);
    for (i = 0; i < ARRAY_COUNT(sHabits); i++) {
        if ((sHabits[i].object == object) && ((sHabits[i].actor == ANYONE) || (sHabits[i].actor == actor->id))) {
            mind->habit = &sHabits[i];
            break;
        }
    }
    for (i = 0; i < ARRAY_COUNT(sChaosBones); i++) {
        if (sChaosBones[i].object == object) {
            mind->bones = &sChaosBones[i];
            break;
        }
    }
    if (mind->bones == NULL) {
        mind->habit = NULL;
    }
    // A tic that nobody else here with the same habit has
    mind->tic = mind->hash % TIC_MAX;
    for (i = 0; (mind->habit != NULL) && (i < CHAOS_MINDS); i++) {
        if ((&sChaosMinds[i] != mind) && (sChaosMinds[i].habit == mind->habit) && (sChaosMinds[i].tic == mind->tic) &&
            ((sChaosClock - sChaosMinds[i].used) < 40) && (taken < TIC_MAX)) {
            mind->tic = (mind->tic + 1) % TIC_MAX;
            taken++;
            i = -1; // from the first again
        }
    }
    return (mind->habit != NULL) ? mind : NULL;
}

/**
 * From the pose it's in towards the one it wants.
 */
static void Ben_ChaosEase(BenPose* pose, BenPose* want, f32 ease) {
    s16* angle = &pose->turn.x;
    s16* wantAngle = &want->turn.x;
    f32* real = &pose->at.x;
    f32* wantReal = &want->at.x;
    s32 i;

    for (i = 0; i < POSE_ANGLES; i++) {
        angle[i] += (s16)((s16)(wantAngle[i] - angle[i]) * ease);
    }
    for (i = 0; i < POSE_REALS; i++) {
        real[i] += (wantReal[i] - real[i]) * ease;
    }
    pose->shake = want->shake;
    pose->wave = want->wave;
}

/**
 * One of the people, once a frame: what it's doing now.
 */
static void Ben_ChaosPerson(PlayState* play, BenMind* mind, s32 busy) {
    Player* player = GET_PLAYER(play);
    Actor* actor = mind->actor;
    s32 talking = (actor == player->talkActor) && (player->stateFlags1 & PLAYER_STATE1_TALKING);
    s16 turned = actor->shape.rot.y - mind->facing;
    BenPose want;

    mind->play = play;
    mind->t = sChaosClock + (mind->hash >> 22);
    mind->dist = actor->xzDistToPlayer;
    mind->tall = mind->bones->tall * actor->scale.y;
    mind->yaw = actor->yawTowardsPlayer - actor->shape.rot.y;
    mind->seen = Ben_ChaosInView(actor);
    mind->watched = mind->seen ? CLAMP_MAX(mind->watched + 1, 10000) : 0;
    mind->alone = mind->seen ? 0 : CLAMP_MAX(mind->alone + 1, 10000);
    mind->free = !busy;
    mind->moves = !busy && !(mind->habit->flags & HABIT_STAYS) && !actor->isLockedOn && (actor != player->talkActor) &&
                  (actor->gravity < 0.0f) && (actor->bgCheckFlags & BGCHECKFLAG_GROUND);
    DECR(mind->timer);
    mind->ease = 0.2f;

    Ben_ChaosNeutral(&want);
    if ((play->csCtx.state != CS_STATE_IDLE) || (!talking && (player->csAction != PLAYER_CSACTION_NONE)) ||
        (play->transitionMode != TRANS_MODE_OFF)) {
        mind->ease = 0.3f; // the game needs it as it was
    } else {
        mind->habit->func(mind, &want);
        if (mind->habit->flags & HABIT_MANY) {
            Tic(mind, &want);
        }
        if (talking) { // it stays where you can see it, the right way up
            want.at.x = want.at.y = want.at.z = 0.0f;
            want.turn.x = want.turn.y = want.turn.z = 0;
            want.size.x = want.size.y = want.size.z = 1.0f;
            want.waist.x = CLAMP(want.waist.x, -0x1800, 0x1800);
            mind->ease = CLAMP_MAX(mind->ease, 0.4f);
        }
    }
    if (want.turn.y != 0) {
        mind->pose.turn.y -= turned; // (it keeps looking where it was, however the game turns it)
    }
    mind->facing = actor->shape.rot.y;
    Ben_ChaosEase(&mind->pose, &want, mind->ease);

    if (mind->moves) {
        if (mind->dist < 150.0f) {
            actor->shape.rot.y = actor->yawTowardsPlayer; // to be talked to
        }
        if (!mind->seen && (sChaosGrabWait == 0) && (player->rideActor == NULL) && (mind->dist < CHAOS_GRAB_DIST) &&
            (fabsf(actor->playerHeightRel) < CHAOS_GRAB_HIGH) && (Rand_ZeroOne() < CHAOS_GRAB_CHANCE)) {
            Ben_ChaosGrab(play, actor);
        }
    }
}

/**
 * How much of somebody is drawn. tools/ben/chaos gives every mesh a plainer one too, without its stains, its teeth and
 * veins or the insides of its holes. That's for whoever's too far away for them to show, and when there are more people
 * about than there's time to draw, for all but the nearest: the more often it's late, the fewer get everything.
 */
#define CHAOS_CROWD 16                      // it only counts the nearest
#define CHAOS_DETAIL_FAR 10.0f              // too far, in their own heights
#define CHAOS_SLOW OS_USEC_TO_CYCLES(40000) // a frame has 50 ms, and the sound takes some
#define CHAOS_FAST OS_USEC_TO_CYCLES(33000)
#define CHAOS_PLAINER (_SHIFTL(G_NOOP, 24, 8) | _SHIFTL(0xBE, 16, 8)) // see emit() in tools/ben/chaos/mesh.py

static f32 sChaosCrowd[CHAOS_CROWD]; // how far off everyone drawn in this frame is, the nearest first
static s32 sChaosCrowdSize;
static s32 sChaosFull = CHAOS_CROWD - 1; // how many get everything
static f32 sChaosDetail;                 // and so how far off that is, going by the last frame
static s32 sChaosPlain;                  // whether whoever's being drawn doesn't

static void Ben_ChaosCount(void) {
    if (gRSPGfxTimeTotal > CHAOS_SLOW) {
        sChaosFull = MAX(MIN(sChaosFull, sChaosCrowdSize) - 1, 1);
    } else if ((gRSPGfxTimeTotal < CHAOS_FAST) && (sChaosFull < CHAOS_CROWD - 1) && ((sChaosClock % 8) == 0)) {
        sChaosFull++;
    }
    sChaosDetail = 32000.0f;
    if (sChaosCrowdSize > sChaosFull) {
        sChaosDetail = (sChaosCrowd[sChaosFull - 1] + sChaosCrowd[sChaosFull]) / 2.0f;
    }
    sChaosCrowdSize = 0;
}

/**
 * Counts somebody in as they're about to be drawn, and says whether they get the plainer one.
 */
static s32 Ben_ChaosIsPlain(PlayState* play, Actor* actor, f32 tall) {
    f32 dist = actor->projectedW;
    s32 i;

    for (i = MIN(sChaosCrowdSize, CHAOS_CROWD); (i > 0) && (sChaosCrowd[i - 1] > dist); i--) {
        if (i < CHAOS_CROWD) {
            sChaosCrowd[i] = sChaosCrowd[i - 1];
        }
    }
    if (i < CHAOS_CROWD) {
        sChaosCrowd[i] = dist;
    }
    sChaosCrowdSize++;
    // (a telescope brings them nearer)
    return (dist > sChaosDetail) || (dist * play->view.fovy > CHAOS_DETAIL_FAR * 60.0f * tall);
}

/**
 * The mesh to draw in place of one, if it's to be a plainer one. The first command of a mesh that has one says where it
 * is (tools/ben/chaos/mesh.py).
 */
Gfx* Ben_ChaosMesh(Gfx* mesh) {
    Gfx* first;

    if (!sChaosPlain || (mesh == NULL) || ((SEGMENT_NUMBER(mesh) != 0x06) && (SEGMENT_NUMBER(mesh) != 0x00))) {
        return mesh;
    }
    first = Lib_SegmentedToVirtual(mesh);
    return (first->words.w0 == CHAOS_PLAINER) ? (Gfx*)first->words.w1 : mesh;
}

void Ben_ChaosUpdate(PlayState* play) {
    sChaosClock++;
    Ben_ChaosCount();
    if (sChaosGrabWait > 0) {
        sChaosGrabWait--;
    }
    if (sChaosFlash > 0) {
        sChaosFlash--;
        if (sChaosFlash == 0) {
            Play_FillScreen(play, false, 0, 0, 0, 0);
        }
    }
}

void Ben_ChaosActorUpdate(PlayState* play, Actor* actor) {
    Player* player = GET_PLAYER(play);
    BenMind* mind;
    s32 busy;
    s32 seen;
    s32 walks;

    if ((actor->update == NULL) || !Ben_ChaosAffects(actor)) {
        return;
    }
    busy = Ben_ChaosBusy(play);
    mind = Ben_ChaosMind(play, actor);
    if (mind != NULL) {
        Ben_ChaosPerson(play, mind, busy);
        if (mind->habit->flags & HABIT_STAYS) {
            return;
        }
    }
    // Now the monsters. An NPC with no habit isn't anybody, and turning it to face you can break it: the lottery shop
    // only opens if it's facing exactly the way it was put
    if ((actor->category != ACTORCAT_ENEMY) || busy || (actor == player->talkActor) || actor->isLockedOn) {
        return;
    }
    seen = Ben_ChaosInView(actor);
    walks = (actor->gravity < 0.0f) && (actor->bgCheckFlags & BGCHECKFLAG_GROUND); // nothing rooted, nothing flying
    if ((actor->colChkInfo.health == 0) || !walks) {
        return;
    }
    if (!seen) {
        if (Rand_ZeroOne() < CHAOS_MONSTER_CHANCE) {
            Ben_ChaosCloser(play, actor, CHAOS_MONSTER_STEP, CHAOS_MONSTER_NEAREST, CHAOS_MONSTER_LEASH);
        }
    } else if ((actor->xzDistToPlayer > CHAOS_LUNGE_NEAR) && (actor->xzDistToPlayer < CHAOS_LUNGE_FAR) &&
               (Rand_ZeroOne() < CHAOS_LUNGE_CHANCE)) {
        if (Ben_ChaosCloser(play, actor, CHAOS_LUNGE, CHAOS_MONSTER_NEAREST, CHAOS_MONSTER_LEASH)) {
            Actor_PlaySfx(actor, NA_SE_EN_REDEAD_AIM);
        }
    } else if (Rand_ZeroOne() < CHAOS_STARE_CHANCE) {
        actor->freezeTimer = CHAOS_STARE + (s32)Rand_ZeroFloat(CHAOS_STARE_RANGE);
    }
}

static void Ben_ChaosTurn(Vec3s* rot) {
    Matrix_RotateYS(rot->y, MTXMODE_APPLY);
    Matrix_RotateXS(rot->x, MTXMODE_APPLY);
    Matrix_RotateZS(rot->z, MTXMODE_APPLY);
}

/**
 * Before one of the people is drawn: the whole of it, as its habit has it.
 */
static void Ben_ChaosPersonDraw(BenMind* mind) {
    BenPose* pose = &mind->pose;

    Matrix_Translate(pose->at.x, pose->at.y, pose->at.z, MTXMODE_APPLY);
    Ben_ChaosTurn(&pose->turn);
    // The way it's facing, for what's turned about its joints
    Matrix_Get(&sChaosBody);
    sChaosBody.xw = sChaosBody.yw = sChaosBody.zw = 0.0f;
    sChaosBodyInv = sChaosBody;
    Matrix_Transpose(&sChaosBodyInv);
    Matrix_Scale(pose->size.x, pose->size.y, pose->size.z, MTXMODE_APPLY);
}

/**
 * Before it's drawn: the whole of it (lean, spasm, stretch) and the rot. Returns what Ben_ChaosActorDrawEnd needs to
 * know: CHAOS_DRAWN if it's one of them, and CHAOS_TINTED as well if the rot went on.
 */
s32 Ben_ChaosActorDraw(PlayState* play, Actor* actor) {
    u32 hash;
    s32 frame;
    s32 i;
    Color_RGB8* rot;
    s16 far;

    if (!Ben_ChaosAffects(actor) || ((actor->category != ACTORCAT_NPC) && (actor->category != ACTORCAT_ENEMY) &&
                                     (Ben_ChaosMind(play, actor) == NULL))) {
        return 0;
    }
    hash = Ben_ChaosHash(actor);
    frame = play->gameplayFrames;

    // Its skeleton, as it's drawn
    sChaosDrawing = actor;
    sChaosMind = Ben_ChaosMind(play, actor);
    if ((sChaosMind != NULL) || (actor->category == ACTORCAT_NPC)) {
        sChaosPlain =
            Ben_ChaosIsPlain(play, actor, (sChaosMind != NULL) ? sChaosMind->bones->tall * actor->scale.y : 60.0f);
    }
    if (sChaosMind != NULL) {
        Ben_ChaosPersonDraw(sChaosMind);
    } else {
        sChaosHeight = CLAMP_MIN(actor->focus.pos.y - actor->world.pos.y, 20.0f);
        sChaosSpasm = Ben_ChaosSpasming(actor, frame);
        sChaosHeadLimb = -1;
        for (i = 0; i < CHAOS_HEADS; i++) {
            if (sChaosHeads[i].actor == actor) {
                sChaosHeadLimb = sChaosHeads[i].limb;
                break;
            }
        }
        sChaosNearest = -1;
        sChaosNearestDist = SQ(sChaosHeight);

        // Crooked: leaning, and swaying
        Matrix_RotateZS((s16)((s32)(hash & (2 * CHAOS_LEAN - 1)) - CHAOS_LEAN +
                              (s32)(Math_SinS((frame * 0x180) + hash) * CHAOS_SWAY)),
                        MTXMODE_APPLY);
        // A spasm now and then
        if (sChaosSpasm) {
            Matrix_RotateZS((s16)Rand_CenteredFloat(CHAOS_SPASM_ROLL), MTXMODE_APPLY);
            Matrix_RotateXS((s16)Rand_CenteredFloat(CHAOS_SPASM_PITCH), MTXMODE_APPLY);
        }
        // Hanging upside down, for a moment
        if (BEN_FLASHES && (((frame + (hash >> 12)) % CHAOS_HANG_EVERY) < CHAOS_HANG)) {
            Matrix_Translate(0.0f, 2.0f * CLAMP(actor->focus.pos.y - actor->world.pos.y, 20.0f, 120.0f), 0.0f,
                             MTXMODE_APPLY);
            Matrix_RotateZS(0x8000, MTXMODE_APPLY);
            sChaosNearestDist = -1.0f; // upside down, so where its head is can't be told this time
        }
    }
    // Too tall, too thin
    Matrix_Scale(CHAOS_STRETCH_XZ, CHAOS_STRETCH_Y, CHAOS_STRETCH_XZ, MTXMODE_APPLY);

    // Rotten, pulsing (unless the game's own hit flash is showing)
    if (actor->colorFilterTimer != 0) {
        return CHAOS_DRAWN;
    }
    rot = &sChaosRot[(hash >> 20) % ARRAY_COUNT(sChaosRot)];
    far = ((sChaosMind != NULL || actor->category == ACTORCAT_NPC) ? CHAOS_TINT_FAR_PEOPLE : CHAOS_TINT_FAR) +
          (s16)(Math_SinS((frame * 0x400) + (hash >> 4)) * CHAOS_TINT_PULSE);

    OPEN_DISPS(play->state.gfxCtx);

    gDPPipeSync(POLY_OPA_DISP++);
    gDPSetFogColor(POLY_OPA_DISP++, rot->r, rot->g, rot->b, 255);
    gSPFogPosition(POLY_OPA_DISP++, 0, far);
    gDPPipeSync(POLY_XLU_DISP++);
    gDPSetFogColor(POLY_XLU_DISP++, rot->r, rot->g, rot->b, 255);
    gSPFogPosition(POLY_XLU_DISP++, 0, far);

    CLOSE_DISPS(play->state.gfxCtx);
    return CHAOS_DRAWN | CHAOS_TINTED;
}

/**
 * Where a head turns (or swells) about `at`, the way it does for this one: the next matrix ops are applied in the
 * actor's own frame (facing where it faces).
 */
static void Ben_ChaosTwist(Actor* actor) {
    switch (Ben_ChaosHeadKind(actor)) {
        case CHAOS_HEAD_COCKED:
            Matrix_RotateZS((s16)(((Ben_ChaosHash(actor) >> 18) % (2 * CHAOS_HEAD_COCK)) - CHAOS_HEAD_COCK),
                            MTXMODE_APPLY);
            break;

        case CHAOS_HEAD_SNAPPED:
            Matrix_RotateZS(CHAOS_HEAD_SNAP, MTXMODE_APPLY);
            break;

        default:
            Matrix_Scale(CHAOS_HEAD_SWELL, CHAOS_HEAD_SWELL, CHAOS_HEAD_SWELL, MTXMODE_APPLY);
            break;
    }
}

/**
 * What comes between these two is done to the joint being drawn, about where it is, in the frame the whole body's in.
 */
static void Ben_ChaosAbout(MtxF* limb) {
    Matrix_Get(limb);
    Matrix_Translate(limb->xw, limb->yw, limb->zw, MTXMODE_NEW);
    Matrix_Mult(&sChaosBody, MTXMODE_APPLY);
}

static void Ben_ChaosAboutEnd(MtxF* limb) {
    Matrix_Mult(&sChaosBodyInv, MTXMODE_APPLY);
    Matrix_Translate(-limb->xw, -limb->yw, -limb->zw, MTXMODE_APPLY);
    Matrix_Mult(limb, MTXMODE_APPLY);
}

/**
 * As long as 1, whatever it was. False if it isn't anything.
 */
static s32 Ben_ChaosUnit(Vec3f* v) {
    f32 len = Math3D_Vec3fMagnitude(v);

    if (len < 0.000001f) {
        return false;
    }
    v->x /= len;
    v->y /= len;
    v->z /= len;
    return true;
}

/**
 * Turns an arm's bone (from its `joint`: 0 the shoulder, 1 the elbow) to lie the way it's wanted.
 */
static void Ben_ChaosAim(BenMind* mind, s32 side, s32 joint, Vec3f* want) {
    Vec3f to = *want;
    Vec3f from;
    Vec3f axis;
    MtxF limb;
    MtxF turn;
    f32 len;

    Matrix_Get(&limb);
    turn = limb;
    turn.xw = turn.yw = turn.zw = 0.0f;
    Matrix_MultVec3fExt(&mind->bone[side][joint], &from, &turn);
    to.x = (side == 0) ? -to.x : to.x; // out to its own side
    Matrix_MultVec3fExt(&to, &axis, &sChaosBody);
    to = axis;
    // Everybody's drawn at a scale of their own, so only which way these point counts, not how long they are
    if (Ben_ChaosUnit(&from) && Ben_ChaosUnit(&to)) {
        Math3D_Vec3f_Cross(&from, &to, &axis);
        len = Math3D_Vec3fMagnitude(&axis);
        if (len > 0.01f) {
            axis.x /= len;
            axis.y /= len;
            axis.z /= len;
            Matrix_Translate(limb.xw, limb.yw, limb.zw, MTXMODE_NEW);
            Matrix_RotateAxisF(Math_Atan2F(len, DOTXYZ(from, to)) * mind->pose.reach[side], &axis, MTXMODE_APPLY);
            Matrix_Translate(-limb.xw, -limb.yw, -limb.zw, MTXMODE_APPLY);
            Matrix_Mult(&limb, MTXMODE_APPLY);
        }
    }
    Matrix_Get(&sChaosArm[side]);
}

/**
 * One of the people's joints.
 */
static void Ben_ChaosPersonLimb(BenMind* mind, s32 limbIndex, Vec3f* pos, Vec3s* rot) {
    BenPose* pose = &mind->pose;
    BenBones* bones = mind->bones;
    MtxF limb;
    MtxF back;
    Vec3f bone;
    s32 side;
    s32 joint;

    if ((limbIndex == 1) && (mind->habit->flags & HABIT_LAID)) {
        Vec3f* scale = &mind->actor->scale;

        Matrix_Scale(1.0f / scale->x, 1.0f / scale->y, 1.0f / scale->z, MTXMODE_APPLY);
        Ben_ChaosPersonDraw(mind);
        Matrix_Scale(scale->x, scale->y, scale->z, MTXMODE_APPLY);
    }
    pos->x *= pose->gap;
    pos->y *= pose->gap;
    pos->z *= pose->gap;
    if (limbIndex > 1) {
        if (pose->shake != 0) {
            rot->x += (s16)Rand_CenteredFloat(2.0f * pose->shake);
            rot->y += (s16)Rand_CenteredFloat(2.0f * pose->shake);
            rot->z += (s16)Rand_CenteredFloat(2.0f * pose->shake);
        }
        if (pose->wave != 0) {
            rot->z += (s16)(sinf((mind->t * mind->waveSpeed * M_PIf) + (limbIndex * mind->wavePhase)) * pose->wave);
        }
    }
    Matrix_TranslateRotateZYX(pos, rot);

    if (limbIndex == bones->waist) {
        Ben_ChaosAbout(&limb);
        Ben_ChaosTurn(&pose->waist);
        Ben_ChaosAboutEnd(&limb);
    }
    if (limbIndex == bones->head) {
        f32 unit = mind->tall / 60.0f;

        Ben_ChaosAbout(&limb);
        Matrix_Translate(pose->headAt.x * unit, pose->headAt.y * unit, pose->headAt.z * unit, MTXMODE_APPLY);
        Ben_ChaosTurn(&pose->head);
        Matrix_Scale(pose->headSize, pose->headSize, pose->headSize, MTXMODE_APPLY);
        Ben_ChaosAboutEnd(&limb);
        return;
    }
    for (side = 0; side < 2; side++) {
        for (joint = 0; joint < 3; joint++) {
            if ((bones->arms[side][joint] == 0) || (limbIndex != bones->arms[side][joint])) {
                continue;
            }
            if (joint > 0) { // which way the last one lay
                Matrix_Get(&limb);
                back = sChaosArm[side];
                bone.x = limb.xw - back.xw;
                bone.y = limb.yw - back.yw;
                bone.z = limb.zw - back.zw;
                back.xw = back.yw = back.zw = 0.0f;
                Matrix_Transpose(&back);
                Matrix_MultVec3fExt(&bone, &mind->bone[side][joint - 1], &back);
            }
            if (joint < 2) {
                Ben_ChaosAim(mind, side, joint, (joint == 0) ? &pose->arm[side] : &pose->fore[side]);
            }
            return;
        }
    }
}

void Ben_ChaosLimb(Actor* actor, s32 limbIndex, Vec3f* pos, Vec3s* rot) {
    MtxF* cur;
    MtxF limb;
    Vec3f at;
    f32 dist;

    if ((actor == NULL) || (actor != sChaosDrawing)) {
        Matrix_TranslateRotateZYX(pos, rot);
        return;
    }
    if (sChaosMind != NULL) {
        Ben_ChaosPersonLimb(sChaosMind, limbIndex, pos, rot);
        return;
    }
    cur = Matrix_GetCurrent();
    // A monster's: every bone that starts above the waist, far too long (the people's models are already wrong)
    if ((actor->category != ACTORCAT_NPC) && (limbIndex > 1) &&
        (((cur->yw - actor->world.pos.y) / sChaosHeight) > CHAOS_LONG_FROM)) {
        pos->x *= CHAOS_LONG;
        pos->y *= CHAOS_LONG;
        pos->z *= CHAOS_LONG;
    }
    // In a spasm, every joint on its own
    if (sChaosSpasm) {
        rot->x += (s16)Rand_CenteredFloat(CHAOS_LIMB_SPASM);
        rot->y += (s16)Rand_CenteredFloat(CHAOS_LIMB_SPASM);
        rot->z += (s16)Rand_CenteredFloat(CHAOS_LIMB_SPASM);
    }
    Matrix_TranslateRotateZYX(pos, rot);
    if (limbIndex <= 1) {
        return;
    }

    // The head: the joint nearest where it looks from (and not above it)
    cur = Matrix_GetCurrent();
    at.x = cur->xw;
    at.y = cur->yw;
    at.z = cur->zw;
    if (at.y <= (actor->focus.pos.y + (CHAOS_HEAD_ABOVE * sChaosHeight))) {
        dist = Math_Vec3f_DistXYZ(&at, &actor->focus.pos);
        if (SQ(dist) < sChaosNearestDist) {
            sChaosNearestDist = SQ(dist);
            sChaosNearest = limbIndex;
        }
    }
    if (limbIndex != sChaosHeadLimb) {
        return;
    }
    // ...turned (or swollen) about its neck, in the actor's own frame
    Matrix_Get(&limb);
    Matrix_Translate(at.x, at.y, at.z, MTXMODE_NEW);
    Matrix_RotateYS(actor->shape.rot.y, MTXMODE_APPLY);
    Ben_ChaosTwist(actor);
    Matrix_RotateYS(-actor->shape.rot.y, MTXMODE_APPLY);
    Matrix_Translate(-at.x, -at.y, -at.z, MTXMODE_APPLY);
    Matrix_Mult(&limb, MTXMODE_APPLY);
}

/**
 * After it's drawn: the light put back, and its head remembered for next time.
 */
void Ben_ChaosActorDrawEnd(PlayState* play, Actor* actor, s32 drawn) {
    s32 i;

    if (drawn & CHAOS_TINTED) {
        OPEN_DISPS(play->state.gfxCtx);

        gDPPipeSync(POLY_OPA_DISP++);
        POLY_OPA_DISP = Play_SetFog(play, POLY_OPA_DISP);
        gDPPipeSync(POLY_XLU_DISP++);
        POLY_XLU_DISP = Play_SetFog(play, POLY_XLU_DISP);

        CLOSE_DISPS(play->state.gfxCtx);
    }
    if ((sChaosMind == NULL) && (sChaosNearest >= 0)) {
        for (i = 0; i < CHAOS_HEADS; i++) {
            if (sChaosHeads[i].actor == actor) {
                break;
            }
        }
        if (i == CHAOS_HEADS) {
            i = sChaosHeadNext;
            sChaosHeadNext = (sChaosHeadNext + 1) % CHAOS_HEADS;
            sChaosHeads[i].actor = actor;
        }
        sChaosHeads[i].limb = sChaosNearest;
    }
    sChaosDrawing = NULL;
    sChaosMind = NULL;
    sChaosPlain = false;
}
