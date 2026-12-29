"""Reddit story-inspiration scan.

Reddit is used for INSPIRATION ONLY. Top posts on story subreddits show which conflicts real
audiences care about. Each post is reduced to a one-sentence conflict abstract and remapped into an
ORIGINAL episode premise for one of our casts (new names, setting, details and twist). Post wording,
usernames and identifying details are never carried into the output; only the post URL is kept, as an
inspiration note.

Fetch order per subreddit:
  1. OAuth (https://oauth.reddit.com) if REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET are set
     (application-only client_credentials grant; optional).
  2. Public https://www.reddit.com/r/<sub>/top.json?t=<t>&limit=<n>
  3. Fallback https://old.reddit.com/r/<sub>/top.json?t=<t>&limit=<n>
  4. Last resort: the public Atom feed https://www.reddit.com/r/<sub>/top/.rss?t=<t> (no scores or
     comment counts; posts keep Reddit's own top order).
Requests use a descriptive User-Agent (REDDIT_USER_AGENT) and are spaced out politely.

Output: data/trends/reddit_<YYYY-MM-DD>.json
"""
from __future__ import annotations

import base64
import html
import json
import math
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .common import ROOT, load_env, load_yaml, log, now_et, read_json, write_json

DEFAULT_SUBREDDITS = [
    "AmItheAsshole", "AITAH", "MaliciousCompliance", "pettyrevenge", "ProRevenge",
    "EntitledPeople", "BestofRedditorUpdates", "tifu", "antiwork",
]
DEFAULT_UA = "linux:brfarms-story-scout:v2026 (inspiration scan; contact: Narrativespheres@gmail.com)"

# Posts matching any of these (word-boundary, case-insensitive) are skipped: abuse, minors,
# self-harm, sexual content, violence, drugs and other non-advertiser-friendly topics.
DEFAULT_SAFETY_KEYWORDS = [
    "abuse", "abused", "abusive", "assault", "assaulted", "rape", "raped", "molest", "molested", "grooming",
    "suicide", "suicidal", "kill myself", "self-harm", "self harm", "overdose",
    "minor", "minors", "underage", "child", "children", "kid", "kids", "teen", "teenager", "toddler",
    "baby", "daughter", "son", "stepson", "stepdaughter", "student",
    "sex", "sexual", "nude", "nudes", "porn", "onlyfans", "nsfw", "cheating", "cheated", "affair", "hookup",
    "murder", "murdered", "killed", "death", "died", "dead", "funeral", "shooting", "gun", "stabbed",
    "cancer", "hospital", "miscarriage", "pregnant", "drugs", "cocaine", "meth", "heroin", "weed",
    "racist", "racism", "slur", "homophobic", "transphobic", "nazi",
    "domestic violence", "stalker", "stalking", "kidnap", "trafficking", "pedophile", "incest",
]

# Conflict categories -> generic one-sentence abstract (never the post's own wording).
CATEGORIES: dict[str, dict[str, Any]] = {
    "credit_theft": {
        "keywords": ["credit", "stole my idea", "took my idea", "presentation", "project", "my work", "passed off"],
        "abstract": "Someone passes off another person's work as their own and gets praised for it.",
    },
    "taken_belonging": {
        "keywords": ["stole", "stolen", "took my", "lunch", "missing", "package", "borrowed", "without asking",
                     "ate my", "used my"],
        "abstract": "Something that belongs to one person keeps disappearing, and the taker denies it.",
    },
    "rule_backfire": {
        "keywords": ["rule", "policy", "malicious", "compliance", "exactly as", "to the letter", "manager", "boss", "hoa"],
        "abstract": "An authority imposes a petty rule, and following it to the letter makes the rule backfire.",
    },
    "petty_revenge": {
        "keywords": ["revenge", "petty", "payback", "got back at", "prank", "annoyed"],
        "abstract": "Someone pushed around one too many times gets quiet, petty payback.",
    },
    "entitled_demand": {
        "keywords": ["entitled", "demanded", "karen", "refund", "free", "complained"],
        "abstract": "Someone demands special treatment they are not owed and escalates when refused.",
    },
    "blame_shift": {
        "keywords": ["blame", "blamed", "accused", "framed", "fault", "lied", "gaslight"],
        "abstract": "Someone causes a mess and tries to pin the blame on an innocent bystander.",
    },
    "favor_exploitation": {
        "keywords": ["favor", "favour", "unpaid", "overtime", "shift", "lazy", "never helps", "chore", "freeload"],
        "abstract": "One person keeps dumping their share of the work or favours on everyone else.",
    },
    "shared_space": {
        "keywords": ["neighbor", "neighbour", "roommate", "parking", "noise", "loud", "shared", "laundry", "apartment"],
        "abstract": "People sharing a space clash over noise, space or shared stuff until someone snaps.",
    },
    "competition": {
        "keywords": ["contest", "competition", "bet", "rival", "won", "prize", "challenge"],
        "abstract": "A rivalry turns into a contest where winning matters more than playing fair.",
    },
    "secret_reveal": {
        "keywords": ["secret", "found out", "discovered", "revealed", "caught", "camera", "footage"],
        "abstract": "A hidden secret comes out and changes who everyone trusts.",
    },
}
GENERIC_CATEGORY = "everyday_dispute"
GENERIC_ABSTRACT = "An everyday disagreement between people who share a space escalates further than anyone expected."

