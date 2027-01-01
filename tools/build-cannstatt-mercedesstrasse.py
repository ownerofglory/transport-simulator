"""Build the houses between Mercedesstraße and Wilhelmsplatz in Bad Cannstatt."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cannstatt_houses import build

build('cannstatt-mercedesstrasse', 'Mercedesstraße to Wilhelmsplatz', [
    ('1 No. 87', (-66, -88, 7), (-30, -70, 11), 22),
    ('2 Nos. 78 to 84', (-18, -42, 7), (-52, -16, 11), 22),
    ('3 Wilhelmsplatz', (120, 132, 8), (100, 186, 9), 22),
    ('4 No. 81', (-8, 10, 8), (8, -22, 9), 22),
    ('5 From above', (330, -420, 330), (20, 20, 0), 32),
    ('6 Nos. 68 and 70', (116, 128, 9), (84, 136, 12), 22)])
