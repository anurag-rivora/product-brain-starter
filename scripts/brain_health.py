#!/usr/bin/env python3
"""Health checks for the product brain, and what's waiting on whom.

Standard library only. Run from the repo root:

    python scripts/brain_health.py                      the full report (weekly)
    python scripts/brain_health.py --today 2026-12-01   pretend today is another date
    python scripts/brain_health.py --strict             exit 1 if anything is flagged, for CI
    python scripts/brain_health.py --citations          only the citation check (after an approval)
    python scripts/brain_health.py --waiting            rebuild brain/waiting.md, grouped by person
    python scripts/brain_health.py --person "Nadia Brooks"   one person's section
    python scripts/brain_health.py --me                 your own section, by git user.name (the start hook)

It reads files in the repository and makes no network calls. Only --waiting
writes, and only brain/waiting.md. --me also reads your git user.name.
"""

import argparse
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAIN = ROOT / "brain"
WAITING = BRAIN / "waiting.md"
ENTRY_DIRS = ["decisions", "rules", "clarifications", "code-notes"]
SKIP_DIRS = {".git", "node_modules", "__pycache__"}
TEXT_SUFFIXES = {".md", ".yml", ".yaml", ".example", ".txt"}
FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.S)
ENTRY_ID = re.compile(r"\b[DRCK]-\d+\b")
NOBODY = "No owner found"


def parse_front_matter(text):
    """Read simple 'key: value' lines. Nested values stay as plain text."""
    match = FRONT_MATTER.match(text)
    if not match:
        return {}
    data = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line[0] in " \t#" or ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = clean(value)
    return data


def clean(value):
    """Strip a trailing ' # comment' and surrounding quotes."""
    value = value.strip()
    if value.startswith("#"):
        return ""
    if value[:1] in ('"', "'"):
        end = value.find(value[0], 1)
        if end > 0:
            return value[1:end]
    elif " #" in value:
        value = value.split(" #", 1)[0].strip()
    return value.strip("\"'")