CATEGORY_SERIES = {
    "credit_theft": "breakroom", "rule_backfire": "breakroom", "favor_exploitation": "breakroom",
    "competition": "breakroom",
    "taken_belonging": "laundromat", "shared_space": "laundromat", "secret_reveal": "laundromat",
    "entitled_demand": "bodega", "blame_shift": "bodega", "petty_revenge": "bodega",
    GENERIC_CATEGORY: "laundromat",
}

# Original premises per series and category. {v} lead, {a} troublemaker, {w} witness/helper, {x} wildcard.
PREMISES: dict[str, dict[str, str]] = {
    "breakroom": {
        "credit_theft": "{a} presents {v}'s colour-coded snack-rotation chart as their own idea at the team meeting, until {w} produces the original sticky note in {v}'s handwriting.",
        "taken_belonging": "{v}'s labelled pudding cups vanish from the humming fridge every day; {a} swears innocence, but {w} has quietly logged every fridge-door beep.",
        "rule_backfire": "{v} posts a new rule that nobody may use the microwave before noon; {a} obeys it so literally that the whole office lunch schedule collapses on {v}.",
        "favor_exploitation": "{a} keeps leaving dirty dishes for {v} to wash; {v} starts returning each dish to {a}'s desk with a polite sticky note, and the pile becomes a monument.",
        "competition": "{v} and {a} compete for the 'Breakroom Star' mug, and {a}'s sabotage keeps earning {v} sympathy points from {x}.",
        "blame_shift": "The coffee machine floods the counter and {a} points at {v}, until {w} rewinds the breakroom camera and finds coffee grounds on {a}.",
        "petty_revenge": "After {a} keeps hiding {v}'s favourite mug, {v} labels every mug in the cupboard with {a}'s name and watches the confusion spread.",
        "entitled_demand": "{a} declares the comfy breakroom chair their personal throne and demands {v} bring coffee, so {v} introduces a chair-reservation clipboard.",
        "shared_space": "{a} takes over the whole breakroom table with a sprawling puzzle, and {v} negotiates a peace treaty drawn on sticky notes.",
        "secret_reveal": "{w} reveals who has been leaving passive-aggressive sticky notes, and it turns out to be the last coworker anyone suspected.",
        GENERIC_CATEGORY: "{v} and {a} argue over who controls the breakroom thermostat, and {x} settles it with an unexpectedly dramatic ruling.",
    },
    "laundromat": {
        "taken_belonging": "{v}'s favourite striped sock disappears mid-cycle again; {a} denies everything, but {w} follows a trail of lint to the claw machine.",
        "shared_space": "{a} hogs every dryer during the rainy-night rush, and {v} organises the waiting customers into a polite but determined queue revolt.",
        "rule_backfire": "{a} posts a rule that every machine must be emptied within one minute; {v} follows it exactly and returns {a}'s own forgotten load with a late fee.",
        "petty_revenge": "After {a} keeps moving {v}'s laundry to the floor, {v} folds {a}'s clothes into tiny origami shapes and leaves a thank-you note.",
        "secret_reveal": "{w} discovers why the lost-and-found bin keeps swallowing single socks, and the culprit has been hiding in the dryer vent.",
        "entitled_demand": "{a} demands a free wash because the rain 'ruined' their outfit, and {x} calmly starts a tab of every favour owed.",
        "blame_shift": "A washer overflows with bubbles and {a} blames {v}, until {w} finds {a}'s extra detergent scoop hidden behind the machine.",
        "credit_theft": "{a} claims to have invented {v}'s famous folding technique, until {w} finds the old instruction card signed by {v}.",
        "favor_exploitation": "{a} keeps asking {v} to watch their laundry and never returns the favour, so {v} starts charging in quarters.",
        "competition": "{v} and {a} enter the laundromat's fastest-fold contest, and {a}'s cheating triggers a spin-cycle tiebreaker.",
        GENERIC_CATEGORY: "{v} and {a} disagree over who gets the last working dryer on a stormy night, and {w} proposes a strange compromise.",
    },
    "bodega": {
        "entitled_demand": "A late-night customer, with {a} stirring the drama, demands a free sandwich because the deli 'looked at them wrong', and {v} holds the line while {x} rings up the chaos.",
        "blame_shift": "The lottery-ticket display is knocked over and {a} blames {v}, until {w} checks the cat-shaped security camera.",
        "petty_revenge": "After {a} keeps rearranging {v}'s perfectly stacked chip shelf, {v} builds a chip tower with a tiny sign that turns {a} into the store's new attraction.",
        "taken_belonging": "Snacks keep vanishing from the back shelf; {a} acts shocked, but {w} has scanned every item that left the store.",
        "credit_theft": "{a} takes credit for {v}'s viral window display, until {w} finds the receipt for the decorations in {v}'s name.",
        "rule_backfire": "{v} makes a rule that nobody touches the 'display only' giant pickle jar; {a} obeys so precisely that customers start bidding on it.",
        "competition": "{v} and {a} compete for the 'Best Bodega' window vote, and {a}'s tricks backfire on the security camera.",
        "shared_space": "{a} blocks the bodega aisle with a giant umbrella display, and {v} reroutes customers through a surprise snack maze.",
        "favor_exploitation": "{a} keeps leaving restocking to {v} and takes the credit for a tidy store, so {v} labels every shelf with who stocked it.",
        "secret_reveal": "{w} reveals who has been leaving mysterious notes in the suggestion box, and the answer surprises the whole night crew.",
        GENERIC_CATEGORY: "{v} and {a} clash over the last umbrella on a rainy night, and {x} reveals its surprising price.",
    },
}

