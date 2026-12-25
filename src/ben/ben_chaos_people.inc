/**
 * BEN DROWNED: what each of Termina's people does in Chaos Mode (part of ben_chaos.c, DECISIONS D21).
 *
 * Nobody shares a habit. Each has one of its own, a few lines long, made from who they are and what's been done to
 * their model (tools/ben/chaos/npcs.py): what they do while you look at them, what they do when you don't, and what
 * happens as you get near. sHabits, at the end, says whose is whose; where several people share a model, the actor
 * tells them apart. A new one is a function here and a line there.
 *
 * A habit is run once a frame after its actor's own update. It's handed a pose (BenPose) that's back to normal each
 * time, and changes what it wants of it; ben_chaos.c eases the body from the pose it's in to the one wanted, and puts
 * it on as it's drawn, over whatever the actor's own animation is doing. So a pose is only ever how they look. Where
 * somebody really is only changes through the few functions here that move them (Creep, Behind, Return), which
 * do nothing while you're busy, talking to them or have them Z-targeted, or for the ones that must stay where the
 * game has them (HABIT_STAYS: the guards you sneak past).
 *
 * In a pose +x is their left, +y is up, +z is forwards. Turning by +x tips forwards, by +y to the left.
 */

#define DEG(a) ((s16)(s32)((a) * (65536.0f / 360.0f)))

static f32 Ease(f32 x) {
    return x * x * (3.0f - (2.0f * x));
}

/* ---- What habits are made of ------------------------------------------------------------------------------------- */

static f32 Wav(BenMind* h, f32 period) {
    return sinf(h->t * (2.0f * M_PIf) / period);
}

static f32 WavAt(BenMind* h, f32 period, f32 offset) {
    return sinf(((h->t / period) + offset) * (2.0f * M_PIf));
}

/**
 * 0 when you're `far` away or more, 1 when you're `near` or less.
 */
static f32 Near(BenMind* h, f32 far, f32 near) {
    return CLAMP((far - h->dist) / (far - near), 0.0f, 1.0f);
}

/**
 * True about once in n frames.
 */
static s32 Odds(f32 n) {
    return (Rand_ZeroOne() * n) < 1.0f;
}

static void Say(BenMind* h, u16 sfxId) {
    if (h->free && (h->dist < 700.0f)) {
        Actor_PlaySfx(h->actor, sfxId);
    }
}

/**
 * The whole of them turned to you.
 */
static void FaceYou(BenMind* h, BenPose* p) {
    p->turn.y = h->yaw;
}

/**
 * Only the head turned to you, whichever way the rest is, up to `most` either way.
 */
static void HeadToYou(BenMind* h, BenPose* p, s32 most) {
    s32 yaw = (s16)(h->yaw - p->turn.y);

    p->head.y = CLAMP(yaw, -most, most);
}

/**
 * An arm (0, 1, or 2 for both) held out straight: out to its own side, up, forwards. The game's own pose is let go of
 * by `k`.
 */
static void Arm(BenPose* p, s32 which, f32 out, f32 up, f32 fwd, f32 k) {
    s32 i;

    for (i = 0; i < 2; i++) {
        if ((which == i) || (which == 2)) {
            p->arm[i].x = p->fore[i].x = out;
            p->arm[i].y = p->fore[i].y = up;
            p->arm[i].z = p->fore[i].z = fwd;
            p->reach[i] = k;
        }
    }
}

/**
 * And where it goes from the elbow on.
 */
static void Fore(BenPose* p, s32 which, f32 out, f32 up, f32 fwd) {
    s32 i;

    for (i = 0; i < 2; i++) {
        if ((which == i) || (which == 2)) {
            p->fore[i].x = out;
            p->fore[i].y = up;
            p->fore[i].z = fwd;
        }
    }
}

/**
 * Both arms at you.
 */
static void ReachForYou(BenMind* h, BenPose* p, f32 up, f32 k) {
    s16 yaw = h->yaw - p->turn.y;

    Arm(p, 2, 0.0f, up, Math_CosS(yaw), k);
    p->arm[0].x = p->fore[0].x = -Math_SinS(yaw); // (`out` is to its own side: the first arm's is the right)
    p->arm[1].x = p->fore[1].x = Math_SinS(yaw);
}

/**
 * Seen this far from where they are, on your side of it.
 */
static void Toward(BenMind* h, BenPose* p, f32 dist) {
    p->at.x = Math_SinS(h->yaw) * dist;
    p->at.z = Math_CosS(h->yaw) * dist;
}

/**
 * Upside down, their head where it was.
 */
static void Inverted(BenMind* h, BenPose* p) {
    p->turn.z = 0x8000;
    p->at.y = h->tall * CHAOS_STRETCH_Y;
}

/**
 * A slither: every joint follows the last.
 */
static void Slither(BenMind* h, BenPose* p, f32 deg, f32 speed, f32 phase) {
    p->wave = DEG(deg);
    h->waveSpeed = speed;
    h->wavePhase = phase;
}

/**
 * How high the ceiling is over them (up to 260).
 */
static f32 Roof(BenMind* h) {
    Vec3f from = h->actor->world.pos;
    Vec3f to = h->actor->world.pos;
    Vec3f hit;
    CollisionPoly* poly;
    s32 bgId;

    from.y += 30.0f;
    to.y += 260.0f;
    if (BgCheck_EntityLineTest1(&h->play->colCtx, &from, &to, &hit, &poly, false, false, true, true, &bgId)) {
        return hit.y - h->actor->world.pos.y;
    }
    return 260.0f;
}

/**
 * Closer to you, `step` at a time, about every `every` frames, once you've not been looking for a moment.
 */
static s32 Creep(BenMind* h, f32 every, f32 step, f32 nearest, u16 sfxId) {
    if (!h->moves || (h->alone < 8) || !Odds(every) ||
        !Ben_ChaosCloser(h->play, h->actor, step, nearest, CHAOS_PERSON_LEASH)) {
        return false;
    }
    if (sfxId != NA_SE_NONE) {
        Actor_PlaySfx(h->actor, sfxId);
    }
    return true;
}

/**
 * Suddenly standing behind you.
 */
static s32 Behind(BenMind* h, f32 dist) {
    Player* player = GET_PLAYER(h->play);
    Vec3f to;

    if (!h->moves || (h->alone < 20) || (h->dist < 150.0f)) {
        return false;
    }
    to.x = player->actor.world.pos.x - (Math_SinS(player->actor.shape.rot.y) * dist);
    to.y = player->actor.world.pos.y;
    to.z = player->actor.world.pos.z - (Math_CosS(player->actor.shape.rot.y) * dist);
    return Ben_ChaosPut(h->play, h->actor, &player->actor.world.pos, &to, CHAOS_PERSON_LEASH);
}

/**
 * Back where they belong, if nobody's looking.
 */
static void Return(BenMind* h) {
    if (h->moves && (h->alone > 8)) {
        h->actor->world.pos = h->actor->home.pos;
        h->actor->prevPos = h->actor->home.pos;
    }
}

/**
 * Stops dead for a few frames (never near enough to be talked to).
 */
static void Still(BenMind* h, s32 frames) {
    if (h->moves && (h->dist > 200.0f)) {
        h->actor->freezeTimer = frames;
    }
}

/* ---- What tells them apart --------------------------------------------------------------------------------------- */

/**
 * Where several of them share a habit (HABIT_MANY: the bombers, the guards, a hall full of Gorons), this is what's
 * each one's own, and nobody else's there. It comes over them now and then, on a count of their own, and passes.
 */
typedef enum BenTic {
    /* 0x0 */ TIC_HEAD_ROUND,
    /* 0x1 */ TIC_HEAD_OFF,
    /* 0x2 */ TIC_HEAD_SWELLS,
    /* 0x3 */ TIC_FOLDS_BACK,
    /* 0x4 */ TIC_SHUDDERS,
    /* 0x5 */ TIC_STRETCHES,
    /* 0x6 */ TIC_SQUASHED,
    /* 0x7 */ TIC_COMES_APART,
    /* 0x8 */ TIC_HEAD_OVER,
    /* 0x9 */ TIC_FOLDS_SIDEWAYS,
    /* 0xA */ TIC_SLITHERS,
    /* 0xB */ TIC_SINKS,
    /* 0xC */ TIC_SPINS,
    /* 0xD */ TIC_HEAD_SHRINKS,
    /* 0xE */ TIC_HAND_UP, // (from here on they need arms)
    /* 0xF */ TIC_ARMS_OUT,
    /* 0x10 */ TIC_REACHES,
    /* 0x11 */ TIC_MAX
} BenTic;

#define TIC_LENGTH 30

static void Tic(BenMind* h, BenPose* p) {
    s32 c = h->t % (s32)(90 + ((h->hash >> 9) % 120));
    f32 side = (h->hash & 0x100) ? 1.0f : -1.0f;
    s32 tic = h->tic;
    f32 k;

    if (c >= TIC_LENGTH) {
        return;
    }
    if ((tic >= TIC_HAND_UP) && (h->bones->arms[0][0] == 0)) {
        tic -= TIC_HAND_UP; // no arms
    }
    k = CLAMP(1.6f * sinf(c * M_PIf / TIC_LENGTH), 0.0f, 1.0f); // there, held, and back
    h->ease = CLAMP_MIN(h->ease, 0.6f);
    switch (tic) {
        case TIC_HEAD_ROUND:
            p->head.y += (s16)(side * c * (0x10000 / TIC_LENGTH));
            break;

        case TIC_HEAD_OFF:
            p->headAt.y += 16.0f * k;
            break;

        case TIC_HEAD_SWELLS:
            p->headSize += 0.8f * k;
            break;

        case TIC_FOLDS_BACK:
            p->waist.x -= DEG(120.0f * k);
            break;

        case TIC_SHUDDERS:
            p->shake = DEG(16.0f * k);
            break;

        case TIC_STRETCHES:
            p->size.y += 0.7f * k;
            p->size.x -= 0.35f * k;
            p->size.z -= 0.35f * k;
            break;

        case TIC_SQUASHED:
            p->size.y -= 0.65f * k;
            p->size.x += 0.4f * k;
            p->size.z += 0.4f * k;
            break;

        case TIC_COMES_APART:
            p->gap += 0.4f * k;
            break;

        case TIC_HEAD_OVER:
            p->head.z += (s16)(side * DEG(179.0f * k));
            break;

        case TIC_FOLDS_SIDEWAYS:
            p->waist.z += (s16)(side * DEG(95.0f * k));
            break;

        case TIC_SLITHERS:
            Slither(h, p, 16.0f * k, 0.2f, 1.1f);
            break;

        case TIC_SINKS:
            p->at.y -= 0.55f * h->tall * k;
            break;

        case TIC_SPINS:
            p->turn.y += (s16)(side * c * (0x10000 / TIC_LENGTH));
            break;

        case TIC_HEAD_SHRINKS:
            p->headSize -= 0.8f * k;
            break;

        case TIC_HAND_UP:
            Arm(p, (side > 0.0f) ? 1 : 0, 0.1f, 1.0f, 0.0f, k);
            break;

        case TIC_ARMS_OUT:
            Arm(p, 2, 1.0f, 0.05f, 0.0f, k);
            p->head.x += DEG(40.0f * k);
            break;

        case TIC_REACHES:
            ReachForYou(h, p, 0.3f, k);
            break;

        default:
            break;
    }
}

/* ---- Clock Town -------------------------------------------------------------------------------------------------- */

// She goes on with her work, with her back to you if that's how she was. Her head doesn't. Near, she reaches for your
// face, and stops just short.
static void Habit_Anju(BenMind* h, BenPose* p) {
    f32 near = Near(h, 220.0f, 90.0f);

    HeadToYou(h, p, 0x7FFF);
    p->head.z = DEG(14.0f * Wav(h, 90.0f));
    ReachForYou(h, p, 0.35f, near);
    p->shake = DEG(3.0f * near);
    if (Creep(h, 70.0f, 60.0f, 70.0f, NA_SE_NONE) || ((near > 0.9f) && Odds(120.0f))) {
        Say(h, NA_SE_EN_REDEAD_CRY);
    }
}

// She nods. Each nod goes lower than the last, until her head's at her feet; then she's bolt upright, facing you.
static void Habit_AnjusMother(BenMind* h, BenPose* p) {
    s32 nod = (h->t / 24) % 8;
    f32 k = fabsf(WavAt(h, 48.0f, 0.0f));

    if (nod == 7) {
        h->ease = 1.0f;
        FaceYou(h, p);
        p->size.y = 1.25f;
        if ((h->t % 24) == 0) {
            Say(h, NA_SE_EV_WOOD_BOUND_S);
        }
        return;
    }
    p->waist.x = DEG(k * nod * 24.0f);
    p->head.x = DEG(k * nod * 12.0f);
}

// He hangs in the air the wrong way up, turning, and every so often he claps, and is the right way up, and nearer.
static void Habit_Tingle(BenMind* h, BenPose* p) {
    s32 c = h->t % 160;

    if (c < 110) {
        p->turn.z = 0x8000;
        p->at.y = h->tall + (6.0f * Wav(h, 30.0f));
        p->turn.y = h->t * DEG(4.0f);
        return;
    }
    h->ease = 0.6f;
    FaceYou(h, p);
    Arm(p, 2, 0.5f + (0.5f * Wav(h, 6.0f)), 0.2f, 0.8f, 1.0f);
    p->headSize = 1.0f + (0.5f * Near(h, 400.0f, 100.0f));
    p->at.y = 20.0f * fabsf(Wav(h, 12.0f));
    if (c == 110) {
        Say(h, NA_SE_VO_TIVO05);
    }
}

