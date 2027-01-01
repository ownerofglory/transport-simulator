"""Build the houses on Seidenstraße, from Berliner Platz to the Russian church in Stuttgart-West."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from west_houses import build

build('west-seidenstrasse', 'Seidenstraße to the Russian church', [
    ('1 Russian church', (-122, 302, 8), (-145, 332, 13), 20),
    ('2 Former Bosch store No. 36', (-16, 74, 8), (18, 46, 12), 20),
    ('3 No. 20', (60, -136, 7), (84, -136, 9), 20),
    ('4 St. Fidelis', (24, 6, 8), (3, -12, 9), 18),
    ('5 From above', (330, -420, 420), (0, -30, 0), 32),
    ('6 Russian church from the west', (-181, 337, 10), (-147, 335, 12), 20),
    ('7 Wilhelm-Hospital', (-102, -6, 14), (-144, 17, 12), 20),
    ('8 Diakonie-Klinikum entrance', (-104, -7, 15), (-88, 44, 11), 20),
    ('9 Hospital garden', (18, -21, 95), (-106, 78, 5), 26)])