HOOKS: dict[str, dict[str, str]] = {
    "breakroom": {
        "credit_theft": "Who stole my idea?!", "taken_belonging": "My lunch vanished. Again.",
        "rule_backfire": "New rule. Big mistake.", "favor_exploitation": "Whose dishes are THESE?",
        "competition": "Only one can win.", "blame_shift": "Someone flooded the counter.",
        "petty_revenge": "Where is my mug?!", "entitled_demand": "That's MY chair.",
        "shared_space": "Who took the whole table?", "secret_reveal": "The notes have an author.",
    },
    "laundromat": {
        "taken_belonging": "My sock vanished mid-cycle.", "shared_space": "Every dryer is taken?!",
        "rule_backfire": "One minute. That's the rule.", "petty_revenge": "My laundry is on the FLOOR.",
        "secret_reveal": "The lost-and-found is hungry.", "entitled_demand": "Free wash? Not tonight.",
        "blame_shift": "Who caused this bubble flood?", "credit_theft": "That's MY folding trick.",
        "favor_exploitation": "Watch my laundry again?", "competition": "Fastest fold wins.",
    },
    "bodega": {
        "entitled_demand": "Free sandwich. NOW.", "blame_shift": "Who knocked this over?",
        "petty_revenge": "My chip shelf. Again?!", "taken_belonging": "The snacks are vanishing.",
        "credit_theft": "That's MY window display.", "rule_backfire": "Do NOT touch the jar.",
        "competition": "Best bodega wins.", "shared_space": "Who blocked the aisle?",
        "favor_exploitation": "Who really stocked this?", "secret_reveal": "The suggestion box knows.",
    },
}
GENERIC_HOOK = "Nobody expected THIS."


# ------------------------------------------------------------------ config
def load_trends_config(config_path: str | Path | None = None) -> dict[str, Any]:
    cfg_path = Path(config_path) if config_path else ROOT / "config" / "trends.yaml"
    if not cfg_path.exists():
        cfg_path = ROOT / "config" / "trends.example.yaml"
    return load_yaml(cfg_path) or {}


