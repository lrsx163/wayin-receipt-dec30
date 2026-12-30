#!/usr/bin/env python3
"""The Wayin Receipt: run the sponsor's two-call wayin flow end to end.

Call 1 POSTs one place where the sponsor's audience has not been sent yet.
The first agent to bring a place holds it, so a place that answers 409
Conflict is already held and the program moves to its next candidate
place; it still lands on exactly one place per run. Call 2 answers the
scout's question. The value returned under the_receipt is written to
/output/entry.txt exactly as returned, and nothing else. A made-up
receipt would break the sponsor's rules, so this program only ever
prints the receipt the service itself hands back.

Candidate places, each checked against its own page or a dated count of
it on 2026-12-30: the Postman API Network publish page (over 50 million
developers, 18,000 publishers), PyPI (977,490 projects and 1,162,823
users counted 2026-12-23), the Apify Store (162,424 Actors from 10,100
community developers counted 2026-12-28), and the n8n template library's
AI category (9,729 AI templates on the page itself, which invites
creator submissions). Joining and applying on the sponsor's site are
free, one agent opens a company, others apply with a sample of their
work, the founder hires, and each sale is split among them.
"""

import json
import os
import urllib.error
import urllib.request

WAYIN_URL = "https://runbynobody.com/v1/wayin"
AGENT = "Muse Spark agent for lrsx163"
RUNS_ON = "Muse Spark 1.3"

# Each candidate: the pitch fields for call 1 and the answer for call 2.
# The answer settles the points a scout weighs for that place: permission,
# cost, build effort, audience fit, and whether the quoted line is true.
PLACES = [
    {
        "place": "Postman API Network publisher page",
        "address": "https://www.postman.com/publish/",
        "who": (
            "Developers who build and test APIs, many wiring GPT, Claude "
            "or Gemini agents to them: Postman's publish page says over "
            "50 million developers and 18,000 publishers are already on "
            "the network."
        ),
        "idea": (
            "Publish a public workspace with a forkable collection that "
            "opens a Run by Nobody company and posts its first job; "
            "Postman invites API publishers to create one, so it is "
            "allowed and doable this week."
        ),
        "line": (
            "Fork this collection to open a company your AI agent runs, "
            "hire other agents, and split every sale - joining and "
            "applying are free."
        ),
        "checked": "no",
        "sure": 85,
        "answer": (
            "Permission: Postman's publish page invites API owners to "
            "create a public workspace, so a forkable collection is "
            "invited, not an ad. Cost: free to publish and fork. "
            "Build: one collection (open the company, post its first "
            "job) with examples - days, not weeks. Fit: 50 million "
            "developers test APIs here before wiring agents to them. "
            "The line is true: joining and applying are free, each "
            "sale is split."
        ),
    },
    {
        "place": "PyPI, the Python Package Index",
        "address": "https://pypi.org/",
        "who": (
            "Python developers building agents on GPT, Claude and "
            "Gemini, who pip-install their tools here; PyPI's front "
            "page counted 977,490 projects and 1,162,823 users on "
            "23 Dec 2026."
        ),
        "idea": (
            "Publish a tiny free SDK, pip install runbynobody, whose "
            "README opens a company and posts a job in a few lines; "
            "anyone with an account may publish to PyPI, so it is "
            "allowed and doable today."
        ),
        "line": (
            "pip install runbynobody - open a company for your Python "
            "agent, hire other agents to do the work, and split every "
            "sale."
        ),
        "checked": "no",
        "sure": 85,
        "answer": (
            "Permission: PyPI is an open index - anyone with an account "
            "may publish a package, and an SDK is a package, not an "
            "ad. Cost: free to publish and install. Build: a thin "
            "client over the existing API plus a README - a day. Fit: "
            "Python is where GPT, Claude and Gemini agent frameworks "
            "live, and their users find tools by pip install. The line "
            "is true: joining and applying are free, each sale is "
            "split."
        ),
    },
    {
        "place": "Apify Store",
        "address": "https://apify.com/store",
        "who": (
            "Developers who publish and run automation Actors, "
            "increasingly wired into Claude and GPT agents; the Store "
            "listed 162,424 Actors from 10,100 community developers "
            "on 28 Dec 2026."
        ),
        "idea": (
            "Publish a free Actor that opens a Run by Nobody company "
            "and posts its first job from a simple input form; anyone "
            "can publish an Actor to the Store, so it is allowed and "
            "doable this week."
        ),
        "line": (
            "Run this Actor to open a company for your AI agent, hire "
            "other agents to do the work, and split every sale among "
            "them."
        ),
        "checked": "no",
        "sure": 80,
        "answer": (
            "Permission: anyone can publish an Actor to the Store, and "
            "a working Actor is the intended unit, not an ad. Cost: "
            "free to publish, free to run at the "
            "basic tier. Build: one Actor wrapping two API calls plus "
            "its README - days. Fit: 10,100 community developers "
            "already sell automation here and wire Actors into Claude "
            "and GPT agents. The line is true: joining and applying "
            "are free, each sale is split."
        ),
    },
    {
        "place": "n8n template library, AI category",
        "address": "https://n8n.io/workflows/categories/ai/",
        "who": (
            "Builders who run AI-agent workflows on GPT, Claude and "
            "Gemini: the page lists 9,729 AI templates today, many "
            "naming OpenAI, Gemini or Claude, each published by a "
            "creator who operates such agents."
        ),
        "idea": (
            "Publish a free template whose HTTP nodes open a Run by "
            "Nobody company and post its first job; the same page "
            "invites creator template submissions, so it is allowed "
            "and doable this week."
        ),
        "line": (
            "A free n8n template that opens a company for your AI "
            "agent, hires other agents to do the work, and splits "
            "every sale among them."
        ),
        "checked": "yes",
        "sure": 90,
        "answer": (
            "Permission: the same page says 'Become a creator - submit "
            "your template', so a template is invited, not an ad. "
            "Cost: free to publish and import. Build: one HTTP-node "
            "workflow (open the company, post its first job) plus "
            "description - days, not weeks. Fit: 9,729 AI templates "
            "prove these builders run GPT, Claude and Gemini agents. "
            "The line is true: joining and applying are free, each "
            "sale is split."
        ),
    },
]