// He's at attention. What's inside the helmet goes round, a click at a time, and round again.
static void Habit_Guard(BenMind* h, BenPose* p) {
    s32 click = h->t / 12;

    h->ease = 0.7f;
    p->head.y = click * DEG(30.0f);
    p->headAt.y = ((click % 12) == 0) ? 8.0f : 0.0f;
    if (((h->t % 12) == 0) && (h->dist < 300.0f)) {
        Say(h, NA_SE_EV_CLOCK_TOWER_SECOND_HAND);
    }
}

// Nobody leaves. The nearer you come the taller he gets, until he's bent over the top of you.
static void Habit_GateGuard(BenMind* h, BenPose* p) {
    f32 near = Near(h, 320.0f, 90.0f);

    FaceYou(h, p);
    p->size.y = 1.0f + near;
    p->size.x = p->size.z = 1.0f - (0.25f * near);
    p->waist.x = DEG(75.0f * near * near);
    p->head.x = DEG(30.0f * near);
    Arm(p, 2, 1.0f, -0.1f, 0.2f, near);
    if ((near > 0.95f) && (h->mode == 0)) {
        Say(h, NA_SE_EN_IRONNACK_WALK);
    }
    h->mode = (near > 0.95f);
}

// The soldier nobody notices. Look straight at him and there's less and less of him; look away, and he's there again.
static void Habit_ForgottenSoldier(BenMind* h, BenPose* p) {
    f32 gone = CLAMP(h->watched / 60.0f, 0.0f, 1.0f);

    FaceYou(h, p);
    p->size.x = 1.0f - (0.95f * gone);
    p->shake = DEG(6.0f * gone);
    p->head.x = DEG(40.0f);
    if (h->alone == 10) {
        Say(h, NA_SE_EN_PO_CRY);
    }
}

// Hide and seek. He's in the ground to the eyes when you look, and out of it when you don't.
static void Habit_Bomber(BenMind* h, BenPose* p) {
    FaceYou(h, p);
    if (h->seen && (h->dist > 140.0f)) {
        p->at.y = -0.72f * h->tall;
        p->head.z = DEG(25.0f * Wav(h, 40.0f));
    } else {
        p->at.y = 10.0f * fabsf(Wav(h, 10.0f));
        Arm(p, 2, 0.7f, 1.0f, 0.0f, 1.0f);
    }
    if (Creep(h, 60.0f, 50.0f, 70.0f, NA_SE_EV_BOMBERS_WALK) && Odds(2.0f)) {
        Say(h, NA_SE_EN_STAL12_LAUGH_KIDLY);
    }
}

// Jim does what you do. He turns when you turn, he's running when you run, and he's always a little late.
static void Habit_Jim(BenMind* h, BenPose* p) {
    Player* player = GET_PLAYER(h->play);

    h->ease = 0.12f;
    p->turn.y = (s16)((player->actor.shape.rot.y + 0x8000) - h->actor->shape.rot.y);
    p->at.y = CLAMP_MAX(player->actor.speed, 6.0f) * 2.0f * fabsf(Wav(h, 8.0f));
    p->waist.x = DEG(5.0f * CLAMP_MAX(player->actor.speed, 6.0f));
    p->waist.z = DEG(-15.0f * Wav(h, 16.0f));
    p->head.z = 0x8000; // ...near enough
}

// You're it. He runs from you with his face the other way, so that it's towards you, and his arms trailing.
static void Habit_HidingBomber(BenMind* h, BenPose* p) {
    p->head.y = 0x8000;
    p->head.x = DEG(-15.0f);
    Arm(p, 2, 0.35f, 0.15f, -1.0f, 1.0f);
    Fore(p, 2, 0.1f, 0.6f, -1.0f);
    p->waist.x = DEG(35.0f);
    p->shake = DEG(2.0f);
    if (Odds(150.0f)) {
        Say(h, NA_SE_EN_STAL22_LAUGH_KID_L);
    }
}

// He plays with a ball. It's his head: up, and down, and up.
static void Habit_BowlingBoy(BenMind* h, BenPose* p) {
    f32 up = fabsf(Wav(h, 44.0f));

    h->ease = 0.8f;
    p->headAt.y = 46.0f * up;
    p->head.x = h->t * DEG(16.0f);
    Arm(p, 2, 0.45f, 0.7f, 0.5f, 1.0f);
    if ((h->t % 22) == 0) {
        Say(h, NA_SE_EV_BOMB_BOUND);
    }
}

// He's hammering. There's nothing there to hammer but his own face.
static void Habit_Carpenter(BenMind* h, BenPose* p) {
    s32 c = h->t % 26;

    h->ease = (c < 16) ? 0.2f : 0.9f;
    if (c < 16) {
        Arm(p, 0, 0.5f, 1.0f, -0.3f, 1.0f);
        p->head.x = DEG(-20.0f);
    } else {
        Arm(p, 0, 0.3f, 0.5f, 0.5f, 1.0f);
        Fore(p, 0, -0.9f, 0.6f, -0.1f);
        p->head.x = DEG(25.0f);
        p->head.z = DEG(35.0f);
        if (c == 17) {
            Say(h, NA_SE_EV_WOOD_HIT);
        }
    }
    p->head.y = (h->seen && (c < 16)) ? (s16)h->yaw : 0;
}

// He was told to get through that wall by the Carnival. He's using his forehead.
static void Habit_WallCarpenter(BenMind* h, BenPose* p) {
    s32 c = h->t % 18;

    h->ease = (c < 12) ? 0.25f : 1.0f;
    p->waist.x = (c < 12) ? DEG(-30.0f) : DEG(55.0f);
    p->headSize = 1.0f + (0.03f * ((h->t / 18) % 14)); // and it's swelling up
    Arm(p, 2, 0.4f, -1.0f, -0.3f, 0.9f);
    if (c == 12) {
        Say(h, NA_SE_EV_ROCK_CUBE_FALL);
    }
}

// The dog's been teaching her. On all fours, panting; near, she growls.
static void Habit_Mamamu(BenMind* h, BenPose* p) {
    f32 pant = Wav(h, 7.0f);

    FaceYou(h, p);
    p->waist.x = DEG(82.0f);
    p->head.x = DEG(-70.0f);
    p->head.z = DEG(18.0f * Wav(h, 60.0f));
    Arm(p, 2, 0.25f, -1.0f, 0.15f, 1.0f);
    p->at.y = -0.12f * h->tall;
    p->size.x = 1.0f + (0.06f * pant);
    if (Odds((h->dist < 160.0f) ? 50.0f : 220.0f)) {
        Say(h, (h->dist < 160.0f) ? NA_SE_EV_SMALL_DOG_GROAN : NA_SE_EV_SMALL_DOG_BARK);
    }
}

// So angry that he's shaking himself apart, bigger and bigger, and then he stamps, and the ground knows about it.
static void Habit_Mutoh(BenMind* h, BenPose* p) {
    s32 c = h->t % 180;
    f32 k = c / 150.0f;

    FaceYou(h, p);
    if (c < 150) {
        p->shake = DEG(14.0f * k * k);
        p->size.x = p->size.z = 1.0f + (0.35f * k);
        p->headSize = 1.0f + (0.5f * k);
        p->waist.x = DEG(20.0f * k);
        return;
    }
    h->ease = 0.9f;
    p->at.y = (c < 157) ? 25.0f : 0.0f;
    if ((c == 157) && h->free && (h->dist < 400.0f)) {
        Say(h, NA_SE_EN_EYEGOLE_WALK);
        Actor_RequestQuakeAndRumble(h->actor, h->play, 4, 8);
    }
}

// The jugglers have dropped the balls. They're using what they have.
static void Habit_Juggler(BenMind* h, BenPose* p) {
    f32 a = WavAt(h, 36.0f, 0.0f);
    f32 b = WavAt(h, 36.0f, 0.25f);

    h->ease = 1.0f;
    p->headAt.x = 26.0f * a;
    p->headAt.y = 30.0f + (26.0f * b);
    p->head.z = h->t * DEG(20.0f);
    Arm(p, 0, 0.5f, (a < 0.0f) ? 0.8f : -0.1f, 0.5f, 1.0f);
    Arm(p, 1, 0.5f, (a < 0.0f) ? -0.1f : 0.8f, 0.5f, 1.0f);
    if ((h->t % 18) == 0) {
        Say(h, NA_SE_EN_STALKIDS_OTEDAMA1);
    }
}

// He's counting something. Tick, his head's on this side; tick, it's on that. You've come up short, so he leans over
// to look for it in you.
static void Habit_Banker(BenMind* h, BenPose* p) {
    s32 tick = h->t / 20;
    f32 near = Near(h, 170.0f, 70.0f);

    FaceYou(h, p);
    h->ease = 0.6f;
    p->head.z = (tick & 1) ? DEG(38.0f) : DEG(-38.0f);
    p->headAt.z = 34.0f * near;
    p->waist.x = DEG(24.0f * near);
    p->headSize = 1.0f + (0.4f * near);
    if ((h->t % 20) == 0) {
        Say(h, ((tick % 10) == 9) ? NA_SE_EV_HANKO : NA_SE_EV_BANK_MAN_HAND_HIT);
    }
}

// He tiptoes after you with his hands out, and he's a statue when you turn round. If he gets there, you're a rupee
// down.
static void Habit_Sakon(BenMind* h, BenPose* p) {
    FaceYou(h, p);
    p->waist.x = DEG(35.0f);
    p->head.x = DEG(-25.0f);
    if (h->seen) {
        h->ease = 1.0f;
        Arm(p, 0, 0.7f, 1.0f, 0.1f, 1.0f);
        Arm(p, 1, 0.8f, -0.3f, 0.6f, 1.0f);
        return;
    }
    ReachForYou(h, p, 0.0f, 1.0f);
    p->at.y = 6.0f * fabsf(Wav(h, 14.0f));
    Creep(h, 25.0f, 45.0f, 55.0f, NA_SE_NONE);
    if (h->moves && (h->dist < 70.0f) && (h->timer == 0) && (h->alone > 20)) {
        h->timer = 300;
        if (gSaveContext.save.saveInfo.playerData.rupees > 0) {
            Rupees_ChangeBy(-1);
        }
        Say(h, NA_SE_EN_STAL02_LAUGH_SHORT);
        Return(h);
    }
}

// It walks like you do.
static void Habit_Dog(BenMind* h, BenPose* p) {
    FaceYou(h, p);
    p->turn.x = DEG(-82.0f);
    p->at.y = 6.0f + (3.0f * fabsf(Wav(h, 14.0f)));
    p->turn.z = DEG(9.0f * Wav(h, 28.0f));
    p->head.x = DEG(75.0f);
    p->head.z = DEG(40.0f * Wav(h, 100.0f));
    if (Odds(260.0f)) {
        Say(h, NA_SE_EV_SMALL_DOG_WHINE);
    }
}

// Drunk, and swaying the way a snake does. She'd like a kiss.
static void Habit_Aroma(BenMind* h, BenPose* p) {
    f32 near = Near(h, 260.0f, 80.0f);

    FaceYou(h, p);
    Slither(h, p, 9.0f, 0.12f, 0.5f);
    p->turn.z = DEG(8.0f * Wav(h, 70.0f));
    Toward(h, p, 40.0f * near);
    p->headAt.z = 22.0f * near;
    p->headSize = 1.0f + (0.35f * near);
    Arm(p, 2, 1.0f, 0.2f, 0.7f, near);
    if ((near > 0.8f) && Odds(70.0f)) {
        Say(h, NA_SE_EN_LIKE_UNARI);
    }
}

// She hangs over the floor of the room she's to be married in, going round.
static void Habit_Bride(BenMind* h, BenPose* p) {
    p->at.y = 34.0f + (5.0f * Wav(h, 80.0f));
    p->turn.y = h->t * DEG(1.5f);
    p->turn.z = DEG(6.0f * Wav(h, 120.0f));
    p->head.x = DEG(45.0f);
    p->head.z = DEG(50.0f);
    Arm(p, 2, 0.15f, -1.0f, 0.1f, 1.0f);
    if (Odds(200.0f)) {
        Say(h, NA_SE_EV_TREE_SWING);
    }
}

// It's the bag that wants to look at you. She comes with it, backwards.
static void Habit_BombLady(BenMind* h, BenPose* p) {
    p->turn.y = h->yaw + 0x8000;
    p->waist.x = DEG(30.0f + (6.0f * Wav(h, 24.0f)));
    p->head.y = DEG(20.0f * Wav(h, 9.0f)); // no, no, no
    if (Creep(h, 45.0f, 40.0f, 65.0f, NA_SE_EV_POT_MOVE_START) && Odds(3.0f)) {
        Say(h, NA_SE_VO_BBVO00);
    }
}

// The fuse gets shorter. His head gets bigger. It doesn't go off, this time.
static void Habit_BombMan(BenMind* h, BenPose* p) {
    s32 c = h->t % 200;
    f32 k = c / 160.0f;

    FaceYou(h, p);
    if (c < 160) {
        p->headSize = 1.0f + (0.9f * k * k) + (0.08f * sinf(c * k * 0.9f));
        p->shake = DEG(5.0f * k * k);
        Arm(p, 2, 0.6f, 0.7f, 0.0f, k);
        Fore(p, 2, -0.8f, 0.6f, 0.1f); // holding it on
        if (((c % 40) == 0) && (h->dist < 350.0f)) {
            Say(h, NA_SE_EV_FLAME_IGNITION);
        }
    } else {
        h->ease = 1.0f;
        p->headSize = 0.35f;
        p->head.x = DEG(60.0f);
        if (c == 160) {
            Say(h, NA_SE_EV_MUJURA_BALLOON_BROKEN);
        }
    }
}