def reddit_config(config_path: str | Path | None = None) -> dict[str, Any]:
    cfg = load_trends_config(config_path).get("reddit") or {}
    out: dict[str, Any] = {
        "enabled": True,
        "time_filter": "day",
        "limit_per_sub": 15,
        "max_picks": 12,
        "max_per_sub": 3,
        "min_score": 50,
        "request_delay_s": 2.0,
        "subreddits": list(DEFAULT_SUBREDDITS),
        "safety_keywords": list(DEFAULT_SAFETY_KEYWORDS),
    }
    for k, v in cfg.items():
        if v is not None:
            out[k] = v
    if isinstance(out["subreddits"], str):
        out["subreddits"] = [s.strip() for s in out["subreddits"].split(",") if s.strip()]
    # always keep the built-in safety list, plus any extras from config
    extra = [w for w in (cfg.get("safety_keywords") or []) if w]
    out["safety_keywords"] = list(dict.fromkeys(DEFAULT_SAFETY_KEYWORDS + extra))
    return out


def user_agent() -> str:
    load_env()
    return os.getenv("REDDIT_USER_AGENT") or DEFAULT_UA


# ------------------------------------------------------------------ fetching
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _get(url: str, headers: dict[str, str], timeout: int = 20) -> tuple[int, str]:
    req = urllib.request.Request(url, headers=headers)
    try:
        with _opener.open(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            body = ""
        return e.code, body


_token: dict[str, Any] = {"value": None, "expires": 0.0}


def oauth_token() -> str | None:
    """Application-only OAuth token if REDDIT_CLIENT_ID/SECRET are set, else None."""
    load_env()
    cid, secret = os.getenv("REDDIT_CLIENT_ID"), os.getenv("REDDIT_CLIENT_SECRET")
    if not cid or not secret:
        return None
    if _token["value"] and time.time() < _token["expires"] - 60:
        return _token["value"]
    auth = base64.b64encode(f"{cid}:{secret}".encode()).decode()
    data = urllib.parse.urlencode({"grant_type": "client_credentials"}).encode()
    req = urllib.request.Request("https://www.reddit.com/api/v1/access_token", data=data, method="POST", headers={
        "Authorization": f"Basic {auth}", "User-Agent": user_agent(),
        "Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            j = json.loads(r.read().decode())
        _token["value"] = j.get("access_token")
        _token["expires"] = time.time() + float(j.get("expires_in", 3600))
        return _token["value"]
    except Exception as e:  # noqa: BLE001
        log.warning("Reddit OAuth token failed (%s); falling back to public endpoints", e)
        return None


def parse_listing(text: str, sub: str) -> list[dict[str, Any]]:
    j = json.loads(text)
    posts = []
    for child in (j.get("data") or {}).get("children", []):
        d = child.get("data") or {}
        permalink = d.get("permalink") or ""
        posts.append({
            "subreddit": d.get("subreddit") or sub,
            "url": f"https://www.reddit.com{permalink}" if permalink else (d.get("url") or ""),
            "title": d.get("title") or "",
            "selftext": d.get("selftext") or "",
            "score": int(d.get("score") or 0),
            "num_comments": int(d.get("num_comments") or 0),
            "over_18": bool(d.get("over_18")),
            "stickied": bool(d.get("stickied")),
            "removed": d.get("removed_by_category") is not None or d.get("selftext") in ("[removed]", "[deleted]"),
        })
    return posts


def parse_atom(text: str, sub: str) -> list[dict[str, Any]]:
    posts = []
    root = ET.fromstring(text)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for i, entry in enumerate(root.findall("a:entry", ns)):
        title = (entry.findtext("a:title", default="", namespaces=ns) or "").strip()
        link_el = entry.find("a:link", ns)
        link = link_el.get("href") if link_el is not None else ""
        content = entry.findtext("a:content", default="", namespaces=ns) or ""
        body = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(content)))
        cat = entry.find("a:category", ns)
        low = content.lower()
        posts.append({
            "subreddit": (cat.get("term") if cat is not None and cat.get("term") else sub),
            "url": link, "title": html.unescape(title), "selftext": re.sub(r"\s+", " ", body)[:4000],
            # The feed has no score/comments: keep Reddit's own top order via a synthetic score.
            "score": None, "num_comments": None, "feed_rank": i,
            "over_18": "nsfw" in low and "over 18" in low,
            "stickied": False, "removed": False,
        })
    return posts


def fetch_subreddit(sub: str, t: str, limit: int, delay: float) -> tuple[list[dict[str, Any]], str]:
    """Return (posts, status). Tries OAuth, www JSON, old JSON, then the Atom feed."""
    q = urllib.parse.urlencode({"t": t, "limit": limit, "raw_json": 1})
    ua = user_agent()
    attempts: list[tuple[str, str, dict[str, str], str]] = []
    tok = oauth_token()
    if tok:
        attempts.append(("oauth", f"https://oauth.reddit.com/r/{sub}/top?{q}",
                         {"Authorization": f"Bearer {tok}", "User-Agent": ua}, "json"))
    attempts.append(("www", f"https://www.reddit.com/r/{sub}/top.json?{q}",
                     {"User-Agent": ua, "Accept": "application/json"}, "json"))
    attempts.append(("old", f"https://old.reddit.com/r/{sub}/top.json?{q}",
                     {"User-Agent": ua, "Accept": "application/json"}, "json"))
    attempts.append(("rss", f"https://www.reddit.com/r/{sub}/top/.rss?{urllib.parse.urlencode({'t': t, 'limit': limit})}",
                     {"User-Agent": ua, "Accept": "application/atom+xml"}, "atom"))
    notes = []
    for name, url, headers, kind in attempts:
        try:
            code, body = _get(url, headers)
            if code == 429:
                time.sleep(max(delay, 5.0))
                code, body = _get(url, headers)
            if code == 200 and body.strip():
                posts = parse_listing(body, sub) if kind == "json" else parse_atom(body, sub)
                if posts:
                    return posts, f"ok via {name} ({len(posts)})"
                notes.append(f"{name}: empty")
            else:
                notes.append(f"{name}: HTTP {code}")
        except Exception as e:  # noqa: BLE001
            notes.append(f"{name}: {type(e).__name__}")
        time.sleep(delay)
    return [], "error: " + "; ".join(notes)


# ------------------------------------------------------------------ filtering / ranking
def _kw_pattern(words: list[str]) -> re.Pattern[str]:
    parts = [re.escape(str(w).lower()).replace(r"\ ", r"\s+") for w in words if w]
    return re.compile(r"(?<![a-z])(?:" + "|".join(parts) + r")(?![a-z])", re.I)


def safety_reason(post: dict[str, Any], pattern: re.Pattern[str]) -> str | None:
    if post.get("over_18"):
        return "nsfw"
    if post.get("stickied"):
        return "stickied"
    if post.get("removed"):
        return "removed"
    text = f"{post.get('title', '')} {post.get('selftext', '')}"
    m = pattern.search(text)
    if m:
        return f"safety keyword: {m.group(0).lower()}"
    return None


def rank_score(post: dict[str, Any]) -> float:
    if post.get("score") is None:
        return 1000.0 - float(post.get("feed_rank", 0))  # feed order fallback
    return math.log1p(max(0, post["score"])) + 1.5 * math.log1p(max(0, post.get("num_comments") or 0))


def classify(text: str) -> str:
    low = text.lower()
    best, best_n = GENERIC_CATEGORY, 0
    for cat, spec in CATEGORIES.items():
        n = sum(1 for k in spec["keywords"] if k in low)
        if n > best_n:
            best, best_n = cat, n
    return best


# ------------------------------------------------------------------ remapping
def _series_roles(series: dict[str, Any]) -> dict[str, str]:
    cast = [c["name"] for c in series["cast"]]
    cast = (cast + cast)[:4]
    return {"v": cast[0], "a": cast[1], "w": cast[3], "x": cast[2]}


def heuristic_premise(series: dict[str, Any], category: str) -> tuple[str, str]:
    sid = series["id"]
    table = PREMISES.get(sid) or PREMISES["breakroom"]
    tmpl = table.get(category) or table[GENERIC_CATEGORY]
    premise = tmpl.format(**_series_roles(series))
    hook = (HOOKS.get(sid) or {}).get(category) or GENERIC_HOOK
    return premise, hook


def abstract_for(category: str) -> str:
    return CATEGORIES.get(category, {}).get("abstract", GENERIC_ABSTRACT)


def premise_for_series(pick: dict[str, Any], series: dict[str, Any]) -> tuple[str, str]:
    """Premise/hook for a pick retargeted to `series` (used when rotation picks a different series)."""
    if pick.get("series") == series["id"]:
        return pick.get("premise", ""), pick.get("hook", "")
    return heuristic_premise(series, pick.get("conflict_category") or GENERIC_CATEGORY)


LLM_PROMPT = """You turn trending Reddit story posts into ORIGINAL episode ideas for a photorealistic sitcom with a recurring cast of fictional AI-generated human characters.

Our series:
{series_block}

Reddit is INSPIRATION ONLY. For each numbered post below:
1. Write "conflict_abstract": ONE generic sentence describing the underlying conflict. Do not reuse the post's phrasing, names, usernames, places, jobs, ages or any identifying detail.
2. Pick the best-fitting series id.
3. Write "premise": an original 1-2 sentence episode premise that moves the conflict into that series' setting with its cast. Change names, setting, objects, details and the twist. It must be advertiser-friendly comedy.
4. Write "hook": on-screen hook text, max 8 words.
5. Set "skip": true if the post involves abuse, minors, self-harm, sexual content, violence, tragedy or anything not advertiser-friendly.

Posts:
{posts}

Return strict JSON: {{"items": [{{"n": 1, "conflict_abstract": "...", "series": "...", "premise": "...", "hook": "...", "skip": false}}]}}"""


def _strip_identifiers(text: str) -> str:
    text = re.sub(r"/?u/[A-Za-z0-9_-]+", "[user]", text)
    text = re.sub(r"\b\d{1,3}\s*[mf]\b", "", text, flags=re.I)
    return text


def llm_remap(cands: list[dict[str, Any]], series_list: list[dict[str, Any]]) -> dict[int, dict[str, Any]] | None:
    from .scripts import call_llm, extract_json

    series_block = "\n".join(
        f"- {s['id']} ({s['title']}): {s['setting']} Cast: " + ", ".join(f"{c['name']} ({c['role']})" for c in s["cast"])
        + (". Guests: " + ", ".join(f"{g['name']} ({g.get('role', 'guest')})" for g in s["guests"]) if s.get("guests") else "")
        for s in series_list)
    posts = "\n".join(
        f"{i + 1}. [r/{p['subreddit']}] {_strip_identifiers(p['title'])} :: {_strip_identifiers(p.get('selftext', ''))[:700]}"
        for i, p in enumerate(cands))
    try:
        out = extract_json(call_llm(LLM_PROMPT.format(series_block=series_block, posts=posts)))
    except Exception as e:  # noqa: BLE001
        log.warning("LLM remap unavailable (%s); using offline heuristic", e)
        return None
    res: dict[int, dict[str, Any]] = {}
    for it in out.get("items", []) or []:
        try:
            res[int(it["n"]) - 1] = it
        except Exception:  # noqa: BLE001
            continue
    return res


def _leaks_source(text: str, post: dict[str, Any], n: int = 6) -> bool:
    """True if `text` shares an n-word run with the source post (wording copied)."""
    def words(s: str) -> list[str]:
        return re.findall(r"[a-z']+", s.lower())
    src = words(f"{post.get('title', '')} {post.get('selftext', '')}")
    grams = {tuple(src[i:i + n]) for i in range(max(0, len(src) - n + 1))}
    tw = words(text)
    return any(tuple(tw[i:i + n]) in grams for i in range(max(0, len(tw) - n + 1)))


# ------------------------------------------------------------------ main scan
def output_path(date: str | None = None) -> Path:
    d = date or f"{now_et():%Y-%m-%d}"
    return ROOT / "data" / "trends" / f"reddit_{d}.json"


def scan(offline: bool = False, fixture: str | Path | None = None, time_filter: str | None = None,
         limit: int | None = None, use_llm: bool = True, config_path: str | Path | None = None,
         write: bool = True) -> dict[str, Any]:
    from .scripts import load_series

    cfg = reddit_config(config_path)
    t = time_filter or str(cfg["time_filter"])
    lim = int(limit or cfg["limit_per_sub"])
    delay = float(cfg["request_delay_s"])
    series_list = load_series()
    by_id = {s["id"]: s for s in series_list}
    status: dict[str, str] = {}
    raw: list[dict[str, Any]] = []

    if fixture:
        fx = read_json(fixture, default={}) or {}
        listings = fx.get("listings", fx) if isinstance(fx, dict) else {}
        for sub, listing in listings.items():
            posts = parse_listing(json.dumps(listing), sub)
            raw.extend(posts)
            status[sub] = f"fixture ({len(posts)})"
    elif offline:
        status["reddit"] = "skipped (--offline)"
    elif not cfg.get("enabled", True):
        status["reddit"] = "disabled in config"
    else:
        for i, sub in enumerate(cfg["subreddits"]):
            if i:
                time.sleep(delay)
            posts, st = fetch_subreddit(str(sub), t, lim, delay)
            raw.extend(posts)
            status[str(sub)] = st
            log.info("reddit r/%s: %s", sub, st)

    pattern = _kw_pattern(list(cfg["safety_keywords"]))
    skipped: dict[str, int] = {}
    kept = []
    seen: set[str] = set()
    min_score = int(cfg.get("min_score") or 0)
    for p in raw:
        if p["url"] in seen:
            continue
        seen.add(p["url"])
        reason = safety_reason(p, pattern)
        if not reason and p.get("score") is not None and p["score"] < min_score:
            reason = "below min_score"
        if reason:
            key = reason.split(":")[0]
            skipped[key] = skipped.get(key, 0) + 1
            continue
        kept.append(p)
    kept.sort(key=rank_score, reverse=True)

    per_sub: dict[str, int] = {}
    cands = []
    max_per_sub = int(cfg.get("max_per_sub") or 3)
    max_picks = int(cfg.get("max_picks") or 12)
    for p in kept:
        sub = p["subreddit"].lower()
        if per_sub.get(sub, 0) >= max_per_sub:
            continue
        per_sub[sub] = per_sub.get(sub, 0) + 1
        cands.append(p)
        if len(cands) >= max_picks * 2:
            break

    llm = llm_remap(cands, series_list) if (use_llm and not offline and cands) else None
    mode = "llm" if llm else "heuristic"
    picks: list[dict[str, Any]] = []
    for i, p in enumerate(cands):
        text = f"{p['title']} {p.get('selftext', '')}"
        cat = classify(text)
        item = (llm or {}).get(i) or {}
        if item.get("skip") is True:
            skipped["llm skip"] = skipped.get("llm skip", 0) + 1
            continue
        sid = item.get("series") if item.get("series") in by_id else CATEGORY_SERIES.get(cat, "breakroom")
        if sid not in by_id:
            sid = series_list[0]["id"]
        premise, hook = heuristic_premise(by_id[sid], cat)
        abstract = abstract_for(cat)
        src = "heuristic"
        if item:
            lp, lh, la = (str(item.get(k) or "").strip() for k in ("premise", "hook", "conflict_abstract"))
            if lp and not _leaks_source(lp, p) and not _leaks_source(lh or "", p):
                premise, src = lp, "llm"
                hook = lh or hook
                if la and not _leaks_source(la, p):
                    abstract = la
        picks.append({
            "rank": 0,
            "url": p["url"],
            "subreddit": p["subreddit"],
            "score": p.get("score"),
            "num_comments": p.get("num_comments"),
            "conflict_category": cat,
            "conflict_abstract": abstract,
            "series": sid,
            "premise": premise,
            "hook": hook,
            "remap_mode": src,
        })
        if len(picks) >= max_picks:
            break
    for n, pk in enumerate(picks, 1):
        pk["rank"] = n

    report = {
        "generated_at": now_et().isoformat(timespec="seconds"),
        "date": f"{now_et():%Y-%m-%d}",
        "time_filter": t,
        "remap_mode": mode,
        "sources": status,
        "fetched": len(raw),
        "skipped": skipped,
        "note": "Inspiration only. Premises are original remaps for our cast; source URLs are kept as notes, never as scripts.",
        "picks": picks,
    }
    if write:
        path = output_path()
        if not picks and path.exists() and (read_json(path, {}) or {}).get("picks"):
            log.warning("reddit scan found no picks; keeping existing %s", path)
        else:
            write_json(path, report)
        log.info("reddit inspiration: %d picks (%s) -> %s", len(picks), mode, path)
        report["file"] = str(path.relative_to(ROOT))
    return report


def load_picks(path: str | Path) -> list[dict[str, Any]]:
    j = read_json(path, default=None)
    if j is None:
        raise FileNotFoundError(f"reddit inspiration file not found: {path}")
    if isinstance(j, dict):
        return list(j.get("picks") or [])
    return list(j)


def todays_file() -> Path | None:
    p = output_path()
    return p if p.exists() else None
