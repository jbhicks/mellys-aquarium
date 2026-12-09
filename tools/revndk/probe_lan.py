"""LAN candidate probe — requires ROKU_IP (fail closed; public-readiness 2a)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import roku_config as _rcfg

IP = _rcfg.die_if_missing_ip("probe_lan.py")
CAND = [IP]

if __name__ == "__main__":
    print("candidates:", ", ".join(CAND))
