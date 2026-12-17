"""
The commemoration of the feria. A feast kept on a privileged feria -- of
Advent, of Lent, an Ember day, a Rogation day, a vigil of the Season -- makes
a commemoration of it at Lauds (and, as a version's rubrics have it, at
Vespers): the feria's antiphon at the Benedictus (the Magnificat), the
season's versicle, and the feria's prayer, often its Sunday's.

Which feasts do, on which ferias, and in what words, the engine says
(engine_dump.pl --part feriae: its occurrence for every date of 1900-2099
that falls in those seasons, and its own getcommemoratio for the text). The
book prints it in two places:

  * in the Proper of the Season, under each feria a feast can meet, the
    commemoration at Lauds and at Vespers ("Pro commemoratione Feriæ"):
    each part (antiphon, versicle, prayer) the book has printed before by
    its first words and the page of that first copy -- the feria's own
    antiphon above, the Sunday's prayer -- whether or not the book prints its
    other repeated texts in full (shorten(), from finish()); and before 1960,
    where a feast reads the feria's first lesson as its last, a line saying
    so, with the feria's page;
  * in the Proper of the Saints, under each feast that can meet one, a note
    naming the Hours (and the lesson at Matins) and, for each week the feast
    can fall in, the page of that week's ferias' commemorations.

apply() does both, from gather(), before the references are made; prune(),
from finish(), keeps a volume's notes to the pages it prints itself.
"""

import copy
import re

import dooffice
import doordo

GROUP = ("Pro commemoratione Feriæ", "For the commemoration of the feria")
HOURS = {"Laudes": ("Ad Laudes", "At Lauds"), "Vespera": ("Ad Vesperas", "At Vespers")}
MONTHS_LA = ("Januarii", "Februarii", "Martii", "Aprilis", "Maii", "Junii", "Julii", "Augusti",
             "Septembris", "Octobris", "Novembris", "Decembris")
MONTHS_EN = ("January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December")
_WEEKDAY_LA = re.compile(r"^(?:Feria\s+(?:II|III|IV|V|VI|Secunda|Tertia|Quarta|Quinta|Sexta)|Sabbato)\s+",
                         re.I)
_WEEKDAY_EN = re.compile(r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday)\b")
_EMBER_EN = re.compile(r"^Ember (?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday)\b")


def _norm(path):
    return re.sub(r"^(Sancti|Tempora|Commune)(?:M|OP|Cist)?/", r"\1/", path or "")


def anchor(file):
    """The label of a feria's commemoration in the Proper of the Season: fixed,
    known from the feria's file alone, so that the feasts' notes can name it
    before the book is finished (prune() drops it where a volume lacks it)."""
    return "fer-" + re.sub(r"[^A-Za-z0-9]+", "-", _norm(file)).strip("-")


def merge(dumps):
    """engine_dump.pl's answers for the windows of the year, as one: each
    feast's ferias, Hours and lessons together; each feria's texts, a text
    said in two windows once, with the dates of both."""
    saints, ferias = {}, {}
    for dump in dumps:
        d = _data(dump)
        for s, e in (d.get("saints") or {}).items():
            t = saints.setdefault(s, {"ferias": set(), "hours": set(), "kind": e.get("kind", ""), "lesson": {}})
            t["ferias"].update(e.get("ferias") or [])
            t["hours"].update(e.get("hours") or [])
            t["lesson"].update(e.get("lesson") or {})
        for f, e in (d.get("ferias") or {}).items():
            t = ferias.setdefault(f, {"title": e.get("title")})
            for k in HOURS:
                have = t.setdefault(k, {})
                for v in e.get(k) or []:
                    have.setdefault(v["l1"], {"l1": v["l1"], "l2": v["l2"], "dates": set()})["dates"].update(
                        v.get("dates") or [])
    for t in saints.values():
        t["ferias"], t["hours"] = sorted(t["ferias"]), sorted(t["hours"])
    for t in ferias.values():
        for k in HOURS:
            variants = sorted(t.pop(k).values(), key=lambda v: (-len(v["dates"]), min(v["dates"] or [""])))
            if variants:
                t[k] = [dict(v, dates=sorted(v["dates"])) for v in variants]
    return {"offices": [{"key": "feriae", "saints": saints, "ferias": ferias}]}


