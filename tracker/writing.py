"""Thesis writing space, experiment plan and claim map (stdlib + SQLite only).

- Thesis: chapters with a Markdown body, a target length, and a daily word goal (kv write:goal).
  Words written per day = growth of the total since the day's first save (kv write:base:<day>).
  Export: Markdown, or LaTeX ([@key] -> \\cite{key}, #/##/### -> chapter/section/subsection).
- Experiments: question, hypothesis, prediction, falsification rule, design, metrics, status, runs.
  First seeded from docs/13-experiment-protocol.md (Stage 0, P1-P5).
- Claims: what the thesis claims, each linked to papers that support or challenge it, and to experiments.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS chapters (
    id INTEGER PRIMARY KEY, ord INTEGER NOT NULL DEFAULT 0, title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '', target INTEGER NOT NULL DEFAULT 6000,
    status TEXT NOT NULL DEFAULT 'outline',          -- outline | drafting | revising | done
    updated TEXT
);
CREATE TABLE IF NOT EXISTS writing_days (day TEXT PRIMARY KEY, words INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS experiments (
    id INTEGER PRIMARY KEY, code TEXT NOT NULL DEFAULT '', title TEXT NOT NULL,
    question TEXT NOT NULL DEFAULT '', hypothesis TEXT NOT NULL DEFAULT '', prediction TEXT NOT NULL DEFAULT '',
    falsified TEXT NOT NULL DEFAULT '', design TEXT NOT NULL DEFAULT '', metrics TEXT NOT NULL DEFAULT '',
    needs TEXT NOT NULL DEFAULT '',                  -- equipment, data, approvals
    status TEXT NOT NULL DEFAULT 'planned',          -- planned | ready | running | analysing | done | dropped
    chapter_id INTEGER, due TEXT NOT NULL DEFAULT '', result TEXT NOT NULL DEFAULT '',
    ord INTEGER NOT NULL DEFAULT 0, updated TEXT
);
CREATE TABLE IF NOT EXISTS exp_runs (
    id INTEGER PRIMARY KEY, exp_id INTEGER NOT NULL, day TEXT NOT NULL,
    note TEXT NOT NULL, outcome TEXT NOT NULL DEFAULT ''    -- '' | ok | failed | partial
);
CREATE TABLE IF NOT EXISTS claims (
    id INTEGER PRIMARY KEY, text TEXT NOT NULL, chapter_id INTEGER, exp_id INTEGER,
    note TEXT NOT NULL DEFAULT '', ord INTEGER NOT NULL DEFAULT 0, updated TEXT
);
CREATE TABLE IF NOT EXISTS claim_links (
    claim_id INTEGER NOT NULL, paper_id INTEGER NOT NULL,
    stance TEXT NOT NULL DEFAULT 'supports',         -- supports | challenges | related
    note TEXT NOT NULL DEFAULT '', PRIMARY KEY (claim_id, paper_id)
);
"""
CH_STATUS = ("outline", "drafting", "revising", "done")
EXP_STATUS = ("planned", "ready", "running", "analysing", "done", "dropped")
STANCES = ("supports", "challenges", "related")


def _now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def words(text: str) -> int:
    text = re.sub(r"```.*?```", " ", text or "", flags=re.S)       # code blocks don't count
    text = re.sub(r"\$\$.*?\$\$|\$[^$\n]*\$", " x ", text, flags=re.S)   # an equation counts as one word
    return len(re.findall(r"[A-Za-z0-9][\w'’-]*", text))


def _kv(con, k, default=""):
    r = con.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
    return r[0] if r else default


