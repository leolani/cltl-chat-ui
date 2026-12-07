"""A real browser for the pages the chat UI serves.

Not named `test_*.py`, like `support.py`. Playwright and its Chromium are
optional: without either, every test built on `BrowserTest` is skipped, because
they check a page and a machine that cannot render one has told us nothing.
"""
import threading
import unittest

from werkzeug.serving import make_server

from tests.support import ServiceHarness, start_scenario

try:
    from playwright.sync_api import Error, expect, sync_playwright
except ImportError:
    # Tests import `expect` from here so that a missing Playwright skips them
    # instead of failing the import.
    Error = expect = sync_playwright = None

TIMEOUT_MS = 10_000


@unittest.skipIf(sync_playwright is None, "playwright is not installed")
class BrowserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.playwright.chromium.launch()
        except Error as e:
            cls.playwright.stop()
            raise unittest.SkipTest(f"no browser to drive: {str(e).splitlines()[0]}")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def serve(self, **kwargs):
        """A started service behind a real HTTP server; returns the harness and its base URL."""
        harness = ServiceHarness(**kwargs)
        self.addCleanup(harness.stop)
        server = make_server("127.0.0.1", 0, harness.service.app, threaded=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)

        return harness, f"http://127.0.0.1:{server.server_port}"

    def new_page(self, **context_options):
        context = self.browser.new_context(**context_options)
        self.addCleanup(context.close)
        context.set_default_timeout(TIMEOUT_MS)
        page = context.new_page()
        page.errors = []
        page.on("pageerror", lambda error: page.errors.append(str(error)))

        return page

    def open_chat(self, viewport=None, **kwargs):
        """The chat page with a scenario running; returns the page, harness and scenario."""
        harness, base_url = self.serve(**kwargs)
        scenario = start_scenario(harness.event_bus)
        harness.await_scenario()
        page = self.new_page(**({"viewport": viewport} if viewport else {}))
        page.goto(f"{base_url}/static/chat.html")

        return page, harness, scenario
