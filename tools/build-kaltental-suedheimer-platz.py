"""Build the houses beside the U1 and U14 from Kaltental to Südheimer Platz."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from heslach_houses import build

build('kaltental-suedheimer-platz', 'Kaltental to Südheimer Platz', 0.3, [
    ('1 Suedheimer Platz', (561, 1077, 10), (556, 1044, 8), 22),
    ('2 Depot', (265, 745, 30), (180, 790, 4), 22),
    ('3 Kaltental', (-410, -697, 9), (-389, -717, 7), 22),
    ('4 Boeblinger Strasse 390', (-122, -269, 8), (-157, -272, 6), 22),
    ('5 From above', (762, -1218, 874), (33, 31, 0), 32),
    ('6 Funicular station', (448, 1018, 6), (458, 986, 2), 22)])