def _set(con, k, v):
    con.execute("INSERT INTO kv(k, v) VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))


# ---------------- seeding (first open only)
def seed(con, repo: Path) -> None:
    if not con.execute("SELECT 1 FROM chapters LIMIT 1").fetchone() and not _kv(con, "write:seeded"):
        outline = [("Introduction", 5000), ("Background and related work", 9000),
                   ("Problem setting", 4000), ("Passive perception has an information floor", 8000),
                   ("Speckle physics prescribes the excitation", 8000), ("The safety–information trade-off", 8000),
                   ("A delay-aware conformal force shield", 9000), ("Experiments", 12000), ("Conclusion", 3000)]
        tex = repo / "paper" / "main.tex"
        note = "*Outline taken from the paper draft (paper/main.tex). Rename, split or reorder chapters freely.*\n\n" if tex.exists() else ""
        for i, (t, n) in enumerate(outline):
            con.execute("INSERT INTO chapters(ord, title, body, target, updated) VALUES (?,?,?,?,?)",
                        (i, t, note if i == 0 else "", n, _now()))
        _set(con, "write:seeded", "1")
    if not con.execute("SELECT 1 FROM experiments LIMIT 1").fetchone() and not _kv(con, "exp:seeded"):
        for i, e in enumerate(_from_protocol(repo / "docs" / "13-experiment-protocol.md")):
            con.execute("""INSERT INTO experiments(code, title, design, prediction, falsified, metrics, needs, ord, updated)
                           VALUES (?,?,?,?,?,?,?,?,?)""",
                        (e["code"], e["title"], e["design"], e["prediction"], e["falsified"], e["metrics"], e["needs"], i, _now()))
        _set(con, "exp:seeded", "1")
    if not con.execute("SELECT 1 FROM claims LIMIT 1").fetchone() and not _kv(con, "claim:seeded"):
        exps = {r[0]: r[1] for r in con.execute("SELECT code, id FROM experiments")}
        for i, (code, text) in enumerate(_seed_claims()):
            con.execute("INSERT INTO claims(text, exp_id, ord, updated) VALUES (?,?,?,?)", (text, exps.get(code), i, _now()))
        _set(con, "claim:seeded", "1")
    con.commit()


def _seed_claims():
    # the thesis's core claims, as stated in docs/09 and the paper draft (edit them in the app)
    return [("P1", "Swapping the image encoder does not reduce the holding-phase error; a second frame or a known dither does."),
            ("P2", "The variance-optimal elevational dither is below the speckle correlation width and grows as frame-to-frame correlation falls."),
            ("P3", "A two-sided dither recovers the sign of the elevational error at a predictable rate."),
            ("P4", "Identifying a vessel needs a number of compressions that scales with the information per compression, fewer than a fixed force ramp."),
            ("P5", "A delay-aware conformal force shield keeps the force-violation rate under a stated bound, even with policy latency.")]


def _from_protocol(md: Path) -> list[dict]:
    if not md.exists():
        return []
    text = md.read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"^## (Stage 0|P\d)[:]?\s*(.*?)\n(.*?)(?=^## |^---|\Z)", text, re.S | re.M):
        code, title, body = m.group(1), m.group(2).strip() or "Rig characterisation", m.group(3)

        def field(*names):
            for n in names:
                f = re.search(rf"^- \*\*{n}[^*]*:\*\*\s*(.*?)(?=^- \*\*|\Z)", body, re.S | re.M)
                if f:
                    return re.sub(r"\n\s+", "\n", f.group(1).strip())
            return ""
        title = re.sub(r"^\(weeks.*?\)\s*", "", title)
        design = "\n".join(f"{n}: {v}" for n in ("Design", "Data", "Sites", "Conditions", "Repeats", "Control", "Safety")
                            if (v := field(n))) or (code != "Stage 0" and " ") or ("Measure force noise, latency, packet loss, phantom stiffness, image–pose sync, "
                                                            "σₑ and c of the probe, and the vein collapse curve (see docs/13 table).")
        steps = "\n".join(f.group(0).strip() for f in re.finditer(r"^- \*\*Step .*?(?=^- \*\*|\Z)", body, re.S | re.M))
        out.append({"code": code, "title": title[:1].upper() + title[1:] if code != "Stage 0" else "Stage 0: rig characterisation",
                    "design": (design.strip() + ("\n" + steps if steps else "")).strip(),
                    "prediction": field("Prediction"), "falsified": field("Falsified if"),
                    "metrics": field("Metrics", "Metric", "Analysis"),
                    "needs": "Gate: if built-in force noise σ_F > 1 N at 500 Hz, use the external F/T sensor before P4–P5." if code == "Stage 0" else ""})
    return out


