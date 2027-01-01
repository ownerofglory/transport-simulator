"""Build the houses beside Hedelfinger Straße from Wangen Marktplatz to Hedelfingen."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wangen_houses import build

build('hedelfingen', 'Wangen Marktplatz to Hedelfingen', [
    ('1 Wilhelmsschule', (-293, 590, 6), (-302, 618, 8), 20),
    ('2 Nos. 26 to 38', (-206, 421, 6), (-230, 419, 8), 20),
    ('3 Nos. 95 to 105', (59, -130, 6), (83, -129, 8), 20),
    ('4 Nos. 151 to 157', (254, -522, 7), (278, -520, 9), 20),
    ('5 From above', (420, -620, 420), (0, 0, 0), 24),
    ('6 Nos. 6 to 14', (-290, 585, 7), (-322, 590, 7), 20)])
