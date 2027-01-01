// damned_waters/engine/tests/test_combat.cpp
// Purpose: GoogleTest suite for the combat rules (combat.hpp) and the enemy brain (core.hpp).
// Ported from the Godot demo's unit tests (test_firearm, test_inventory, test_enemy_brain), plus
// the parts that are new here: the pump gun's tube, med kits, dismemberment, shot rays, auto-aim,
// the hall encounter. Health is on one scale: the survivor 100, a Drowned 60, a 9 mm round 10.
#include <gtest/gtest.h>
#include <cmath>

#include "dw/combat.hpp"

using namespace dw;

namespace {
constexpr float DT = 1.0f / 60;
// Run the brain for `seconds`; returns how many times `ev` came out.
int run(EnemyBrain& b, float seconds, bool sees, float dist, EEvent ev) {
    int n = 0;
    for (float t = 0; t < seconds; t += DT) n += b.update(DT, sees, false, dist) == ev;
    return n;
}
}  // namespace

// ── Firearms ─────────────────────────────────────────────────────────────────────
TEST(Firearm, FireConsumesARoundAndRespectsTheCooldown) {
    Firearm g{Weapon::Pistol, weapon_spec(Weapon::Pistol).mag};
    EXPECT_TRUE(g.fire());
    EXPECT_FALSE(g.fire());                               // the cooldown blocks the next shot
    g.tick(g.spec().fire_interval);
    EXPECT_TRUE(g.fire());
    EXPECT_EQ(g.mag, g.spec().mag - 2);
}

TEST(Firearm, ReloadTakesOnlyWhatIsNeededAndAvailable) {
    Firearm g{Weapon::Pistol, 3};
    EXPECT_EQ(g.reload(4), 4);
    EXPECT_EQ(g.mag, 7);
    EXPECT_FALSE(g.can_fire());                           // not while reloading
    g.tick(g.spec().reload_time);
    EXPECT_EQ(g.reload(100), g.spec().mag - 7);
}

TEST(Firearm, TheM92FSHoldsFifteenAndCritsOnlyOnTheHead) {
    Firearm g{Weapon::Pistol, 15};
    EXPECT_EQ(g.spec().mag, 15);
    bool crit = false;
    EXPECT_FLOAT_EQ(g.damage_for(true, 0.0f, 3.0f, &crit), 60.0f);
    EXPECT_TRUE(crit);
    EXPECT_FLOAT_EQ(g.damage_for(true, 0.99f, 3.0f, &crit), 15.0f);
    EXPECT_FALSE(crit);
    EXPECT_FLOAT_EQ(g.damage_for(false, 0.0f, 3.0f), 15.0f);
}

TEST(Firearm, ACritToTheHeadKillsADrownedOutright) {
    const Firearm g{Weapon::Pistol, 15};
    EXPECT_GE(g.damage_for(true, 0.0f, 3.0f) * BodyDamage::LIFE[R_HEAD], EnemyBrain{}.hp);
}

TEST(Firearm, The870HoldsSixPlusOneAndItsPelletsFallOff) {
    Firearm g{Weapon::Shotgun, weapon_spec(Weapon::Shotgun).mag};
    EXPECT_EQ(g.mag, 7);
    EXPECT_FLOAT_EQ(g.damage_for(false, 0.5f, 2.0f), 10.0f);
    EXPECT_FLOAT_EQ(g.damage_for(false, 0.5f, 6.0f), 5.0f);
    EXPECT_FLOAT_EQ(g.damage_for(false, 0.5f, 20.0f), 0.0f);
}

TEST(Firearm, OnePointBlankBlastDropsADrowned) {
    const Firearm g{Weapon::Shotgun, 7};
    EXPECT_GE(float(g.spec().pellets) * g.damage_for(false, 0.5f, 1.5f), EnemyBrain{}.hp);
}

