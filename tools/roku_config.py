"""Centralized Roku device & local-host environment configuration (REL-01).

Resolves device IP, subnet, safety-guard model/name, review-hub URL, and sim host
from environment variables (or ~/.config/roku_env.sh exports).

Public-readiness lock 2a (2026-12-09): **fail closed** — there is no hardcoded
home-LAN IP, subnet, friendly name, or model default in-tree. Set values via
env / roku_env.sh before deploy or probe tools will refuse to guess.

Environment variables:
  ROKU_IP / ROKU_HOST      Target Roku IPv4 address (required for device tools)
  ROKU_SUBNET              /24 prefix for ECP discovery (default: first 3 octets of ROKU_IP)
  ROKU_MODEL               Expected Roku model-number guard (optional; empty = unset)
  ROKU_FRIENDLY_NAME       Expected friendly-name substring guard (optional; empty = unset)
  ROKU_ALLOW_ANY_DEVICE    Set to 1/true to disable model/name guard for other Rokus
  AQUARIUM_HUB_URL         Review hub URL (default: http://127.0.0.1:8094)
  SIM_HOST                 Local simulator host (default: 127.0.0.1)
"""
import os
import sys


class ConfigError(RuntimeError):
    """Missing required local device configuration."""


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
    """Configured Roku IPv4, or empty string if unset (no in-tree LAN default)."""
    return _get("ROKU_IP") or _get("ROKU_HOST") or ""


def require_roku_ip():
    """Return ROKU_IP/ROKU_HOST or raise ConfigError (fail closed)."""
    ip = default_roku_ip()
    if not ip:
        raise ConfigError(
            "ROKU_IP (or ROKU_HOST) is required. Set it in the environment or "
            "~/.config/roku_env.sh — no hardcoded LAN default ships in-tree."
        )
    return ip


def default_roku_subnet():
    sub = _get("ROKU_SUBNET")
    if sub:
        return sub.rstrip(".")
    parts = default_roku_ip().split(".")
    if len(parts) == 4:
        return ".".join(parts[:3])
    return ""


def require_roku_subnet():
    sub = default_roku_subnet()
    if not sub:
        raise ConfigError(
            "ROKU_SUBNET is required when ROKU_IP is unset. Set ROKU_IP or "
            "ROKU_SUBNET in the environment / ~/.config/roku_env.sh."
        )
    return sub


def target_model():
    return _get("ROKU_MODEL", "").upper()


def target_friendly():
    return _get("ROKU_FRIENDLY_NAME", "").lower()


def allow_any_device():
    return _get("ROKU_ALLOW_ANY_DEVICE", "").lower() in ("1", "true", "yes")


def matches_target_device(model, friendly):
    if allow_any_device():
        return True
    m_want = target_model()
    f_want = target_friendly()
    if not m_want and not f_want:
        # No guard configured: do not match arbitrary LAN devices.
        return False
    return (bool(m_want) and (model or "").strip().upper() == m_want) or (
        bool(f_want) and f_want in (friendly or "").lower()
    )


def hub_url():
    return _get("AQUARIUM_HUB_URL", "http://127.0.0.1:8094")


def sim_host():
    return _get("SIM_HOST", "127.0.0.1")


def die_if_missing_ip(prog="device tool"):
    """Exit 2 with a clear message when ROKU_IP is unset (CLI helpers)."""
    try:
        return require_roku_ip()
    except ConfigError as exc:
        print("%s: %s" % (prog, exc), file=sys.stderr)
        sys.exit(2)
