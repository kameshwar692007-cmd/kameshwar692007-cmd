#!/usr/bin/env python3
"""Fetch live LeetCode streak & submission calendar and render assets/leetcode-streak.svg."""

import datetime
import json
import os
import urllib.request

USERNAME = os.environ.get("LEETCODE_USERNAME", "kameshwar_m")
OUT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets",
    "leetcode-streak.svg",
)

QUERY = """query userProfileCalendar($username: String!, $year: Int) {
  matchedUser(username: $username) {
    userCalendar(year: $year) {
      activeYears
      streak
      totalActiveDays
      submissionCalendar
    }
  }
}"""


def fetch_calendar(username: str) -> dict:
    req = urllib.request.Request(
        "https://leetcode.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"username": username}}).encode(),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://leetcode.com/",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload["data"]["matchedUser"]["userCalendar"]


def fmt_range(start_d: datetime.date | None, end_d: datetime.date | None) -> str:
    if not start_d or not end_d:
        return "—"
    if start_d == end_d:
        return start_d.strftime("%b %d")
    if start_d.year == end_d.year:
        return f"{start_d.strftime('%b %d')} - {end_d.strftime('%b %d')}"
    return f"{start_d.strftime('%b %d, %Y')} - {end_d.strftime('%b %d, %Y')}"


def compute_stats(cal: dict) -> dict:
    sub = json.loads(cal.get("submissionCalendar") or "{}")
    days = sorted(
        {
            datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).date()
            for ts, cnt in sub.items()
            if cnt > 0
        }
    )
    day_set = set(days)
    today = datetime.datetime.now(datetime.timezone.utc).date()

    cur = 0
    check = today if today in day_set else (today - datetime.timedelta(days=1))
    cur_end = check if check in day_set else None
    cur_start = cur_end
    while check in day_set:
        cur += 1
        cur_start = check
        check -= datetime.timedelta(days=1)

    best = 0
    best_start = best_end = None
    run = 0
    prev = None
    r_start = None
    for d in days:
        if prev and (d - prev).days == 1:
            run += 1
        else:
            run = 1
            r_start = d
        if run > best:
            best = run
            best_start, best_end = r_start, d
        prev = d

    api_longest = int(cal.get("streak") or 0)
    longest = max(best, api_longest)
    longest_range = (
        fmt_range(best_start, best_end) if best >= api_longest else "All-time Peak"
    )
    active_days = int(cal.get("totalActiveDays") or len(days))
    total_subs = sum(int(v) for v in sub.values())
    active_range = fmt_range(days[0], days[-1]) if days else "Past 12 Months"

    return {
        "active_days": active_days,
        "total_subs": total_subs,
        "active_range": active_range,
        "current_streak": cur,
        "current_range": fmt_range(cur_start, cur_end) if cur > 0 else "Solve today",
        "longest_streak": longest,
        "longest_range": longest_range,
    }


def render_svg(stats: dict) -> str:
    return f'''<svg width="410" height="178" viewBox="0 0 410 178" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="LeetCode Daily Streak Stats">
  <style>
    :root {{
      --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    text {{ font-family: var(--font-sans); -webkit-font-smoothing: antialiased; }}
    .mono {{ font-family: var(--font-mono); }}
    .card {{ fill: #0D1117; stroke: #2B333F; stroke-width: 1; }}
    .hdr {{ font-size: 11px; font-weight: 700; fill: #F59E0B; letter-spacing: 0.9px; }}
    .num {{ font-size: 26px; font-weight: 800; fill: #F0F6FC; }}
    .cur-num {{ font-size: 26px; font-weight: 800; fill: #F0F6FC; }}
    .lbl {{ font-size: 11.5px; font-weight: 600; fill: #C9D1D9; }}
    .cur-lbl {{ font-size: 11.5px; font-weight: 700; fill: #F59E0B; }}
    .sub {{ font-size: 10px; fill: #8B949E; }}
    @keyframes ringPulse {{
      0%, 100% {{ stroke-opacity: 1; }}
      50% {{ stroke-opacity: 0.55; }}
    }}
    .streak-ring {{ animation: ringPulse 2.6s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .streak-ring {{ animation: none !important; }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="409" height="177" rx="12" class="card" />

  <!-- Top Header -->
  <text x="18" y="25" class="mono hdr">LEETCODE DAILY STREAK</text>
  <text x="392" y="25" text-anchor="end" class="mono sub">{stats["total_subs"]} submissions (1Y)</text>
  <line x1="18" y1="35" x2="392" y2="35" stroke="#1F2733" stroke-width="1" />

  <!-- Left Column: Active Days -->
  <text x="72" y="88" text-anchor="middle" class="num">{stats["active_days"]}</text>
  <text x="72" y="114" text-anchor="middle" class="lbl">Active Days</text>
  <text x="72" y="132" text-anchor="middle" class="sub">{stats["active_range"]}</text>

  <line x1="138" y1="54" x2="138" y2="154" stroke="#212832" stroke-width="1" />

  <!-- Center Column: Current Streak Ring -->
  <circle cx="205" cy="84" r="31" stroke="#2B333F" stroke-width="4.5" fill="none" />
  <circle cx="205" cy="84" r="31" stroke="#F59E0B" stroke-width="4.5" stroke-dasharray="155 45" stroke-linecap="round" transform="rotate(-110 205 84)" fill="none" class="streak-ring" />
  <!-- Flame badge -->
  <circle cx="205" cy="53" r="8" fill="#0D1117" />
  <path d="M205 46.5 C207 49 209 51 209 53.5 C209 55.8 207.2 57.5 205 57.5 C202.8 57.5 201 55.8 201 53.5 C201 51.8 202 50.2 203.2 49 C203.4 50.5 204.2 51.2 204.2 51.2 C204.2 51.2 204 48.5 205 46.5 Z" fill="#F59E0B" />
  <text x="205" y="93" text-anchor="middle" class="cur-num">{stats["current_streak"]}</text>
  <text x="205" y="136" text-anchor="middle" class="cur-lbl">Current Streak</text>
  <text x="205" y="153" text-anchor="middle" class="sub">{stats["current_range"]}</text>

  <line x1="272" y1="54" x2="272" y2="154" stroke="#212832" stroke-width="1" />

  <!-- Right Column: Longest Streak -->
  <text x="338" y="88" text-anchor="middle" class="num">{stats["longest_streak"]}</text>
  <text x="338" y="114" text-anchor="middle" class="lbl">Longest Streak</text>
  <text x="338" y="132" text-anchor="middle" class="sub">{stats["longest_range"]}</text>
</svg>'''


def main():
    cal = fetch_calendar(USERNAME)
    stats = compute_stats(cal)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(render_svg(stats))
    print("Updated", OUT_PATH, stats)


if __name__ == "__main__":
    main()
