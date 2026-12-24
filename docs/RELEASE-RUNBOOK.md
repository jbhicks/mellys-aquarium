# Aquarium Release Runbook (`v1.0.0` & Store `.pkg` Publishing)

This runbook documents the exact, repeatable steps to freeze, gate, sign,
soak-test, and publish **Aquarium** both as a **Roku Streaming Store**
standalone screensaver (`.pkg`, `<= 4.0 MB` Certification 3.7) and as a full-fleet
**GitHub Release** sideload archive (`.zip`).

> **Hard rules (from `AGENTS.md`):**
> - Never deploy to Roku hardware without explicit human authorization.
> - A green test suite never substitutes for the separate hardware deploy word.
> - Keep `source/release_mode.brs` at `return false` and `source/lib_flag.brs`
>   at `return ""` on `main` unless a release branch/tag explicitly configures a
>   live HTTPS CDN base URL.

---

## 1. Pre-Freeze Verification (Local, Zero Hardware Needed)

Run on a clean checkout of `main` using the project virtualenv
(`<HOME>/.venvs/aquarium/bin/python` or `.venv/bin/python`):

```bash
PY=<HOME>/.venvs/aquarium/bin/python

# 1. Full release gate suite (37 stages: quick + fish-gate + sim + store preflight + settings + store boot)
$PY tools/check_all.py --release

# 2. Release-Candidate preflight & readiness report (Static Analysis, Store zip, CDN bundle, provenance, docs)
$PY tools/rc_preflight.py

# 3. End-to-end LIB-01/02 cachefs download + resume + eviction + fallback integration proof
$PY tools/sim/lib_e2e_test.py
$PY tools/sim/lib02_s3b_sim.py
```

Every stage above must exit `0` with `0 fail` before freezing a release version.

---

## 2. Version Bump

Edit `manifest` at the repository root (pure LF, trailing newline):

```ini
major_version=1
minor_version=0
build_version=0
```

Verify the manifest immediately:

```bash
$PY tools/preflight.py --require screensaver_private=0 --assert-release-defaults --store
```

---

## 3. Build Release Artifacts

### 3A. Full-Fleet Sideload Archive (GitHub Releases / Developer Mode)

```bash
$PY tools/package.py
# Output: dist/aquarium.zip (~13.5 MB, all 24 species bundled offline)
sha256sum dist/aquarium.zip
```

### 3B. Roku Streaming Store Starter Archive (`<= 3.90 MB`)

```bash
$PY tools/package.py --store
# Output: dist/aquarium-store.zip (~3.58 MB <= 3.90 MB ceiling)
# Automatically inside the Store zip only:
#   - Bundles 7 iconic Hawaiian starter species (_r + turn2_*_r) + load-time _l mirroring
#   - Drops title= and supports_input_launch= (Roku Static Analysis Requirement 4.5)
#   - Flips releaseMode() -> return true (silences high-rate debug prints)
#   - Includes components/SettingsScene.{xml,brs} (SceneGraph RunScreenSaverSettings)
sha256sum dist/aquarium-store.zip
```

### 3C. Static HTTPS CDN Art Library Bundle (`LIB-01` / `REL-02`)

```bash
$PY tools/lib_cdn_bundle.py --out-dir dist/cdn-lib --profile store-delta
$PY tools/lib_cdn_bundle.py --verify dist/cdn-lib
# Output: dist/cdn-lib/ (library.json + 17 non-starter species, 32 files, ~2.65 MiB)
```

Upload the contents of `dist/cdn-lib/` to a static HTTPS host (e.g., Cloudflare
R2 bucket or GitHub Release / GitHub Pages static path) preserving relative
paths (`<BASE_URL>/library.json` and `<BASE_URL>/images/fish/...`).

**Hosted (2026-12-09):** the bundle is served from the repo's orphan `cdn`
branch, so `libBaseUrl()` can be set to either of:

- `https://raw.githubusercontent.com/jbhicks/mellys-aquarium/cdn/`
- `https://cdn.jsdelivr.net/gh/jbhicks/mellys-aquarium@cdn/`

(`raw.` is GitHub-native; jsdelivr is a caching CDN in front of the same
branch. Verify `<BASE_URL>/library.json` returns HTTP 200 over **HTTPS**
anonymously before shipping a build that fetches — the repo is public, so
no auth headers are involved.)

Before signing a Store `.pkg` that fetches from the live CDN:
1. Verify `<BASE_URL>/library.json` returns HTTP `200` over **HTTPS** (never `http://`).
2. Set `libBaseUrl()` in `source/lib_flag.brs` to `"https://<your-cdn-base>/"`
   (must end with `/`; `preflight.py --store` rejects cleartext `http://`).
3. Re-run `$PY tools/preflight.py --store` and `$PY tools/package.py --store`.

---

## 4. One-Time `genkey` Signing Key Creation & Offline Backup

> **CRITICAL:** Roku permanently binds a published channel's future update
> lineage to the **Developer ID (`genkey` signing key)** used for its first
> submission. If this key or password is lost, updates can **never** be pushed
> to existing users.

On the target Roku hardware (Developer Mode enabled, reachable at `$ROKU_HOST`):

1. Connect to the Roku BrightScript packaging console on port `8080`:
   ```bash
   telnet "$ROKU_HOST" 8080
   ```
2. Run `genkey` **once**:
   ```text
   > genkey
   ```
3. Record the returned **Password** and **DevID** immediately.
4. Immediately sign a minimal package and **back up the signed `.pkg` + Password
   + DevID** in at least two secure offline locations (e.g., password manager +
   encrypted offline archive). Roku allows restoring the signing key onto a
   replacement developer device later via the Developer Installer **Utilities →
   Rekey** using any previously signed `.pkg` and its password.