def _data(dump):
    offices = (dump or {}).get("offices") or []
    return offices[0] if offices else {}


def _date_words(dates, english):
    """ "die 21 Decembris" / "on 21 December"; "ante diem 17 Decembris" for the
    days before the O antiphons."""
    days = sorted({d for d in dates})
    if days and all("12-17" <= d <= "12-23" for d in days):
        names = ", ".join(str(int(d[3:])) for d in days)
        return ("on %s December" % names) if english else ("die %s Decembris" % names)
    if days and all(d < "12-17" for d in days):
        return "before 17 December" if english else "ante diem 17 Decembris"
    return ""


def _strip_first(column):
    """The engine's own first line, "Commemoratio Feria V infra ...": on the
    feria's own page its name is said already."""
    for i, line in enumerate(column):
        if line.is_blank:
            continue
        if re.match(r"^\s*Commemorati", line.text):
            del column[i]
        break
    while column and column[0].is_blank:
        del column[0]
    # The engine's "_" between the antiphon, the versicle and the prayer is
    # one blank line, as in the book's other commemorations, not two.
    column[:] = [l for i, l in enumerate(column) if not (l.is_blank and i and column[i - 1].is_blank)]
    while column and column[-1].is_blank:
        column.pop()


def _week(office, title=""):
    """(Latin, English) for the ferias of the feria's week: "Feria infra
    Hebdomadam I Adventus", "a weekday of the 1st week of Advent". title: the
    feria's own name, as its rank gives it (the engine's): the book titles a
    feria of September by its week of the month ("Hebdomada III Septembris ·
    Feria IV"), where the Ember Wednesday is "Feria Quarta Quattuor Temporum
    Septembris"."""
    la = title or (office.title if office is not None else "") or ""
    stripped = _WEEKDAY_LA.sub("", la)
    label_la = ("Feria " + stripped) if stripped != la else la
    en = doordo.season_english(la)
    if not en and office is not None and office.title2 not in (la, office.title):
        en = office.title2
    if _EMBER_EN.match(en):
        en = _EMBER_EN.sub("an Ember day", en)
    elif en.startswith("Rogation "):
        en = "a Rogation day"
    elif _WEEKDAY_EN.match(en):
        en = _WEEKDAY_EN.sub("a weekday", en)
    return label_la, en or label_la


ROMAN = {3: "III", 9: "IX", 12: "XII"}


def _lessons(numbers, english):
    """ "IX", or "IX or III" where the feast's lesson differs from year to year."""
    return (" or " if english else " vel ").join(ROMAN.get(n, str(n)) for n in sorted(numbers, reverse=True))


def _hours_words(hours, english, lessons=()):
    h = set(hours) | ({"Matutinum"} if lessons else set())
    names = [n for k, n in (("Matutinum", ("Matutinum", "Matins")), ("Laudes", ("Laudes", "Lauds")),
                            ("Vespera", ("Vesperas", "Vespers"))) if k in h]
    words = [n[1] if english else n[0] for n in names]
    if lessons:  # "ad Matutinum (Lectio IX)": the feria's lesson is the feast's last
        words[0] += (" (lesson %s)" if english else " (Lectio %s)") % _lessons(lessons, english)
    if len(words) == 1:
        return ("at %s only" if english else "ad %s tantum") % words[0]
    return ("at " if english else "ad ") + ", ".join(words[:-1]) + (" and " if english else " et ") + words[-1]


