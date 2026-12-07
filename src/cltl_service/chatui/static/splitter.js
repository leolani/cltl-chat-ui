/*
 * The draggable bar between the chat and the side panel.
 *
 * It sets one number, the chat column's share of the workspace, as the CSS
 * variable `--chat-share` that panels.css reads; everything else is layout. The
 * share is a percentage rather than pixels so that resizing the window keeps the
 * split where the person put it, and it is clamped on every move so neither
 * column can be dragged below MIN_COLUMN.
 *
 * Pointer capture keeps the drag going when the pointer crosses an iframe (the
 * Monitoring and Display tabs), and the `cltl-dragging` class stops iframes from
 * taking the events in browsers where it would not.
 */
(function () {
    "use strict";

    var MIN_COLUMN = 320;
    var DEFAULT_SHARE = 50;
    var KEY_STEP = 16;
    var STORAGE_KEY = "cltl.chatui.chatShare";

    var workspace = null;
    var splitter = null;

    document.addEventListener("DOMContentLoaded", function () {
        workspace = document.getElementById("workspace");
        splitter = document.getElementById("splitter");
        if (!workspace || !splitter) {
            return;
        }

        setShare(stored() || DEFAULT_SHARE);

        splitter.addEventListener("pointerdown", onPointerDown);
        splitter.addEventListener("pointermove", onPointerMove);
        splitter.addEventListener("pointerup", onPointerUp);
        splitter.addEventListener("pointercancel", onPointerUp);
        splitter.addEventListener("dblclick", function () {
            setShare(DEFAULT_SHARE);
            store(DEFAULT_SHARE);
        });
        splitter.addEventListener("keydown", onKeyDown);
        // The clamp depends on the width, so a narrower window re-applies it.
        window.addEventListener("resize", function () {
            setShare(current());
        });
    });

    function onPointerDown(event) {
        if (event.button !== 0) {
            return;
        }
        splitter.setPointerCapture(event.pointerId);
        workspace.classList.add("cltl-dragging");
        event.preventDefault();
    }

    function onPointerMove(event) {
        if (!splitter.hasPointerCapture(event.pointerId)) {
            return;
        }
        var box = content();
        // The bar's centre follows the pointer: half its width comes off the
        // chat column's edge.
        setShare((event.clientX - box.left - splitter.offsetWidth / 2) / box.width * 100);
    }

    function onPointerUp(event) {
        if (splitter.hasPointerCapture(event.pointerId)) {
            splitter.releasePointerCapture(event.pointerId);
        }
        workspace.classList.remove("cltl-dragging");
        store(current());
    }

    function onKeyDown(event) {
        var step = {ArrowLeft: -KEY_STEP, ArrowRight: KEY_STEP}[event.key];
        if (step === undefined) {
            return;
        }
        setShare(current() + step / content().width * 100);
        store(current());
        event.preventDefault();
    }

    // The area the two columns and the bar share: the workspace less its padding.
    function content() {
        var style = window.getComputedStyle(workspace);
        var left = workspace.getBoundingClientRect().left + parseFloat(style.paddingLeft);
        var width = workspace.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);

        return {left: left, width: width};
    }

    function current() {
        return parseFloat(workspace.style.getPropertyValue("--chat-share")) || DEFAULT_SHARE;
    }

    function setShare(share) {
        var box = content();
        // A window too narrow for two minimum columns falls back to an even split.
        var min = Math.min(MIN_COLUMN / box.width * 100, 50);
        var max = Math.max(100 - (MIN_COLUMN + splitter.offsetWidth) / box.width * 100, 50);
        var clamped = Math.min(Math.max(share, min), max);

        workspace.style.setProperty("--chat-share", clamped + "%");
        splitter.setAttribute("aria-valuenow", String(Math.round(clamped)));
    }

    // localStorage can be absent or throw (private windows, blocked site data);
    // the split then simply starts at the default each time.
    function stored() {
        try {
            var value = parseFloat(window.localStorage.getItem(STORAGE_KEY));
            return isFinite(value) ? value : null;
        } catch (e) {
            return null;
        }
    }

    function store(share) {
        try {
            window.localStorage.setItem(STORAGE_KEY, String(share));
        } catch (e) {
            // Nothing to do: see stored().
        }
    }
})();
