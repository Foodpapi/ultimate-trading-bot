"""Each signal computed with the future removed must match the signal computed with all data."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from core import load, weights
from tournament import load_strategy

def main():
    m = load()
    bad = []
    for p in sorted((Path(__file__).resolve().parents[1] / "strategies").glob("s*.py")):
        f = load_strategy(p).signal
        full = weights(m, f(m))
        for cut in ("2019-03-14", "2022-11-02", "2025-07-25"):
            part = m.upto(cut)
            w = weights(part, f(part))
            if not np.allclose(w.tail(20), full.loc[w.index[-20:]], atol=1e-8):
                bad.append((p.stem, cut))
    print("look-ahead failures:", bad or "none")
    assert not bad

if __name__ == "__main__":
    main()