def apply(offices, dump, two, lang1_is_english=False, lang2_is_english=False):
    """Print the ferias' commemorations in the Proper of the Season and the
    notes in the Proper of the Saints. (ferias given a commemoration, feasts
    given a note)."""
    import dobreviary  # its line and heading makers (it imports this module)

    data = _data(dump)
    ferias, saints = data.get("ferias") or {}, data.get("saints") or {}
    if not (ferias or saints):
        return 0, 0
    english = (lang1_is_english, lang2_is_english)

    def pick(la, en, c):
        return en if english[c] else la

    season = {o.file: o for o in offices if o.part.key == "tempora" and o.file}
    printed = {}  # feria file -> its office, where its commemoration is printed
    # The ferias whose first lesson a feast reads as its last (before 1960):
    # feria file -> the numbers of that lesson in the feasts.
    lesson_of = {}
    for e in saints.values():
        for f, n in (e.get("lesson") or {}).items():
            lesson_of.setdefault(f, set()).add(n)
    for f, e in sorted(ferias.items()):
        o = season.get(_norm(f))
        if o is None:
            continue
        hour = dooffice.Hour(key=GROUP[1] if lang2_is_english else GROUP[0], heading=GROUP[0])
        hour.group = "X"  # the Diurnal's (book_offices): Lauds and Vespers
        hour.feria_block = True
        # A line of its own first, which carries the label the feasts' notes
        # give the page of: a section of one line is never referred to.
        cols = [[_rubric(pick("Quando fit de Festo, Feria commemoratur hoc modo.",
                              "When a feast is kept, the feria is commemorated thus.", c))]
                for c in range(2 if two else 1)]
        cols[0][0].marks = [anchor(f)]
        head = dooffice.Section(columns=cols)
        head.as_it_is = True
        hour.sections.append(head)
        if f in lesson_of:
            # At Matins: the feast's last lesson is this feria's first, with
            # its Gospel, printed with the feria above (its page).
            label = dobreviary.office_label(o)
            cols = []
            for c in range(2 if two else 1):
                line = _rubric(pick("Lectio %s Festi est Lectio I hujus Feriæ, cum Evangelio",
                                    "The feast's lesson %s is the first lesson of this feria, with its Gospel",
                                    c) % _lessons(lesson_of[f], english[c]))
                line.ref = (label, c)
                cols.append([dobreviary._heading_line(pick("Ad Matutinum", "At Matins", c)), line])
            sec = dooffice.Section(columns=cols)
            sec.as_it_is = True
            hour.sections.append(sec)
        for k in ("Laudes", "Vespera"):
            variants = e.get(k) or []
            for v in variants:
                sec = dobreviary._lines(v["l1"], v["l2"], two, lang2_is_english)
                if sec is None:
                    continue
                for col in sec.columns:
                    _strip_first(col)
                when = [_date_words(v.get("dates") or [], english[c]) if len(variants) > 1 else ""
                        for c in range(len(sec.columns))]
                for c, col in enumerate(sec.columns):
                    name = pick(*HOURS[k], c)
                    col.insert(0, dobreviary._heading_line(name + (" (%s)" % when[c] if when[c] else "")))
                sec.feria = True  # its texts printed before become references (shorten)
                hour.sections.append(sec)
        if len(hour.sections) > 1:
            o.hours.append(hour)
            printed[f] = o

    # The feasts: a note in their Commemorations.
    noted = 0
    by_file = {}
    for o in offices:
        if o.part.key == "sancti" and o.file:
            by_file.setdefault(o.file, o)
    order = {o.file: i for i, o in enumerate(offices) if o.part.key == "tempora"}
    for s, e in sorted(saints.items()):
        o = by_file.get(_norm(s))
        if o is None:
            continue
        weeks = {}  # Latin label -> (English, the first feria's file in the book)
        for f in sorted(e.get("ferias") or [], key=lambda f: (order.get(_norm(f), 10 ** 6), f)):
            target = printed.get(f)
            week = _week(target, (ferias.get(f, {}).get("title") or [""])[0] or f.split("/")[-1])
            if week[0] not in weeks:
                weeks[week[0]] = (week[1], f if target is not None else None)
        if not weeks:
            continue
        cols = []
        for c in range(2 if two else 1):
            lines = [_rubric(pick("Commemoratio Feriæ occurrentis %s, ut in Proprio de Tempore:",
                                  "The occurring feria is commemorated %s, as in the Proper of the Season:",
                                  c) % _hours_words(e.get("hours") or ["Laudes"], english[c],
                                                    set((e.get("lesson") or {}).values())))]
            for la, (en, target) in weeks.items():
                line = _rubric(pick(la, en, c))
                if target is not None:
                    line.ref = (anchor(target), c)
                lines.append(line)
            cols.append(lines)
        sec = dooffice.Section(columns=cols)
        sec.as_it_is = True  # every feast's note says much the same: each its own
        hour = next((h for h in o.hours if getattr(h, "group", None) == "X"), None)
        if hour is None:
            hour = dooffice.Hour(key="Commemorations" if lang2_is_english else "Commemorationes",
                                 heading="Commemorationes")
            hour.group = "X"
            at = next((i for i, h in enumerate(o.hours)
                       if getattr(h, "group", None) in ("Z", "ALT")), len(o.hours))
            o.hours.insert(at, hour)
        hour.sections.append(sec)
        noted += 1
    return len(printed), noted


