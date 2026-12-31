"""Build the houses beside the U1 and U14 from Vaihingen Bf to Kaltental."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from heslach_houses import build

build('vaihingen-kaltental', 'Vaihingen Bf to Kaltental', 0.1, [
    ('1 Schillerplatz', (-427, -295, 11), (-420, -328, 8), 22),
    ('2 Herrenberger Strasse', (-478, -405, 6), (-459, -418, 5), 22),
    ('3 Haeberlinstrasse', (-333, -137, 7), (-328, -169, 5), 22),
    ('4 Haugstrasse', (-335, -156, 7), (-375, -134, 6), 22),
    ('5 From above', (543, -778, 538), (95, -10, 0), 32),
    ('6 Unterer Bruehl', (649, 419, 7), (608, 421, 6), 22)])
