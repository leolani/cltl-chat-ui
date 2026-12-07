/*
 * The stop button.
 *
 * It types the deployment's stop phrase into the chat box and presses Enter, so
 * the phrase takes exactly the path a person's own message does: it is echoed
 * into the transcript and posted as an utterance. What stops the scenario is
 * cltl-context's keyword service recognising that utterance, not anything here.
 *
 * That has two consequences. The phrase has to be one of the deployment's
 * keywords, and the keyword service ignores it outside the `eliza` intention, so
 * a press while the conversation is still being set up does nothing. The page
 * only knows whether a scenario exists, so that is what the button follows.
 *
 * After a press the button turns red and reloads the page on the next press: the
 * UI is not usable for a new conversation until it is reloaded, but doing that
 * automatically would take the finished conversation away from the reader.
 *
 * If the deployment configures `download_url`, a link beside it then downloads
 * the stopped scenario's data from cltl-emissor-data. The chat UI forgets the
 * scenario id the moment it stops, so the page remembers the first one it saw.
 */
(function () {
    "use strict";

    var SCENARIO_INTERVAL = 3000;

    // Served from <mount>/static/stop.js: two segments, as in chat.js.
    var restPath = window.location.pathname.split("/").slice(0, -2).join("/");

    var LABEL_STOP = "Stop conversation";
    var LABEL_RELOAD = "Reload for a new conversation";
    var TOOLTIP_RELOAD = "Reload to switch to a new chat";

    var button = null;
    var downloadLink = null;
    var downloadUrl = null;
    var idLabel = null;
    var idText = null;
    // The scenario this page is for. /chat/scenario reports null once the
    // scenario has stopped, which is exactly when the link is needed.
    var scenarioId = null;
    var phrase = null;
    // Once the stop phrase has been sent the button becomes a reload button and
    // stays one. The page is never reloaded for the user: they may still want
    // to read the conversation, and the reload discards it from view.
    var stopped = false;

    document.addEventListener("DOMContentLoaded", function () {
        button = document.getElementById("stop-scenario");
        downloadLink = document.getElementById("download-scenario");
        idLabel = document.getElementById("scenario-id-label");
        idText = document.getElementById("scenario-id");
        if (!button) {
            return;
        }

        get("/config").then(function (config) {
            phrase = config.stop_phrase || null;
            downloadUrl = config.download_url || null;
            if (phrase) {
                button.hidden = false;
                button.addEventListener("click", onClick);
            }

            // The scenario id is shown whether or not there is a stop button.
            pollScenario();
        }, function (error) {
            console.log("Could not read the chat UI configuration:", error);
        });
    });

    function onClick() {
        if (stopped) {
            window.location.reload();
        } else {
            stop();
        }
    }

    function stop() {
        var input = document.querySelector("#chat .input-wrap textarea");
        if (!input || !phrase) {
            return;
        }

        // Bubbles listens for the legacy keyCode, which the KeyboardEvent
        // constructor does not populate.
        var enter = new KeyboardEvent("keypress", {key: "Enter", bubbles: true, cancelable: true});
        Object.defineProperty(enter, "keyCode", {value: 13});

        input.value = phrase;
        input.dispatchEvent(enter);

        stopped = true;
        button.textContent = LABEL_RELOAD;
        button.title = TOOLTIP_RELOAD;
        button.classList.add("cltl-stopped");
        button.disabled = false;
        showDownload();
    }

    function showScenarioId() {
        if (!idLabel || !idText) {
            return;
        }

        idText.textContent = scenarioId;
        idLabel.hidden = false;
    }

    function showDownload() {
        if (!downloadLink || !downloadUrl || !scenarioId) {
            return;
        }

        var base = downloadUrl.replace(/\/?$/, "/");
        downloadLink.href = base + "scenarios/" + encodeURIComponent(scenarioId) + "/download";
        downloadLink.hidden = false;
    }

    function pollScenario() {
        get("/chat/scenario").then(function (data) {
            // The first scenario this page sees is the one it is for: the
            // conversation is bound to it until the page is reloaded, whereas
            // /chat/scenario follows whatever the server runs next. Keeping the
            // latest id would send the download to a scenario started later.
            if (data.scenario_id && !scenarioId) {
                scenarioId = data.scenario_id;
                showScenarioId();
            }
            // A stopped page is waiting for a reload whatever the scenario does.
            if (phrase) {
                button.disabled = stopped ? false : !data.scenario_id;
            }
        }, function (error) {
            console.log("Could not read the current scenario:", error);
        }).then(reschedule, reschedule);
    }

    function reschedule() {
        setTimeout(pollScenario, SCENARIO_INTERVAL);
    }

    // Two-argument `then(onOk, onError)`, for the reason chat.js documents.
    function get(path) {
        return fetch(restPath + path, {headers: {"Accept": "application/json"}})
            .then(function (response) {
                return response.ok
                    ? response.json()
                    : response.text().then(function (body) {
                        return Promise.reject({status: response.status, body: body});
                    });
            });
    }
})();
