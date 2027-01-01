"""Build the houses on Ostendplatz to Leo-Vetter-Bad in Stuttgart-Ost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ost_houses import build

build('ost-ostheim', 'Ostendplatz to Leo-Vetter-Bad', [
    ('1 No. 60 corner', (-50, 23, 6), (-83, 32, 8), 20),
    ('2 No. 59 corner', (-71, 15, 6), (-40, 30, 8), 20),
    ('3 Nos. 55 and 57', (-72, 47, 5), (-49, 42, 7), 20),
    ('4 Landhausstraße 193', (36, -39, 7), (59, -37, 9), 20),
    ('5 From above', (180, -255, 150), (40, -25, 0), 32),
    ('6 Landhausstraße 182', (66, -41, 7), (78, -61, 9), 20)])