# ---------------- thesis
def chapters(con) -> dict:
    rows = [dict(r) for r in con.execute("SELECT id, ord, title, target, status, updated, body FROM chapters ORDER BY ord, id")]
    for r in rows:
        r["words"] = words(r.pop("body"))
    total = sum(r["words"] for r in rows)
    today = dt.date.today().isoformat()
    base = int(_kv(con, f"write:base:{today}", total))
    days = [dict(r) for r in con.execute("SELECT day, words FROM writing_days ORDER BY day DESC LIMIT 14")]
    return {"chapters": rows, "total": total, "target": sum(r["target"] for r in rows),
            "goal": int(_kv(con, "write:goal", "300")), "today": max(0, total - base), "days": days[::-1],
            "statuses": CH_STATUS}


def chapter(con, cid: int) -> dict:
    r = con.execute("SELECT * FROM chapters WHERE id=?", (cid,)).fetchone()
    if not r:
        raise ValueError("no such chapter")
    d = dict(r)
    d["words"] = words(d["body"])
    d["claims"] = [dict(x) for x in con.execute("SELECT id, text FROM claims WHERE chapter_id=? ORDER BY ord", (cid,))]
    d["experiments"] = [dict(x) for x in con.execute("SELECT id, code, title, status FROM experiments WHERE chapter_id=? ORDER BY ord", (cid,))]
    return d


def _total(con) -> int:
    return sum(words(r[0]) for r in con.execute("SELECT body FROM chapters"))


def save_chapter(con, b: dict) -> int:
    today = dt.date.today().isoformat()
    if not _kv(con, f"write:base:{today}"):
        _set(con, f"write:base:{today}", _total(con))         # the day's starting point
    title = str(b.get("title", "")).strip()[:200]
    if b.get("id"):
        cid = int(b["id"])
        sets, args = [], []
        for k in ("title", "body"):
            if k in b:
                sets.append(f"{k}=?")
                args.append(str(b[k]) if k == "body" else title)
        if "target" in b:
            sets.append("target=?")
            args.append(max(100, int(b["target"] or 0)))
        if b.get("status") in CH_STATUS:
            sets.append("status=?")
            args.append(b["status"])
        if sets:
            con.execute(f"UPDATE chapters SET {', '.join(sets)}, updated=? WHERE id=?", (*args, _now(), cid))
    else:
        if not title:
            raise ValueError("give the chapter a title")
        n = con.execute("SELECT COALESCE(MAX(ord), -1) + 1 FROM chapters").fetchone()[0]
        cid = con.execute("INSERT INTO chapters(ord, title, updated) VALUES (?,?,?)", (n, title, _now())).lastrowid
    written = max(0, _total(con) - int(_kv(con, f"write:base:{today}", 0)))
    con.execute("INSERT INTO writing_days(day, words) VALUES (?,?) ON CONFLICT(day) DO UPDATE SET words=excluded.words", (today, written))
    con.commit()
    return cid


def move_chapter(con, cid: int, d: int) -> None:
    ids = [r[0] for r in con.execute("SELECT id FROM chapters ORDER BY ord, id")]
    i = ids.index(cid)
    j = max(0, min(len(ids) - 1, i + d))
    ids[i], ids[j] = ids[j], ids[i]
    for n, x in enumerate(ids):
        con.execute("UPDATE chapters SET ord=? WHERE id=?", (n, x))
    con.commit()


def set_goal(con, n: int) -> None:
    _set(con, "write:goal", max(50, min(5000, int(n))))
    con.commit()


