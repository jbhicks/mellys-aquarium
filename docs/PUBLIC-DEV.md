# Public developer machine setup

Home-LAN addresses are **not** hardcoded in tip tooling (public-readiness
locks `1c` / `2a`, 2026-12-09). Configure your own device before deploy or probe.

## Required env (or `~/.config/roku_env.sh`)

```bash
export ROKU_IP=192.168.0.50          # your Roku's LAN IP
export ROKU_MODEL=3830R               # optional identity guard
export ROKU_FRIENDLY_NAME=myroku      # optional substring guard
# export ROKU_ALLOW_ANY_DEVICE=1      # only if you intentionally skip guards
# export ROKU_SUBNET=192.168.0        # for /24 discovery when IP unset
# export AQUARIUM_HUB_URL=http://127.0.0.1:8094
```

`tools/roku_config.py` reads these (and the env file). Device tools **exit**
if `ROKU_IP` / `ROKU_HOST` is missing.

## Clone layout

Use any local path. Docs may say `<AQUARIUM_HOME>` instead of a personal path.
WebGL multi-agent slots still follow `tools/webgl/coord/README.md` (ports A/B/C).

## Historical docs

`docs/DECISION-LOG.md` and older APPROVALS rows may still mention past home-lab
IPs; that is intentional archival text, not a live config surface.