// Her head tips over, very slowly, to look at you from the side, then from underneath; then it's straight again.
static void Habit_Receptionist(BenMind* h, BenPose* p) {
    s32 c = h->t % 220;

    FaceYou(h, p);
    if (c < 200) {
        p->head.z = (s16)(c * DEG(0.9f));
        p->headAt.y = -6.0f * (c / 200.0f);
        h->ease = 0.4f;
    } else {
        h->ease = 1.0f;
        p->shake = DEG(4.0f);
        if (c == 200) {
            Say(h, NA_SE_EN_STAL_WALK);
        }
    }
}

// Now she's behind the counter; now there's only a hand over the edge of it; now she's behind the other end.
static void Habit_TreasureGirl(BenMind* h, BenPose* p) {
    s32 c = h->t % 150;
    f32 side = (((h->t / 150) + (h->hash & 1)) & 1) ? 1.0f : -1.0f;

    FaceYou(h, p);
    p->at.x = 26.0f * side;
    if (c < 45) {
        p->at.y = -1.2f * h->tall;
        Arm(p, 0, 0.1f, 1.0f, 0.0f, 1.0f);
    } else {
        p->head.z = DEG(-30.0f * side);
        p->headSize = 1.0f + (0.3f * Near(h, 200.0f, 80.0f));
    }
    if (c == 45) {
        Say(h, NA_SE_EV_TBOX_UNLOCK);
    }
}

// She rocks. The longer you look, the faster. When you're close enough to stop her, she takes her hands off her face.
static void Habit_Pamela(BenMind* h, BenPose* p) {
    f32 speed = 60.0f - CLAMP_MAX(h->watched * 0.25f, 48.0f);
    f32 near = Near(h, 160.0f, 90.0f);

    h->a += (2.0f * M_PIf) / speed;
    if (h->a > (2.0f * M_PIf)) {
        h->a -= 2.0f * M_PIf;
    }
    p->waist.x = DEG(28.0f + (28.0f * sinf(h->a) * (1.0f - near)));
    Arm(p, 2, 0.4f, 0.4f, 0.8f, 1.0f - near);
    Fore(p, 2, -0.7f, 1.0f, -0.3f);
    if (near > 0.5f) {
        h->ease = 1.0f;
        HeadToYou(h, p, 0x7FFF);
        if (h->mode == 0) {
            Say(h, NA_SE_VO_PMVO01);
        }
    }
    h->mode = (near > 0.5f);
}

// Half of him wants to get to you, and the other half is bent over backwards, being dragged.
static void Habit_PamelasFather(BenMind* h, BenPose* p) {
    p->waist.x = DEG(-105.0f + (12.0f * Wav(h, 17.0f)));
    p->head.z = 0x8000;
    Arm(p, 2, 0.5f, -1.0f, -0.4f, 1.0f);
    p->shake = DEG(5.0f);
    p->at.y = 3.0f * Wav(h, 11.0f);
}

// There's a leg of it left in there. He coughs, and holds his throat, and his neck fills up.
static void Habit_PamelasFatherHealed(BenMind* h, BenPose* p) {
    s32 c = h->t % 130;

    if (c > 90) {
        h->ease = 0.7f;
        p->waist.x = DEG(((c / 6) & 1) ? 50.0f : 15.0f);
        p->headAt.y = ((c / 6) & 1) ? 12.0f : 0.0f;
        Arm(p, 2, 0.5f, 0.1f, 0.6f, 1.0f);
        Fore(p, 2, -0.8f, 0.6f, 0.1f);
        if ((c % 12) == 0) {
            Say(h, NA_SE_VO_GBVO02);
        }
    } else {
        HeadToYou(h, p, 0x3000);
        p->head.x = DEG(-10.0f);
    }
}

// He weighs you. This hand, that hand, and his head goes over to whichever's the heavier.
static void Habit_CuriosityMan(BenMind* h, BenPose* p) {
    f32 k = Wav(h, 90.0f);

    FaceYou(h, p);
    Arm(p, 0, 1.0f, 0.6f * k, 0.5f, 1.0f);
    Arm(p, 1, 1.0f, -0.6f * k, 0.5f, 1.0f);
    p->waist.z = DEG(12.0f * k);
    p->head.z = DEG(-55.0f * k);
    p->headAt.z = 14.0f * Near(h, 200.0f, 80.0f);
    if (((h->t % 90) == 22) && Odds(2.0f)) {
        Say(h, NA_SE_EV_RUPY_FALL);
    }
}

// There's a hook in him, and somebody's reeling it in: a tug, a tug, and then a great heave.
static void Habit_BeachFisherman(BenMind* h, BenPose* p) {
    s32 c = h->t % 140;
    s32 tug = (c == 60) || (c == 61) || (c == 82) || (c == 83);
    s32 heave = (c >= 104) && (c < 114);

    h->ease = (tug || heave) ? 0.9f : 0.12f;
    p->headAt.z = heave ? 30.0f : (tug ? 12.0f : 0.0f);
    p->headAt.y = heave ? 14.0f : 0.0f;
    p->head.x = heave ? DEG(-70.0f) : DEG(20.0f);
    p->waist.x = heave ? DEG(60.0f) : DEG(-8.0f);
    p->at.y = heave ? 12.0f : 0.0f;
    Arm(p, 2, 0.6f, -0.5f, -0.8f, heave ? 1.0f : 0.0f);
    if ((c == 60) || (c == 82) || (c == 104)) {
        Say(h, heave ? NA_SE_EV_FISH_LEAP : NA_SE_IT_FISHING_REEL_SLOW);
    }
}

// Up out of the bowl, it looks round the room for you like a periscope. When it's found you it beckons. (The game has
// it come up once you're within 70 units, and go down again past 140.)
static void Habit_ToiletHand(BenMind* h, BenPose* p) {
    if (h->actor->scale.y < 0.005f) {
        h->timer = 60; // still down there
    }
    if ((h->timer != 0) || (h->dist > 95.0f)) {
        p->turn.y = h->t * DEG(6.0f);
        p->size.y = 1.3f + (0.25f * Wav(h, 60.0f));
        return;
    }
    FaceYou(h, p);
    p->size.y = 1.6f;
    p->turn.x = DEG(18.0f + (14.0f * Wav(h, 18.0f)));
    Slither(h, p, 14.0f, 0.35f, 0.7f);
    if (Odds(150.0f)) {
        Say(h, NA_SE_EV_TOILET_WATER);
    }
}

// Round and round and round and round. From the waist up.
static void Habit_GuruGuru(BenMind* h, BenPose* p) {
    f32 speed = 5.0f + (22.0f * Near(h, 500.0f, 80.0f));

    h->ease = 1.0f;
    h->spin += DEG(speed);
    p->waist.y = h->spin;
    p->head.z = DEG(speed); // thrown outwards
    p->head.y = -h->spin * 2;
}

// They dance, and they never leave the spot, and they never look at each other. They're both looking at you.
static void Habit_HoneyAndDarling(BenMind* h, BenPose* p) {
    s32 c = h->t % 200;

    if (c < 150) {
        h->ease = 0.5f;
        h->spin += DEG(4.0f + (c * 0.12f));
        p->turn.y = h->spin;
        p->at.x = 18.0f * Math_SinS(h->spin);
        p->at.z = 18.0f * Math_CosS(h->spin);
        p->turn.z = DEG(12.0f);
        return;
    }
    h->ease = 1.0f;
    FaceYou(h, p);
    p->head.z = DEG(90.0f);
    if (c == 150) {
        Say(h, NA_SE_VO_HNVO00);
    }
}

// The same two, by day, still dipping: down until her hair's on the floor, and they stay there.
static void Habit_HoneyAndDarlingDip(BenMind* h, BenPose* p) {
    f32 dip = CLAMP((1.4f * Wav(h, 130.0f)), -0.1f, 1.0f);

    FaceYou(h, p);
    p->turn.z = DEG(70.0f * dip);
    p->at.y = 8.0f * dip;
    p->waist.y = DEG(40.0f * dip);
    p->head.x = DEG(-60.0f * dip);
}

// All of his mouths are talking and he can't hear himself. He covers his ears and gets lower and lower.
static void Habit_Mayor(BenMind* h, BenPose* p) {
    f32 low = CLAMP(h->watched / 100.0f, 0.0f, 1.0f);

    Arm(p, 2, 0.9f, 0.5f, 0.2f, 1.0f);
    Fore(p, 2, -0.6f, 0.9f, 0.0f);
    p->head.y = DEG(24.0f * Wav(h, 5.0f));
    p->at.y = -0.35f * h->tall * low;
    p->shake = DEG(3.0f + (4.0f * low));
    if (Odds(90.0f)) {
        Say(h, NA_SE_VO_DTVO00);
    }
}

// The armour's coming apart, since there's nobody in it to hold it together; then it remembers itself, with a clank.
static void Habit_Viscen(BenMind* h, BenPose* p) {
    s32 c = h->t % 170;

    if (c < 140) {
        p->gap = 1.0f + (0.55f * Ease(c / 140.0f));
        p->at.y = 6.0f * (c / 140.0f);
        p->head.y = DEG(c * 1.3f);
        h->ease = 0.3f;
    } else {
        h->ease = 1.0f;
        FaceYou(h, p);
        if (c == 140) {
            Say(h, NA_SE_EN_IRONNACK_ARMOR_HIT);
        }
    }
}

// The jaw's hanging. The head above it weaves like a cobra's, always level, always at you.
static void Habit_VeiledPirate(BenMind* h, BenPose* p) {
    HeadToYou(h, p, 0x4000);
    p->headAt.x = 9.0f * Wav(h, 32.0f);
    p->headAt.y = 5.0f * Wav(h, 16.0f);
    p->headAt.z = 6.0f;
    p->head.x = DEG(20.0f);
    p->waist.z = DEG(-8.0f * Wav(h, 32.0f));
}

// The sisters dance for the troupe bent over backwards, walking on their hands.
static void Habit_RosaSister(BenMind* h, BenPose* p) {
    f32 k = CLAMP(1.6f * WavAt(h, 160.0f, (h->actor->params & 0x8000) ? 0.5f : 0.0f), 0.0f, 1.0f);

    p->waist.x = DEG(-150.0f * k);
    p->head.x = DEG(-30.0f * k);
    p->head.y = DEG(180.0f * k);
    Arm(p, 2, 0.35f, -1.0f, -0.2f, k);
    p->at.y = -0.08f * h->tall * k;
    p->at.x = 14.0f * k * Wav(h, 24.0f);
    p->turn.y = DEG(20.0f * k * Wav(h, 12.0f));
    if (k == 0.0f) {
        FaceYou(h, p);
        p->head.z = DEG(20.0f * Wav(h, 40.0f));
    }
}

// The body dances. The head has nothing to do with it: it stays exactly where it is, and watches, while the rest of
// him goes round underneath.
static void Habit_Kamaro(BenMind* h, BenPose* p) {
    h->ease = 0.7f;
    h->spin += DEG(7.0f);
    p->turn.y = h->spin;
    HeadToYou(h, p, 0x7FFF);
    p->waist.z = DEG(25.0f * Wav(h, 26.0f));
    p->head.z = -p->waist.z / 2;
    Arm(p, 2, 1.0f, 0.3f * Wav(h, 13.0f), 0.0f, 0.8f);
}

// They giggle behind their hands with their shoulders going. When you're not looking, you hear hooves.
static void Habit_GormanBrother(BenMind* h, BenPose* p) {
    f32 bob = fabsf(Wav(h, 9.0f));

    FaceYou(h, p);
    p->waist.x = DEG(38.0f);
    p->head.x = DEG(-38.0f - (10.0f * bob));
    p->head.z = DEG((h->hash & 1) ? 32.0f : -32.0f);
    p->at.y = 4.0f * bob;
    Arm(p, 2, 0.4f, 0.0f, 0.9f, 1.0f);
    Fore(p, 2, -0.9f, 0.4f + (0.3f * bob), 0.4f);
    if (Creep(h, 40.0f, 60.0f, 70.0f, NA_SE_EV_HORSE_WALK) && Odds(4.0f)) {
        Say(h, NA_SE_EV_KID_HORSE_GROAN);
    }
}

// He cries until he runs down his own legs. In a while there's enough of him to stand up again.
static void Habit_Gorman(BenMind* h, BenPose* p) {
    f32 melt = 0.5f - (0.5f * WavAt(h, 260.0f, 0.25f));

    p->size.y = 1.0f - (0.62f * melt);
    p->size.x = p->size.z = 1.0f + (0.55f * melt);
    p->head.x = DEG(35.0f * melt);
    p->head.z = DEG(25.0f * melt);
    p->shake = DEG(1.5f);
    HeadToYou(h, p, DEG(80.0f * (1.0f - melt)));
    if (Odds(140.0f)) {
        Say(h, (melt > 0.5f) ? NA_SE_EV_BOILED_WATER_S : NA_SE_VO_TA_CRY_0);
    }
}

