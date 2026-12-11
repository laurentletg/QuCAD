import pickle
from pathlib import Path

stats_path = Path(__file__).resolve().parent / "outputs" / "stats" / "stats.p"
with stats_path.open("rb") as f:
    data = pickle.load(f)

stats = data["wtstats"]
for group in ("positive", "negative", "all"):
    before = stats["fifo"]["waitTime"][group]["mean"]
    after = stats["preresume"]["waitTime"][group]["mean"]
    print(f"{group:10}  without={before:6.2f}  with={after:6.2f}  change={after-before:+6.2f} min")