TEST(Firearm, The870LoadsOneShellAtATimeAndRacksTheFirstIntoAnEmptyGun) {
    Firearm g{Weapon::Shotgun, 0};
    const WeaponSpec& s = g.spec();
    EXPECT_EQ(g.reload(3), 0);                             // nothing yet: the shells follow one by one
    EXPECT_TRUE(g.is_reloading());
    EXPECT_EQ(g.tick(s.reload_time), 0);                   // the first one also needs a pump
    EXPECT_EQ(g.tick(s.rack_time), 1);
    EXPECT_EQ(g.mag, 1);
    EXPECT_EQ(g.tick(s.reload_time), 1);
    EXPECT_EQ(g.tick(s.reload_time), 1);
    EXPECT_EQ(g.mag, 3);
    EXPECT_FALSE(g.is_reloading());
    EXPECT_EQ(g.tick(s.reload_time), 0);                   // asked for three, got three
}

TEST(Firearm, FiringStopsThe870sReloadButNotAPistols) {
    Firearm g{Weapon::Shotgun, 2};
    g.reload(5);
    g.tick(g.spec().reload_time);                          // one shell in
    EXPECT_EQ(g.mag, 3);
    EXPECT_TRUE(g.fire());                                 // straight out of the reload
    EXPECT_EQ(g.mag, 2);
    EXPECT_FALSE(g.is_reloading());
    EXPECT_EQ(g.to_load, 0);
    Firearm p{Weapon::Pistol, 3};
    p.reload(10);
    EXPECT_FALSE(p.fire());                                // a magazine change can't be cut short
}

// ── Health ───────────────────────────────────────────────────────────────────────
TEST(Health, KitsHealThirtySixtyAndEverythingAndNothingElseHeals) {
    EXPECT_FLOAT_EQ(healed(40, I_MED_S), 70);
    EXPECT_FLOAT_EQ(healed(30, I_MED_M), 90);
    EXPECT_FLOAT_EQ(healed(70, I_MED_M), MAX_HEALTH);      // capped at full
    EXPECT_FLOAT_EQ(healed(5, I_MED_L), MAX_HEALTH);
    EXPECT_FLOAT_EQ(healed(40, I_SHELLS), 40);             // ammo isn't medicine
    EXPECT_TRUE(is_medicine(I_MED_S));
    EXPECT_FALSE(is_medicine(I_HANDGUN));
    EXPECT_EQ(item_by_key("first_aid"), I_MED_M);          // the room data's EHBO kit
    EXPECT_EQ(item_spec(I_MED_L).max_stack, 1);            // one kit to a slot
}

TEST(Health, FiveBitesKillFromFull) {
    float hp = MAX_HEALTH;
    int bites = 0;
    while (hp > 0) { hp -= 20; ++bites; }
    EXPECT_EQ(bites, 5);
    EXPECT_EQ(condition(MAX_HEALTH - 20), Condition::Fine);
    EXPECT_EQ(condition(MAX_HEALTH - 40), Condition::Caution);   // the second bite starts the limp
    EXPECT_EQ(condition(MAX_HEALTH - 80), Condition::Danger);
}

// ── The case ─────────────────────────────────────────────────────────────────────
TEST(Inventory, AmmoStacksToItsCapThenSpills) {
    Inventory inv;
    EXPECT_EQ(inv.add(I_HANDGUN_AMMO, 110), 0);
    EXPECT_EQ(inv.add(I_HANDGUN_AMMO, 20), 0);
    EXPECT_EQ(inv.count_of(I_HANDGUN_AMMO), 130);
    EXPECT_EQ(inv.free_slots(), 6);                       // a 120 cap: the rest took a second slot
}

TEST(Inventory, AFullCaseReportsWhatDidNotFit) {
    Inventory inv;
    for (int i = 0; i < 8; ++i) inv.add(I_MED_M, 1);
    EXPECT_EQ(inv.add(I_CELLAR_KEY, 1), 1);
    EXPECT_EQ(inv.remove(I_MED_M, 1), 1);
    EXPECT_EQ(inv.add(I_CELLAR_KEY, 1), 0);
}

TEST(Inventory, TheRoomsNameTheirKeys) {   // a pickup's "item" finds its item; one key to a slot
    EXPECT_EQ(item_by_key("staff_pass"), I_STAFF_PASS);
    EXPECT_EQ(item_by_key("cellar_key"), I_CELLAR_KEY);
    EXPECT_EQ(item_by_key("no_such_thing"), I_NONE);
    EXPECT_EQ(item_spec(I_STAFF_PASS).max_stack, 1);
    EXPECT_TRUE(is_key(I_STAFF_PASS));
    EXPECT_FALSE(is_key(I_MED_S));
}

