"""Build the houses beside the U1 and U14 in Heslach, from Südheimer Platz to Erwin-Schoettle-Platz."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from heslach_houses import build

build('heslach', 'Heslach', 0.62, [
    ('1 No. 181', (-88, -88, 11), (-85, -116, 9), 22),
    ('2 No. 178', (-76, -86, 7), (-110, -107, 7), 22),
    ('3 Brewery', (252, 183, 9), (208, 184, 9), 20),
    ('4 No. 119', (303, 209, 12), (292, 186, 9), 22),
    ('5 From above', (492, -710, 503), (73, 8, 0), 32),
    ('6 No. 185', (-135, -141, 12), (-133, -165, 9), 22)])