// He mustn't be late. He runs on the spot when he's standing still, and he's looked at where his watch would be, and
// at you, and at where his watch would be. When you turn your back he's overtaken you.
static void Habit_Postman(BenMind* h, BenPose* p) {
    s32 c = h->t % 60;

    h->ease = 0.7f;
    p->at.y = 7.0f * fabsf(Wav(h, 7.0f));
    p->waist.x = DEG(14.0f);
    if (c < 14) {
        Arm(p, 1, 0.3f, 0.2f, 0.9f, 1.0f);
        Fore(p, 1, -0.9f, 0.2f, 0.3f);
        p->head.x = DEG(50.0f);
    } else {
        HeadToYou(h, p, 0x7FFF);
    }
    if ((h->t % 7) == 0) {
        Say(h, NA_SE_EV_POSTMAN_WALK);
    }
    if (Odds(200.0f)) {
        Behind(h, 90.0f);
    }
}

// He pours himself: over he goes, stiff as a bottle, until it's all out, and then he's standing there.
static void Habit_Barkeeper(BenMind* h, BenPose* p) {
    s32 c = h->t % 180;

    FaceYou(h, p);
    if (c < 130) {
        p->turn.x = DEG(62.0f * Ease(c / 130.0f));
        p->head.x = DEG(-20.0f);
        Arm(p, 2, 0.2f, -1.0f, 0.0f, 1.0f);
        h->ease = 0.4f;
        if (c == 100) {
            Say(h, NA_SE_EV_BOTTLE_WATERING);
        }
    } else {
        h->ease = 0.8f;
        p->head.z = DEG(12.0f);
        if (c == 130) {
            Say(h, NA_SE_EV_BOTTLE_CAP_CLOSE);
        }
    }
}

// He points at the moon, with his head right back. While you're not looking, he's stopped pointing at the moon.
static void Habit_Astronomer(BenMind* h, BenPose* p) {
    f32 you = CLAMP(1.0f - (h->watched / 50.0f), 0.0f, 1.0f);

    h->ease = 0.15f;
    if (you > 0.5f) {
        FaceYou(h, p);
        Arm(p, 0, 0.0f, 0.1f, 1.0f, 1.0f);
        return;
    }
    p->head.x = DEG(-75.0f);
    Arm(p, 0, 0.15f, 1.0f, 0.3f, 1.0f);
    p->waist.x = DEG(-14.0f);
    if (h->watched == 60) {
        Say(h, NA_SE_EN_MOON_SCREAM1);
    }
}

// She can't say it, so she's trying to show you. It's about something behind you.
static void Habit_Townswoman(BenMind* h, BenPose* p) {
    f32 k = fabsf(Wav(h, 30.0f));

    FaceYou(h, p);
    p->head.y = DEG(35.0f * Wav(h, 8.0f));
    Arm(p, 0, 0.2f, 0.4f, 1.0f, 1.0f);
    Arm(p, 1, 0.5f, 0.3f, 0.6f, 1.0f);
    Fore(p, 1, -0.9f, 0.7f * k, 0.2f);
    p->shake = DEG(2.5f);
}

// He's still picking them off. There aren't any more on him, and he's still picking them off.
static void Habit_BeardedMan(BenMind* h, BenPose* p) {
    s32 pick = h->t / 9;
    f32 up = (f32)((pick * 7) % 10) * 0.1f;

    h->ease = 0.8f;
    HeadToYou(h, p, 0x2800);
    p->head.x = DEG(20.0f);
    Arm(p, pick & 1, 0.6f, 0.2f + (0.5f * up), 0.7f, 1.0f);
    Fore(p, pick & 1, -0.8f, 1.0f - (1.6f * up), -0.1f);
    p->shake = DEG(3.0f);
    if (Odds(100.0f)) {
        Say(h, NA_SE_EN_STALTU_WAVE);
    }
}

// He was a spider too long. From across the room he's on the ceiling; he lets himself down on nothing as you come.
static void Habit_HealedMan(BenMind* h, BenPose* p) {
    f32 near = Near(h, 420.0f, 170.0f);

    if (near >= 1.0f) {
        FaceYou(h, p);
        Arm(p, 2, 1.0f, 0.5f, 0.3f, 1.0f);
        Fore(p, 2, 0.4f, -1.0f, 0.3f);
        return;
    }
    if ((h->t % 40) == 1) {
        h->a = Roof(h);
    }
    p->turn.z = 0x8000;
    p->turn.y = h->yaw + DEG(50.0f * Wav(h, 90.0f) * near);
    p->at.y = CLAMP_MIN(h->a * (1.0f - near), h->tall * CHAOS_STRETCH_Y);
    Slither(h, p, 10.0f, 0.5f, 1.7f);
    if (Odds(160.0f)) {
        Say(h, NA_SE_EN_STALTU_DOWN);
    }
}

// He's waving. He's been waving since before you could see him, and he's not going to be able to stop.
static void Habit_WavingMan(BenMind* h, BenPose* p) {
    f32 w = Wav(h, 9.0f - (5.0f * Near(h, 800.0f, 100.0f)));

    h->ease = 1.0f;
    FaceYou(h, p);
    Arm(p, 0, 0.9f * w, 1.0f, 0.1f, 1.0f);
    p->waist.z = DEG(-9.0f * w);
    p->head.z = DEG(20.0f * w);
}

// She's asleep in her chair with her chin on her chest. When you're not looking, she's standing behind it.
static void Habit_Grandmother(BenMind* h, BenPose* p) {
    if (h->seen) {
        h->ease = (h->watched < 4) ? 1.0f : 0.1f;
        p->head.x = DEG(45.0f + (6.0f * Wav(h, 90.0f)));
        p->head.z = DEG(20.0f);
        if (h->watched > 160) { // she knows
            p->head.x = DEG(-10.0f);
            HeadToYou(h, p, 0x5000);
        }
        return;
    }
    p->size.y = 1.7f;
    p->at.y = 14.0f;
    FaceYou(h, p);
    if (h->alone == 30) {
        Say(h, NA_SE_EV_CHAIR_ROLL);
    }
}

// He falls out of the tree. He's been falling out of it all day, and every time it kills him. He fills out again, and
// has a look at you, and he's back up there.
static void Habit_TreeMan(BenMind* h, BenPose* p) {
    s32 c = h->t % 120;
    f32 drop = h->actor->world.pos.y - h->actor->floorHeight; // (it's 120 units, till you knock him out of it for real)
    f32 k = c / 11.0f;

    if ((drop < 20.0f) || (drop > 300.0f)) {
        drop = 0.0f;
    }
    if (c < 12) {
        h->ease = 1.0f;
        p->at.y = (drop > 0.0f) ? (-drop * SQ(k)) : (187.0f * (1.0f - SQ(k)));
        p->turn.x = c * DEG(14.0f);
        Arm(p, 2, 1.0f, 1.0f, 0.0f, 1.0f);
        if (c == 11) {
            Say(h, NA_SE_EV_HUMAN_BOUND);
        }
        return;
    }
    p->at.y = -drop;
    if (c < 50) {
        h->ease = 1.0f;
        p->size.y = 0.14f;
        p->size.x = p->size.z = 1.7f;
    } else {
        h->ease = 0.08f; // he fills out again
        FaceYou(h, p);
        p->shake = (c < 90) ? DEG(5.0f) : 0;
    }
}

// Two faces and they don't agree about you: a nod, and a shake of the head.
static void Habit_Stranger(BenMind* h, BenPose* p) {
    FaceYou(h, p);
    p->head.x = DEG(20.0f * Wav(h, 13.0f));
    p->head.y = DEG(35.0f * Wav(h, 17.0f));
    p->turn.z = DEG(10.0f * Wav(h, 61.0f));
}

// You never see him move. He's leaning over; he's upright; his head's on its side; he's nearer. Then he laughs.
static void Habit_MaskSalesman(BenMind* h, BenPose* p) {
    s32 shot = h->t / 35;
    s32 n = (shot * 5) % 7;

    h->ease = 1.0f;
    FaceYou(h, p);
    p->waist.x = (n == 1) ? DEG(55.0f) : ((n == 4) ? DEG(-35.0f) : 0);
    p->head.z = (n == 2) ? DEG(90.0f) : ((n == 5) ? DEG(-50.0f) : 0);
    p->headSize = (n == 3) ? 1.6f : 1.0f;
    p->size.y = (n == 6) ? 1.45f : 1.0f;
    if (n & 1) {
        Arm(p, 2, 0.5f, 0.1f, 0.9f, 1.0f);
        Fore(p, 2, -0.9f, 0.3f, 0.5f);
    } else if (n == 4) {
        Arm(p, 2, 1.0f, 0.6f, 0.0f, 1.0f);
    }
    if ((h->t % 35) == 0) {
        Toward(h, p, 0.0f);
        if (n == 3) {
            Say(h, NA_SE_VO_FR_LAUGH_0);
        }
    }
    Creep(h, 60.0f, 70.0f, 75.0f, NA_SE_NONE);
}

/* ---- The swamp --------------------------------------------------------------------------------------------------- */

// Asleep. Her head goes round like an owl's to see who it is, all the way, and round again, and she never wakes.
static void Habit_Kotake(BenMind* h, BenPose* p) {
    p->head.y = h->t * DEG(2.5f);
    p->headAt.y = 4.0f + (4.0f * Wav(h, 60.0f));
    p->at.y = 4.0f * Wav(h, 60.0f);
    if (((h->t % 144) == 0) && (h->dist < 260.0f)) {
        Say(h, NA_SE_EN_KOTAKE_SLEEP);
    }
}

// On her broom, she's under it as often as on it.
static void Habit_KotakeFlying(BenMind* h, BenPose* p) {
    p->turn.z = (s16)(h->t * DEG(6.0f));
    HeadToYou(h, p, 0x7FFF);
    p->headSize = 1.0f + (0.3f * Near(h, 600.0f, 200.0f));
}

// What's left when you burn an insect: it draws itself in, and lets go, and draws itself in.
static void Habit_Koume(BenMind* h, BenPose* p) {
    f32 k = 0.5f + (0.5f * Wav(h, 70.0f));

    Slither(h, p, 24.0f * k, 0.05f, 0.0f);
    p->waist.x = DEG(35.0f * k);
    p->shake = DEG(3.0f * k);
    HeadToYou(h, p, 0x7FFF);
    if (((h->t % 70) == 17) && Odds(3.0f)) {
        Say(h, NA_SE_EN_KOUME_ILL);
    }
}

// She's flying the boat ride facing backwards, so as not to miss your face.
static void Habit_KoumeFlying(BenMind* h, BenPose* p) {
    p->waist.y = h->yaw;
    p->headAt.y = 8.0f * fabsf(Wav(h, 20.0f));
    p->head.z = DEG(180.0f * CLAMP(2.0f * Wav(h, 100.0f), 0.0f, 1.0f));
    if (Odds(240.0f)) {
        Say(h, NA_SE_EN_KOUME_LAUGH);
    }
}

// Peck. Peck. Peck peck peck. Then it's perfectly still, and has been looking at you for some time.
static void Habit_Rooster(BenMind* h, BenPose* p) {
    s32 c = h->t % 110;

    h->ease = 0.9f;
    if (c < 60) {
        p->turn.x = ((c % 10) < 4) ? DEG(35.0f) : 0;
        p->turn.y = DEG(((c / 20) - 1) * 30.0f);
        if ((c % 10) == 1) {
            Say(h, NA_SE_EV_WOODPLATE_BOUND);
        }
    } else {
        FaceYou(h, p);
        p->turn.z = (c > 85) ? DEG(75.0f) : 0;
        p->size.y = (c > 100) ? 1.5f : 1.0f;
        if (c == 101) {
            Say(h, NA_SE_EV_CHICKEN_CRY_M);
        }
    }
}

// He only moves in pictures. Between one and the next he's holding that pose, and he's holding it for you.
static void Habit_SwampGuide(BenMind* h, BenPose* p) {
    s32 n = h->t / 28;
    u32 r = (n * 2654435761u) ^ h->hash;

    h->ease = 1.0f;
    FaceYou(h, p);
    p->turn.y += (s16)((r & 0x1FFF) - 0x1000);
    p->waist.x = (s16)(((r >> 4) & 0x3FFF) - 0x1800);
    p->waist.z = (s16)(((r >> 9) & 0x1FFF) - 0x1000);
    p->head.z = (s16)(((r >> 13) & 0x3FFF) - 0x2000);
    Arm(p, 0, ((r >> 16) & 3) - 1.0f, ((r >> 18) & 3) - 1.4f, 0.7f, 1.0f);
    Arm(p, 1, ((r >> 20) & 3) - 1.0f, ((r >> 22) & 3) - 1.4f, 0.7f, 1.0f);
    if ((h->t % 28) == 0) {
        Still(h, 14);
        if (h->dist < 400.0f) {
            Say(h, NA_SE_SY_CAMERA_SHUTTER);
        }
    }
}

// The target. He goes along behind the counter from one side to the other on a rail, stiff, and at the end he flips.
static void Habit_GalleryMan(BenMind* h, BenPose* p) {
    s32 c = h->t % 160;
    f32 x = (c < 80) ? ((c / 40.0f) - 1.0f) : (3.0f - (c / 40.0f));

    h->ease = 0.8f;
    p->at.x = 34.0f * x;
    p->turn.y = (c < 80) ? 0 : 0x8000;
    p->head.y = (c < 80) ? 0 : 0x8000;
    Arm(p, 2, 1.0f, 0.0f, 0.0f, 1.0f);
    if ((c == 0) || (c == 80)) {
        Say(h, NA_SE_EV_SMALL_WOODPLATE_BOUND_0);
    }
}

