/**
 * BEN DROWNED: Chaos Mode's people and monsters (BEN_CHAOS, DECISIONS D20).
 *
 * In Chaos Mode every NPC and every enemy in Termina is wrong, all the time, wherever you go. Hooked into the game's
 * own actor update and draw (z_actor.c), so it reaches every one of them without touching any of their code:
 *  - How they look: rotted through, in one of four colours (blood, char, drowned, corpse), pulsing slowly; too tall
 *    and too thin; crooked, leaning and swaying; every so often a spasm wrenches them about for a few frames; and
 *    (Screen flashes on) once in a long while they're hanging upside down for a frame.
 *  - Their bodies (Ben_ChaosLimb, hooked into every skeleton the game draws, z_skelanime.c): everything above the
 *    waist far too long (necks, arms, shoulders), and the head wrong, one of four ways for each of them: cocked, the
 *    neck snapped so it lies on the shoulder, swollen half as big again, or (people only) turned right round, the
 *    body's back to you and the face looking at you over it. In a spasm every joint jerks on its own.
 *  - Their faces: over each one's own, a long face like old porcelain with nothing behind the eyes, one of two
 *    (ben_chaos_faces.inc.c, tools/ben/gen_ben_chaos_faces.py): a pin of light in each socket and a black grin far
 *    too wide, or empty sockets running black and the mouth hanging open. It always turns to you, whichever way the
 *    rest of it faces. Unlit and unfogged, so it's there in the dark. The head is whichever joint is nearest to where
 *    it looks from (its focus), found as it's drawn and used from the next frame on.
 *  - The people: they all turn to watch you. While you can't see them they come closer, a step at a time, and you
 *    hear the step. Get one right behind you and it grabs you: a scream, a red flash, half a heart (never the last),
 *    and when you turn round it's back where it belongs.
 *  - The monsters: while you can't see them they close in. While you can, they stop dead now and then and just
 *    watch you, and now and then they're suddenly much closer than they were, with a groan.
 * Nobody goes further than a little way from where they belong (people less than monsters), so whoever the game needs
 * you to find is still about where they should be. None of it happens while you're talking, in a cutscene, going
 * through a door or playing a minigame, or to whoever you're talking to or have Z-targeted, or on BEN's own file.
 * None of it can kill Link. BEN and the visitors from other stories are left as they are: they're bad enough already.
 */

#include "ben/ben.h"
#include "global.h"

