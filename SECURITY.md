# Security Policy

## Supported versions

Security fixes land on the default branch (`main`) of
[jbhicks/mellys-aquarium](https://github.com/jbhicks/mellys-aquarium).

## Reporting a vulnerability

Please **do not** open a public GitHub issue for sensitive reports.

1. Use GitHub **Security Advisories** for this repository (preferred), or
2. Open a private report via the repository’s security contact if Advisories
   are unavailable.

Include: affected path or package version, reproduction steps, and impact.
We will acknowledge the report and work a fix or disclosure timeline with you.

## Scope notes

- This project is a Roku screensaver and local WebGL studio. It collects **no**
  end-user telemetry (see `docs/PRIVACY.md`).
- Do not commit secrets. Local credentials belong in environment variables or
  `~/.config/roku_env.sh` (gitignored patterns cover common secret filenames).
- Reverse-engineering helpers under `tools/re/` / `tools/revndk/` are clean-room
  discovery against hardware the maintainer owns — not for attacking third-party
  devices or services.