def _cite_keys(con) -> dict[int, str]:
    """A stable citation key per paper: firstauthorYEARfirstword, e.g. ames2019control."""
    keys, used = {}, set()
    for pid, authors, year, title in con.execute("SELECT id, authors, year, title FROM papers ORDER BY id"):
        a = re.sub(r"[^a-z]", "", ((authors or "anon").split(",")[0].split(" et al")[0].split()[-1:] or ["anon"])[0].lower()) or "anon"
        w = next((x for x in re.findall(r"[a-z]+", (title or "").lower()) if x not in {"a", "an", "the", "on", "of", "for", "and", "to", "in"}), "x")
        k = f"{a}{(year or '')[:4]}{w}"
        n, base = 1, k
        while k in used:                                  # same author, year and word: ames2019control, ames2019controlb…
            n += 1
            k = base + "abcdefghijklmnopqrstuvwxyz"[min(n, 26) - 1]
        used.add(k)
        keys[pid] = k
    return keys


def cite_key(con, pid: int) -> str:
    return _cite_keys(con).get(pid, f"p{pid}")


def export(con, fmt: str) -> tuple[str, str, bytes]:
    rows = [dict(r) for r in con.execute("SELECT title, body FROM chapters ORDER BY ord, id")]
    if fmt == "md":
        out = "\n\n".join(f"# {r['title']}\n\n{r['body'].strip()}" for r in rows) + "\n"
        return "thesis.md", "text/markdown; charset=utf-8", out.encode()
    keys = set(_cite_keys(con).values())
    parts = ["% Exported from Lumen. Citations use refs.bib keys made by Lumen (firstauthorYEARword).",
             "\\documentclass[11pt]{report}", "\\usepackage{amsmath,amssymb,graphicx,hyperref}", "\\begin{document}"]
    for r in rows:
        parts.append(f"\\chapter{{{_tex_text(r['title'])}}}")
        parts.append(_md_to_tex(r["body"]))
    parts += ["\\bibliographystyle{plain}", "\\bibliography{refs}", "\\end{document}"]
    return "thesis.tex", "application/x-tex; charset=utf-8", "\n\n".join(parts).encode()


def bibtex(con) -> bytes:
    keys = _cite_keys(con)
    out = []
    for pid, title, authors, year, venue, url in con.execute("SELECT id, title, authors, year, venue, url FROM papers"):
        au = " and ".join(a.strip() for a in (authors or "").replace(" et al.", "").replace(" et al", "").split(",") if a.strip())
        out.append(f"@misc{{{keys[pid]},\n  title = {{{{{title}}}}},\n  author = {{{au}}},\n  year = {{{(year or '')[:4]}}},\n"
                   f"  howpublished = {{{venue or ''}}},\n  url = {{{url or ''}}}\n}}")
    return ("\n\n".join(out) + "\n").encode()


def _tex_text(s: str) -> str:
    return re.sub(r"([%&#_{}])", r"\\\1", s).replace("–", "--").replace("—", "---")


def _md_to_tex(md: str) -> str:
    lines, out, in_list = (md or "").splitlines(), [], None
    for ln in lines:
        m = re.match(r"^(#{1,3})\s+(.*)", ln)
        if in_list and not re.match(r"^\s*([-*]|\d+\.)\s+", ln):
            out.append(f"\\end{{{in_list}}}")
            in_list = None
        if m:
            cmd = {1: "section", 2: "subsection", 3: "subsubsection"}[len(m.group(1))]
            out.append(f"\\{cmd}{{{_inline(m.group(2))}}}")
            continue
        li = re.match(r"^\s*([-*]|\d+\.)\s+(.*)", ln)
        if li:
            kind = "itemize" if li.group(1) in "-*" else "enumerate"
            if in_list != kind:
                if in_list:
                    out.append(f"\\end{{{in_list}}}")
                out.append(f"\\begin{{{kind}}}")
                in_list = kind
            out.append(f"  \\item {_inline(li.group(2))}")
            continue
        out.append(_inline(ln))
    if in_list:
        out.append(f"\\end{{{in_list}}}")
    return "\n".join(out)