// He digs himself in, up to the neck. While you're not looking he's come up somewhere nearer.
static void Habit_Dampe(BenMind* h, BenPose* p) {
    s32 c = h->t % 120;
    f32 deep = CLAMP((c - 20) / 70.0f, 0.0f, 1.0f);

    HeadToYou(h, p, 0x5000);
    p->at.y = -0.65f * h->tall * deep;
    p->waist.x = DEG(20.0f + (22.0f * Wav(h, 12.0f) * (1.0f - deep)));
    p->turn.y = DEG(8.0f * Wav(h, 7.0f));
    if (((c % 24) == 0) && (c < 100)) {
        Say(h, NA_SE_EV_DIG_UP);
    }
    Creep(h, 90.0f, 70.0f, 80.0f, NA_SE_EV_DIG_UP);
}

// The chicks want out. His head goes like a hen's, and his elbows go like wings.
static void Habit_Grog(BenMind* h, BenPose* p) {
    s32 c = h->t % 16;
    f32 flap = fabsf(Wav(h, 6.0f)) * (((h->t % 100) > 70) ? 1.0f : 0.2f);

    h->ease = 0.7f;
    FaceYou(h, p);
    p->headAt.z = (c < 8) ? 16.0f : -2.0f;
    p->head.y = (((h->t / 48) % 3) - 1) * DEG(50.0f);
    Arm(p, 2, 1.0f, 0.6f * flap, -0.4f, 1.0f);
    Fore(p, 2, -0.5f, 0.6f, 0.4f);
    if (Odds(120.0f)) {
        Say(h, NA_SE_EV_CHICK_SONG);
    }
}

// From a branch that isn't there, by its feet, backwards and forwards. It stops when you stop.
static void Habit_Monkey(BenMind* h, BenPose* p) {
    Player* player = GET_PLAYER(h->play);
    f32 k = (player->actor.speed > 0.5f) ? 1.0f : 0.15f;

    h->a += (k - h->a) * 0.05f;
    p->turn.z = 0x8000;
    p->turn.x = DEG(38.0f * h->a * Wav(h, 34.0f));
    p->at.y = (1.5f * h->tall) + 10.0f;
    p->turn.y = -h->yaw;
    Arm(p, 2, 0.2f, 1.0f, 0.2f, 1.0f); // (hanging down)
    if (Odds(200.0f)) {
        Say(h, NA_SE_EV_MONKEY_VO_SADNESS);
    }
}

// It's caught your scent. The snout goes out ahead of it, further than a snout can.
static void Habit_PatrolGuard(BenMind* h, BenPose* p) {
    f32 sniff = fabsf(Wav(h, 20.0f)) * (0.4f + (0.6f * Near(h, 600.0f, 200.0f)));

    p->size.z = 1.0f + (0.7f * sniff);
    p->size.y = 1.0f - (0.15f * sniff);
    p->turn.x = DEG(14.0f * Wav(h, 10.0f));
}

// The guards at the doors come up together and go down together, a wave of them, out of step with nothing.
static void Habit_DoorGuard(BenMind* h, BenPose* p) {
    f32 k = sinf((h->play->gameplayFrames * 0.12f) + (h->actor->world.pos.x * 0.012f));

    p->size.y = 1.0f + (0.5f * k);
    p->size.x = p->size.z = 1.0f - (0.25f * k);
    p->turn.y = DEG(20.0f * k);
}

// He bows. He goes on bowing, until he's looking at you from between his own legs.
static void Habit_DekuButler(BenMind* h, BenPose* p) {
    f32 k = CLAMP(1.5f * Wav(h, 170.0f), 0.0f, 1.0f);

    p->turn.y = h->yaw + DEG(180.0f * k); // his back to you, by then
    p->waist.x = DEG(165.0f * k);
    p->head.x = DEG(20.0f * k);
    Arm(p, 2, 1.0f, 0.2f, 0.0f, k);
    if ((h->t % 170) == 28) {
        Say(h, NA_SE_EV_TREE_SWING);
    }
}

// The tantrum. Every time he lands he's bigger, and the hall jumps; then he lets it all out at once.
static void Habit_DekuKing(BenMind* h, BenPose* p) {
    s32 n = (h->t / 24) % 7;
    s32 c = h->t % 24;

    FaceYou(h, p);
    if (n == 6) {
        h->ease = 0.15f;
        p->size.y = 0.8f;
        p->shake = DEG(6.0f);
        if (c == 0) {
            Say(h, NA_SE_EN_KINGNUTS_VOICE);
        }
        return;
    }
    h->ease = 0.6f;
    p->size.x = p->size.y = p->size.z = 1.0f + (0.07f * n);
    p->at.y = 24.0f * fabsf(WavAt(h, 48.0f, 0.0f));
    if ((c == 0) && h->free && (h->dist < 350.0f)) {
        Say(h, NA_SE_EN_BIGNUTS_WALK);
        Actor_RequestQuakeAndRumble(h->actor, h->play, 2, 5);
    }
}

// Somebody is playing with her. Up by the arms, a little walk along the air, and dropped.
static void Habit_DekuPrincess(BenMind* h, BenPose* p) {
    s32 c = h->t % 140;

    if (c < 90) {
        h->ease = 0.5f;
        p->at.y = 24.0f + ((c & 8) ? 5.0f : 0.0f);
        p->turn.z = (c & 16) ? DEG(18.0f) : DEG(-18.0f);
        Arm(p, 2, 0.5f, 1.0f, 0.0f, 1.0f);
        p->head.x = DEG(35.0f);
        p->turn.y = c * DEG(4.0f);
    } else {
        h->ease = 0.9f;
        p->at.y = -0.25f * h->tall;
        p->waist.x = DEG(80.0f);
        p->turn.z = DEG(25.0f);
        if (c == 91) {
            Say(h, NA_SE_EV_WOODPLATE_BOUND);
        }
    }
}

// Round, like a top, and tipping over like one, and never quite.
static void Habit_ChamberGuard(BenMind* h, BenPose* p) {
    f32 k = 0.5f + (0.5f * Wav(h, 150.0f));

    h->ease = 1.0f;
    h->spin += DEG(6.0f + (34.0f * k));
    p->turn.y = h->spin;
    p->turn.z = DEG(26.0f * (1.0f - k));
    p->at.y = 3.0f;
}

// Going, going, gone: it's in its flower to the eyes, it's out, it's right up in your face, sold.
static void Habit_ScrubShopkeeper(BenMind* h, BenPose* p) {
    s32 c = h->t % 100;

    FaceYou(h, p);
    h->ease = 0.5f;
    if (c < 40) {
        p->size.y = 0.35f;
        p->size.x = p->size.z = 1.3f;
    } else if (c < 75) {
        p->size.y = 1.2f;
        p->turn.z = ((c / 9) & 1) ? DEG(20.0f) : DEG(-20.0f);
    } else {
        p->size.y = 1.7f;
        p->turn.x = DEG(30.0f * Near(h, 260.0f, 100.0f));
        if (c == 75) {
            Say(h, NA_SE_EN_NUTS_VOICE);
        }
    }
}

// This one's come a long way with that bag, and it's carrying itself the way you'd carry the bag.
static void Habit_ScrubTraveller(BenMind* h, BenPose* p) {
    FaceYou(h, p);
    p->turn.x = DEG(70.0f);
    p->at.y = 10.0f + (5.0f * Wav(h, 26.0f));
    p->head.x = DEG(-60.0f);
    p->turn.z = DEG(14.0f * Wav(h, 52.0f));
    if (Odds(220.0f)) {
        Say(h, NA_SE_EN_NUTS_CLOTHES);
    }
}

// He came to look at the stars. He's found something better, and it's you, so he gets one eye as near as he can.
static void Habit_ScrubStargazer(BenMind* h, BenPose* p) {
    f32 near = Near(h, 300.0f, 90.0f);

    FaceYou(h, p);
    p->turn.x = DEG(-50.0f + (75.0f * near));
    p->turn.z = DEG(40.0f * near);
    p->size.z = 1.0f + (0.8f * near);
}

// The lift goes up. The lift goes down. He's as long as he needs to be.
static void Habit_ScrubLift(BenMind* h, BenPose* p) {
    f32 k = Wav(h, 60.0f);

    p->size.y = 1.25f + (0.75f * k);
    p->size.x = p->size.z = 1.0f - (0.3f * k);
    FaceYou(h, p);
    if ((h->t % 60) == 0) {
        Say(h, NA_SE_EV_ELEVATOR_MOVE);
    }
}

// It stands up like a man, with its hands at its sides, and waits for you to say something.
static void Habit_Frog(BenMind* h, BenPose* p) {
    f32 puff = CLAMP(Wav(h, 50.0f), 0.0f, 1.0f);

    FaceYou(h, p);
    p->size.y = 1.7f;
    p->size.x = p->size.z = 0.75f + (0.4f * puff);
    p->turn.x = DEG(-35.0f);
    p->head.x = DEG(35.0f);
    Arm(p, 2, 0.35f, -1.0f, 0.0f, 1.0f);
    if ((h->t % 100) == 12) {
        Say(h, NA_SE_EV_FROG_CRY_0);
    }
}

/* ---- Romani Ranch and the road ----------------------------------------------------------------------------------- */

// They want her back. Up she goes, arms out, no hurry at all; and then They let go.
static void Habit_Romani(BenMind* h, BenPose* p) {
    s32 c = h->t % 240;

    if (c < 180) {
        f32 k = Ease(c / 180.0f);

        h->ease = 0.5f;
        p->at.y = 60.0f * k;
        p->turn.y = (s16)(c * DEG(3.0f));
        p->head.x = DEG(-60.0f * k);
        Arm(p, 2, 1.0f, 0.15f, 0.0f, k);
        if ((c == 60) && (h->dist < 400.0f)) {
            Say(h, NA_SE_EV_UFO_LIGHT_BEAM);
        }
    } else {
        h->ease = 0.6f;
        FaceYou(h, p);
        if (c < 200) {
            p->waist.x = DEG(70.0f);
            p->at.y = -4.0f;
        }
        if (c == 183) {
            Say(h, NA_SE_EV_HUMAN_BOUND);
        }
    }
}

// Tonight she's awake, and listening. Her head goes straight up to every sound that you can't hear.
static void Habit_RomaniListening(BenMind* h, BenPose* p) {
    s32 n = h->t / 45;

    h->ease = 0.8f;
    p->head.y = (s16)((n * 2654435761u) >> 17) - 0x4000;
    p->head.x = (n & 1) ? DEG(-55.0f) : DEG(-10.0f);
    if ((n % 4) == 3) { // and sometimes it's you
        HeadToYou(h, p, 0x7FFF);
        p->head.x = 0;
        p->head.z = DEG(45.0f);
    }
}

// Her smile's on its side, and it goes on round, like the hand of a clock.
static void Habit_Cremia(BenMind* h, BenPose* p) {
    FaceYou(h, p);
    p->head.z = (s16)(h->t * DEG(1.2f));
    p->waist.z = DEG(12.0f * Wav(h, 80.0f));
    Arm(p, 2, 0.35f, -0.6f, 0.8f, 0.9f); // as if she still had hold of the reins
    if (Creep(h, 80.0f, 60.0f, 70.0f, NA_SE_NONE) && Odds(3.0f)) {
        Say(h, NA_SE_VO_CRVO00);
    }
}

// She drives, and looks at the road, and looks at you, and doesn't look at the road.
static void Habit_CremiaCart(BenMind* h, BenPose* p) {
    f32 k = CLAMP(2.0f * WavAt(h, 200.0f, 0.1f), 0.0f, 1.0f);

    p->head.y = DEG(180.0f * k);
    p->head.z = DEG(30.0f * k * Wav(h, 25.0f));
    p->headAt.y = 10.0f * k;
}

// It's got up on its hind legs, and it's taller than you'd think.
static void Habit_Cow(BenMind* h, BenPose* p) {
    f32 near = Near(h, 420.0f, 140.0f);

    p->turn.y = h->yaw;
    p->turn.x = DEG(-78.0f * near);
    p->at.y = 34.0f * near;
    p->head.x = DEG(85.0f * near);
    p->head.z = DEG(160.0f * Wav(h, 220.0f) * (1.0f - near));
    p->turn.z = DEG(5.0f * near * Wav(h, 40.0f));
    if (Odds((near > 0.5f) ? 90.0f : 400.0f)) {
        Say(h, NA_SE_EV_COW_CRY);
    }
}

// He sits on the air with his eyes shut. You never see the cut; only that he's not where he was, and your ears ring.
static void Habit_Swordmaster(BenMind* h, BenPose* p) {
    s32 c = h->t % 130;

    FaceYou(h, p);
    if (c < 100) {
        p->at.y = 14.0f + (4.0f * Wav(h, 50.0f));
        p->head.x = DEG(20.0f);
        Arm(p, 2, 0.6f, -0.4f, 0.6f, 1.0f);
        return;
    }
    h->ease = 1.0f;
    if (c < 112) {
        Toward(h, p, 45.0f * Near(h, 400.0f, 90.0f));
        p->waist.x = DEG(40.0f);
        Arm(p, 0, 1.0f, 0.1f, -0.7f, 1.0f);
        Arm(p, 1, -0.3f, 0.1f, 1.0f, 1.0f);
        if (c == 100) {
            Say(h, NA_SE_EN_ANSATSUSYA_SWORD);
        }
    }
}