def _key(line):
    """A line's words as compared: without "Ant.", the asterisk, the flex,
    soft hyphens (the feria's own antiphon at the Benedictus has no "Ant."
    and, in the Roman books, its commemoration no asterisk)."""
    t = re.sub(r"^\s*Ant\.\s*", "", line.text.replace("\xad", ""))
    return " ".join(re.sub(r"[*†‡]", " ", t).split())


def _items(col):
    """A commemoration's parts in one column, as lists of line indices: the
    antiphon, the versicle with its response, the prayer (the lines after
    "Orémus", its conclusion and Amen with it)."""
    items, j, n = [], 0, len(col)
    while j < n:
        line = col[j]
        t = line.text.strip()
        if line.is_blank or line.is_heading or getattr(line, "ref", None):
            j += 1
        elif t.startswith("Ant."):
            items.append([j])
            j += 1
        elif t.startswith(("℣", "V.")):
            pair = [j] + ([j + 1] if j + 1 < n and col[j + 1].text.strip().startswith(("℟", "R.")) else [])
            items.append(pair)
            j = pair[-1] + 1
        elif re.match(r"^(Orémus|Oremus|Let us pray)\b", t):
            body = [k for k in range(j + 1, n) if not col[k].is_blank]
            if body and not any(getattr(col[k], "ref", None) for k in body):
                items.append(body)
            break
        else:
            j += 1
    return items


