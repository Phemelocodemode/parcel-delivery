"""Run everything: python run.py   (start the practice cloud first: npx azurite --location data/azurite --skipApiVersionCheck)

--keep-data    don't make the raw files again
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    keep = "--keep-data" in sys.argv and (ROOT / "data" / "raw").exists()
    for step in ["generate", "upload", "clean", "van_days", "load", "check_results"][keep:]:
        subprocess.run([sys.executable, "-W", "ignore", "-X", "utf8", f"pipeline/{step}.py"], cwd=ROOT, check=True)
