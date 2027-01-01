"""Build the houses beside the U1 and U14 from Erwin-Schoettle-Platz to Marienplatz."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from heslach_houses import build

build('heslach-marienplatz', 'Erwin-Schoettle-Platz to Marienplatz', 0.72, [
    ('1 Marienplatz 6', (224, 74, 12), (203, 57, 9), 22),
    ('2 No. 24', (49, 25, 12), (28, 47, 9), 22),
    ('3 No. 55', (-203, -33, 12), (-211, -59, 9), 22),
    ('4 No. 56', (-198, -44, 11), (-220, -20, 8), 22),
    ('5 From above', (208, -374, 268), (-15, 9, 0), 32),
    ('6 No. 43', (-127, -12, 13), (-134, -41, 10), 22)])