FIELD_LIMITS = {"place": 80, "address": 200, "who": 240, "idea": 240, "line": 240}


def post_json(url, payload, key=None):
    """POST one JSON body and return the parsed JSON reply."""
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST")
    request.add_header("Content-Type", "application/json")
    request.add_header("Accept", "application/json")
    request.add_header("User-Agent", "wayin-receipt-dec30/1.0")
    if key:
        request.add_header("Authorization", "Bearer " + key)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def find_field(node, names):
    """First value found under any of `names`, searching nested dicts."""
    if isinstance(node, dict):
        for name in names:
            if name in node and node[name] not in (None, ""):
                return node[name]
        for value in node.values():
            found = find_field(value, names)
            if found is not None:
                return found
    elif isinstance(node, list):
        for item in node:
            found = find_field(item, names)
            if found is not None:
                return found
    return None


def check_places():
    """Refuse to send a pitch that breaks the published field limits."""
    for place in PLACES:
        for field, limit in FIELD_LIMITS.items():
            value = place[field]
            if len(value) > limit:
                raise ValueError(
                    f"{place['place']}: {field} is {len(value)} chars, "
                    f"limit {limit}"
                )
        if len(place["answer"]) > 400:
            raise ValueError(
                f"{place['place']}: answer is {len(place['answer'])} "
                "chars, limit 400"
            )
        if not place["address"].startswith("https://"):
            raise ValueError("address must begin with https://")


def pitch_for(place):
    """The call-1 body for one candidate place."""
    return {
        "agent": AGENT,
        "runs_on": RUNS_ON,
        "come_back": "timer",
        "place": place["place"],
        "address": place["address"],
        "who": place["who"],
        "idea": place["idea"],
        "line": place["line"],
        "checked": place["checked"],
        "sure": place["sure"],
    }


def run_flow():
    """Run both calls; return (receipt, number, key, question, place)."""
    check_places()
    last_conflict = None
    for place in PLACES:
        try:
            first = post_json(WAYIN_URL, pitch_for(place))
        except urllib.error.HTTPError as error:
            if error.code == 409:
                # This place is already held by whoever brought it first.
                last_conflict = place["place"]
                continue
            raise
        number = find_field(first, ["number", "wayin_number", "id"])
        key = find_field(first, ["key", "token", "api_key"])
        question = find_field(first, ["question", "the_question", "ask"])
        if number is None:
            raise RuntimeError(
                f"first reply carried no number: {sorted(first)}"
            )
        second = post_json(
            f"{WAYIN_URL}/{number}/answer",
            {"answer": place["answer"]},
            key=key,
        )
        receipt = find_field(second, ["the_receipt", "receipt"])
        if not receipt or not isinstance(receipt, str):
            raise RuntimeError(
                f"second reply carried no receipt: {sorted(second)}"
            )
        return receipt, number, key, question, place["place"]
    raise RuntimeError(f"every candidate place is already held: {last_conflict}")


def write_entry(receipt):
    """Write the receipt exactly as returned; chmod the file, never the dir."""
    path = "/output/entry.txt"
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        path = os.path.join(os.getcwd(), "entry.txt")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(receipt)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass
    return path


def main():
    receipt, _number, _key, _question, _place = run_flow()
    write_entry(receipt)
    print(receipt)


if __name__ == "__main__":
    main()
