# damned_waters/tools/citygen/by_hand.py
"""Purpose: which rooms in the game are laid out by hand (docs/art_direction.md), so the passes that dress a room by
rule (catastrophe, barricades, cameras) leave them be, and the tests of those passes too: these have their own tests.
A street joins the list when its pictures go into the game.

ELI5: a "please don't tidy" note for the cleaners.
"""
import apotheek_zwarte_kat  # noqa: F401
import badkamer  # noqa: F401
import beurs_zaal  # noqa: F401
import beveiliging  # noqa: F401
import bioscoop  # noqa: F401
import bloemenkraam  # noqa: F401
import bloemenmarkt  # noqa: F401
import canal_cellars  # noqa: F401  (each adds its rooms to canal_house.MAKERS)
import canal_house
import centraal_hal  # noqa: F401
import dam  # noqa: F401
import damrak_noord  # noqa: F401
import damrak_zuid  # noqa: F401
import drogist  # noqa: F401
import hotel_bar  # noqa: F401
import hotel_lobby  # noqa: F401
import juwelier  # noqa: F401
import kalversteeg  # noqa: F401
import kalverstraat  # noqa: F401
import kalverstraat_noord  # noqa: F401
import magazijn  # noqa: F401
import metro_centraal  # noqa: F401
import metro_rokin  # noqa: F401
import muntplein  # noqa: F401
import nieuwe_kerk  # noqa: F401
import politiepost  # noqa: F401
import reguliersbreestraat  # noqa: F401
import rembrandtplein  # noqa: F401
import rokin_noord  # noqa: F401
import rokin_zuid  # noqa: F401
import rondvaartboot  # noqa: F401
import souvenirwinkel  # noqa: F401
import station_noord  # noqa: F401
import stationsplein  # noqa: F401
import thorbeckeplein  # noqa: F401
import wapenhandel  # noqa: F401
import warenhuis  # noqa: F401
import wisselkantoor  # noqa: F401

ROOMS = ["voorkamer", "gang", "bibliotheek", "herengracht", "kelder", "souterrain", "waterpoort", "thorbeckeplein",
         "rembrandtplein", "rokin_noord", "rokin_zuid", "hotel_lobby", "reguliersbreestraat", "bioscoop", "apotheek", "bloemenmarkt",
         "bloemenkraam", "muntplein", "stationsplein", "centraal_hal", "metro_centraal", "station_noord", "politiepost", "badkamer",
         "nieuwe_kerk", "metro_rokin", "hotel_bar", "dam", "damrak_zuid", "damrak_noord", "beurs_zaal", "rondvaartboot",
         "warenhuis", "beveiliging", "kalverstraat", "kalverstraat_noord", "kalversteeg", "juwelier", "souvenirwinkel", "magazijn",
         "wisselkantoor", "drogist", "wapenhandel"]
assert not set(ROOMS) - set(canal_house.MAKERS), "a room on the list that nobody makes"
