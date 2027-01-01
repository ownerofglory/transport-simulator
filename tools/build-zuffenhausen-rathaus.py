"""Build the houses beside the U15 and U7 in Zuffenhausen, from Hohensteinstraße to the town hall."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from zuffenhausen_houses import build

build('zuffenhausen-rathaus', 'Hohensteinstraße to Zuffenhausen Rathaus', [
    ('1 No. 68', (-20, -131, 5), (-1, -146, 7), 20),
    ('2 Town hall', (-2, 226, 8), (34, 188, 15), 24),
    ('3 Nos. 89 to 93', (21, -7, 4), (0, 5, 6), 20),
    ('4 Nos. 62 to 66', (-27, -150, 5), (-9, -166, 7), 20),
    ('5 From above', (150, -420, 130), (0, -20, 0), 28),
    ('6 Pauluskirche', (-45, 285, 10), (-95, 236, 20), 24)])