#define CHAOS_WATCH_DIST 1000.0f    // people this close all turn to watch you
#define CHAOS_PERSON_CHANCE 0.012f  // each frame a person is out of sight, this likely it's a step closer (~4 s)
#define CHAOS_PERSON_STEP 70.0f     // that far
#define CHAOS_PERSON_NEAREST 60.0f  // and never nearer than this
#define CHAOS_PERSON_LEASH 450.0f   // or further than this from where it belongs
#define CHAOS_MONSTER_CHANCE 0.025f // a monster out of sight: this likely, each frame (~2 s)
#define CHAOS_MONSTER_STEP 90.0f
#define CHAOS_MONSTER_NEAREST 150.0f
#define CHAOS_MONSTER_LEASH 900.0f
#define CHAOS_LUNGE_CHANCE 0.004f // a monster in plain view, between these: this likely it's suddenly closer (~12 s)
#define CHAOS_LUNGE_NEAR 220.0f
#define CHAOS_LUNGE_FAR 600.0f
#define CHAOS_LUNGE 110.0f
#define CHAOS_STARE_CHANCE 0.006f // a monster in plain view: this likely it stops dead and watches you (~8 s)
#define CHAOS_STARE 8             // for this long
#define CHAOS_STARE_RANGE 12      // plus up to this much more
#define CHAOS_GRAB_DIST 75.0f     // a person this close behind you
#define CHAOS_GRAB_HIGH 50.0f     // and about level with you
#define CHAOS_GRAB_CHANCE 0.02f   // grabs you, this likely each frame
#define CHAOS_GRAB_WAIT 400       // and then nobody can for this long (20 s)
#define CHAOS_GRAB_DAMAGE 0x08    // half a heart
#define CHAOS_FLASH 3             // the red flash lasts this long (Screen flashes on)
#define CHAOS_STEP_HIGHEST 60.0f  // a step can go this far up or down, no more
#define CHAOS_TINT_FAR 1400       // the rot: lower is stronger (the game's hit flash goes 1700-4500)
#define CHAOS_TINT_PULSE 300      // and it pulses this much either way
#define CHAOS_STRETCH_Y 1.25f     // too tall
#define CHAOS_STRETCH_XZ 0.85f    // and too thin
#define CHAOS_LEAN 0x400          // leaning up to this far
#define CHAOS_SWAY 0x200          // swaying this much more
#define CHAOS_SPASM_EVERY 70      // a spasm at least this often
#define CHAOS_SPASM_RANGE 120     // plus up to this much (each one its own)
#define CHAOS_SPASM 6             // lasting this long
#define CHAOS_SPASM_ROLL 0x2400   // wrenched this far
#define CHAOS_SPASM_PITCH 0x1800
#define CHAOS_HANG_EVERY 467 // upside down for a moment, once in this long (Screen flashes on)
#define CHAOS_HANG 2
#define CHAOS_LONG 1.45f // every bone that starts above this (of its height) is this much longer
#define CHAOS_LONG_FROM 0.5f
#define CHAOS_LIMB_SPASM 0x1800 // in a spasm each joint jerks up to half this far, on its own
#define CHAOS_HEAD_ABOVE 0.1f   // the head: the joint nearest its focus, no more than this (of its height) above it
#define CHAOS_HEAD_COCK -0x1A00 // cocked
#define CHAOS_HEAD_SNAP 0x3800  // the neck snapped
#define CHAOS_HEAD_SWELL 1.6f   // swollen
#define CHAOS_FACE_SIZE 0.26f   // a face is this wide (of its height)
#define CHAOS_FACE_UP -0.02f    // its chin this far up from the neck
#define CHAOS_FACE_OUT 0.15f    // and this far out from it, towards you
#define CHAOS_HEADS 32          // whose head is which, remembered for this many of them

typedef enum BenChaosHead {
    /* 0 */ CHAOS_HEAD_COCKED,
    /* 1 */ CHAOS_HEAD_SNAPPED,
    /* 2 */ CHAOS_HEAD_TURNED, // people only
    /* 3 */ CHAOS_HEAD_SWOLLEN
} BenChaosHead;

typedef struct BenChaosHeadEntry {
    /* 0x0 */ Actor* actor;
    /* 0x4 */ s16 limb;
} BenChaosHeadEntry;

#include "ben_chaos_faces.inc.c"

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
static s32 sChaosFaceShown;   // its head was drawn, here:
static Vec3f sChaosFaceAt;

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

static s32 Ben_ChaosHeadKind(Actor* actor) {
    u32 hash = Ben_ChaosHash(actor);

    if (actor->category == ACTORCAT_NPC) {
        return (hash >> 24) & 3;
    }
    return ((hash >> 24) % 3 == 2) ? CHAOS_HEAD_SWOLLEN : (s32)((hash >> 24) % 3); // a monster's never turns round
}

static s32 Ben_ChaosSpasming(Actor* actor, s32 frame) {
    u32 hash = Ben_ChaosHash(actor);
    s32 every = CHAOS_SPASM_EVERY + ((hash >> 8) % CHAOS_SPASM_RANGE);

    return ((frame + (hash >> 16)) % every) < CHAOS_SPASM;
}