def parse_date(value):
    try:
        return datetime.strptime((value or "").strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def rel(path):
    return path.relative_to(ROOT).as_posix()


def read(path):
    return path.read_text(encoding="utf-8", errors="ignore")


def load_entries():
    entries = []
    for folder in ENTRY_DIRS:
        for path in sorted((BRAIN / folder).rglob("*.md")):
            if path.name.lower() == "readme.md":
                continue
            meta = parse_front_matter(read(path))
            if meta.get("id"):
                meta["_path"] = path
                entries.append(meta)
    return entries


def open_question_rows():
    """Rows from brain/open-questions.md whose status is not answered or closed."""
    path = BRAIN / "open-questions.md"
    rows = []
    if not path.exists():
        return rows
    for line in read(path).splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or not re.match(r"^Q-\d+", cells[0]):
            continue
        if cells[5].lower() in ("answered", "closed"):
            continue
        rows.append({"id": cells[0], "question": cells[1], "owner": cells[2],
                     "raised_on": parse_date(cells[4]), "blocking": cells[3]})
    return rows


def inbox_proposals():
    """(name, proposed_on, front matter, path) for each file in brain/inbox/."""
    folder = BRAIN / "inbox"
    found = []
    if not folder.exists():
        return found
    for path in sorted(folder.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        meta = parse_front_matter(read(path))
        proposed = parse_date(meta.get("proposed_on"))
        if proposed is None:
            proposed = datetime.fromtimestamp(path.stat().st_mtime).date()
        found.append((path.stem, proposed, meta, path))
    return found


# --- The owners list in AGENTS.md -------------------------------------------

def parse_scope(text):
    """'{product: payments, area: refunds}' -> dict. 'all' -> {}. Unreadable -> None."""
    text = (text or "").strip().strip("`").strip().strip("{}").strip()
    if not text or re.match(r"^all\b", text.lower()):
        return {}
    scope = {}
    for part in text.split(","):
        if ":" in part:
            key, value = part.split(":", 1)
            scope[key.strip().lower()] = value.strip().strip("`\"'").lower()
    return scope or None


def owners_list():
    """(scope, approver) rows from the 'Who approves what' table in AGENTS.md."""
    path = ROOT / "AGENTS.md"
    rows = []
    if not path.exists():
        return rows
    in_section = False
    for line in read(path).splitlines():
        if line.startswith("#"):
            in_section = line.lstrip("#").strip().lower().startswith("who approves what")
            continue
        if not in_section or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or not cells[1] or set(cells[0]) <= set("-: "):
            continue
        if cells[0].lower() == "scope" or "FILL IN" in cells[0] or "FILL IN" in cells[1]:
            continue
        scope = parse_scope(cells[0])
        if scope is not None:
            rows.append((scope, cells[1]))
    return rows


def person_name(text):
    """'Nadia Brooks (PM for refunds)' or 'Nadia Brooks, with the Head of Finance' -> 'Nadia Brooks'."""
    return re.split(r"[(,]", text or "", 1)[0].strip().strip("\"'")


def approver_for(meta, owners):
    """The most specific owners-list row whose scope (or type, or department) matches this entry."""
    scope = dict(parse_scope(meta.get("scope", "")) or {})
    for key in ("type", "department"):
        if meta.get(key):
            scope.setdefault(key, meta[key].lower())
    best = None
    for row_scope, person in owners:
        if all(scope.get(k) == v for k, v in row_scope.items()):
            if best is None or len(row_scope) > best[0]:
                best = (len(row_scope), person)
    return person_name(best[1]) if best else None


def entry_person(meta, owners):
    """Who answers for an entry: the owners list first, then the entry's own fields."""
    for value in (approver_for(meta, owners), meta.get("approver"),
                  meta.get("confirmed_by"), meta.get("owner"), meta.get("owner_role")):
        name = person_name(value)
        if name and "FILL IN" not in name:
            return name
    return None


def feature_owner(folder):
    """The owner: line in features/<slug>/brief.md (or its Owner table row)."""
    brief = folder / "brief.md"
    if not brief.exists():
        return None
    text = read(brief)
    match = (re.search(r"^\s*owner:\s*(.+?)\s*$", text, re.M | re.I)
             or re.search(r"^\|\s*owner\s*\|\s*([^|]+?)\s*\|", text, re.M | re.I))
    if match:
        name = person_name(clean(match.group(1)))
        if name and "FILL IN" not in name:
            return name
    return None


def file_owner(path, owners):
    """Who updates a file: the feature owner, the entry's approver, or the catch-all row."""
    parts = path.relative_to(ROOT).parts
    if len(parts) > 2 and parts[0] == "features" and parts[1] != "_template":
        name = feature_owner(ROOT / "features" / parts[1])
        if name:
            return name
    if parts[0] == "brain":
        meta = parse_front_matter(read(path))
        if meta.get("id"):
            name = entry_person(meta, owners)
            if name:
                return name
    return approver_for({}, owners)


# --- The checks ----------------------------------------------------------------

def repo_text_files():
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        yield path


def replacing_entries(entry, entries):
    """Entries whose supersedes names this one."""
    return [e for e in entries if entry["id"] in ENTRY_ID.findall(e.get("supersedes", ""))]


def still_cited(entry, entries=()):
    """Files that mention a replaced or stopped entry.

    Left out: the entry's own file, the index, the waiting file, sources/ (never
    edited after the fact), the entries that replaced it, and the files that only
    explain how the brain works (README files and the skills in .claude/), which
    use IDs as examples.
    """
    pattern = re.compile(r"\b" + re.escape(entry["id"]) + r"\b")
    skip = {entry["_path"], BRAIN / "INDEX.md", WAITING}
    skip.update(e["_path"] for e in replacing_entries(entry, entries))
    hits = []
    for path in repo_text_files():
        if path in skip or path.relative_to(ROOT).parts[0] in ("sources", ".claude"):
            continue
        if path.name.lower() == "readme.md":
            continue
        for line in read(path).splitlines():
            if line.lstrip().startswith("supersedes:"):
                continue
            if pattern.search(line):
                hits.append(path)
                break
    return hits


def scoped_to_all(entry):
    scope = entry.get("scope", "").lower()
    return scope == "all" or re.search(r"[:\s,{]all\s*[,}]|^\{?\s*all\s*\}?$", scope) is not None


def find_questions(entries, today):
    """(id, age in days, blocking, question, owner) for each open question."""
    questions = []
    for row in open_question_rows():
        age = (today - row["raised_on"]).days if row["raised_on"] else None
        questions.append((row["id"], age, row["blocking"], row["question"], row["owner"]))
    for e in entries:
        if e.get("type") == "clarification" and (e.get("status") == "proposed" or not e.get("answer")):
            asked = parse_date(e.get("asked_on"))
            questions.append((e["id"], (today - asked).days if asked else None, e.get("blocking", ""),
                              e.get("question") or e.get("title", ""), e.get("owner_role", "")))
    return questions


def find_stale(approved, today):
    """(entry, reason) for approved entries past review_by, or confirmed over 90 days ago."""
    stale = []
    for e in approved:
        review_by = parse_date(e.get("review_by"))
        confirmed = parse_date(e.get("confirmed_on"))
        if review_by and review_by < today:
            stale.append((e, "past review_by " + review_by.isoformat()))
        elif not review_by and confirmed and (today - confirmed).days > 90:
            stale.append((e, "confirmed %d days ago" % (today - confirmed).days))
    return stale


def find_cited(entries):
    """(entry, [paths]) for replaced or stopped entries still cited somewhere."""
    cited = []
    for e in entries:
        if e.get("status") in ("replaced", "stopped"):
            hits = still_cited(e, entries)
            if hits:
                cited.append((e, hits))
    return cited


def replaced_note(entry, entries):
    newer = ENTRY_ID.findall(entry.get("replaced_by", "")) or [e["id"] for e in replacing_entries(entry, entries)]
    if newer:
        return "replaced by " + ", ".join(newer)
    return entry.get("status", "")


# --- The full report (unchanged) ------------------------------------------------

def full_report(entries, today):
    approved = [e for e in entries if e.get("status") == "approved"]
    questions = find_questions(entries, today)
    no_person = [e["id"] for e in approved if not e.get("confirmed_by") and not e.get("owner")]
    stale = find_stale(approved, today)
    cited = find_cited(entries)
    proposals = inbox_proposals()
    old_proposals = [(name, (today - d).days) for name, d, _, _ in proposals if (today - d).days > 14]
    all_scope = [e["id"] for e in entries if scoped_to_all(e)]

    flagged = 0
    print("Product brain health, %s" % today.isoformat())
    print("Entries: %d (%d approved), inbox proposals: %d" % (len(entries), len(approved), len(proposals)))
    print()

    def line(n, label, count, detail=""):
        nonlocal flagged
        flagged += 1 if count else 0
        print("%d. %-52s %d%s" % (n, label, count, ("   " + detail) if detail else ""))

    ages = ", ".join("%s (%s)" % (q[0], ("%dd" % q[1]) if q[1] is not None else "age unknown") for q in questions)
    line(1, "Open questions", len(questions), ages)
    line(2, "Approved entries with no confirmer or owner", len(no_person), ", ".join(no_person))
    line(3, "Approved entries past their review date", len(stale),
         ", ".join("%s (%s)" % (e["id"], why) for e, why in stale))
    line(4, "Replaced or stopped entries still cited", len(cited),
         ", ".join("%s in %s" % (e["id"], "; ".join(rel(h) for h in hits)) for e, hits in cited))
    line(5, "Inbox proposals older than 14 days", len(old_proposals),
         ", ".join("%s (%dd)" % p for p in old_proposals))
    line(6, "Entries scoped to \"all\"", len(all_scope), ", ".join(all_scope))
    print()
    print("Nothing flagged." if not flagged else "%d of 6 checks flagged. A person decides what to do about each." % flagged)
    return flagged


# --- The citation check, and what's waiting on whom ------------------------------

def citation_report(entries, owners, today):
    cited = find_cited(entries)
    print("Citation check, %s" % today.isoformat())
    if not cited:
        print("Nothing cites a replaced or stopped entry.")
        return 0
    for e, hits in cited:
        print("%s (%s) is still cited in:" % (e["id"], replaced_note(e, entries)))
        for path in hits:
            print("  %-56s owner: %s" % (rel(path), file_owner(path, owners) or NOBODY))
    print("Each file goes on its owner's list in brain/waiting.md. Nothing rewrites itself: the owner approves each change.")
    return len(cited)


def waiting_items(entries, owners, today):
    """{person: {kind: [lines]}}, plus the display name of each person."""
    groups, names = {}, {}

    def add(person, kind, text):
        person = person or NOBODY
        key = person.lower()
        names.setdefault(key, person)
        groups.setdefault(key, {}).setdefault(kind, []).append(text)

    for _, proposed, meta, path in inbox_proposals():
        person = approver_for(meta, owners) or person_name(meta.get("approver"))
        days = (today - proposed).days
        add(person, "proposals", "%s %s. Proposed %s, waiting %d days%s. `%s`" % (
            meta.get("id", path.stem), meta.get("title", "").rstrip("."), proposed.isoformat(), days,
            (". Would replace " + meta["supersedes"]) if meta.get("supersedes") else "", rel(path)))
    for e, hits in find_cited(entries):
        for path in hits:
            add(file_owner(path, owners), "files", "`%s` cites %s (%s)" % (rel(path), e["id"], replaced_note(e, entries)))
    for qid, age, blocking, question, owner in find_questions(entries, today):
        blocks = ", blocking" if (blocking or "").lower() == "yes" else ""
        question = question.strip()
        if question and question[-1] not in ".?!":
            question += "."
        add(person_name(owner), "questions", "%s %s Open %s%s." % (
            qid, question, ("%d days" % age) if age is not None else "since an unknown date", blocks))
    for e, why in find_stale([e for e in entries if e.get("status") == "approved"], today):
        add(entry_person(e, owners), "review", "%s %s (%s). Re-confirm it, replace it or stop it." % (
            e["id"], e.get("title", "").rstrip("."), why))
    return groups, names


KINDS = [("proposals", "Proposals to approve"),
         ("files", "Files to update (they cite a replaced or stopped entry)"),
         ("questions", "Open questions to answer"),
         ("review", "Entries past their review date")]


def section_lines(items):
    lines = []
    for kind, label in KINDS:
        if items.get(kind):
            lines.append("%s:" % label)
            lines.extend("- " + text for text in items[kind])
            lines.append("")
    return lines


def write_waiting(groups, names, today):
    order = sorted((k for k in groups if names[k] != NOBODY), key=str.lower)
    order += [k for k in groups if names[k] == NOBODY]
    lines = ["# What's waiting on whom", "",
             "Rebuilt by `python scripts/brain_health.py --waiting` on %s, after each approval and in the "
             "weekly health check. Don't edit it by hand. Your session start shows you your own section." % today.isoformat(),
             ""]
    if not order:
        lines += ["Nothing is waiting on anyone.", ""]
    for key in order:
        lines += ["## " + names[key], ""] + section_lines(groups[key])
    if any(names[k] == NOBODY for k in order):
        lines += ["Items under \"%s\" need a row in the owners list in AGENTS.md, or an `owner:` line in the "
                  "feature's brief." % NOBODY, ""]
    WAITING.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8", newline="\n")
    count = sum(len(v) for g in groups.values() for v in g.values())
    print("Wrote %s: %d items for %d people." % (rel(WAITING), count, len(order)))


def print_person(groups, names, person, today):
    key = person.strip().lower()
    if key not in groups:
        print("Nothing in the product brain is waiting on %s (%s)." % (person, today.isoformat()))
        return
    print("Waiting on %s in the product brain (%s):" % (names[key], today.isoformat()))
    print()
    print("\n".join(section_lines(groups[key])).rstrip())


def git_user_name():
    try:
        result = subprocess.run(["git", "config", "user.name"], cwd=ROOT,
                                capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description="Product brain health report")
    parser.add_argument("--today", help="Override today's date (YYYY-MM-DD)")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if anything is flagged")
    parser.add_argument("--citations", action="store_true",
                        help="Run only the citation check: files still citing a replaced or stopped entry, with owners")
    parser.add_argument("--waiting", action="store_true",
                        help="Rebuild brain/waiting.md, grouped by person (the only option that writes)")
    parser.add_argument("--person", help="Print one person's section of what's waiting")
    parser.add_argument("--me", action="store_true",
                        help="Print your own section, using git config user.name (for the session-start hook)")
    args = parser.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    today = parse_date(args.today) if args.today else date.today()
    if today is None:
        sys.exit("Bad --today value. Use YYYY-MM-DD.")

    entries = load_entries()
    if not (args.citations or args.waiting or args.person or args.me):
        flagged = full_report(entries, today)
        return 1 if (args.strict and flagged) else 0

    owners = owners_list()
    flagged = 0
    if args.citations:
        flagged += citation_report(entries, owners, today)
    if args.waiting or args.person or args.me:
        groups, names = waiting_items(entries, owners, today)
        if args.waiting:
            if args.citations:
                print()
            write_waiting(groups, names, today)
        if args.person:
            print_person(groups, names, args.person, today)
        if args.me:
            name = git_user_name()
            if not name:
                print("Set your name with `git config user.name` to see what's waiting on you in the product brain.")
            else:
                print_person(groups, names, name, today)
    return 1 if (args.strict and flagged) else 0


if __name__ == "__main__":
    sys.exit(main())
