"""Build the houses beside the U8 from Möhringen to Sonnenberg."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from filder_houses import build

build('moehringen-sonnenberg', 'Möhringen to Sonnenberg', [
    ('1 Student towers', (-75, -330, 22), (10, -400, 12), 24),
    ('2 Moehringen station', (-182, -434, 8), (-191, -468, 5), 26),
    ('3 Leinenweberstrasse', (-597, -572, 16), (-555, -598, 4), 26),
    ('4 St Hedwig', (99, -238, 12), (40, -249, 8), 26),
    ('5 From above', (160, -900, 260), (-200, -430, 0), 26),
    ('6 Sonnenberg', (283, 707, 9), (327, 697, 5), 26)])
