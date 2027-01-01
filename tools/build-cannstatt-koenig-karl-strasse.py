"""Build the houses on König-Karl-Straße, from Wilhelmsplatz to the Kursaal in Bad Cannstatt."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cannstatt_houses import build

build('cannstatt-koenig-karl-strasse', 'Wilhelmsplatz to the Kursaal', [
    ('1 Nos. 10 to 16', (120, 99, 8), (116, 124, 9), 20),
    ('2 Nos. 25 to 33', (-24, -58, 7), (24, -36, 9), 22),
    ('3 No. 7', (158, 164, 8), (174, 136, 10), 22),
    ('4 Mineralbad', (196, 372, 14), (240, 385, 5), 22),
    ('5 From above', (430, -520, 430), (0, 0, 0), 32),
    ('6 Nos. 38 to 46', (-98, -160, 8), (-106, -135, 9), 20)])
