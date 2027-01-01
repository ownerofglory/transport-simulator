"""Build the houses beside the U15 on Freihofstraße, from Heutingsheimer Straße to Stammheim."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stammheim_houses import build

build('stammheim', 'Heutingsheimer Straße to Stammheim', [
    ('1 Town hall', (-60, 288, 10), (-27, 256, 11), 24),
    ('2 Asperger Straße 6', (-69, 336, 4), (-89, 349, 6), 20),
    ('3 Freihofstraße 7', (-84, 207, 5), (-100, 189, 7), 20),
    ('4 Freihofstraße 46 to 54', (48, -187, 4), (65, -170, 6), 20),
    ('5 From above', (330, -480, 340), (-10, 10, 0), 26),
    ('6 Freihofstraße 1 and 2', (-71, 274, 5), (-94, 268, 7), 20)])
