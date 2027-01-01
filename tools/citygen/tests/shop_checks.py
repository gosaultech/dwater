# damned_waters/tools/citygen/tests/shop_checks.py
# Purpose: what every small shop's test asks of its layout (juwelier, wapenhandel, drogist, souvenirwinkel, magazijn, wisselkantoor),
# as one set of checks to mix into its TestCase: set `room`, and the spots nobody may stand on in `shut`.
#
# ELI5: the fire inspector's list; the same one for every shop in the street.
import copy
import json

import canal_house
from walked import Walk


class ShopChecks:
    room, start, shut = "", "from_street", ()

    @classmethod
    def setUpClass(cls):
        cls.W = Walk(cls.room, cls.start)

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(self.W.out_of_reach(), [])

    def test_nobody_stands_where_nobody_can(self):
        for x, z in self.shut:
            self.assertFalse(self.W.near(x, z, 0.3), (x, z))

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(self.W.unseen(), [])
        lost = self.W.lost()
        self.assertLess(len(lost), 0.02 * len(self.W.way) + 1, lost[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in self.W.tall().items():
            self.assertGreater(least, 0.11, c)
            self.assertGreater(middle, 0.17, c)

    def test_no_camera_stands_in_anything_and_the_dead_can_be_seen(self):
        self.assertEqual(self.W.buried_cameras(), [])
        self.assertEqual(self.W.bodies(), [])

    def test_run_twice_it_is_the_same(self):
        made = self.W.made
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(made))), json.dumps(made))