TEST(Inventory, RemovingTheLastOneFreesTheSlot) {
    Inventory inv;
    inv.add(I_SHELLS, 6);
    EXPECT_EQ(inv.remove(I_SHELLS, 10), 6);
    EXPECT_FALSE(inv.has(I_SHELLS));
    EXPECT_EQ(inv.free_slots(), 8);
    EXPECT_EQ(item_by_key("shotgun_shells"), I_SHELLS);   // the room data's names
    EXPECT_EQ(item_by_key("nonsense"), I_NONE);
}

// ── The brain ────────────────────────────────────────────────────────────────────
TEST(EnemyBrain, EveryWindupIsReadable) {
    EXPECT_GE(EnemyBrain{}.windup, 0.5f);                 // the design bible's hard floor
}

TEST(EnemyBrain, SixBodyShotsKillADrowned) {
    EnemyBrain b;
    for (int i = 0; i < 5; ++i) EXPECT_NE(b.take_hit(10.0f), EHit::Died);
    EXPECT_EQ(b.take_hit(10.0f), EHit::Died);
}

TEST(EnemyBrain, StaggerImmunityButHeavyHitsAlwaysStagger) {
    EnemyBrain b;
    EXPECT_EQ(b.take_hit(10.0f), EHit::Staggered);
    EXPECT_EQ(b.take_hit(10.0f), EHit::Hurt);             // inside the immunity window
    EXPECT_EQ(b.take_hit(10.0f, 2), EHit::Staggered);     // shotgun and kick go through it
}

TEST(EnemyBrain, AStaggeredDrownedIsKickableAndAKickFloorsIt) {
    EnemyBrain b;
    b.take_hit(10.0f);
    EXPECT_TRUE(b.kickable());
    EXPECT_EQ(b.take_hit(verbs::KICK_DAMAGE, 2, true), EHit::Floored);
    EXPECT_FALSE(b.kickable());
    EXPECT_EQ(run(b, b.floor_time + 0.05f, true, 3.0f, EEvent::GotUp), 1);
}

TEST(EnemyBrain, APerfectDodgeOverbalancesItLongEnoughToKick) {
    EnemyBrain b;
    b.state = EState::Pursuit;
    b.update(DT, true, false, 1.0f);                       // in reach: the wind-up starts
    b.overbalance(verbs::OVERBALANCE_TIME);
    EXPECT_TRUE(b.kickable());
    EXPECT_EQ(run(b, verbs::OVERBALANCE_TIME - 0.1f, true, 1.0f, EEvent::Pursue), 0);   // longer than a plain stagger
    EXPECT_TRUE(b.kickable());
    EXPECT_EQ(run(b, 0.2f, true, 1.0f, EEvent::Pursue), 1);
    EXPECT_EQ(b.hold, 0.0f);                               // and a later stagger is ordinary again
}

TEST(Skill, TheCounterWindowIsTheLastMomentOfTheLunge) {
    EnemyBrain b;
    EXPECT_FALSE(counterable(b));                          // idle: nothing to counter
    b.state = EState::Pursuit;
    b.update(DT, true, false, 1.0f);                       // wind-up begins
    EXPECT_FALSE(counterable(b));                          // too early: you'd eat the bite
    run(b, b.windup - verbs::COUNTER_WINDOW + 0.02f, true, 1.0f, EEvent::None);
    EXPECT_TRUE(counterable(b));
    run(b, verbs::COUNTER_WINDOW, true, 1.0f, EEvent::None);
    EXPECT_FALSE(counterable(b));                          // too late: it has bitten
}

TEST(Skill, OnlyALateDodgeIsPerfect) {
    EXPECT_TRUE(perfect_dodge(0.05f));
    EXPECT_TRUE(perfect_dodge(verbs::PERFECT_WINDOW));
    EXPECT_FALSE(perfect_dodge(verbs::PERFECT_WINDOW + 0.05f));   // dodged too soon: an ordinary dodge
    EXPECT_FALSE(perfect_dodge(-1.0f));                    // not dodging at all
}