def shorten(offices, langs, ids):
    """The commemorations of the ferias, as printed: each part of one (its
    antiphon, versicle, prayer) that the book has printed before -- the
    feria's own antiphon a few lines above, the Sunday's prayer, the season's
    versicle, an earlier feria's -- becomes its opening words and the page of
    that first copy, whether or not the book prints its other repeated texts
    in full. Runs in book order, after the book's own references (finish).
    How many parts were shortened."""
    import dobreviary

    where = dobreviary._locators(offices, langs)
    first = {}  # (column, the line's words) -> (hour, section index, line index)
    n = 0

    def remember(hour, i):
        for c, col in enumerate(hour.sections[i].columns):
            for j, line in enumerate(col):
                if not (line.is_blank or line.is_heading or getattr(line, "ref", None)):
                    first.setdefault((c, _key(line)), (hour, i, j))

    for office, hour, i in dobreviary._printed_sections(offices):
        section = hour.sections[i]
        if not getattr(section, "feria", False):
            remember(hour, i)
            continue
        cols = [list(col) for col in section.columns]
        items = [_items(col) for col in cols]
        if len({len(it) for it in items}) != 1:  # the columns not alike: left as they are
            remember(hour, i)
            continue
        changed = False
        # Last part first, so that the line indices of the parts before stay.
        # A section other texts already refer to (the book's own references,
        # made first, mark its heading) stays as it is: a reader sent to it
        # must find the text there, not another reference.
        if any(getattr(l, "marks", None) for col in cols for l in col):
            remember(hour, i)
            continue
        for parts in reversed(list(zip(*items))):
            # The first copy is the first language's; the other column's is the
            # same section's line in that language, beside it: else the two
            # columns could send the reader to two pages (an English versicle
            # said earlier beside other Latin).
            src = first.get((0, _key(cols[0][parts[0][0]])))
            if src is None:
                continue
            fh, fi, _fj = src
            found = [src]
            for c, part in enumerate(parts[1:], 1):
                col = fh.sections[fi].columns[c] if c < len(fh.sections[fi].columns) else []
                key = _key(cols[c][part[0]])
                j = next((j for j, l in enumerate(col) if not l.is_blank and _key(l) == key), None)
                found.append((fh, fi, j) if j is not None else None)
            if not all(found):
                continue
            # How far each column's part goes on as the first copy does.
            same = []
            for c, (part, (fh, fi, fj)) in enumerate(zip(parts, found)):
                src = fh.sections[fi].columns[c]
                k = 0
                while k < len(part) and fj + k < len(src) and _key(src[fj + k]) == _key(cols[c][part[k]]):
                    k += 1
                same.append(k)
            for c, (part, (fh, fi, fj)) in enumerate(zip(parts, found)):
                ident = dobreviary._mark(fh, fi, fj, ids, c)
                ref = dobreviary.dotranslate.with_body(cols[c][part[0]], dobreviary._incipit(cols[c][part[0]]))
                ref.ref = (ident, c, dobreviary._where(where, fh, fi, c))
                cols[c][part[0]] = ref
                for k in reversed(part[1:same[c]]):  # the rest of what was printed before
                    del cols[c][k]
            changed = True
            n += 1
        if changed:
            # The blank line after a part said by reference goes too: the parts
            # are a line each now (one printed in full keeps its space).
            cols = [[l for j, l in enumerate(col)
                     if not (l.is_blank and j and getattr(col[j - 1], "ref", None))] for col in cols]
            new = copy.copy(section)
            new.columns = cols
            hour.sections[i] = new
        remember(hour, i)
    return n


def prune(offices):
    """In a book or a volume, the feasts' notes give a page only where the
    feria's commemoration is printed in it: a volume is finished and set on
    its own, its references to its own pages, and a page in another volume is
    never known (the week is named still, without one)."""
    here = {m for o in offices for h in o.hours for s in h.sections for c in s.columns for l in c
            for m in (getattr(l, "marks", None) or ()) if str(m).startswith("fer-")}
    for o in offices:
        if o.part.key != "sancti":
            continue
        for h in o.hours:
            for i, s in enumerate(h.sections):
                if not getattr(s, "as_it_is", False):
                    continue
                gone = [(c, j) for c, col in enumerate(s.columns) for j, line in enumerate(col)
                        if getattr(line, "ref", None) and str(line.ref[0]).startswith("fer-")
                        and line.ref[0] not in here]
                if not gone:
                    continue
                # Sections may be shared (the whole book's and a volume's): a copy.
                new = copy.copy(s)
                new.columns = [list(col) for col in s.columns]
                for c, j in gone:
                    bare = copy.copy(new.columns[c][j])
                    bare.ref = None
                    new.columns[c][j] = bare
                h.sections[i] = new


def _rubric(text):
    return dooffice.Line(runs=[dooffice.Run(text=text, red=True, italic=True)])
