// damned_waters/engine/tests/test_fights.cpp
// Purpose: the action's rules (dw/fights.hpp): who comes when, what the dead leave behind, and what a gas bottle does.
#include <gtest/gtest.h>

#include "dw/fights.hpp"

using namespace dw;

namespace {
FightSpec three_waves() {
    FightSpec s;
    s.id = "plein";
    s.waves = {{0, 0.5f, {"verdronkene"}}, {1, 1.0f, {"loper", "loper"}}, {0, 1.0f, {"reus"}}};
    return s;
}
int wait_for(Fight& f, const FightSpec& s, int standing, float seconds) {
    for (float t = 0; t < seconds; t += 0.1f)
        if (const int w = f.update(0.1f, s, true, standing); w >= 0) return w;
    return -1;
}
}  // namespace

TEST(Fights, NothingHappensTillHeStepsIn) {
    Fight f;
    const FightSpec s = three_waves();
    for (int k = 0; k < 100; ++k) EXPECT_EQ(f.update(0.1f, s, false, 0), -1);
    EXPECT_EQ(f.phase, Fight::Phase::Waiting);
    EXPECT_EQ(wait_for(f, s, 0, 2), 0);
}

TEST(Fights, TheNextWaveWaitsForTheLastToThinOut) {
    Fight f;
    const FightSpec s = three_waves();
    ASSERT_EQ(wait_for(f, s, 0, 2), 0);
    EXPECT_EQ(wait_for(f, s, 2, 30), -1);   // two still up, and it comes at one
    EXPECT_EQ(wait_for(f, s, 1, 2), 1);
    EXPECT_EQ(wait_for(f, s, 1, 30), -1);   // the giant waits for an empty floor
    EXPECT_EQ(wait_for(f, s, 0, 2), 2);
}

TEST(Fights, ItGoesOnWhenHeLeavesAndEndsWithTheLastOne) {
    Fight f;
    FightSpec s = three_waves();
    s.waves.resize(1);
    f.update(0.1f, s, true, 0);
    int came = -1;
    for (int k = 0; k < 20 && came < 0; ++k) came = f.update(0.1f, s, false, 0);
    EXPECT_EQ(came, 0);
    f.update(0.1f, s, false, 1);
    EXPECT_EQ(f.phase, Fight::Phase::On);
    f.update(0.1f, s, false, 0);
    EXPECT_EQ(f.phase, Fight::Phase::Won);
    EXPECT_EQ(wait_for(f, s, 0, 5), -1);
}

TEST(Fights, EveryKindIsKnownByItsName) {
    for (const char* k : {"verdronkene", "loper", "reus", "grachtenvorst"}) EXPECT_STREQ(breed(breed_by_key(k)).key, k);
    EXPECT_EQ(breed_by_key("kelderkind"), -1);
    EXPECT_GT(breed(1).speed, 1.9f);                                 // he can't stroll away from a runner
    EXPECT_LT(breed(1).speed, 3.8f);                                  // but he can outrun it
}

TEST(Fights, NobodyRunsDryWhoKeepsFighting) {
    Droppings d;
    Carried c{0, 0, true, 100, 1};
    unsigned r = 7;
    auto roll = [&] { r = r * 1103515245u + 12345u; return float(r >> 16 & 0x7FFF) / 32767.0f; };
    int lowest = 1 << 20;
    c.rounds = 30;
    for (int k = 0; k < 400; ++k) {   // seven rounds a kill, every third with the shotgun instead
        if (k % 3 == 0 && c.shells >= 2) c.shells -= 2;
        else c.rounds -= 7;
        lowest = std::min(lowest, c.rounds + 6 * c.shells);
        const Drop got = d.kill(c, roll(), roll());
        if (got.item == I_HANDGUN_AMMO) c.rounds += got.count;
        if (got.item == I_SHELLS) c.shells += got.count;
    }
    EXPECT_GT(lowest, 0);
    EXPECT_LT(c.rounds, 400);   // nor does he drown in it
}

TEST(Fights, NoShellsWithoutTheGunAndNoDroughtPastFour) {
    Droppings d;
    for (int k = 0; k < 200; ++k) EXPECT_NE(d.kill({0, 0, false, 100, 0}, float(k % 10) / 10, 0.0f).item, int(I_SHELLS));
    int dry = 0;
    for (int k = 0; k < 40; ++k) {
        dry = d.kill({500, 60, true, 100, 2}, 0.99f, 0.5f).item == I_NONE ? dry + 1 : 0;
        EXPECT_LT(dry, Droppings::DROUGHT);
    }
}

TEST(Fights, HurtWithNothingToPatchHimUp) {
    Droppings d;
    EXPECT_EQ(d.kill({100, 20, true, 20, 0}, 0.1f, 0.5f).item, int(I_MED_S));
    EXPECT_NE(d.kill({100, 20, true, 20, 1}, 0.1f, 0.5f).item, int(I_MED_S));
}

TEST(Fights, AGasBottleKillsACrowdAndOnlyHurtsHim) {
    EXPECT_GE(blast::DAMAGE * blast::share(1.0f), breed(0).hp);
    EXPECT_GE(blast::DAMAGE * blast::share(blast::CORE), breed(0).hp);
    EXPECT_LT(blast::HIM, MAX_HEALTH);
    EXPECT_EQ(blast::share(blast::RADIUS), 0.0f);
    EXPECT_LT(blast::DAMAGE, breed(3).hp);
    EXPECT_FALSE(blast::tempting(5, 2.0f));   // not while he stands beside it
    EXPECT_FALSE(blast::tempting(1, 9.0f));
    EXPECT_TRUE(blast::tempting(3, 9.0f));
}

TEST(Fights, HoldsHimOnlyWhileItLastsAndNeverForGood) {
    FightSpec s;
    s.waves = {{0, 0, {"grachtenvorst"}}};
    Fight f;
    EXPECT_FALSE(f.holding());                 // not begun
    f.update(0.1f, s, true, 0);
    EXPECT_TRUE(f.holding());
    for (int k = 0; k < 10 * 250; ++k) f.update(0.1f, s, true, 1);   // (the last one never comes)
    EXPECT_FALSE(f.holding());
    f.update(0.1f, s, true, 0);
    EXPECT_EQ(f.phase, Fight::Phase::Won);
}

TEST(Fights, SweepingUpAlwaysLeavesRoomForAKey) {
    Inventory inv;
    inv.add(I_HANDGUN, 1);
    inv.add(I_SHOTGUN, 1);
    for (int k = 0; k < 40; ++k)
        for (const int item : {int(I_HANDGUN_AMMO), int(I_SHELLS), int(I_MED_M), int(I_MED_S)}) {
            const int some = sweeps(inv, item, item == I_HANDGUN_AMMO ? 15 : item == I_SHELLS ? 6 : 1);
            EXPECT_EQ(inv.add(item, some), 0);
        }
    EXPECT_EQ(inv.count_of(I_HANDGUN_AMMO), item_spec(I_HANDGUN_AMMO).max_stack);   // one full stack of each
    EXPECT_EQ(inv.count_of(I_SHELLS), item_spec(I_SHELLS).max_stack);
    EXPECT_GE(inv.count_of(I_MED_M) + inv.count_of(I_MED_S), 2);
    EXPECT_GE(inv.free_slots(), 2);
    EXPECT_EQ(inv.add(I_STAFF_PASS, 1), 0);
}