> **2026-12-24 backup-readiness audit (non-secret checks only, APPROVALS row 119):**
> lineage key is already active on `.158` — never re-run `genkey` on an established lineage.
> `ROKU_PKG_PASSWORD` is configured non-empty on the `.221` self-hosted runner, but
> `release-device.yml` has 0 GitHub runs and no `.pkg` file was found in common `.221`/`.49`
> folders. Before signing future Store `.pkg` builds, keep a signed `.pkg` copy (Rekey input)
> plus `DevID` and password in offline backup folders OUTSIDE git. A `.pkg` from
> `roku_packager.py` also requires `.158` online and the explicit package/install word.

5. **Never** commit signing passwords, DevIDs, or `.pkg` private artifacts into
   git (`tools/repo_hygiene.py` enforces zero credential leaks).

---

## 5. Package Encrypted `.pkg` for Roku Streaming Store

Automated (preferred) — `tools/roku_packager.py` installs the store zip onto the
key-bearing Roku, signs it with the genkey password, downloads and verifies the
`.pkg` (Certification 3.7 size ceiling + Roku package magic) in one run:

```bash
python tools/roku_packager.py --name "Melly's Aquarium" --version 1.0.0 \
    --zip dist/aquarium-store.zip --out dist/MellysAquarium_1.0.0.pkg
```

Secrets resolve like `tools/deploy_roku.py`: the dev installer password comes
from Windows Credential Manager (`roku_dev`/`api`) / `ROKU_DEV_PASSWORD` /
`~/.config/roku_env.sh`; the genkey signing password comes from
`ROKU_PKG_PASSWORD` (add it to `~/.config/roku_env.sh`, mode 600) or an
interactive prompt. Neither is ever printed.

Confirm the screensaver runs cleanly on-device (it is the Store build):
- Appears in *Settings → Theme → Screensavers → Aquarium*.
- *"Change screensaver settings"* opens `SettingsScene` (`RunScreenSaverSettings`),
  saves lighting/clock preferences across a reboot, and displays full on-TV
  credits (`About and credits`).
- Cold start from splash to first rendered reef frame measures **`< 2.5 s`**.
- Any remote key exits cleanly back to the Roku home screen.
- If CDN `libBaseUrl()` is active, verify `[lib]` fetches and promotes sheets
  into `cachefs:/aquarium/lib/` with zero errors.

Manual fallback: open `http://$ROKU_HOST/plugin_package` (Packager tab in the
Roku Dev Installer), enter App Name/Version `Melly's Aquarium/1.0.0` and the
genkey password, click **Package**, download the `.pkg`, then verify
**`<= 4,194,304` bytes** (Certification Requirement 3.7).

---

## 6. Roku Developer Dashboard — Static Analysis Dry-Run

1. Log in to <https://developer.roku.com/> → **Manage My Apps → Add a Channel**
   (or open the draft Aquarium listing).
2. Upload the signed `.pkg` under **Package Upload** (do NOT submit yet).
3. Run **Static Analysis** in the Developer Dashboard.
4. Confirm **0 errors** (especially verifying Requirement 3.7 package size,
   Requirement 4.5 standalone screensaver manifest, and zero legacy SDK1
   component warnings).

---

## 7. 24-Hour Release Candidate Hardware Soak

With the signed RC build running on target Roku hardware (`ROKU_HOST`):

```bash
# Start single-instance telnet soak recorder (writes to gitignored tmp/logs/).
# `--out` and `--log` are aliases; bare PATH also works. Unknown flags refuse
# (they must not fall into the connect loop — measured 2026-12-08 on a DOWN TV).
$PY tools/sim/roku03_soak_recorder.py --out tmp/logs/rc-v1.0.0-soak.log

# If the device is DOWN, arm the standing re-arm watcher instead of waiting:
# $PY tools/sim/soak_rearm_watcher.py --watchdog-log tmp/logs/soak-rearm-watch.log \
#     --log tmp/logs/rc-v1.0.0-soak.log

# After 24 hours, digest and verify soak health:
$PY tools/sim/roku03_soak_digest.py tmp/logs/rc-v1.0.0-soak.log
```

Pass criteria for `v1.0.0`:
- Zero BrightScript crashes or error lines across a full 24h day→dusk→night→dawn cycle.
- Steady-state bitmap heap `< 37–40 MiB` (`memLevel=normal`).
- Daytime frame pacing steady at `60 fps`.
- Clean `cachefs:/` library fetch and offline fallback behavior.
- Offline readiness pin: `$PY tools/sim/roku03_soak_hygiene_check.py` → `ROKU03-SOAK-HYGIENE PASS`.

---

## 8. Store Submission & GitHub `v1.0.0` Tag

1. In Roku Developer Dashboard, populate listing copy, privacy policy URL, and
   assets from [`docs/store-assets/LISTING.md`](store-assets/LISTING.md):
   - Posters: `docs/store-assets/poster_540x405.png`, `docs/store-assets/poster_1920x1080.png`
   - 5 live device screenshots (`1920×1080` or `1280×720`)
   - Privacy Policy URL (`docs/PRIVACY.md` publicly reachable over HTTPS)
2. Submit the Static-Analysis-clean `.pkg` for Roku certification review.
3. On GitHub (`main` clean and pushed):
   ```bash
   git tag -a v1.0.0 -m "Aquarium v1.0.0 — Roku Streaming Store & open-source release"
   git push origin main --tags
   ```
4. Attach `dist/aquarium.zip` (full 24-species sideload build), its SHA-256
   checksum, and release notes to the GitHub Release for `v1.0.0`.