TEST(EnemyBrain, DeathIsFinal) {
    EnemyBrain b;
    b.hp = 2;
    b.take_hit(1.0f);
    EXPECT_EQ(b.take_hit(1.0f), EHit::Died);
    EXPECT_EQ(b.take_hit(1.0f), EHit::Ignored);
    run(b, 1.0f, true, 0.5f, EEvent::None);
    EXPECT_EQ(b.state, EState::Dead);
}

TEST(EnemyBrain, StrikesOnceAfterTheTellThenRecovers) {
    EnemyBrain b;
    b.state = EState::Pursuit;
    EXPECT_EQ(b.update(DT, true, false, 1.0f), EEvent::Windup);
    EXPECT_EQ(run(b, b.windup - 0.05f, true, 1.0f, EEvent::Strike), 0);
    EXPECT_EQ(run(b, b.strike_window + 0.2f, true, 1.0f, EEvent::Strike), 1);
    EXPECT_EQ(b.state, EState::Recovery);
}

// ── Dismemberment ────────────────────────────────────────────────────────────────
TEST(BodyDamage, AnArmComesOffAtTheShoulderWithItsForearm) {
    BodyDamage d;
    int off = -1;
    for (int i = 0; i < 3; ++i) EXPECT_EQ(d.hit(R_UARM_L, 10.0f), -1);  // three rounds hold
    off = d.hit(R_UARM_L, 10.0f);
    EXPECT_EQ(off, R_UARM_L);
    EXPECT_TRUE(d.off[R_FARM_L]);                         // the forearm hangs from it
    EXPECT_FALSE(d.off[R_FARM_R]);
    EXPECT_EQ(d.hands(), 1);
    EXPECT_EQ(d.hit(R_FARM_L, 50.0f), -1);                // nothing left there to hit
}

TEST(BodyDamage, AForearmComesOffAtTheElbow) {
    BodyDamage d;
    d.hit(R_FARM_R, 10.0f);
    d.hit(R_FARM_R, 10.0f);
    EXPECT_EQ(d.hit(R_FARM_R, 10.0f), R_FARM_R);
    EXPECT_FALSE(d.off[R_UARM_R]);
}

TEST(BodyDamage, LosingALegMakesItACrawler) {
    BodyDamage d;
    EXPECT_FALSE(d.lost_leg());
    d.hit(R_SHIN_L, 30.0f);
    EXPECT_TRUE(d.lost_leg());
    EXPECT_FALSE(d.off[R_THIGH_L]);
}

TEST(BodyDamage, ACritBurstsTheHeadAndTheJawCanBeShotAway) {
    BodyDamage a;
    EXPECT_EQ(a.hit(R_HEAD, 40.0f, true), R_HEAD);
    EXPECT_TRUE(a.head_gone());
    EXPECT_TRUE(a.off[R_JAW]);                            // the jaw hangs from the head
    BodyDamage b;
    EXPECT_EQ(b.hit(R_JAW, 10.0f), -1);
    EXPECT_EQ(b.hit(R_JAW, 10.0f), R_JAW);
    EXPECT_FALSE(b.head_gone());
    BodyDamage c;
    EXPECT_EQ(c.hit(R_BODY, 1000.0f), -1);                // the torso never comes off
}

TEST(BodyDamage, LimbsSoakDamageAndTheHeadDoesNot) {
    EXPECT_LT(BodyDamage::LIFE[R_FARM_L], BodyDamage::LIFE[R_BODY]);
    EXPECT_GT(BodyDamage::LIFE[R_HEAD], BodyDamage::LIFE[R_BODY]);
}

