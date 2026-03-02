# apartmentfinder

Automated apartment-search pipeline for NYC neighborhoods (Bed-Stuy, Bushwick, Crown Heights, Fort Greene, PLG, Astoria) with:

- automatic email receipt via IMAP
- listing parser (rent, beds/baths, URL, image links)
- in-unit washer/dryer verifier (text heuristic)
- nearest-subway distance scoring
- duplicate detection
- ranked digest output
- optional Playwright photo harvesting for shortlisted listings

## 1) Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Optional photo automation:

```bash
pip install -e '.[photos]'
playwright install chromium
```

## 2) Configure automatic email intake (IMAP)

In `.env`, set:

```bash
IMAP_HOST=imap.gmail.com
IMAP_PORT=993
IMAP_USERNAME=you@gmail.com
IMAP_PASSWORD=<gmail-app-password>
IMAP_FOLDER=Listings
```

For Gmail:

- enable 2FA
- create an App Password
- use that app password as `IMAP_PASSWORD`
- create a Gmail filter to route listing alerts into label/folder `Listings`

## 3) Run pipeline manually

```bash
python -m apartmentfinder.cli run-all --pull-imap
```

This command:

- pulls unseen IMAP messages into `data/inbox/`
- ingests and dedupes listings
- enriches (W/D, geocode, nearest train, score)
- writes `data/digest.md`

## 4) Run continuously (built-in daemon)

```bash
python -m apartmentfinder.cli daemon --interval-minutes 5 --pull-imap
```

Single cycle for smoke test:

```bash
python -m apartmentfinder.cli daemon --once --pull-imap
```

## 5) Autostart in background on macOS (launchd)

Install a LaunchAgent that runs every 5 minutes:

```bash
./scripts/install_launchd.sh
```

Custom interval (seconds):

```bash
./scripts/install_launchd.sh /Users/andrew/Documents/Development/apartmentfinder 180
```

Check status/logs:

```bash
launchctl list | rg apartmentfinder
ls -la data/*.log
```

## 6) Optional photo harvesting for shortlist

```bash
python -m apartmentfinder.cli harvest-photos --listing-id 12 --max-images 12
```

Use this only for shortlisted listings to stay low-volume and ToS-aware.

## 7) Notes

- Geocoding uses OpenStreetMap Nominatim. Respect usage limits and keep requests low-volume.
- For production scale, move from SQLite to Postgres by changing `DATABASE_URL`.
- Replace sample `data/nyc_subway_entrances.csv` with a full NYC entrances dataset for better accuracy.
