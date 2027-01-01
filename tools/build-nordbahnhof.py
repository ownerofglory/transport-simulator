"""Build the houses beside the U12 on Nordbahnhofstraße, from Löwentor to Mittnachtstraße."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nordbahnhof_houses import build

build('nordbahnhof', 'Löwentor to Mittnachtstraße', [
    ('1 Nos. 92 and 94', (24, -645, 8), (50, -645, 11), 20),
    ('2 Nos. 96 and 98', (26, -591, 6), (48, -601, 8), 20),
    ('3 No. 104', (20, -540, 9), (50, -556, 12), 22),
    ('4 Nos. 87 to 97', (38, -685, 6), (16, -674, 8), 20),
    ('5 From above', (-80, -420, 90), (40, -620, 0), 30),
    ('6 Löwentor', (-31, 347, 3), (-15.4, 331.9, 6), 22)])
