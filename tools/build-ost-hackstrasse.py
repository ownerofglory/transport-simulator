"""Build the houses on Hackstraße from Stöckach to Bergfriedhof in Stuttgart-Ost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ost_houses import build

build('ost-hackstrasse', 'Hackstraße from Stöckach to Bergfriedhof', [
    ('1 Nos. 17 to 21', (202, -15, 8), (185, 2, 10), 20),
    ('2 Former cigarette factory No. 13-15', (146, -11, 8), (130, 6, 10), 20),
    ('3 Corner house No. 37', (235, 5, 7), (219, -25, 9), 20),
    ('4 Karl-Olga-Krankenhaus', (425, -26, 9), (420, -3, 11), 20),
    ('5 From above', (350, -355, 230), (150, -25, 0), 28),
    ('6 No. 34', (203, 6, 8), (192, -15, 10), 20)])
