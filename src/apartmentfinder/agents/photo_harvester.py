from __future__ import annotations


def harvest_image_urls(url: str, max_images: int = 10) -> list[str]:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        raise RuntimeError(
            "Playwright not installed. Install with `pip install .[photos]` and run `playwright install`."
        ) from exc

    images: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="networkidle", timeout=30000)
        srcs = page.eval_on_selector_all("img", "els => els.map(e => e.src).filter(Boolean)")
        browser.close()

    for src in srcs:
        if src not in images:
            images.append(src)
        if len(images) >= max_images:
            break
    return images
