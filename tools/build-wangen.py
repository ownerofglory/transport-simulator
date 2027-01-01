"""Build the houses beside the U9 and U13 from Im Degen to Wangen Marktplatz."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wangen_houses import build

build('wangen', 'Im Degen to Wangen Marktplatz', [
    ('1 Ulmer Straße 278 and 280', (-250, 16, 8), (-282, 34, 13), 22),
    ('2 Inselstraße 3 and 5', (-262, 55, 6), (-215, 100, 8), 22),
    ('3 St. Christophorus', (226, 74, 9), (184, 60, 13), 20),
    ('4 Wasenstraße 2 to 11', (314, -260, 6), (290, -264, 8), 20),
    ('5 From above', (330, -520, 380), (40, -40, 0), 26),
    ('6 Wasenstraße 17 to 23', (322, -179, 7), (298, -179, 9), 20)])
