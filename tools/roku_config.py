"""Centralized Roku device & local-host environment configuration (REL-01).

Resolves device IP, subnet, safety-guard model/name, review-hub URL, and sim host
from environment variables (or ~/.config/roku_env.sh exports) with documented
defaults so public scripts carry no opaque hardcoded LAN assumptions while
preserving the 3830R device safety guard by default.

Environment variables:
  ROKU_IP / ROKU_HOST      Target Roku IPv4 address (default: 192.168.1.158)
  ROKU_SUBNET              /24 prefix for ECP discovery (default: first 3 octets of ROKU_IP)
  ROKU_MODEL               Expected Roku model-number guard (default: 3830R)
  ROKU_FRIENDLY_NAME       Expected friendly-name substring guard (default: melly)
  ROKU_ALLOW_ANY_DEVICE    Set to 1/true to disable model/name guard for other Rokus
  AQUARIUM_HUB_URL         Review hub URL (default: http://127.0.0.1:8094)
  SIM_HOST                 Local simulator host (default: 127.0.0.1)
"""
import os


def _read_env_file():
    """Load simple `export KEY=VALUE` pairs from ~/.config/roku_env.sh (non-destructive)."""
    out = {}
    envf = os.path.expanduser("~/.config/roku_env.sh")
    if not os.path.isfile(envf):
        return out
    try:
        with open(envf, "r", encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                ln = raw.strip()
                if ln.startswith("export "):
                    ln = ln[len("export "):].strip()
                if "=" in ln and not ln.startswith("#"):
                    k, _, v = ln.partition("=")
                    k = k.strip()
                    v = v.strip().strip("'\"")
                    if k:
                        out[k] = v
    except OSError:
        pass
    return out


def _get(name, default=""):
    val = os.environ.get(name)
    if val:
        return val
    return _read_env_file().get(name, default)


def default_roku_ip():
    return _get("ROKU_IP") or _get("ROKU_HOST") or "192.168.1.158"


def default_roku_subnet():
    sub = _get("ROKU_SUBNET")
    if sub:
        return sub.rstrip(".")
    parts = default_roku_ip().split(".")
    if len(parts) == 4:
        return ".".join(parts[:3])
    return "192.168.1"


def target_model():
    return _get("ROKU_MODEL", "3830R").upper()


def target_friendly():
    return _get("ROKU_FRIENDLY_NAME", "melly").lower()


def allow_any_device():
    return _get("ROKU_ALLOW_ANY_DEVICE", "").lower() in ("1", "true", "yes")


def matches_target_device(model, friendly):
    if allow_any_device():
        return True
    m_want = target_model()
    f_want = target_friendly()
    return (bool(m_want) and (model or "").strip().upper() == m_want) or (
        bool(f_want) and f_want in (friendly or "").lower()
    )


def hub_url():
    return _get("AQUARIUM_HUB_URL", "http://127.0.0.1:8094")


def sim_host():
    return _get("SIM_HOST", "127.0.0.1")
