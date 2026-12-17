/**
 * BEN DROWNED: Chaos Mode's people and monsters (BEN_CHAOS, DECISIONS D20).
 *
 * In Chaos Mode every NPC and every enemy in Termina is wrong, all the time, wherever you go. Hooked into the game's
 * own actor update and draw (z_actor.c), so it reaches every one of them without touching any of their code:
 *  - How they look: rotted through, in one of four colours (blood, char, drowned, corpse), pulsing slowly; too tall
 *    and too thin; crooked, leaning and swaying; every so often a spasm wrenches them about for a few frames; and
 *    (Screen flashes on) once in a long while they're hanging upside down for a frame.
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
#define CHAOS_TINT_FAR 1800       // the rot: lower is stronger (the game's hit flash goes 1700-4500)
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

static s16 sChaosGrabWait = 0;
static s16 sChaosFlash = 0;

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
        if (actor->xzDistToPlayer < CHAOS_WATCH_DIST) {
            actor->shape.rot.y = actor->yawTowardsPlayer;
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

s32 Ben_ChaosActorDraw(PlayState* play, Actor* actor) {
    u32 hash;
    s32 frame;
    s32 every;
    Color_RGB8* rot;
    s16 far;

    if (!Ben_ChaosAffects(actor)) {
        return false;
    }
    hash = Ben_ChaosHash(actor);
    frame = play->gameplayFrames;

    // Crooked: leaning, and swaying
    Matrix_RotateZS(
        (s16)((s32)(hash & (2 * CHAOS_LEAN - 1)) - CHAOS_LEAN + (s32)(Math_SinS((frame * 0x180) + hash) * CHAOS_SWAY)),
        MTXMODE_APPLY);
    // A spasm now and then
    every = CHAOS_SPASM_EVERY + ((hash >> 8) % CHAOS_SPASM_RANGE);
    if (((frame + (hash >> 16)) % every) < CHAOS_SPASM) {
        Matrix_RotateZS((s16)Rand_CenteredFloat(CHAOS_SPASM_ROLL), MTXMODE_APPLY);
        Matrix_RotateXS((s16)Rand_CenteredFloat(CHAOS_SPASM_PITCH), MTXMODE_APPLY);
    }
    // Hanging upside down, for a moment
    if (BEN_FLASHES && (((frame + (hash >> 12)) % CHAOS_HANG_EVERY) < CHAOS_HANG)) {
        Matrix_Translate(0.0f, 2.0f * CLAMP(actor->focus.pos.y - actor->world.pos.y, 20.0f, 120.0f), 0.0f,
                         MTXMODE_APPLY);
        Matrix_RotateZS(0x8000, MTXMODE_APPLY);
    }
    // Too tall, too thin
    Matrix_Scale(CHAOS_STRETCH_XZ, CHAOS_STRETCH_Y, CHAOS_STRETCH_XZ, MTXMODE_APPLY);

    // Rotten, pulsing (unless the game's own hit flash is showing)
    if (actor->colorFilterTimer != 0) {
        return false;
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
    return true;
}

void Ben_ChaosActorDrawEnd(PlayState* play) {
    OPEN_DISPS(play->state.gfxCtx);

    gDPPipeSync(POLY_OPA_DISP++);
    POLY_OPA_DISP = Play_SetFog(play, POLY_OPA_DISP);
    gDPPipeSync(POLY_XLU_DISP++);
    POLY_XLU_DISP = Play_SetFog(play, POLY_XLU_DISP);

    CLOSE_DISPS(play->state.gfxCtx);
}