def _inline(s: str) -> str:
    keep = []

    def hold(m):
        keep.append(m.group(0))
        return f"\x00{len(keep) - 1}\x00"
    s = re.sub(r"\$\$.*?\$\$|\$[^$]+\$", hold, s)                       # maths stays as written
    def cite(m):
        keep.append("\\cite{" + ",".join(k.strip().lstrip("@") for k in m.group(1).split(";")) + "}")
        return f"\x00{len(keep) - 1}\x00"
    s = re.sub(r"\[@([\w:-]+(?:\s*;\s*@[\w:-]+)*)\]", cite, s)
    s = _tex_text(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"\\emph{\1}", s)
    s = re.sub(r"`(.+?)`", r"\\texttt{\1}", s)
    return re.sub("\x00(\\d+)\x00", lambda m: keep[int(m.group(1))], s)


# ---------------- experiments
def experiments(con) -> dict:
    rows = [dict(r) for r in con.execute("SELECT * FROM experiments ORDER BY ord, id")]
    runs = {}
    for r in con.execute("SELECT * FROM exp_runs ORDER BY day DESC, id DESC"):
        runs.setdefault(r["exp_id"], []).append(dict(r))
    for r in rows:
        r["runs"] = runs.get(r["id"], [])
        r["claims"] = [dict(x) for x in con.execute("SELECT id, text FROM claims WHERE exp_id=?", (r["id"],))]
    ch = [dict(r) for r in con.execute("SELECT id, title FROM chapters ORDER BY ord")]
    return {"experiments": rows, "statuses": EXP_STATUS, "chapters": ch}


FIELDS = ("code", "title", "question", "hypothesis", "prediction", "falsified", "design", "metrics", "needs", "due", "result")


def save_experiment(con, b: dict) -> int:
    vals = {k: str(b.get(k, "")).strip() for k in FIELDS if k in b}
    if "title" in vals and not vals["title"]:
        raise ValueError("give the experiment a title")
    status = b.get("status") if b.get("status") in EXP_STATUS else None
    chapter_id = int(b["chapter_id"]) if str(b.get("chapter_id", "")).isdigit() else None
    if b.get("id"):
        eid = int(b["id"])
        sets = [f"{k}=?" for k in vals] + (["status=?"] if status else []) + (["chapter_id=?"] if "chapter_id" in b else [])
        args = [*vals.values()] + ([status] if status else []) + ([chapter_id] if "chapter_id" in b else [])
        con.execute(f"UPDATE experiments SET {', '.join(sets)}, updated=? WHERE id=?", (*args, _now(), eid))
    else:
        n = con.execute("SELECT COALESCE(MAX(ord), -1) + 1 FROM experiments").fetchone()[0]
        eid = con.execute("INSERT INTO experiments(title, ord, updated) VALUES (?,?,?)", (vals.get("title") or "New experiment", n, _now())).lastrowid
        return save_experiment(con, {**b, "id": eid})
    con.commit()
    return eid


def add_run(con, b: dict) -> None:
    note = str(b.get("note", "")).strip()
    if not note:
        raise ValueError("say what happened")
    eid = int(b["exp_id"])
    day = str(b.get("day") or dt.date.today().isoformat())[:10]
    outcome = b.get("outcome") if b.get("outcome") in ("ok", "failed", "partial") else ""
    con.execute("INSERT INTO exp_runs(exp_id, day, note, outcome) VALUES (?,?,?,?)", (eid, day, note, outcome))
    code = con.execute("SELECT code, title FROM experiments WHERE id=?", (eid,)).fetchone()
    con.execute("INSERT INTO notebook(day, project, kind, text, created) VALUES (?,?,?,?,?)",   # also in the lab notebook
                (day, (code["code"] or code["title"])[:60], "experiment", note + (f" ({outcome})" if outcome else ""), _now()))
    con.execute("UPDATE experiments SET status=CASE WHEN status IN ('planned','ready') THEN 'running' ELSE status END, updated=? WHERE id=?", (_now(), eid))
    con.commit()