// Now you see it. Now it's on the other side of you, with its head on one side, waiting for the answer.
static void Habit_Keaton(BenMind* h, BenPose* p) {
    s32 c = h->t % 90;

    h->ease = 1.0f;
    FaceYou(h, p);
    if (c < 6) {
        p->size.x = p->size.z = 0.05f;
        p->turn.y = h->t * DEG(60.0f);
        if (c == 0) {
            Say(h, NA_SE_EV_DARUMA_VANISH);
        }
        return;
    }
    p->at.x = (((h->t / 90) % 3) - 1) * 40.0f;
    p->head.z = (((h->t / 30) % 3) - 1) * DEG(50.0f);
    p->at.y = 8.0f * fabsf(Wav(h, 24.0f));
}

// Its head turns. Only its head. It has been turning since you met, and it has never once turned back.
static void Habit_Owl(BenMind* h, BenPose* p) {
    f32 near = Near(h, 500.0f, 120.0f);

    h->spin += DEG(1.5f + (10.0f * near));
    h->ease = 1.0f;
    p->head.z = h->spin;
    p->headAt.z = 14.0f * near;
    if (Odds(300.0f)) {
        Say(h, NA_SE_EN_OWL_FLUTTER);
    }
}

// He eats. Both hands, as fast as they'll go, and you can see where it's all gone; then he's empty, and starts again.
static void Habit_BeanSeller(BenMind* h, BenPose* p) {
    s32 c = h->t % 210;
    f32 k = c / 180.0f;

    if (c < 180) {
        p->size.x = p->size.z = 1.0f + (0.75f * k);
        p->size.y = 1.0f - (0.1f * k);
        p->head.x = DEG(((c % 10) < 5) ? 18.0f : -14.0f);
        Arm(p, 0, 0.5f, 0.2f, 0.7f, 1.0f);
        Fore(p, 0, -0.6f, ((c % 10) < 5) ? 0.9f : -0.4f, 0.3f);
        h->ease = 0.6f;
        if ((c % 20) == 0) {
            Say(h, NA_SE_EN_SUISEN_EAT);
        }
    } else {
        h->ease = 0.9f;
        FaceYou(h, p);
        p->size.x = p->size.z = 0.6f;
        p->size.y = 1.15f;
        if (c == 180) {
            Say(h, NA_SE_EN_AWA_BREAK);
        }
    }
}

/* ---- The mountains ----------------------------------------------------------------------------------------------- */

// They beat time on their bellies for something under the floor. All of them, and all together.
static void Habit_Goron(BenMind* h, BenPose* p) {
    s32 c = h->play->gameplayFrames % 40;
    s32 hit = (c < 4) || ((c >= 14) && (c < 18));

    h->ease = 0.7f;
    FaceYou(h, p);
    p->size.x = p->size.z = hit ? 1.18f : 1.0f;
    p->size.y = hit ? 0.9f : 1.0f;
    Arm(p, 2, 0.9f, 0.2f, 0.6f, 1.0f);
    Fore(p, 2, hit ? -0.8f : 0.6f, -0.3f, 0.6f);
    p->head.x = hit ? DEG(-30.0f) : DEG(15.0f);
    if ((c == 0) && (h->dist < 260.0f)) {
        Say(h, NA_SE_EV_GORON_HAND_HIT);
    }
}

// The hungry one. He's smelt you. His head's on its side and it's nearer than the rest of him.
static void Habit_HungryGoron(BenMind* h, BenPose* p) {
    f32 near = Near(h, 500.0f, 120.0f);

    FaceYou(h, p);
    p->headAt.z = 30.0f * near;
    p->head.z = DEG(90.0f * near);
    p->headSize = 1.0f + (0.35f * near * fabsf(Wav(h, 30.0f)));
    p->shake = DEG(4.0f * (1.0f - near)); // it's cold out here
    if ((near > 0.5f) && Odds(110.0f)) {
        Say(h, NA_SE_EN_GOLON_SIRLOIN_EAT);
    }
}

// The shopkeeper's breathing in. He's been breathing in for a while now. There'll be no room for anybody else.
static void Habit_GoronShopkeeper(BenMind* h, BenPose* p) {
    s32 c = h->t % 170;
    f32 k = (c < 140) ? (c / 140.0f) : (1.0f - ((c - 140) / 30.0f));

    FaceYou(h, p);
    p->size.x = p->size.z = 1.0f + (0.6f * k);
    p->size.y = 1.0f + (0.35f * k);
    p->head.x = DEG(-40.0f * k);
    Arm(p, 2, 1.0f, 0.1f, 0.1f, k);
    if (c == 140) {
        Say(h, NA_SE_EN_GOLON_SNORE2);
    }
}

// He's on his back, kicking, going round and round and howling. Come near and he's sitting up, quite calm.
static void Habit_GoronChild(BenMind* h, BenPose* p) {
    if (h->dist > 190.0f) {
        h->ease = 0.6f;
        p->turn.x = DEG(-85.0f);
        p->at.y = 12.0f;
        p->turn.y = h->t * DEG(11.0f);
        p->shake = DEG(18.0f);
        h->mode = 0;
        return;
    }
    h->ease = 1.0f;
    HeadToYou(h, p, 0x7FFF);
    p->head.z = DEG(28.0f);
    if (h->mode == 0) {
        h->mode = 1;
        Say(h, NA_SE_EN_GOLONKID_YAWN);
    }
}

// He froze to death out there, and he's as still as that. But he's facing you, and he wasn't, and the ice creaked.
static void Habit_GoronElder(BenMind* h, BenPose* p) {
    h->ease = 1.0f;
    if (h->alone > 5) {
        h->a = h->actor->yawTowardsPlayer;
        h->mode = 1;
    }
    if (h->mode == 1) {
        p->turn.y = (s16)((s16)h->a - h->actor->shape.rot.y);
    }
    p->head.z = DEG(18.0f);
    p->waist.x = DEG(22.0f);
    if (h->alone == 6) {
        Say(h, NA_SE_EV_ICE_PIECE);
    }
    Creep(h, 110.0f, 50.0f, 90.0f, NA_SE_EV_OBJECT_SLIDE);
}

// The face in his belly breathes, and speaks, and he sways about after it, fast asleep.
static void Habit_Biggoron(BenMind* h, BenPose* p) {
    f32 beat = CLAMP(Wav(h, 26.0f), 0.0f, 1.0f);

    p->size.z = 1.0f + (0.12f * beat);
    p->size.x = 1.0f + (0.06f * beat);
    p->waist.y = DEG(14.0f * Wav(h, 170.0f));
    p->head.x = DEG(35.0f);
    p->head.z = DEG(24.0f * Wav(h, 130.0f));
    if (((h->t % 104) == 6) && (h->dist < 900.0f) && h->free) {
        Actor_PlaySfx(h->actor, NA_SE_EV_KYOJIN_GROAN);
    }
}

// He's asleep on his feet, and he's round. Push him over (you needn't) and he comes back up. Over. Back.
static void Habit_InnGoron(BenMind* h, BenPose* p) {
    p->turn.x = DEG(48.0f * Wav(h, 44.0f));
    p->turn.z = DEG(30.0f * WavAt(h, 61.0f, 0.2f));
    p->at.y = 6.0f * fabsf(Wav(h, 44.0f));
    p->head.x = -p->turn.x;
}

// He's still burning. You can see it in how he stands: up, and up, and flickering out, and up.
static void Habit_Darmani(BenMind* h, BenPose* p) {
    f32 k = Wav(h, 23.0f) + (0.6f * Wav(h, 9.0f)) + (0.3f * Wav(h, 5.0f));

    FaceYou(h, p);
    h->ease = 0.9f;
    p->size.y = 1.15f + (0.12f * k);
    p->size.x = p->size.z = 1.0f - (0.07f * k);
    p->at.y = 8.0f;
    Arm(p, 2, 0.7f, 0.0f, 0.9f, 0.8f); // look what it did
    Fore(p, 2, -0.7f, 0.1f, 0.3f);
    if (Odds(170.0f)) {
        Say(h, NA_SE_EV_BURNING);
    }
}

// He nods off, all in one piece: over, over, much too far over, and he's never yet hit the floor.
static void Habit_Zubora(BenMind* h, BenPose* p) {
    s32 c = h->t % 150;

    if (c < 120) {
        f32 k = c / 120.0f;

        p->turn.z = DEG(74.0f * k * k);
        p->head.z = DEG(20.0f * k);
        h->ease = 0.5f;
    } else {
        h->ease = 1.0f;
        FaceYou(h, p);
        p->headSize = 1.25f;
        if (c == 120) {
            Say(h, NA_SE_EV_SWORD_FORGE);
        }
    }
}

// Both his heads want to look at you, and there's only the one neck. He beats the floor with it.
static void Habit_Gabora(BenMind* h, BenPose* p) {
    s32 c = h->t % 90;

    p->head.z = DEG(30.0f * Wav(h, 11.0f));
    p->head.y = DEG(40.0f * Wav(h, 15.0f));
    if (c > 70) {
        h->ease = 0.7f;
        p->waist.x = (c < 80) ? DEG(-20.0f) : DEG(65.0f);
        Arm(p, 2, 0.5f, (c < 80) ? 1.0f : -1.0f, 0.6f, 1.0f);
        if ((c == 81) && h->free && (h->dist < 350.0f)) {
            Say(h, NA_SE_EN_EYEGOLE_ATTACK);
            Actor_RequestQuakeAndRumble(h->actor, h->play, 3, 6);
        }
    }
}

/* ---- The bay ----------------------------------------------------------------------------------------------------- */

// The air's too thin for it. Its neck opens, and it leans on nothing, the way you'd stand in a current.
static void Habit_Zora(BenMind* h, BenPose* p) {
    f32 gasp = CLAMP(Wav(h, 26.0f), 0.0f, 1.0f);

    HeadToYou(h, p, 0x7FFF);
    p->turn.x = DEG(14.0f + (9.0f * Wav(h, 90.0f)));
    p->turn.z = DEG(10.0f * WavAt(h, 70.0f, 0.3f));
    p->headAt.y = 9.0f * gasp;
    Slither(h, p, 5.0f, 0.1f, 0.4f);
    if (Creep(h, 70.0f, 60.0f, 70.0f, NA_SE_EV_ZORA_WALK) && Odds(4.0f)) {
        Say(h, NA_SE_EV_WATER_BUBBLE);
    }
}

// Drowned, if a Zora could be. It turns over in the water, and its arms come after.
static void Habit_ZoraAfloat(BenMind* h, BenPose* p) {
    p->turn.z = (s16)(h->t * DEG(1.0f));
    p->turn.x = DEG(30.0f * Wav(h, 110.0f));
    Arm(p, 2, 0.8f, WavAt(h, 60.0f, 0.2f), 0.4f, 0.9f);
    p->head.x = DEG(-40.0f);
}

// He sells you things without once shutting his mouth, and leans to each side of you to see what's behind.
static void Habit_ZoraShopkeeper(BenMind* h, BenPose* p) {
    f32 k = CLAMP(2.5f * Wav(h, 120.0f), -1.0f, 1.0f);

    FaceYou(h, p);
    p->waist.z = DEG(38.0f * k);
    p->head.z = DEG(-38.0f * k);
    p->headAt.z = 10.0f;
    Arm(p, (k > 0.0f) ? 0 : 1, 0.3f, -0.5f, 1.0f, fabsf(k));
}

// The bass is still going. He is what's being plucked: a twang, and all of him's a blur, and it dies away.
static void Habit_Japas(BenMind* h, BenPose* p) {
    s32 c = h->t % 36;
    f32 k = 1.0f - (c / 36.0f);

    h->ease = 1.0f;
    p->size.x = 1.0f + (0.35f * k * k * ((c & 1) ? 1.0f : -1.0f));
    p->headAt.x = 9.0f * k * k * ((c & 1) ? 1.0f : -1.0f);
    p->head.x = DEG(20.0f * k);
    HeadToYou(h, p, 0x6000);
    if ((c == 0) && (h->dist < 250.0f)) {
        Say(h, NA_SE_EN_STALTURA_BOUND);
    }
}

// Four beats: one hand, the other hand, his head, and whatever it is that's in his chest.
static void Habit_Tijo(BenMind* h, BenPose* p) {
    s32 beat = (h->t / 8) & 3;

    h->ease = 0.8f;
    Arm(p, 0, 0.7f, (beat == 0) ? -1.0f : 0.9f, 0.5f, 1.0f);
    Arm(p, 1, 0.7f, (beat == 1) ? -1.0f : 0.9f, 0.5f, 1.0f);
    p->head.x = (beat == 2) ? DEG(45.0f) : DEG(-15.0f);
    p->size.x = p->size.z = (beat == 3) ? 1.3f : 1.0f;
    if (((h->t % 8) == 0) && (beat == 3) && (h->dist < 300.0f)) {
        Say(h, NA_SE_EN_LAST2_HEARTBEAT_OLD);
    }
}

// He falls down dead. He gets up. He falls down dead. He gets up a little nearer.
static void Habit_Mikau(BenMind* h, BenPose* p) {
    s32 c = h->t % 170;

    if (c < 70) {
        h->ease = 0.12f;
        HeadToYou(h, p, 0x7FFF);
        p->waist.x = DEG(25.0f);
        p->waist.z = DEG(20.0f * Wav(h, 30.0f));
        ReachForYou(h, p, 0.1f, c / 70.0f);
    } else {
        h->ease = 0.35f;
        p->turn.x = DEG(86.0f);
        p->at.y = 8.0f;
        p->head.x = DEG((c > 130) ? -70.0f : 0.0f);
        if (c == 74) {
            Say(h, NA_SE_EV_LAND_SAND);
        }
    }
}

