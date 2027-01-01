"""Build the houses on Teinacher Straße and Schmidener Straße, from the Kursaal to Gnesener Straße in Bad Cannstatt."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cannstatt_houses import build

build('cannstatt-schmidener-strasse', 'Kursaal to Gnesener Straße', [
    ('1 Nos. 94 to 102', (287, 173, 8), (287, 149, 10), 20),
    ('2 Teinacher Straße 21 to 29', (-126, -92, 7), (-102, -90, 9), 20),
    ('3 Nos. 50 to 56', (-96, 7, 6), (-79, -9, 8), 20),
    ('4 Sichelstraße 7 to 13', (75, 68, 8), (72, 92, 10), 20),
    ('5 From above', (170, -330, 230), (80, 30, 0), 24),
    ('6 No. 102 with its dome', (346, 197, 8), (326, 164, 12), 20)])
