"""Build the houses on Hölderlinstraße and around Hölderlinplatz in Stuttgart-West."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from west_houses import build

build('west-hoelderlinplatz', 'Hölderlinplatz', [
    ('1 Hölderlinplatz 2 to 6', (-121, -20, 8), (-100, -42, 11), 17),
    ('2 Hölderlinstraße 64', (-93, 18, 8), (-101, 51, 10), 20),
    ('3 Hölderlinstraße 60 and 62', (-73, 52, 7), (-74, 76, 9), 20),
    ('4 Hölderlinstraße 51 to 57', (-102, 37, 8), (-78, 36, 10), 20),
    ('5 From above', (130, -380, 330), (-40, 40, 0), 32),
    ('6 Johannesstraße', (-106, -96, 8), (-118, -50, 10), 22)])
