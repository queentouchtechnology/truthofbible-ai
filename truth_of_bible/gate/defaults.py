"""First prices of Gate (TOB Gate Settings → Prices). Used once to fill the empty field; after that Frappe decides."""

PRICES = """# Home
house = 150
villa = 600
mansion = 2500
garden = 100
fountain = 150
playground = 200
garage = 300
pool = 400
helipad = 800
# Vehicles
bicycle = 50
scooter = 120
motorbike = 250
car_small = 400
car_sedan = 600
car_family = 800
van = 900
bus = 1500
small_plane = 2500
helicopter = 3500
jet = 6000
# Properties
p_flowers = 250, 12
p_bakery = 300, 15
p_flat = 350, 17
p_books = 450, 22
p_falafel = 500, 25
p_clothes = 550, 27
p_pharmacy = 600, 30
p_house = 700, 35
p_office = 900, 45
p_hotel = 3000, 150
# Animals
dove = 20
hen = 20
cat = 30
sheep = 40
wild_goat = 40
donkey = 60
deer = 70
peacock = 80
cow = 80
eagle = 100
horse = 120
camel = 120
lion = 200
giraffe = 220
rhino = 220
elephant = 250
# Garden
flower_bed_round = 20
bench_of_marble = 20
blossom_tree_rose = 30
blossom_tree_white = 30
blossom_tree_gold = 30
light_pillar = 40
garden_arch = 50
vine_arbour = 80
feast_table = 100
fountain_of_life = 150
home_first = 200
home_round = 300
home_tall = 400
# Joy park
golden_seesaw = 40
golden_swing = 60
golden_slide = 80
joy_wheel = 120
round_of_animals = 500
flying_swings = 700
great_wheel = 1200
joy_coaster = 2500
"""

#: How a thing is called in the XP history.
NAMES = {
	'house': 'First house',
	'villa': 'Villa',
	'mansion': 'Mansion',
	'garden': 'Flower garden',
	'fountain': 'Fountain',
	'playground': 'Playground',
	'garage': 'Garage',
	'pool': 'Swimming pool',
	'helipad': 'Helicopter place',
	'bicycle': 'Bicycle',
	'scooter': 'Scooter',
	'motorbike': 'Motorbike',
	'car_small': 'Small car',
	'car_sedan': 'Car',
	'car_family': 'Family car',
	'van': 'Van',
	'bus': 'Bus',
	'small_plane': 'Small plane',
	'helicopter': 'Helicopter',
	'jet': 'Jet',
	'p_flowers': 'Flower shop',
	'p_bakery': 'Bakery',
	'p_flat': 'Flat',
	'p_books': 'Bookshop',
	'p_falafel': 'Falafel shop',
	'p_clothes': 'Clothes shop',
	'p_pharmacy': 'Pharmacy',
	'p_house': 'Town house',
	'p_office': 'Office house',
	'p_hotel': 'Hotel',
	'dove': 'Dove',
	'hen': 'Hen',
	'cat': 'Cat',
	'sheep': 'Sheep',
	'wild_goat': 'Goat',
	'donkey': 'Donkey',
	'deer': 'Deer',
	'peacock': 'Peacock',
	'cow': 'Cow',
	'eagle': 'Eagle',
	'horse': 'White horse',
	'camel': 'Camel',
	'lion': 'Lion',
	'giraffe': 'Giraffe',
	'rhino': 'Rhino',
	'elephant': 'Elephant',
	'flower_bed_round': 'Flowers',
	'bench_of_marble': 'Bench',
	'blossom_tree_rose': 'Rose blossom',
	'blossom_tree_white': 'White blossom',
	'blossom_tree_gold': 'Gold blossom',
	'light_pillar': 'Pillar of light',
	'garden_arch': 'Arch of roses',
	'vine_arbour': 'Vine arbour',
	'feast_table': 'Feast table',
	'fountain_of_life': 'Fountain',
	'home_first': 'Small home',
	'home_round': 'Round home',
	'home_tall': 'Tall home',
	'golden_seesaw': 'Seesaw',
	'golden_swing': 'Swing',
	'golden_slide': 'Slide',
	'joy_wheel': 'Dove wheel',
	'round_of_animals': 'Animal round',
	'flying_swings': 'Flying swings',
	'great_wheel': 'Great wheel',
	'joy_coaster': 'Roller coaster',
}
