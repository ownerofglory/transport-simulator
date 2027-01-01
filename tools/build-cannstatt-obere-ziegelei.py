"""Build the houses on Schmidener Straße, from Gnesener Straße to Obere Ziegelei in Bad Cannstatt."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cannstatt_houses import build

build('cannstatt-obere-ziegelei', 'Gnesener Straße to Obere Ziegelei', [
    ('1 Shop pavilion of No. 169', (70, 50, 4), (90, 66, 5), 22),
    ('2 Nos. 143 to 151', (17, -20, 24), (21, 8, 9), 20),
    ('3 Nos. 136 to 144', (-51, -41, 6), (-29, -50, 8), 20),
    ('4 No. 184', (274, 190, 7), (277, 166, 9), 20),
    ('5 From above', (120, -330, 210), (20, 20, 0), 26),
    ('6 Nos. 150 to 158', (55, 29, 7), (46, 6, 9), 20)])
