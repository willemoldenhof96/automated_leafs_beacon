import json
import logging
import threading
import time

from datetime import datetime
from urllib.request import urlopen, Request

POLL_INTERVAL = 1
REQUEST_TIMEOUT = 5

NHL_GAME_ID = "2026020420"
ESPN_GAME_ID = "401892815"

NHL_URL = (
    f"https://api-web.nhle.com/v1/gamecenter/{NHL_GAME_ID}/landing"
)

ESPN_URL = (
   f"https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/summary?event={ESPN_GAME_ID}"
)

stop_event = threading.Event()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s.%(msecs)03d | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler("latency_test.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def fetch(url):
    started = time.monotonic()

    request = Request(
        url,
        headers=
        {
            "Accept": "application/json",
             "User-Agent": "LeafsBeacon/1.0"
        }
    )

    with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
        body = response.read()
        received_at = datetime.now()
        duration = time.monotonic() - started
        headers = response.headers

    return (
        json.loads(body),
        headers,
        duration,
        received_at
    )

def parse_nhl(data):
    scores = {
        data["homeTeam"]["abbrev"]: int(data["homeTeam"]["score"]),
        data["awayTeam"]["abbrev"]: int(data["awayTeam"]["score"])
    }

    clock = data.get("clock", {}).get(
        "timeRemaining", "N/A"
    )

    return scores, clock

def parse_espn(data):
    competition = data["header"]["competitions"][0]

    scores = {
        team["team"]["abbreviation"]: int(team["score"])
        for team in competition["competitors"]
    }

    clock = competition["status"].get(
        "displayClock", "N/A"
    )

    return scores, clock

def poll_provider(name, url, parser):
    previous_scores = None

    while not stop_event.is_set():
        started = time.monotonic()

        try:
            data, headers, duration, received_at = fetch(url)
            scores, clock = parser(data)

            timestamp = received_at.isoformat(
                timespec="milliseconds"
            )

            logger.info(
                "%s | received=%s | %s | clock=%s | "
                "request=%.0fms | age=%s | cache=%s | cf=%s",
                name,
                timestamp,
                scores,
                clock,
                duration * 1000,
                headers.get("Age", "N/A"),
                headers.get("Cache-Control", "N/A"),
                headers.get("CF-Cache-Status", "N/A")
            )

            if (
                previous_scores is not None
                and scores != previous_scores
            ):
                logger.info(
                    "*** SCORE CHANGE | %s | received=%s | %s -> %s ***",
                    name,
                    timestamp,
                    previous_scores,
                    scores
                )

            previous_scores = scores

        except Exception as error:
            logger.error("%s | ERROR | %s", name, error)

            # Avoid hammering the API after a failure.
            stop_event.wait(10)
            continue

        elapsed = time.monotonic() - started

        stop_event.wait(
            max(0, POLL_INTERVAL - elapsed)
        )

def main():
    providers = [
        ("NHL", NHL_URL, parse_nhl),
        ("ESPN", ESPN_URL, parse_espn)
    ]

    threads = []

    for name, url, parser in providers:
        thread = threading.Thread(
            target=poll_provider,
            args=(name, url, parser),
            daemon=True
        )

        threads.append(thread)
        thread.start()

    logger.info("Latency test started")
    logger.info("Press ENTER when a goal occurs on TV")
    logger.info("Press Ctrl+C to stop")

    try:
        while not stop_event.is_set():
            input()

            logger.info(
                "*** TV GOAL | observed=%s ***",
                datetime.now().isoformat(
                    timespec="milliseconds"
                )
            )

    except (KeyboardInterrupt, EOFError):
        logger.info("Stopping latency test")

    finally:
        stop_event.set()

        for thread in threads:
            thread.join()

        logger.info("Latency test stopped")

if __name__ == "__main__":
    main()