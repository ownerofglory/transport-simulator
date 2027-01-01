"""Build the houses on Waiblinger Straße, from Wilhelmsplatz to Uff-Kirchhof in Bad Cannstatt."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cannstatt_houses import build

build('cannstatt-waiblinger-strasse', 'Wilhelmsplatz to Uff-Kirchhof', [
    ('1 Nos. 34 to 38', (84, 50, 8), (74, 20, 10), 22),
    ('2 Lutherkirche', (178, 74, 6), (214, 48, 21), 20),
    ('3 Rough stone terrace', (148, 66, 7), (164, 42, 5), 22),
    ('4 Wilhelmsplatz', (-292, -50, 11), (-205, -55, 8), 22),
    ('5 From above', (260, -640, 420), (-10, 10, 0), 32),
    ('6 Nos. 20 to 28', (-100, -14, 8), (-35, -24, 9), 22)])
