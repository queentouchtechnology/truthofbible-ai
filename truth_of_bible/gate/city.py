"""The city of Gate: what rides cost, the bus and tram lines and what happens in the streets. No site or database needed.

The owner changes all of it in TOB Gate Settings; the values here fill the fields once."""

#: rides the phone may buy, and how they are called in the XP history. A ride is used up: it is never "owned".
RIDES = {
	"taxi_near": "Taxi ride",
	"taxi_middle": "Taxi ride",
	"taxi_far": "Taxi ride",
	"car_rent": "Rented car",
	"bus_fare": "Bus ticket",
	"tram_fare": "Tram ticket",
	"stop_more": "Rode past the stop",
	"horse_ride": "Horse ride",
	"gift_cost": "Gift for somebody",
}
NUMBERS = ("horse_minutes", "gift_xp", "vehicles_near", "tram_seconds")
LIFE = ("lifts", "people_wait", "drivers_react", "make_way", "truck_jobs", "day_night", "bus_help")

#: places with a street where a bus can stop. The tram has its own three, on the rails of Jaffa Road.
BUS_STOPS = ("School", "City park", "Synagogue", "Dormition Abbey", "Mount of Olives", "Third Temple", "Gethsemane", "University",
			 "Damascus Gate", "Hospital", "Train station", "Parliament", "Museum", "Fire station", "Beach", "Stadium",
			 "Animal park", "Airfield", "Workshops", "Army base", "Fuel station", "Windmill")
TRAM_STOPS = ("Jaffa Gate", "Market", "Train station")

LINES = (
	("Bus", "1 Mount of Olives", "#D11F3A", ("School", "Synagogue", "Dormition Abbey", "Mount of Olives", "Third Temple")),
	("Bus", "2 Hospital", "#1558C7", ("School", "Hospital", "Train station", "Parliament", "Museum", "Fire station", "School")),
	("Bus", "3 Beach", "#157F48", ("School", "Fire station", "Beach")),
	("Bus", "4 Airfield", "#7C36B5", ("Train station", "Stadium", "Animal park", "Airfield")),
	("Bus", "5 Workshops", "#B85C00", ("Train station", "Workshops", "Army base")),
	("Bus", "6 Damascus Gate", "#0B7A75", ("School", "Damascus Gate", "University", "Gethsemane")),
	("Tram", "Jaffa Road", "#191709", ("Jaffa Gate", "Market", "Train station")),
)


#: a line has so many Stop lists in TOB Gate Line: stop_1, stop_2 ...
MOST_STOPS = 10

PLACES = (
	("Taxi stand", "School"),
	("Taxi stand", "Train station"),
	("Taxi stand", "Hospital"),
	("Taxi stand", "Beach"),
	("Taxi stand", "Airfield"),
	("Horses with owner", "City park"),
)

MOMENTS = ("Hello", "Price", "On the way", "Arrived", "Your stop", "Not enough XP", "School mission", "Free lift", "No lift", "Horse owner")
WORDS = (
	("Hello", "Shalom! Where do you want to go?"),
	("Hello", "Good day, my friend. Where shall I take you?"),
	("Price", "To {place}? That is {xp} XP. Please sit down."),
	("On the way", "I like this city. Every street has a story of the Bible."),
	("On the way", "\"The Lord will watch over your coming and going.\" Psalm 121."),
	("Arrived", "Here we are: {place}. God bless you!"),
	("Your stop", "This is your stop: {place}!"),
	("Not enough XP", "I am sorry, that is {xp} XP. Come back after a mission!"),
	("School mission", "The school sent me. I take you to {place} and wait for you."),
	("Free lift", "Get in, I drive that way too. It costs you nothing."),
	("No lift", "I am sorry, today I have no time."),
	("Horse owner", "She is gentle. A ride costs {xp} XP. Be good to her."),
)


def line_stops(kind: str, names: list) -> tuple[list, list]:
	"""The Stop lists of a line. Returns (stops without gaps, stops where this kind can't stop)."""
	known = TRAM_STOPS if kind == "Tram" else BUS_STOPS
	stops, wrong = [], []
	for name in names:
		if not name:
			continue
		if name not in known:
			wrong.append(name)
		elif not stops or stops[-1] != name:
			stops.append(name)
	return stops, wrong


def within(value, least: int, most: int) -> int:
	return max(least, min(most, int(value or 0)))
