"""The download link beside the stop button, in a real browser.

The service tests cover what `/config` reports; this covers the page that reads
it. The link is built by `stop.js` from the scenario id it polls, and the chat UI
forgets that id the moment the scenario stops, so only a browser can say which
scenario the link ends up pointing at.

Skipped, not failed, where Playwright or its Chromium is not installed: they
check the page, and a machine that cannot render one has told us nothing about it.
"""
import json
import unittest

from tests.browser_support import BrowserTest, expect
from tests.support import start_scenario, stop_scenario

DOWNLOAD_URL = "/emissor/"


def polled(scenario_id):
    """A response of the page's own scenario poll that names `scenario_id`."""
    def matches(response):
        return (response.url.endswith("/chat/scenario") and response.ok
                and json.loads(response.text()).get("scenario_id") == scenario_id)

    return matches


class DownloadButtonTest(BrowserTest):
    def open_page(self, **kwargs):
        kwargs.setdefault("stop_phrase", "Bye")
        page, harness, scenario = self.open_chat(**kwargs)
        # The button is enabled by the poll that has seen the scenario.
        if kwargs["stop_phrase"]:
            expect(page.locator("#stop-scenario")).to_be_enabled()

        return page, harness, scenario

    def test_the_link_is_not_there_until_the_scenario_is_stopped(self):
        page, _, _ = self.open_page(download_url=DOWNLOAD_URL)

        expect(page.locator("#download-scenario")).to_be_hidden()

    def test_the_link_points_at_the_scenario_that_was_stopped(self):
        page, harness, scenario = self.open_page(download_url=DOWNLOAD_URL)

        page.locator("#stop-scenario").click()
        stop_scenario(harness.event_bus, scenario)
        harness.await_no_scenario()

        expect(page.locator("#download-scenario")).to_have_attribute(
            "href", f"/emissor/scenarios/{scenario.id}/download")

    def test_a_scenario_started_later_does_not_take_over_the_link(self):
        """The page is for the scenario it first saw, until it is reloaded."""
        page, harness, first = self.open_page(download_url=DOWNLOAD_URL)
        stop_scenario(harness.event_bus, first)
        second = start_scenario(harness.event_bus)
        # Wait for the page's own poll to have seen the newer scenario, so that
        # the test fails on a link that follows it rather than on a late poll.
        with page.expect_response(polled(second.id)):
            pass

        page.locator("#stop-scenario").click()

        expect(page.locator("#download-scenario")).to_have_attribute(
            "href", f"/emissor/scenarios/{first.id}/download")

    def test_the_scenario_id_is_shown_and_stays_after_the_stop(self):
        page, harness, scenario = self.open_page(download_url=DOWNLOAD_URL)

        expect(page.locator("#scenario-id")).to_have_text(scenario.id)
        page.locator("#stop-scenario").click()
        stop_scenario(harness.event_bus, scenario)
        harness.await_no_scenario()

        expect(page.locator("#scenario-id")).to_have_text(scenario.id)

    def test_the_scenario_id_is_shown_without_a_stop_phrase(self):
        page, _, scenario = self.open_page(stop_phrase=None)

        expect(page.locator("#scenario-id")).to_have_text(scenario.id)
        expect(page.locator("#stop-scenario")).to_be_hidden()

    def test_there_is_no_link_without_a_download_url(self):
        page, harness, scenario = self.open_page()

        page.locator("#stop-scenario").click()
        stop_scenario(harness.event_bus, scenario)
        expect(page.locator("#stop-scenario")).to_have_class("cltl-stopped")

        expect(page.locator("#download-scenario")).to_be_hidden()


if __name__ == "__main__":
    unittest.main()
