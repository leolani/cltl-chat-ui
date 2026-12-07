"""The page layout: it fills the window, and the bar between the columns drags.

Only a browser can say how wide things end up, so these measure the rendered
boxes. The pixel PNG is the smallest valid image the annotator will take; what is
asserted about it is that it grows into the room it is given.
"""
import base64

from cltl.chatui.memory import MemoryImageStore
from tests.browser_support import BrowserTest, expect
from tests.support import IMAGE_TOPIC, png_bytes

WIDE = {"width": 1400, "height": 900}
MIN_COLUMN = 320
SPLITTER = "#splitter"


def with_image_panel(**kwargs):
    """What switches the side panel on: an image store gives it the annotator tab."""
    return dict(image_store=MemoryImageStore(), image_topic=IMAGE_TOPIC, **kwargs)


def box(page, selector):
    return page.locator(selector).bounding_box()


def drag_to(page, x):
    bar = box(page, SPLITTER)
    y = bar["y"] + bar["height"] / 2
    page.mouse.move(bar["x"] + bar["width"] / 2, y)
    page.mouse.down()
    page.mouse.move(x, y, steps=8)
    page.mouse.up()


class LayoutTest(BrowserTest):
    def open_wide(self, **kwargs):
        page, harness, scenario = self.open_chat(viewport=WIDE, **with_image_panel(**kwargs))
        expect(page.locator("#side-panel")).to_be_visible()

        return page

    def test_the_columns_fill_the_window(self):
        page = self.open_wide()

        workspace = box(page, "#workspace")
        self.assertEqual(WIDE["height"], round(workspace["height"]))
        for selector in ("#chat", "#side-panel"):
            # Well past the 520px both used to be fixed at.
            self.assertGreater(box(page, selector)["height"], 700, selector)
        # The panel runs the full height; the chat window gives up a strip under
        # it to the controls.
        self.assertGreater(box(page, "#side-panel")["height"], box(page, "#chat")["height"])
        self.assertAlmostEqual(box(page, "#side-panel")["height"], box(page, "#conversation")["height"], delta=1)
        # Side by side, sharing the row with no cap on either column.
        self.assertGreater(box(page, "#side-panel")["width"], 640)

    def test_dragging_the_bar_left_gives_the_side_panel_the_room(self):
        page = self.open_wide()
        before = box(page, "#side-panel")["width"]

        drag_to(page, 500)

        self.assertGreater(box(page, "#side-panel")["width"], before + 100)
        self.assertLess(box(page, "#conversation")["width"], 520)
        self.assertEqual([], page.errors)

    def test_neither_column_can_be_dragged_shut(self):
        page = self.open_wide()

        drag_to(page, 0)
        self.assertGreaterEqual(round(box(page, "#conversation")["width"]), MIN_COLUMN)

        drag_to(page, WIDE["width"])
        self.assertGreaterEqual(round(box(page, "#side-panel")["width"]), MIN_COLUMN)

    def test_the_drag_carries_on_across_an_iframe(self):
        page = self.open_wide(monitoring_url="/chat/scenario")
        page.locator("#tab-monitor").click()
        # Start on the bar, finish deep inside the frame the panel is showing.
        drag_to(page, 1100)

        self.assertGreater(box(page, "#conversation")["width"], 900)

    def test_the_split_survives_a_reload_and_resets_on_a_double_click(self):
        page = self.open_wide()
        drag_to(page, 500)
        dragged = box(page, "#conversation")["width"]

        page.reload()
        expect(page.locator("#side-panel")).to_be_visible()
        self.assertAlmostEqual(dragged, box(page, "#conversation")["width"], delta=2)

        page.locator(SPLITTER).dblclick()
        self.assertAlmostEqual(WIDE["width"] / 2, box(page, "#conversation")["width"], delta=40)

    def test_the_arrow_keys_move_the_bar(self):
        page = self.open_wide()
        before = box(page, "#conversation")["width"]

        page.locator(SPLITTER).focus()
        for _ in range(5):
            page.keyboard.press("ArrowLeft")

        self.assertAlmostEqual(before - 80, box(page, "#conversation")["width"], delta=4)

    def test_the_bar_is_gone_when_the_columns_are_stacked(self):
        page, _, _ = self.open_chat(viewport={"width": 800, "height": 900}, **with_image_panel())
        expect(page.locator("#side-panel")).to_be_visible()

        expect(page.locator(SPLITTER)).to_be_hidden()
        self.assertEqual(520, round(box(page, "#chat")["height"]))
        self.assertLess(box(page, "#chat")["y"], box(page, "#side-panel")["y"])

    def test_there_is_no_bar_without_a_side_panel(self):
        page, _, _ = self.open_chat(viewport=WIDE)

        expect(page.locator("#side-panel")).to_be_hidden()
        expect(page.locator(SPLITTER)).to_be_hidden()
        self.assertGreater(box(page, "#conversation")["width"], WIDE["width"] - 80)

    def test_the_image_grows_into_the_room_it_is_given(self):
        page = self.open_wide()
        page.evaluate("src => { document.getElementById('annotate-image').src = src; }",
                      "data:image/png;base64," + base64.b64encode(png_bytes(40, 30)).decode())
        image = page.locator("#annotate-image")
        expect(image).to_be_visible()
        # 40x30 pixels, shown far larger than that.
        self.assertGreater(box(page, "#annotate-image")["width"], 200)
        narrow = box(page, "#annotate-image")["width"]

        drag_to(page, 400)

        page.wait_for_function(
            "w => document.getElementById('annotate-image').getBoundingClientRect().width > w", arg=narrow)
        grown = box(page, "#annotate-image")
        self.assertAlmostEqual(4 / 3, grown["width"] / grown["height"], delta=0.02)

    def test_regions_stay_on_the_picture_when_it_is_resized(self):
        page = self.open_wide()
        page.evaluate("src => { document.getElementById('annotate-image').src = src; }",
                      "data:image/png;base64," + base64.b64encode(png_bytes(40, 30)).decode())
        expect(page.locator("#annotate-image")).to_be_visible()
        drag_to(page, 400)
        page.wait_for_timeout(300)

        image = box(page, "#annotate-image")
        overlay = box(page, ".a9s-annotationlayer svg, svg.a9s-annotationlayer")

        self.assertAlmostEqual(image["x"], overlay["x"], delta=1)
        self.assertAlmostEqual(image["width"], overlay["width"], delta=1)
        self.assertAlmostEqual(image["height"], overlay["height"], delta=1)
