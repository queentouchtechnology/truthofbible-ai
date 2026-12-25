"""Walk with Jesus: Era V (levels 109-164, on the way to Jerusalem) becomes playable."""
import frappe

from truth_of_bible.life import seed


def execute():
	seed.fill_levels("levels_era5.json")
	from truth_of_bible.life import engine
	engine.clear_cache()
