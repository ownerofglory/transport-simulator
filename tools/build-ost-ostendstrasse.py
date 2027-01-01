"""Build the houses on Ostendstraße from Bergfriedhof to Ostendplatz in Stuttgart-Ost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ost_houses import build

build('ost-ostendstrasse', 'Ostendstraße from Bergfriedhof to Ostendplatz', [
    ('1 Nos. 46 and 48', (70, -197, 5), (47, -190, 7), 20),
    ('2 Nos. 37 and 39', (44, -136, 6), (77, -145, 8), 20),
    ('3 Nos. 47 and 49', (54, -194, 5), (77, -200, 7), 20),
    ('4 No. 20 corner', (-12, 42, 8), (4, 72, 10), 20),
    ('5 From above', (150, -340, 170), (0, -60, 0), 32),
    ('6 Nos. 21 to 29', (30, -17, 6), (53, -24, 8), 20)])
