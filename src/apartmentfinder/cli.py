from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

import typer
from sqlalchemy import delete, select

from apartmentfinder.agents.digest import build_digest
from apartmentfinder.agents.ingest import ingest_eml_file, ingest_from_imap_to_dir, ingest_maildir
from apartmentfinder.agents.photo_harvester import harvest_image_urls
from apartmentfinder.agents.transit import load_stations_csv
from apartmentfinder.config import settings
from apartmentfinder.db import init_db, session_scope
from apartmentfinder.models import Listing, ListingImage, Station
from apartmentfinder.pipeline import process_unscored

app = typer.Typer(help="Apartment listing automation pipeline")


def _run_cycle(pull_imap_first: bool) -> tuple[int, int, int, Path]:
    init_db()
    pulled = 0
    with session_scope() as session:
        if session.scalar(select(Station.id).limit(1)) is None:
            load_stations_csv(session, settings.stations_csv)
        if pull_imap_first:
            pulled = ingest_from_imap_to_dir(settings.input_dir)
        inserted = ingest_maildir(session, settings.input_dir)
        processed = process_unscored(session)
        out = build_digest(session)
    return pulled, inserted, processed, out


@app.command("init-db")
def init_db_cmd() -> None:
    init_db()
    typer.echo("Database initialized")


@app.command("load-stations")
def load_stations(reset: bool = typer.Option(False, help="Delete existing stations first")) -> None:
    init_db()
    with session_scope() as session:
        if reset:
            session.execute(delete(Station))
        added = load_stations_csv(session, settings.stations_csv)
    typer.echo(f"Loaded {added} stations")


@app.command("pull-imap")
def pull_imap(output_dir: Path = typer.Option(settings.input_dir, help="Directory for pulled .eml files")) -> None:
    init_db()
    pulled = ingest_from_imap_to_dir(output_dir)
    typer.echo(f"Pulled {pulled} email(s) from IMAP")


@app.command("ingest-file")
def ingest_file(path: Path) -> None:
    init_db()
    with session_scope() as session:
        listing = ingest_eml_file(session, path)
    typer.echo("Inserted listing" if listing else "Skipped (duplicate message-id)")


@app.command("ingest-dir")
def ingest_dir(path: Path = typer.Option(settings.input_dir, help="Directory containing .eml files")) -> None:
    init_db()
    with session_scope() as session:
        inserted = ingest_maildir(session, path)
    typer.echo(f"Inserted {inserted} listings")


@app.command("process")
def process() -> None:
    init_db()
    with session_scope() as session:
        count = process_unscored(session)
    typer.echo(f"Processed {count} listings")


@app.command("digest")
def digest(output_file: Path | None = None) -> None:
    init_db()
    with session_scope() as session:
        out = build_digest(session, output_file=output_file)
    typer.echo(f"Digest written: {out}")


@app.command("run-all")
def run_all(
    pull_imap_first: bool = typer.Option(
        True,
        "--pull-imap/--no-pull-imap",
        help="Pull unseen emails from IMAP before ingesting local .eml files",
    )
) -> None:
    pulled, inserted, processed, out = _run_cycle(pull_imap_first=pull_imap_first)
    typer.echo(f"Pulled {pulled}, ingested {inserted}, processed {processed}, digest at {out}")


@app.command("daemon")
def daemon(
    interval_minutes: int = typer.Option(settings.poll_interval_minutes, min=1, help="Polling interval in minutes"),
    once: bool = typer.Option(False, help="Run one cycle then exit"),
    pull_imap_first: bool = typer.Option(
        True,
        "--pull-imap/--no-pull-imap",
        help="Pull unseen emails from IMAP each cycle",
    ),
) -> None:
    while True:
        started = time.monotonic()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            pulled, inserted, processed, out = _run_cycle(pull_imap_first=pull_imap_first)
            typer.echo(
                f"[{now}] Pulled {pulled}, ingested {inserted}, processed {processed}, digest at {out}"
            )
        except Exception as exc:
            typer.echo(f"[{now}] Cycle failed: {exc}")

        if once:
            return

        elapsed = time.monotonic() - started
        sleep_seconds = max(0.0, interval_minutes * 60 - elapsed)
        time.sleep(sleep_seconds)


@app.command("harvest-photos")
def harvest_photos(listing_id: int, max_images: int = 10) -> None:
    init_db()
    with session_scope() as session:
        listing = session.get(Listing, listing_id)
        if not listing or not listing.source_url:
            raise typer.BadParameter("Listing not found or source_url missing")
        urls = harvest_image_urls(listing.source_url, max_images=max_images)
        existing = {img.image_url for img in listing.images}
        added = 0
        for url in urls:
            if url in existing:
                continue
            session.add(ListingImage(listing_id=listing.id, image_url=url))
            added += 1
    typer.echo(f"Added {added} image(s)")


if __name__ == "__main__":
    app()
