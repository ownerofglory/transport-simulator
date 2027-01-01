"""Build the houses beside the U7 and U15 on Ludwigsburger Straße, from Friedrichswahl to Zuffenhausen Kelterplatz."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from zuffenhausen_houses import build

build('zuffenhausen', 'Friedrichswahl to Zuffenhausen Kelterplatz', [
    ('1 No. 9', (-98, -367, 5), (-120, -357, 7), 20),
    ('2 Nos. 10 to 16', (-107, -358, 5), (-88, -373, 7), 20),
    ('3 Nos. 73 and 75', (30, 139, 6), (9, 151, 8), 20),
    ('4 Nos. 52 to 58', (-37, -26, 6), (-19, -42, 8), 20),
    ('5 From above', (60, -560, 130), (-60, -170, 0), 28),
    ('6 Kelterplatz 1', (28, 196, 9), (75, 236, 10), 22)])