// ── Shots ────────────────────────────────────────────────────────────────────────
TEST(Ray, HitsACapsuleFromTheSideAndItsCaps) {
    const P3 a{0, 1, 0}, b{0, 2, 0};
    EXPECT_NEAR(ray_capsule({-5, 1.5f, 0}, {1, 0, 0}, a, b, 0.25f), 4.75f, 1e-4f);
    EXPECT_NEAR(ray_capsule({0, 5, 0}, {0, -1, 0}, a, b, 0.25f), 2.75f, 1e-4f);   // down the axis onto the top cap
    EXPECT_LT(ray_capsule({-5, 1.5f, 1}, {1, 0, 0}, a, b, 0.25f), 0.0f);          // passes behind
    EXPECT_LT(ray_capsule({5, 1.5f, 0}, {1, 0, 0}, a, b, 0.25f), 0.0f);           // pointing away
    EXPECT_FLOAT_EQ(ray_capsule({0, 1.5f, 0.1f}, {1, 0, 0}, a, b, 0.25f), 0.0f);  // starts inside
}

TEST(Ray, TheNearestVolumeTakesTheShot) {
    const HitVolume v[] = {{0, R_BODY, {0, 1, -3}, {0, 1.5f, -3}, 0.2f}, {1, R_HEAD, {0, 1.2f, -6}, {0, 1.2f, -6}, 0.12f}};
    const RayHit h = first_hit({0, 1.2f, 0}, {0, 0, -1}, 25.0f, v, 2);
    EXPECT_EQ(h.owner, 0);
    EXPECT_NEAR(h.t, 2.8f, 1e-4f);
    EXPECT_EQ(first_hit({0, 1.2f, 0}, {0, 0, -1}, 2.0f, v, 2).owner, -1);   // out of range
}

TEST(AutoAim, TakesTheNearestInFrontAndIgnoresTheDead) {
    const AimCandidate c[] = {{0, -4, true}, {0, -2, false}, {0, 3, true}, {0.5f, -6, true}};
    EXPECT_EQ(pick_target(0, 0, 0, c, 4), 0);            // yaw 0 looks down -Z
    EXPECT_EQ(pick_target(0, 0, kPi, c, 4), 2);          // turned round
    const AimCandidate within[] = {{0, -20, true}}, far[] = {{0, -30, true}};
    EXPECT_EQ(pick_target(0, 0, 0, within, 1), 0);   // as far as the pistol reaches (25 m): locked
    EXPECT_EQ(pick_target(0, 0, 0, far, 1), -1);     // beyond it: not
}

// ── The player's condition ───────────────────────────────────────────────────────
TEST(Condition, BandsAndLimp) {
    EXPECT_EQ(condition(100), Condition::Fine);
    EXPECT_EQ(condition(50), Condition::Caution);
    EXPECT_EQ(condition(20), Condition::Danger);
    EXPECT_EQ(condition(0), Condition::Dead);
    EXPECT_EQ(limp_of(Condition::Fine), 0.0f);
    EXPECT_GT(limp_of(Condition::Danger), limp_of(Condition::Caution));
    EXPECT_LT(limp_speed(Condition::Danger), 1.0f);
}

// ── The hall ─────────────────────────────────────────────────────────────────────
TEST(HallEncounter, TheDoorBangsAfterTheFirstDiesThenTwoMoreComeIn) {
    HallEncounter e;
    EXPECT_EQ(e.update(1.0f, 1), HallEncounter::Event::None);
    EXPECT_EQ(e.update(0.1f, 0), HallEncounter::Event::None);   // it died: a quiet beat first
    int bangs = 0, waves = 0, cleared = 0;
    for (float t = 0; t < 10; t += DT) {
        const auto ev = e.update(DT, e.phase == HallEncounter::Phase::Second ? 2 : 0);
        bangs += ev == HallEncounter::Event::DoorBang;
        waves += ev == HallEncounter::Event::SecondWave;
    }
    EXPECT_EQ(bangs, 1);
    EXPECT_EQ(waves, 1);
    for (float t = 0; t < 2; t += DT) cleared += e.update(DT, 0) == HallEncounter::Event::Cleared;
    EXPECT_EQ(cleared, 1);
}

// ── The force of the shots (RE2's push-back) ─────────────────────────────────────
TEST(Impact, ThreePistolRoundsInQuickSuccessionDriveItBackButSpreadOutTheyDoNot) {
    Impact i;
    EXPECT_FALSE(i.hit(1.0f));
    i.tick(0.45f);
    EXPECT_FALSE(i.hit(1.0f));
    i.tick(0.45f);
    EXPECT_TRUE(i.hit(1.0f));   // the third, as fast as the pistol fires
    EXPECT_FLOAT_EQ(i.force, 0.0f);
    Impact slow;
    for (int k = 0; k < 6; ++k) { EXPECT_FALSE(slow.hit(1.0f)) << k; slow.tick(1.5f); }   // one every second and a half: never
}