static s32 Ben_ChaosAffects(Actor* actor) {
    if ((actor->category != ACTORCAT_NPC) && (actor->category != ACTORCAT_ENEMY)) {
        return false;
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
 * Moves it up to `step` towards you, if there's ground there, nothing in the way, and it won't be nearer to you than
 * `nearest` or further from where it belongs than `leash`. Returns true if it moved.
 */
static s32 Ben_ChaosCloser(PlayState* play, Actor* actor, f32 step, f32 nearest, f32 leash) {
    Vec3f from;
    Vec3f to;
    Vec3f hitPos;
    CollisionPoly* poly;
    s32 bgId;
    f32 floorY;

    step = CLAMP_MAX(step, actor->xzDistToPlayer - nearest);
    if (step < 10.0f) {
        return false;
    }
    to.x = actor->world.pos.x + (Math_SinS(actor->yawTowardsPlayer) * step);
    to.y = actor->world.pos.y + 40.0f;
    to.z = actor->world.pos.z + (Math_CosS(actor->yawTowardsPlayer) * step);
    if (Math_Vec3f_DistXZ(&to, &actor->home.pos) > leash) {
        return false;
    }
    from = actor->world.pos;
    from.y += 40.0f;
    if (BgCheck_EntityLineTest1(&play->colCtx, &from, &to, &hitPos, &poly, true, false, false, true, &bgId)) {
        return false; // a wall
    }
    to.y = actor->world.pos.y + 80.0f;
    floorY = BgCheck_EntityRaycastFloor3(&play->colCtx, &poly, &bgId, &to);
    if ((floorY == BGCHECK_Y_MIN) || (fabsf(floorY - actor->world.pos.y) > CHAOS_STEP_HIGHEST)) {
        return false; // a drop, a ledge or water
    }
    to.y = floorY;
    actor->world.pos = to;
    actor->prevPos = to;
    return true;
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

void Ben_ChaosUpdate(PlayState* play) {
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
    s32 seen;
    s32 walks;

    if ((actor->update == NULL) || !Ben_ChaosAffects(actor) || Ben_ChaosBusy(play) || (actor == player->talkActor) ||
        actor->isLockedOn) {
        return;
    }
    seen = Ben_ChaosInView(actor);
    walks = (actor->gravity < 0.0f) && (actor->bgCheckFlags & BGCHECKFLAG_GROUND); // nothing rooted, nothing flying

    if (actor->category == ACTORCAT_NPC) {
        if (actor->xzDistToPlayer < CHAOS_WATCH_DIST) { // (or, head turned round, their backs, and the face)
            actor->shape.rot.y =
                actor->yawTowardsPlayer + ((Ben_ChaosHeadKind(actor) == CHAOS_HEAD_TURNED) ? 0x8000 : 0);
        }
        if (seen) {
            return;
        }
        if (walks && (Rand_ZeroOne() < CHAOS_PERSON_CHANCE) &&
            Ben_ChaosCloser(play, actor, CHAOS_PERSON_STEP, CHAOS_PERSON_NEAREST, CHAOS_PERSON_LEASH)) {
            Actor_PlaySfx(actor, NA_SE_PL_WALK_GROUND);
        }
        if ((sChaosGrabWait == 0) && (player->rideActor == NULL) && (actor->xzDistToPlayer < CHAOS_GRAB_DIST) &&
            (fabsf(actor->playerHeightRel) < CHAOS_GRAB_HIGH) && (Rand_ZeroOne() < CHAOS_GRAB_CHANCE)) {
            Ben_ChaosGrab(play, actor);
        }
        return;
    }

    // A monster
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

    if (!Ben_ChaosAffects(actor)) {
        return 0;
    }
    hash = Ben_ChaosHash(actor);
    frame = play->gameplayFrames;

    // Its skeleton, as it's drawn
    sChaosDrawing = actor;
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
    sChaosFaceShown = false;

    // Crooked: leaning, and swaying
    Matrix_RotateZS(
        (s16)((s32)(hash & (2 * CHAOS_LEAN - 1)) - CHAOS_LEAN + (s32)(Math_SinS((frame * 0x180) + hash) * CHAOS_SWAY)),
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
    // Too tall, too thin
    Matrix_Scale(CHAOS_STRETCH_XZ, CHAOS_STRETCH_Y, CHAOS_STRETCH_XZ, MTXMODE_APPLY);

    // Rotten, pulsing (unless the game's own hit flash is showing)
    if (actor->colorFilterTimer != 0) {
        return CHAOS_DRAWN;
    }
    rot = &sChaosRot[(hash >> 20) % ARRAY_COUNT(sChaosRot)];
    far = CHAOS_TINT_FAR + (s16)(Math_SinS((frame * 0x400) + (hash >> 4)) * CHAOS_TINT_PULSE);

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
            Matrix_RotateZS(CHAOS_HEAD_COCK, MTXMODE_APPLY);
            break;

        case CHAOS_HEAD_SNAPPED:
            Matrix_RotateZS(CHAOS_HEAD_SNAP, MTXMODE_APPLY);
            break;

        case CHAOS_HEAD_TURNED:
            Matrix_RotateYS(0x8000, MTXMODE_APPLY);
            break;

        default:
            Matrix_Scale(CHAOS_HEAD_SWELL, CHAOS_HEAD_SWELL, CHAOS_HEAD_SWELL, MTXMODE_APPLY);
            break;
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
    cur = Matrix_GetCurrent();
    // Every bone that starts above the waist, far too long
    if ((limbIndex > 1) && (((cur->yw - actor->world.pos.y) / sChaosHeight) > CHAOS_LONG_FROM)) {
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
    sChaosFaceShown = true;
    sChaosFaceAt = at;
}

/**
 * Its face, over its own head, and always turned to you: whichever way the rest of it faces, the face finds you.
 * Cocked or snapped heads tilt it too; a swollen head swells it.
 */
static void Ben_ChaosDrawFace(PlayState* play, Actor* actor) {
    s32 kind = Ben_ChaosHeadKind(actor);
    f32 swell = (kind == CHAOS_HEAD_SWOLLEN) ? CHAOS_HEAD_SWELL : 1.0f;
    f32 size = (CHAOS_FACE_SIZE * sChaosHeight / CHAOS_FACE_WIDTH) * swell;

    OPEN_DISPS(play->state.gfxCtx);

    Matrix_Push();
    Matrix_Translate(sChaosFaceAt.x, sChaosFaceAt.y, sChaosFaceAt.z, MTXMODE_NEW);
    Matrix_RotateYS(Math_Vec3f_Yaw(&sChaosFaceAt, &play->view.eye), MTXMODE_APPLY);
    if (kind == CHAOS_HEAD_COCKED) {
        Matrix_RotateZS(CHAOS_HEAD_COCK, MTXMODE_APPLY);
    } else if (kind == CHAOS_HEAD_SNAPPED) {
        Matrix_RotateZS(CHAOS_HEAD_SNAP, MTXMODE_APPLY);
    }
    Matrix_Translate(0.0f, CHAOS_FACE_UP * sChaosHeight * swell, CHAOS_FACE_OUT * sChaosHeight * swell, MTXMODE_APPLY);
    Matrix_Scale(size, size, size, MTXMODE_APPLY);
    MATRIX_FINALIZE_AND_LOAD(POLY_OPA_DISP++, play->state.gfxCtx);
    gSPDisplayList(POLY_OPA_DISP++, sChaosFaceSetupDL);
    gDPSetPrimColor(POLY_OPA_DISP++, 0, 0, 255, 255, 255, 255);
    gSPDisplayList(POLY_OPA_DISP++, sChaosFacePlateDL);
    gSPDisplayList(POLY_OPA_DISP++, ((Ben_ChaosHash(actor) >> 26) & 1) ? sChaosFaceGapeDL : sChaosFaceGrinDL);
    Matrix_Pop();

    CLOSE_DISPS(play->state.gfxCtx);
}

/**
 * After it's drawn: the light put back, its face on, and its head remembered for next time.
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
    if (sChaosFaceShown) {
        Ben_ChaosDrawFace(play, actor);
    }
    if (sChaosNearest >= 0) {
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
}
