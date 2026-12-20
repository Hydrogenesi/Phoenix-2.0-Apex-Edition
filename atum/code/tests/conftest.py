import sys
from pathlib import Path

# The model scripts import each other by plain name from atum/code/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
