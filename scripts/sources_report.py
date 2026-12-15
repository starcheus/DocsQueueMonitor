"""Signups per acquisition source (users.source), read-only.

Usage:
    .venv/bin/python scripts/sources_report.py            # all time
    .venv/bin/python scripts/sources_report.py --days 7   # last 7 days
    .venv/bin/python scripts/sources_report.py --link fb_praha   # print tracked link

Sources: src:<tag> = tracked link ?start=src_<tag>, ref:<id> = invite from a user,
telegram = plain /start, empty = users from before tracking existed.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "data" / "bot.db"
BOT = "Docs_Queue_Monitor_bot"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=None)
    parser.add_argument("--link", metavar="TAG", help="print tracked link for TAG and exit")
    args = parser.parse_args()

    if args.link:
        import sys

        sys.path.insert(0, str(DB.parent.parent / "src"))
        from app.bot.share import source_bot_link

        print(source_bot_link(BOT, args.link))
        return

    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    where = ""
    params: tuple = ()
    if args.days:
        where = "where u.created_at >= datetime('now', ?)"
        params = (f"-{args.days} days",)
    rows = con.execute(
        f"""
        select coalesce(u.source, '(unknown)') as src,
               count(distinct u.id) as users,
               count(distinct case when s.is_active and u.is_active and not u.is_blocked
                                   then u.id end) as subscribed,
               max(u.created_at) as last_signup
        from users u
        left join subscriptions s on s.user_id = u.id
        {where}
        group by src
        order by users desc, src
        """,
        params,
    ).fetchall()

    period = f"last {args.days} days" if args.days else "all time"
    print(f"Signups by source ({period})")
    print(f"{'source':<32}{'users':>6}{'subscribed':>12}  last signup")
    total = subscribed = 0
    for src, users, subs, last in rows:
        total += users
        subscribed += subs
        print(f"{src:<32}{users:>6}{subs:>12}  {(last or '')[:16]}")
    print(f"{'TOTAL':<32}{total:>6}{subscribed:>12}")


if __name__ == "__main__":
    main()
