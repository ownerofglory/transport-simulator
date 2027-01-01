"""Build the houses beside the U15 on Stammheimer Straße, from Salzwiesenstraße to Heutingsheimer Straße."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stammheim_houses import build

build('stammheim-sued', 'Salzwiesenstraße to Heutingsheimer Straße', [
    ('1 Nos. 78 to 88', (56, -128, 6), (79, -126, 8), 20),
    ('2 Nos. 66 to 74', (90, -181, 6), (114, -177, 8), 20),
    ('3 Gäuweg', (31, -84, 6), (45, -65, 8), 20),
    ('4 Church of the Nativity', (-94, 167, 3), (-74, 155, 5), 20),
    ('5 From above', (330, -480, 340), (-10, 10, 0), 26),
    ('6 Apartments at Wimpfener Straße', (-82, 51, 6), (-116, 52, 8), 20)])