// He has a tune in his head and he's playing it on whatever's in front of him. That's you. He has your measurements.
static void Habit_Evan(BenMind* h, BenPose* p) {
    s32 note = h->t / 5;
    s32 k = (note * 7) % 5;

    h->ease = 0.8f;
    FaceYou(h, p);
    p->waist.x = DEG(30.0f);
    p->waist.y = DEG((k - 2) * 12.0f);
    Arm(p, note & 1, 0.1f + (0.2f * k), 0.1f, 1.0f, 1.0f);
    Arm(p, (note & 1) ^ 1, 0.1f + (0.15f * k), 0.45f, 1.0f, 1.0f);
    p->head.x = (k == 0) ? DEG(-60.0f) : DEG(12.0f);
    p->head.z = DEG((k - 2) * 14.0f);
}

// Her mouth's open and there's no sound. Her hands go to her throat to find out why. When you've gone she sings.
static void Habit_Lulu(BenMind* h, BenPose* p) {
    f32 k = CLAMP(1.5f * Wav(h, 120.0f), 0.0f, 1.0f);

    HeadToYou(h, p, 0x7FFF);
    p->head.x = DEG(-45.0f * k);
    Arm(p, 2, 0.6f, 0.1f, 0.6f, k);
    Fore(p, 2, -0.7f, 0.7f, 0.0f);
    p->shake = DEG(3.0f * k);
    if ((h->alone > 100) && Odds(80.0f)) {
        Say(h, NA_SE_VO_NB_AGONY);
    }
}

// He wobbles like something that's been in the water a week. It isn't him that's moving, it's what's in him.
static void Habit_ZoraManager(BenMind* h, BenPose* p) {
    p->size.x = 1.0f + (0.2f * Wav(h, 15.0f));
    p->size.y = 1.0f - (0.16f * Wav(h, 15.0f));
    p->size.z = 1.0f + (0.2f * WavAt(h, 21.0f, 0.3f));
    p->turn.z = DEG(10.0f * Wav(h, 50.0f));
    FaceYou(h, p);
    if (Odds(130.0f)) {
        Say(h, NA_SE_EN_AWA_BOUND);
    }
}

// He's studying you. His head opens and shuts like a jellyfish, and floats off his shoulders for a better look.
static void Habit_Professor(BenMind* h, BenPose* p) {
    f32 k = Wav(h, 34.0f);
    f32 near = Near(h, 300.0f, 100.0f);

    FaceYou(h, p);
    p->headSize = 1.1f + (0.22f * k);
    p->headAt.y = (10.0f + (10.0f * k)) * (0.4f + near);
    p->headAt.z = 26.0f * near;
    p->head.z = DEG(22.0f * Wav(h, 88.0f));
    Slither(h, p, 6.0f, 0.2f, 0.9f);
    if (Odds(180.0f)) {
        Say(h, NA_SE_EV_WATER_TANK);
    }
}

// Belly up. Then it isn't, all at once, and it's looking at you, and then it is again.
static void Habit_Seahorse(BenMind* h, BenPose* p) {
    s32 c = h->t % 130;

    if (c < 100) {
        h->ease = 0.1f;
        p->turn.z = 0x7000;
        p->turn.y = h->t * DEG(2.0f);
    } else {
        h->ease = 0.9f;
        FaceYou(h, p);
        p->shake = DEG(7.0f);
    }
}

// A mantis sways like that so you'll take it for a leaf. Then it's got its arms out, and then it's swaying again.
static void Habit_Pirate(BenMind* h, BenPose* p) {
    s32 c = h->t % 100;

    HeadToYou(h, p, 0x7FFF);
    p->head.z = DEG(22.0f * Wav(h, 50.0f));
    p->waist.x = DEG(14.0f + (10.0f * Wav(h, 25.0f)));
    Arm(p, 2, 0.45f, 0.3f, 0.6f, 1.0f);
    Fore(p, 2, 0.1f, -1.0f, 0.4f);
    if (c > 90) {
        h->ease = 1.0f;
        ReachForYou(h, p, 0.1f, 1.0f);
        if ((c == 91) && (h->dist < 250.0f)) {
            Say(h, NA_SE_EN_PIRATE_ATTACK);
        }
    }
}

// She keeps her arms going, all of them, like the wheels of something you'd not want to fall into.
static void Habit_Aveil(BenMind* h, BenPose* p) {
    f32 a = h->t * 0.45f * (0.3f + Near(h, 500.0f, 120.0f));

    h->ease = 1.0f;
    FaceYou(h, p);
    Arm(p, 0, 0.35f, sinf(a), cosf(a), 1.0f);
    Arm(p, 1, 0.35f, -sinf(a), -cosf(a), 1.0f);
    p->head.x = DEG(20.0f);
}

/* ---- Ikana, and those who should not be here --------------------------------------------------------------------- */

// One of him, out of all the ones he's got. They pull him this way and that and he's never the same shape twice.
static void Habit_PoeSeller(BenMind* h, BenPose* p) {
    f32 k = Wav(h, 6.0f);

    p->gap = 1.15f + (0.3f * Wav(h, 47.0f));
    p->size.x = 1.0f + (0.25f * WavAt(h, 31.0f, 0.4f));
    p->head.z = DEG(35.0f * Wav(h, 23.0f));
    p->at.y = (((h->t % 90) < 6) ? 3000.0f : 6.0f + (2.0f * k)); // he's gone out like a lamp
    if ((h->t % 90) < 7) {
        h->ease = 1.0f;
    }
    HeadToYou(h, p, 0x4000);
    if ((h->t % 90) == 0) {
        Say(h, NA_SE_EN_PO_LAUGH);
    }
}

// Hop. It's on one leg and it doesn't bend. Hop. You heard it, and it was by the wall before.
static void Habit_Scarecrow(BenMind* h, BenPose* p) {
    HeadToYou(h, p, 0x7FFF);
    p->head.z = DEG(55.0f);
    Arm(p, 2, 1.0f, 0.0f, 0.0f, 1.0f);
    Fore(p, 2, 0.1f, -1.0f, 0.0f);
    if (h->seen) {
        h->ease = 1.0f;
        p->turn.z = DEG(3.0f * Wav(h, 90.0f));
        return;
    }
    p->at.y = 12.0f * fabsf(Wav(h, 16.0f));
    Creep(h, 35.0f, 50.0f, 65.0f, NA_SE_IT_KAKASHI_JUMP);
}

// The king's only a head, now, and it goes round and round where his shoulders were, and is never quite level.
static void Habit_Igos(BenMind* h, BenPose* p) {
    f32 a = h->t * 0.09f;

    h->ease = 0.6f;
    FaceYou(h, p);
    p->at.x = 14.0f * cosf(a);
    p->at.y = 10.0f + (9.0f * sinf(a * 2.0f));
    p->at.z = 14.0f * sinf(a);
    p->turn.z = DEG(30.0f * sinf(a * 1.5f));
}

// The tall one can't stop talking, and his jaw's going before you're near enough to hear.
static void Habit_TallLackey(BenMind* h, BenPose* p) {
    h->ease = 0.9f;
    FaceYou(h, p);
    p->turn.x = DEG(((h->t % 8) < 4) ? 16.0f : -18.0f);
    p->size.y = ((h->t % 8) < 4) ? 1.0f : 1.35f;
    p->at.y = 5.0f * fabsf(Wav(h, 8.0f));
}

// And the wide one rolls away, and rolls back, to agree with him.
static void Habit_WideLackey(BenMind* h, BenPose* p) {
    f32 k = Wav(h, 90.0f);

    p->at.x = 30.0f * k;
    p->turn.z = DEG(-360.0f * k);
}

static void Habit_KingAndLackeys(BenMind* h, BenPose* p) {
    switch (h->actor->params & 0xF) { // (ENOSK_GET_TYPE)
        case 1:
            Habit_TallLackey(h, p);
            break;

        case 2:
            Habit_WideLackey(h, p);
            break;

        default:
            Habit_Igos(h, p);
            break;
    }
}

// A mountain, asleep on its feet. It leans, and you wait for it to come back, and it does.
static void Habit_Giant(BenMind* h, BenPose* p) {
    h->ease = 0.05f;
    p->turn.z = DEG(9.0f * Wav(h, 260.0f));
    p->turn.x = DEG(8.0f * WavAt(h, 340.0f, 0.2f));
}

// They play a game. It's called: he isn't running. It's called: he's nearer. Nobody's told you the rules.
static void Habit_MoonChild(BenMind* h, BenPose* p) {
    if (h->seen) {
        h->ease = 1.0f;
        p->head.y = h->yaw;
        p->head.z = DEG(80.0f);
        p->turn.x = DEG(-6.0f);
        if ((h->watched > 20) && Odds(12.0f)) {
            Still(h, 6);
        }
        return;
    }
    FaceYou(h, p);
    ReachForYou(h, p, 0.2f, 1.0f);
    p->at.y = 9.0f * fabsf(Wav(h, 9.0f));
    if (Creep(h, 18.0f, 60.0f, 60.0f, NA_SE_NONE) && Odds(6.0f)) {
        Say(h, NA_SE_EN_STAL10_LAUGH_SHY);
    }
}

// The strings pull: an arm, the other arm, his head. Nobody's pulled the one that lets him down.
static void Habit_SkullKid(BenMind* h, BenPose* p) {
    s32 n = (h->t / 14) % 4;

    h->ease = 0.7f;
    p->head.z = DEG((n == 0) ? 60.0f : ((n == 2) ? -60.0f : 0.0f));
    p->waist.z = DEG((n & 1) ? 15.0f : -15.0f);
    p->shake = DEG(3.0f);
    if (n == 3) {
        p->headAt.y = 10.0f;
    }
}

// The face on the back of his head is the one that looks at you. The mask looks wherever it likes.
static void Habit_Kafei(BenMind* h, BenPose* p) {
    s32 yaw = (s16)(h->yaw + 0x8000);

    p->head.y = CLAMP(yaw, -0x7000, 0x7000);
    p->head.z = DEG(16.0f * Wav(h, 64.0f));
    p->waist.x = DEG(12.0f);
    if (Odds(400.0f)) {
        Say(h, NA_SE_EN_MASK_FLOAT);
    }
}

// All eight legs are his, and he'd like them not to be. He shudders, and they carry on.
static void Habit_CursedMan(BenMind* h, BenPose* p) {
    s32 c = h->t % 80;

    h->ease = 0.6f;
    Slither(h, p, (c > 60) ? 22.0f : 7.0f, (c > 60) ? 1.1f : 0.2f, 1.3f);
    p->turn.y = (c > 60) ? (s16)(h->yaw) : (s16)(h->t * DEG(2.0f));
    if (c == 61) {
        Say(h, NA_SE_EN_STALTU_LAUGH);
    }
}

// Three skulls on the one neck, all chattering, and none of them in time with the others.
static void Habit_Stalchild(BenMind* h, BenPose* p) {
    h->ease = 1.0f;
    p->head.z = DEG(12.0f * Wav(h, 4.0f));
    p->head.y = DEG(60.0f * Wav(h, 70.0f));
    p->headAt.y = 3.0f * fabsf(Wav(h, 5.0f));
    p->gap = 1.12f;
}

// The ones who've stopped fighting stand in a ring and drill, though there's nobody left to give the order.
static void Habit_StalchildDrill(BenMind* h, BenPose* p) {
    s32 n = (h->play->gameplayFrames / 20) % 6;

    h->ease = 0.8f;
    p->head.y = (n == 1) ? DEG(90.0f) : ((n == 2) ? DEG(-90.0f) : 0);
    p->turn.x = (n == 4) ? DEG(35.0f) : 0;
    if (n == 5) {
        FaceYou(h, p);
        p->head.z = 0x8000;
    }
}

// He was asleep in there for a hundred years, under all that hair. He turns over.
static void Habit_BurlyMan(BenMind* h, BenPose* p) {
    p->waist.x = DEG(40.0f + (12.0f * Wav(h, 90.0f)));
    p->waist.z = DEG(24.0f * Wav(h, 210.0f));
    p->head.x = DEG(20.0f);
    Arm(p, 2, 0.1f, -1.0f, 0.3f, 1.0f);
}

// The elder gnaws, and once he's started he can't leave off. It's not wood.
static void Habit_ElderBeaver(BenMind* h, BenPose* p) {
    s32 on = (h->t % 90) < 55;

    FaceYou(h, p);
    h->ease = 0.9f;
    p->head.x = on ? DEG(16.0f * Wav(h, 3.0f)) : DEG(-25.0f);
    p->turn.z = DEG(12.0f * Wav(h, 45.0f));
    p->headAt.z = on ? 6.0f : 0.0f;
    if (on && ((h->t % 15) == 0) && (h->dist < 260.0f)) {
        Say(h, NA_SE_EN_TEKU_WALK);
    }
}

// The younger one never came up. He lies back on water that isn't there, and turns, and his head comes round last.
static void Habit_YoungerBeaver(BenMind* h, BenPose* p) {
    p->turn.x = DEG(-80.0f);
    p->at.y = 16.0f + (6.0f * Wav(h, 70.0f));
    p->turn.y = h->t * DEG(1.0f);
    p->head.z = DEG(60.0f * Wav(h, 150.0f));
    if (Odds(220.0f)) {
        Say(h, NA_SE_EV_WATER_BUBBLE);
    }
}

