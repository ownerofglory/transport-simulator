"""Build the houses beside the U8 from Sonnenberg to Degerloch Albstraße."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from filder_houses import build

build('sonnenberg-albstrasse', 'Sonnenberg to Degerloch Albstraße', [
    ('1 Degerlocher Strasse', (-268, -209, 8), (-305, -195, 5), 26),
    ('2 Peregrinastrasse', (-25, -15, 8), (-29, 27, 5), 26),
    ('3 Schoettlestrasse', (156, 168, 16), (225, 154, 8), 26),
    ('4 Park and ride', (369, 408, 24), (379, 314, 9), 26),
    ('5 From above', (300, -250, 280), (150, 130, 0), 26),
    ('6 Degerlocher Turm', (375, 445, 24), (490, 415, 23), 24)])
