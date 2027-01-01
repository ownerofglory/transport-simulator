"""Build the houses on Schloßstraße, from Berliner Platz to Schwab-/Bebelstraße in Stuttgart-West."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from west_houses import build

build('west-schlossstrasse', 'Schloßstraße', [
    ('1 Nos. 81 to 85', (-89, -52, 8), (-88, -76, 10), 20),
    ('2 No. 60', (267, 95, 7), (266, 119, 9), 20),
    ('3 Former grammar school No. 53C', (352, 110, 20), (312, 60, 10), 24),
    ('4 Bebelstraße 21 and 23', (-503, -164, 8), (-512, -187, 10), 20),
    ('5 From above', (60, -760, 480), (0, 0, 0), 32),
    ('6 Towards Berliner Platz', (120, 40, 9), (240, 95, 8), 24)])