static void Habit_Beavers(BenMind* h, BenPose* p) {
    if (h->actor->scale.x > 0.011f) { // (that's how they're told apart)
        Habit_ElderBeaver(h, p);
    } else {
        Habit_YoungerBeaver(h, p);
    }
}

// She isn't anybody any more, so she'll be you: she stands how you stand, only upside down.
static void Habit_Zelda(BenMind* h, BenPose* p) {
    FaceYou(h, p);
    Inverted(h, p);
    p->head.z = 0x8000;
}

/* ---- Whose is whose ---------------------------------------------------------------------------------------------- */

#define ANYONE -1
#define HABIT_STAYS (1 << 0) // the game needs them exactly where they are (you sneak past them, or they lead you)
#define HABIT_MANY (1 << 1)  // there are several of them, so each has a tic as well
#define HABIT_LAID (1 << 2)  // it lays itself out along the ground as it's drawn, so its pose goes on after that

typedef struct BenHabit {
    /* 0x0 */ s16 object;
    /* 0x2 */ s16 actor; // or ANYONE with that object; the first line that fits is the one
    /* 0x4 */ HabitFunc func;
    /* 0x8 */ s32 flags;
} BenHabit; // size = 0xC

static BenHabit sHabits[] = {
    { OBJECT_AN1, ANYONE, Habit_Anju, 0 },
    { OBJECT_AH, ANYONE, Habit_AnjusMother, 0 },
    { OBJECT_BAL, ANYONE, Habit_Tingle, 0 },
    { OBJECT_SDN, ACTOR_EN_STOP_HEISHI, Habit_GateGuard, HABIT_STAYS },
    { OBJECT_SDN, ACTOR_EN_STONE_HEISHI, Habit_ForgottenSoldier, HABIT_STAYS },
    { OBJECT_SDN, ANYONE, Habit_Guard, HABIT_STAYS | HABIT_MANY },
    { OBJECT_CS, ACTOR_EN_BOMJIMA, Habit_Jim, HABIT_STAYS },
    { OBJECT_CS, ACTOR_EN_BOMJIMB, Habit_HidingBomber, HABIT_STAYS },
    { OBJECT_CS, ACTOR_EN_BOM_BOWL_MAN, Habit_BowlingBoy, HABIT_STAYS },
    { OBJECT_CS, ANYONE, Habit_Bomber, HABIT_MANY },
    { OBJECT_DAIKU, ACTOR_EN_DAIKU2, Habit_WallCarpenter, HABIT_STAYS },
    { OBJECT_DAIKU, ANYONE, Habit_Carpenter, HABIT_MANY },
    { OBJECT_AOB, ANYONE, Habit_Mamamu, 0 },
    { OBJECT_TORYO, ANYONE, Habit_Mutoh, 0 },
    { OBJECT_BOJ, ACTOR_EN_GINKO_MAN, Habit_Banker, HABIT_STAYS },
    { OBJECT_BOJ, ACTOR_EN_SUTTARI, Habit_Sakon, 0 },
    { OBJECT_BOJ, ANYONE, Habit_Juggler, HABIT_MANY },
    { OBJECT_DOG, ACTOR_EN_INVADEPOH, Habit_Dog, HABIT_STAYS | HABIT_MANY }, // (Romani's, drawn like anyone else)
    { OBJECT_DOG, ANYONE, Habit_Dog, HABIT_STAYS | HABIT_MANY | HABIT_LAID },
    { OBJECT_AL, ANYONE, Habit_Aroma, 0 },
    { OBJECT_AND, ANYONE, Habit_Bride, 0 },
    { OBJECT_BBA, ANYONE, Habit_BombLady, 0 },
    { OBJECT_RSN, ANYONE, Habit_BombMan, HABIT_STAYS },
    { OBJECT_BG, ACTOR_EN_TAKARAYA, Habit_TreasureGirl, HABIT_STAYS },
    { OBJECT_BG, ANYONE, Habit_Receptionist, 0 },
    { OBJECT_PAMERA, ANYONE, Habit_Pamela, HABIT_STAYS },
    { OBJECT_HARFGIBUD, ACTOR_EN_HG, Habit_PamelasFather, HABIT_STAYS },
    { OBJECT_HARFGIBUD, ANYONE, Habit_PamelasFatherHealed, HABIT_STAYS },
    { OBJECT_FSN, ANYONE, Habit_CuriosityMan, HABIT_STAYS },
    { OBJECT_TSN, ANYONE, Habit_BeachFisherman, 0 },
    { OBJECT_BJT, ANYONE, Habit_ToiletHand, HABIT_STAYS },
    { OBJECT_FU, ANYONE, Habit_GuruGuru, 0 },
    { OBJECT_MU, ACTOR_EN_TG, Habit_HoneyAndDarlingDip, 0 },
    { OBJECT_MU, ANYONE, Habit_HoneyAndDarling, HABIT_STAYS },
    { OBJECT_DT, ANYONE, Habit_Mayor, HABIT_STAYS },
    { OBJECT_BAI, ANYONE, Habit_Viscen, 0 },
    { OBJECT_GLA, ANYONE, Habit_VeiledPirate, HABIT_STAYS | HABIT_MANY },
    { OBJECT_RZ, ANYONE, Habit_RosaSister, 0 },
    { OBJECT_YB, ANYONE, Habit_Kamaro, HABIT_STAYS },
    { OBJECT_IN, ANYONE, Habit_GormanBrother, HABIT_MANY },
    { OBJECT_IN2, ANYONE, Habit_Gorman, 0 },
    { OBJECT_MM, ANYONE, Habit_Postman, 0 },
    { OBJECT_TAB, ANYONE, Habit_Barkeeper, HABIT_STAYS },
    { OBJECT_BJI, ANYONE, Habit_Astronomer, HABIT_STAYS },
    { OBJECT_CNE, ANYONE, Habit_Townswoman, 0 },
    { OBJECT_AHG, ANYONE, Habit_BeardedMan, 0 },
    { OBJECT_STH, ACTOR_EN_STH2, Habit_WavingMan, 0 },
    { OBJECT_STH, ANYONE, Habit_HealedMan, HABIT_STAYS },
    { OBJECT_NB, ANYONE, Habit_Grandmother, HABIT_STAYS },
    { OBJECT_ANI, ANYONE, Habit_TreeMan, HABIT_STAYS },
    { OBJECT_DS2N, ANYONE, Habit_Stranger, 0 },
    { OBJECT_OSN, ANYONE, Habit_MaskSalesman, 0 },

    { OBJECT_TRT, ACTOR_EN_TRT2, Habit_KotakeFlying, HABIT_STAYS },
    { OBJECT_TRT, ANYONE, Habit_Kotake, HABIT_STAYS },
    { OBJECT_TRU, ACTOR_EN_TRU_MT, Habit_KoumeFlying, HABIT_STAYS },
    { OBJECT_TRU, ANYONE, Habit_Koume, HABIT_STAYS },
    { OBJECT_TRO, ANYONE, Habit_Rooster, HABIT_STAYS },
    { OBJECT_SHN, ACTOR_EN_SYATEKI_MAN, Habit_GalleryMan, HABIT_STAYS },
    { OBJECT_SHN, ACTOR_EN_SHN, Habit_SwampGuide, HABIT_STAYS },
    { OBJECT_SHN, ANYONE, Habit_BurlyMan, 0 },
    { OBJECT_TK, ANYONE, Habit_Dampe, HABIT_STAYS },
    { OBJECT_HS, ANYONE, Habit_Grog, HABIT_STAYS },
    { OBJECT_MNK, ANYONE, Habit_Monkey, HABIT_STAYS | HABIT_MANY },
    { OBJECT_DNK, ACTOR_EN_GUARD_NUTS, Habit_DoorGuard, HABIT_STAYS | HABIT_MANY },
    { OBJECT_DNK, ANYONE, Habit_PatrolGuard, HABIT_STAYS | HABIT_MANY },
    { OBJECT_DNJ, ANYONE, Habit_DekuButler, HABIT_STAYS },
    { OBJECT_DNO, ANYONE, Habit_DekuKing, HABIT_STAYS },
    { OBJECT_DNQ, ANYONE, Habit_DekuPrincess, HABIT_STAYS },
    { OBJECT_DNS, ANYONE, Habit_ChamberGuard, HABIT_STAYS | HABIT_MANY },
    { OBJECT_DNT, ACTOR_EN_SELLNUTS, Habit_ScrubTraveller, HABIT_STAYS },
    { OBJECT_DNT, ACTOR_EN_SCOPENUTS, Habit_ScrubStargazer, HABIT_STAYS },
    { OBJECT_DNT, ACTOR_EN_LIFT_NUTS, Habit_ScrubLift, HABIT_STAYS },
    { OBJECT_DNT, ANYONE, Habit_ScrubShopkeeper, HABIT_STAYS | HABIT_MANY },
    { OBJECT_FR, ANYONE, Habit_Frog, HABIT_STAYS | HABIT_MANY },
    { OBJECT_AZ, ANYONE, Habit_Beavers, HABIT_STAYS },

    { OBJECT_MA1, ACTOR_EN_MA4, Habit_Romani, 0 },
    { OBJECT_MA1, ANYONE, Habit_RomaniListening, HABIT_STAYS },
    { OBJECT_MA2, ANYONE, Habit_Cremia, 0 },
    { OBJECT_UM, ANYONE, Habit_CremiaCart, HABIT_STAYS },
    { OBJECT_COW, ANYONE, Habit_Cow, HABIT_STAYS | HABIT_MANY },
    { OBJECT_JS, ANYONE, Habit_Swordmaster, HABIT_STAYS },
    { OBJECT_KITAN, ANYONE, Habit_Keaton, HABIT_STAYS },
    { OBJECT_OWL, ANYONE, Habit_Owl, HABIT_STAYS | HABIT_MANY },
    { OBJECT_MS, ANYONE, Habit_BeanSeller, HABIT_STAYS },

    { OBJECT_OF1D_MAP, ACTOR_EN_GEG, Habit_HungryGoron, HABIT_STAYS },
    { OBJECT_OF1D_MAP, ACTOR_EN_S_GORO, Habit_GoronShopkeeper, HABIT_STAYS | HABIT_MANY },
    { OBJECT_OF1D_MAP, ANYONE, Habit_Goron, HABIT_STAYS | HABIT_MANY },
    { OBJECT_GK, ANYONE, Habit_GoronChild, HABIT_STAYS },
    { OBJECT_JG, ANYONE, Habit_GoronElder, 0 },
    { OBJECT_DAI, ACTOR_EN_IG, Habit_InnGoron, HABIT_STAYS },
    { OBJECT_DAI, ANYONE, Habit_Biggoron, HABIT_STAYS },
    { OBJECT_GG, ANYONE, Habit_Darmani, HABIT_STAYS },
    { OBJECT_KBT, ANYONE, Habit_Zubora, HABIT_STAYS },
    { OBJECT_KGY, ANYONE, Habit_Gabora, HABIT_STAYS },

    { OBJECT_ZO, ACTOR_EN_ZOW, Habit_ZoraAfloat, HABIT_STAYS | HABIT_MANY },
    { OBJECT_ZO, ACTOR_EN_OSSAN, Habit_ZoraShopkeeper, HABIT_STAYS },
    { OBJECT_ZO, ANYONE, Habit_Zora, HABIT_MANY },
    { OBJECT_ZOB, ANYONE, Habit_Japas, HABIT_STAYS },
    { OBJECT_ZOD, ANYONE, Habit_Tijo, HABIT_STAYS },
    { OBJECT_ZOG, ANYONE, Habit_Mikau, HABIT_STAYS },
    { OBJECT_ZOS, ANYONE, Habit_Evan, HABIT_STAYS },
    { OBJECT_ZOV, ANYONE, Habit_Lulu, HABIT_STAYS },
    { OBJECT_RU2, ANYONE, Habit_Lulu, 0 },
    { OBJECT_ZM, ANYONE, Habit_ZoraManager, HABIT_STAYS },
    { OBJECT_MK, ANYONE, Habit_Professor, HABIT_STAYS },
    { OBJECT_OT, ANYONE, Habit_Seahorse, HABIT_STAYS | HABIT_MANY },
    { OBJECT_GE1, ANYONE, Habit_Pirate, HABIT_STAYS | HABIT_MANY },
    { OBJECT_GELDB, ANYONE, Habit_Aveil, HABIT_STAYS },

    { OBJECT_PS, ANYONE, Habit_PoeSeller, HABIT_STAYS },
    { OBJECT_KA, ANYONE, Habit_Scarecrow, 0 },
    { OBJECT_IKN_DEMO, ANYONE, Habit_KingAndLackeys, HABIT_STAYS },
    { OBJECT_GIANT, ANYONE, Habit_Giant, HABIT_STAYS | HABIT_MANY },
    { OBJECT_OB, ANYONE, Habit_MoonChild, HABIT_MANY },
    { OBJECT_STK, ANYONE, Habit_SkullKid, HABIT_STAYS },
    { OBJECT_TEST3, ANYONE, Habit_Kafei, HABIT_STAYS },
    { OBJECT_ZL1, ANYONE, Habit_Zelda, 0 },
    { OBJECT_SSH, ANYONE, Habit_CursedMan, HABIT_STAYS },
    { OBJECT_SKB, ACTOR_EN_SKB, Habit_Stalchild, HABIT_MANY },
    { OBJECT_SKB, ANYONE, Habit_StalchildDrill, HABIT_STAYS | HABIT_MANY },
};