# ---------------- claims
def claims(con) -> dict:
    rows = [dict(r) for r in con.execute("""SELECT c.*, e.code AS exp_code, e.status AS exp_status, ch.title AS chapter
                                            FROM claims c LEFT JOIN experiments e ON e.id=c.exp_id
                                            LEFT JOIN chapters ch ON ch.id=c.chapter_id ORDER BY c.ord, c.id""")]
    keys = _cite_keys(con)
    for r in rows:
        r["links"] = [dict(x) | {"key": keys.get(x["paper_id"], "")} for x in con.execute(
            """SELECT l.paper_id, l.stance, l.note, p.title, p.authors, p.year FROM claim_links l JOIN papers p ON p.id=l.paper_id
               WHERE l.claim_id=? ORDER BY l.stance, p.year""", (r["id"],))]
        sup = sum(1 for x in r["links"] if x["stance"] == "supports")
        r["evidence"] = "untested" if not r["links"] and r["exp_status"] != "done" else \
            "thin" if sup < 2 and r["exp_status"] != "done" else "ok"
    return {"claims": rows, "stances": STANCES,
            "chapters": [dict(r) for r in con.execute("SELECT id, title FROM chapters ORDER BY ord")],
            "experiments": [dict(r) for r in con.execute("SELECT id, code, title FROM experiments ORDER BY ord")]}


def save_claim(con, b: dict) -> int:
    text = str(b.get("text", "")).strip()
    if "text" in b and not text:
        raise ValueError("write the claim")
    ch = int(b["chapter_id"]) if str(b.get("chapter_id", "")).isdigit() else None
    ex = int(b["exp_id"]) if str(b.get("exp_id", "")).isdigit() else None
    if b.get("id"):
        cid = int(b["id"])
        con.execute("UPDATE claims SET text=COALESCE(NULLIF(?, ''), text), chapter_id=?, exp_id=?, note=?, updated=? WHERE id=?",
                    (text, ch, ex, str(b.get("note", "")), _now(), cid))
    else:
        n = con.execute("SELECT COALESCE(MAX(ord), -1) + 1 FROM claims").fetchone()[0]
        cid = con.execute("INSERT INTO claims(text, chapter_id, exp_id, ord, updated) VALUES (?,?,?,?,?)", (text, ch, ex, n, _now())).lastrowid
    con.commit()
    return cid


def link(con, b: dict) -> None:
    cid, pid = int(b["claim_id"]), int(b["paper_id"])
    if b.get("stance") == "none":
        con.execute("DELETE FROM claim_links WHERE claim_id=? AND paper_id=?", (cid, pid))
    else:
        st = b.get("stance") if b.get("stance") in STANCES else "supports"
        con.execute("""INSERT INTO claim_links(claim_id, paper_id, stance, note) VALUES (?,?,?,?)
                       ON CONFLICT(claim_id, paper_id) DO UPDATE SET stance=excluded.stance, note=excluded.note""",
                    (cid, pid, st, str(b.get("note", ""))[:500]))
    con.commit()


def suggest(con, claim_id: int, search) -> list[dict]:
    """Papers from the library that may bear on a claim (full-text search over the library), not yet linked."""
    text = con.execute("SELECT text FROM claims WHERE id=?", (claim_id,)).fetchone()[0]
    have = {r[0] for r in con.execute("SELECT paper_id FROM claim_links WHERE claim_id=?", (claim_id,))}
    out, seen = [], set()
    for h in search(text):
        pid = h.get("paper_id")
        if pid and pid not in have and pid not in seen:
            seen.add(pid)
            out.append(h)
    return out[:6]


def remove(con, kind: str, rid: int) -> None:
    table = {"chapter": "chapters", "experiment": "experiments", "claim": "claims", "run": "exp_runs"}[kind]
    con.execute(f"DELETE FROM {table} WHERE id=?", (rid,))
    if kind == "claim":
        con.execute("DELETE FROM claim_links WHERE claim_id=?", (rid,))
    if kind == "experiment":
        con.execute("DELETE FROM exp_runs WHERE exp_id=?", (rid,))
        con.execute("UPDATE claims SET exp_id=NULL WHERE exp_id=?", (rid,))
    if kind == "chapter":
        con.execute("UPDATE claims SET chapter_id=NULL WHERE chapter_id=?", (rid,))
        con.execute("UPDATE experiments SET chapter_id=NULL WHERE chapter_id=?", (rid,))
    con.commit()