TEST(Impact, TwoAtTheHeadOrOneBlastOfBuckshotIsEnough) {
    Impact head;
    EXPECT_FALSE(head.hit(1.4f));
    head.tick(0.45f);
    EXPECT_TRUE(head.hit(1.4f));
    Impact blast;
    EXPECT_TRUE(blast.hit(0.35f * 7));   // seven of eight pellets
}

TEST(Impact, KnockedBackItReelsWhateverItsImmunityButNotWhenDown) {
    EnemyBrain b;
    b.go(EState::Pursuit);
    b.take_hit(5.0f);   // the first hit staggers; it's immune to the next for a while
    b.update(0.5f, true, false, 4.0f);
    b.knock_back(1.0f);
    EXPECT_EQ(b.state, EState::Stagger);
    EXPECT_FLOAT_EQ(b.hold, 1.0f);
    EnemyBrain down;
    down.go(EState::Floored);
    down.knock_back(1.0f);
    EXPECT_EQ(down.state, EState::Floored);
}

// ── On its own: shuffling about (core.hpp, Wander) ───────────────────────────────
TEST(Wander, ItWalksToAPointNearHomeStandsAWhileAndGoesOn) {
    Wander w;
    w.home_x = 10;
    w.home_z = 5;
    w.seed = 1234567u;
    float x = 10, z = 5;
    int points = 0, stands = 0;
    bool was_walking = false;
    for (int f = 0; f < 60 * 60; ++f) {   // a minute
        bool needs = false;
        const float dt = 1.0f / 60;
        float moved = 0;
        if (w.update(dt, x, z, Wander::SPEED * dt, needs)) {
            const float d = std::hypot(w.to_x - x, w.to_z - z);
            x += (w.to_x - x) / d * Wander::SPEED * dt;
            z += (w.to_z - z) / d * Wander::SPEED * dt;
            moved = Wander::SPEED * dt;
        } else if (needs) {
            float px, pz;
            w.propose(x, z, px, pz);
            EXPECT_LE(std::hypot(px - w.home_x, pz - w.home_z), Wander::RADIUS + 1e-4f);   // never far from home
            w.go_to(px, pz);
            ++points;
        }
        (void)moved;
        if (was_walking && !w.walking) ++stands;
        was_walking = w.walking;
        EXPECT_LE(std::hypot(x - w.home_x, z - w.home_z), Wander::RADIUS + 0.5f);
    }
    EXPECT_GE(points, 4);   // it keeps going somewhere
    EXPECT_GE(stands, 3);   // and stands a while between
}

TEST(Wander, BlockedItGivesUpOnThatPointAndStands) {
    Wander w;
    w.go_to(3, 0);
    bool needs = false;
    for (int f = 0; f < 90; ++f) w.update(1.0f / 60, 0, 0, 0.0f, needs);   // a wall in the way: no headway
    EXPECT_FALSE(w.walking);
    EXPECT_GT(w.pause, 0.0f);
}

TEST(Wander, KeepsClearOfDoors) {
    // A door at (0, 0): a shuffle that ends near it, or passes it on the way, is refused.
    EXPECT_FALSE(Wander::clear_of(-3, 0.5f, -1.0f, 0.5f, 0, 0));   // ends 1.1 m from it
    EXPECT_FALSE(Wander::clear_of(-3, 0.8f, 3, 0.8f, 0, 0));       // walks past it 0.8 m off
    EXPECT_TRUE(Wander::clear_of(-3, 2.0f, 3, 2.0f, 0, 0));        // 2 m off all the way
    EXPECT_FALSE(Wander::clear_of(0.5f, 1.0f, 3, 3, 0, 0));        // starts by it: it stays put
    EXPECT_NEAR(Wander::seg_dist(0, 0, -1, 1, 1, 1), 1.0f, 1e-5f);
}
