"""Server-side report API. Call from a synchronous worker."""
from shutil import which
from playwright.sync_api import sync_playwright

from .adapter import prepare
from .build import build


def render_editor(payload, *, client, profile=None):
    """Return HTML text for one authorized scan."""
    return build(prepare(payload, client=client, profile=profile))


def render_pdf(payload, *, client, profile=None):
    """Return complete A4 PDF bytes. No shared filenames or network fetches."""
    html = render_editor(payload, client=client, profile=profile)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        try:
            page = browser.new_page()
            page.route("**/*", lambda route: route.abort())
            page.emulate_media(media="print")
            page.set_content(html)
            page.evaluate("window.ready")
            errors = page.evaluate("errors")
            if errors:
                raise ValueError(" ".join(errors))
            return page.pdf(prefer_css_page_size=True, print_background=True, outline=True, tagged=True)
        finally:
            browser.close()
