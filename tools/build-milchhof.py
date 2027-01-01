"""Build the houses beside the U12 on Nordbahnhofstraße, from Mittnachtstraße to Budapester Platz."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nordbahnhof_houses import build

build('milchhof', 'Mittnachtstraße to Budapester Platz', [
    ('1 No. 64', (129, 490, 6), (150, 480, 8), 20),
    ('2 Nos. 68 and 70', (128, 535, 9), (157, 540, 12), 24),
    ('3 Nos. 80 and 82', (137, 641, 8), (162, 666, 12), 24),
    ('4 Nos. 84 and 86', (139, 699, 6), (160, 688, 8), 20),
    ('5 From above', (-60, 330, 110), (150, 540, 0), 30),
    ('6 Martinskirche', (196, 390, 9), (168, 410, 11), 22)])
