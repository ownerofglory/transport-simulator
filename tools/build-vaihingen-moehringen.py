"""Build the houses beside the U8 from Vaihingen Bf to Möhringen."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from filder_houses import build

build('vaihingen-moehringen', 'Vaihingen Bf to Möhringen', [
    ('1 Vaihingen station', (-911, -108, 9), (-871, -120, 7), 26),
    ('2 Filderhof', (-798, -73, 14), (-855, -53, 7), 26),
    ('3 Kupferstrasse', (-172, -37, 16), (-221, -71, 4), 26),
    ('4 SSB offices', (-104, -70, 20), (-61, -143, 7), 24),
    ('5 From above', (-250, -560, 300), (-180, 0, 0), 26),
    ('6 Vaihinger Strasse', (1075, 39, 12), (1031, 33, 6), 26)])
