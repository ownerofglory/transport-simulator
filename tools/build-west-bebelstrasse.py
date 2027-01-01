"""Build the houses on Bebelstraße, from Schwabstraße to Vogelsang in Stuttgart-West."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from west_houses import build

build('west-bebelstrasse', 'Bebelstraße', [
    ('1 No. 36', (140, -8, 9), (149, 14, 11), 20),
    ('2 Nos. 48 to 52', (7, -13, 7), (20, 7, 9), 20),
    ('3 Nos. 58 and 60', (-92, -21, 8), (-103, 1, 10), 20),
    ('4 Nos. 55 to 63', (-18, 2, 8), (-31, -18, 10), 20),
    ('5 From above', (0, -560, 380), (0, 0, 0), 32),
    ('6 Nos. 73 to 77', (-129, -3, 8), (-141, -24, 10), 20)])
