"""Build the houses on Landhausstraße from Leo-Vetter-Bad to Gaisburg in Stuttgart-Ost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ost_houses import build

build('ost-gaisburg', 'Landhausstraße from Leo-Vetter-Bad to Gaisburg', [
    ('1 School No. 255', (167, -74, 8), (165, -51, 10), 20),
    ('2 Nos. 213 to 221', (-279, 98, 7), (-255, 102, 9), 20),
    ('3 Nos. 260 to 264', (290, -96, 7), (266, -101, 9), 20),
    ('4 Nos. 230 to 238', (72, -10, 7), (76, -41, 8), 20),
    ('5 From above', (220, -410, 260), (30, -10, 0), 28),
    ('6 No. 204', (-222, 89, 8), (-238, 77, 10), 20)])
