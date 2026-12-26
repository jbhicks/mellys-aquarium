# Roku Streaming Store — Listing Copy & Asset Kit (REL-05)

Ready-to-paste metadata and asset checklist for submitting **Aquarium** to the
Roku Developer Dashboard (*Manage My Apps → Add a Channel → Screensaver*).

---

## 1. Store Metadata

- **Channel Name:** `Melly's Oceanarium`
- **Screensaver Title (`screensaver_title`):** `Melly's Oceanarium`
- **Category:** `Screensavers`
- **Monetization:** `Free` (no ads, no in-app purchases, no account sign-in)
- **Languages:** `English`
- **Regions:** All Roku Streaming Store territories (no geo-restrictions)
- **Content Rating / Classification:** `All Ages` / General Audience (calm aquatic nature scene)
- **Privacy Policy URL:**
  `https://github.com/jbhicks/mellys-aquarium/blob/main/docs/PRIVACY.md`
  *(or equivalent GitHub Pages static URL once enabled)*
- **Support / Contact URL:**
  `https://github.com/jbhicks/mellys-aquarium/issues`

### Short Description (Roku Store summary, <= 120 chars)

> A living Hawaiian coral reef screensaver with sunlit caustics, natural reef fish behaviors, and a gentle day-night cycle.

### Full Description

> Turn your TV into a calm, sunlit Hawaiian coral reef.
>
> **Melly's Oceanarium** is a free, open-source screensaver built cleanly for Roku with
> smooth 60 fps animation, layered coral reef depth, shimmering underwater
> caustics, swaying sea plants, and realistic reef fish behaviors — including
> schooling, reef grazing, gentle turns, and a Hawaiian cleaner wrasse station.
>
> **Features**
> - **Living Day–Night Solar Cycle:** Follow real local sunrise and sunset times
>   (Hawaii, US West, Mountain, Central, or East), hold the reef in bright
>   sunlit noon or calm moonlit twilight, or enjoy a relaxing 20-minute full-day
>   cycle via *Settings → Theme → Screensavers → Melly's Oceanarium → Change screensaver
>   settings*.
> - **Optional Anti-Burn-In Clock:** Choose Off, 12-hour, or 24-hour for the
>   subtle wandering corner clock.
> - **100% Offline Ready:** Boots immediately with iconic Hawaiian reef species
>   and never requires an account, subscription, or internet connection.
> - **Privacy First:** Zero ads, zero tracking, zero analytics, and zero data
>   collection.

### Search Keywords

`mellys oceanarium, oceanarium, aquarium, fish tank, coral reef, hawaii, ocean, tropical fish, screensaver, relaxing, ambient, marine`

---

## 2. Privacy & Data Declarations (Roku Portal Questionnaire)

Matches [`docs/PRIVACY.md`](../PRIVACY.md):

- Collects personal information (PII): **No**
- Collects Roku Advertising Identifier (RIDA) or device IDs: **No**
- Uses third-party analytics or crash-reporting SDKs: **No**
- Displays advertisements or in-app purchases: **No**
- Network calls: **None** when offline or with library flag dormant; when the
  optional HTTPS art library is enabled, read-only `GET` requests solely for
  static `library.json` and checksum-verified PNG sprite sheets.

---

## 3. Portal & In-Package Artwork Checklist

All in-package assets are mechanically verified by `tools/store_branding.py --check`
and `tools/preflight.py --store` (official `developer.roku.com` sizes,
non-interlaced PNG, total package branding `< 250 KiB`):

| Asset | File | Spec | Status |
| --- | --- | --- | --- |
| In-package HD Focus Icon | `images/icon_hd.png` | `290×218` PNG | Ready (`23,005 B`) |
| In-package FHD Focus Icon | `images/icon_fhd.png` | `540×405` PNG | Ready (`63,539 B`) |
| In-package HD Splash | `images/splash_hd.png` | `1280×720` PNG | Ready (`52,974 B`) |
| In-package FHD Splash | `images/splash_fhd.png` | `1920×1080` PNG | Ready (`102,189 B`) |
| Portal Store Poster (HD) | `docs/store-assets/poster_540x405.png` | `540×405` PNG | Ready (`287,028 B`) |
| Portal Store Poster (FHD) | `docs/store-assets/poster_1920x1080.png` | `1920×1080` PNG | Ready (`2,017,892 B`) |
| Portal Screenshots (5 phases) | `docs/store-assets/screenshot_01_day.png` … `screenshot_05_night.png` | `1280×720` PNG | Ready (Day/Dawn/Sunset/Dusk/Night live captures) |

Branding rules verified:
- Zero Roku logos, remote glyphs, or misleading third-party badges.
- 100% genuine production Aquarium artwork (`tools/store_branding.py`).

---

## 4. Device Screenshot Shot-List (Once Roku Dev Hardware Is Online)

Capture 5 clean `1920×1080` (or `1280×720`) frames from the release-candidate
build on Roku hardware (no debug overlays; `releaseMode() = true`):

1. **Sunlit Noon Reef** — Yellow tang, queen angelfish, moorish idol, and
   humuhumu cruising across the bright Option A reef with live sand caustics.
2. **Schooling Reef Life** — Green chromis and butterflyfish weaving between
   mid-reef and foreground coral bands.
3. **Cleaner Wrasse Station** — Cleaner wrasse tending a paused client fish at
   the coral station.
4. **Golden Twilight** — Warm sunset/dusk water gradient with gentle light
   shafts and wandering corner clock.
5. **Settings & Credits Screen** — Native Roku SceneGraph
   `RunScreenSaverSettings()` menu (`components/SettingsScene.xml`) showing
   solar mode and clock options.
