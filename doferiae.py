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

  * in the Proper of the Season, in one table at its end ("Commemorationes
    Feriarum"): by season and week, each weekday's antiphon at Lauds and at
    Vespers, then the week's versicle and prayer once, where most of its
    weekdays share them; a weekday's own versicle and prayer under it where
    it has its own (Lent, the Ember days), a date's texts (17-23 December,
    the O antiphons) in a row of its own; before 1960, where a feast reads
    the feria's first lesson as its last, a line saying so, with its page.
    Everything in full: nothing said is looked for elsewhere;
  * in the Proper of the Saints, under each feast that can meet one, a note
    naming the Hours (and the lesson at Matins) and, for each week the feast
    can fall in, the page of that week in the table (and of a date's row,
    where the feast's date is one).

apply() does both, from gather(), before the references are made; prune(),
from finish(), keeps a volume's notes to the pages it prints itself.
"""

import collections
import copy
import re

import dooffice
import doordo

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
    if not en:  # never the Latin in the English column, where it can be said
        en = _day_english(_numerals(la)) or ""
    if _EMBER_EN.match(en):
        en = _EMBER_EN.sub("an Ember day", en)
    elif en.startswith("Rogation "):
        en = "a Rogation day"
    elif _WEEKDAY_EN.match(en):
        en = _WEEKDAY_EN.sub("a weekday", en)
    return label_la, en or label_la


ROMAN = {3: "III", 9: "IX", 12: "XII"}
# A weekday by its numeral, as the Psalter's days: "Feria II", not "Feria Secunda".
NUMERALS = {"Secunda": "II", "Tertia": "III", "Quarta": "IV", "Quinta": "V", "Sexta": "VI"}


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


TABLE_KEY = "feriae-tabula"
TABLE_TITLE = ("Commemorationes Feriarum", "The commemorations of the ferias")
# The seasons the table is divided by, from the week's file: (stem, Latin, English).
SEASONS = ((r"Adv", "Tempore Adventus", "In Advent"),
           (r"Quadp3|Quad[1-4]", "Tempore Quadragesimæ", "In Lent"),
           (r"Quad[56]", "Tempore Passionis", "In Passiontide"),
           (r"Pasc", "Tempore Paschali", "In Paschaltide"),
           (r"0\d\d|Pent", "Post Pentecosten", "After Pentecost"))
PER_WEEK = ("per hebdomadam", "through the week")


def _week_of(file):
    """"Tempora/Adv3" for "TemporaM/Adv3-4" (and "Tempora/Adv1-1o", the 1570
    variants; "Tempora/093" for an Ember day of September), or None."""
    m = re.match(r"^(.*/[^/-]+)-\d", _norm(file))
    return m.group(1) if m else None


def _season(week):
    stem = week.split("/")[-1]
    return next(((la, en) for pat, la, en in SEASONS if re.match(pat, stem)), ("", ""))


WEEKDAYS_EN = {"Feria II": "Monday", "Feria III": "Tuesday", "Feria IV": "Wednesday",
               "Feria V": "Thursday", "Feria VI": "Friday", "Sabbato": "Saturday"}
EMBER_EN = ((r"Advent", "Advent"), (r"Quadrages", "Lent"), (r"Pentecost", "Pentecost"),
            (r"Septemb", "September"))


def _numerals(title):
    """ "Feria IV ..." for "Feria Quarta ...", as the Psalter's days are named."""
    return re.sub(r"^Feria (%s)\b" % "|".join(NUMERALS), lambda n: "Feria " + NUMERALS[n.group(1)], title)


def _day_english(day_la):
    """A row's day in English from its Latin, where the engine's English title
    names no weekday (Divino Afflatu's "Feria IV Quattuor Temporum in Adventu",
    the Rogation Wednesday, the Vigil of the Ascension): "Ember Wednesday of
    Advent", "Wednesday". None for a day that is not a weekday."""
    if "Vigilia Ascensionis" in day_la:  # Reduced 1955's "Feria in Rogationibus in Vigilia Ascensionis"
        return "The Vigil of the Ascension"
    m = re.match(r"^(Feria (?:II|III|IV|V|VI)|Sabbato)\b", day_la)
    if not m:
        return None
    day = WEEKDAYS_EN[m.group(1)]
    if "Quattuor Temporum" in day_la:
        season = next((en for pat, en in EMBER_EN if re.search(pat, day_la)), None)
        return "Ember %s of %s" % (day, season) if season else "Ember " + day
    return day


def _dated(dates):
    """A text said on its dates (17-23 December: the O antiphons), not the feria's own."""
    return bool(dates) and all("12-17" <= d <= "12-23" for d in dates)


def _split(col):
    """A commemoration's column, as (antiphon lines, versicle lines, prayer lines):
    the antiphon "Ant. ...", the versicle and response, the prayer from
    "Orémus" (its conclusion and Amen with it)."""
    ant, vers, prayer = [], [], []
    rest = False
    for line in col:
        t = line.text.strip()
        if line.is_blank or line.is_heading:
            continue
        if rest or re.match(r"^(Orémus|Oremus|Let us pray)\b", t):
            rest = True
            prayer.append(line)
        elif t.startswith(("℣", "℟", "V.", "R.")):
            vers.append(line)
        else:
            ant.append(line)
    return ant, vers, prayer


def _sig(section):
    """The versicle and prayer of a commemoration, as compared in its week."""
    return tuple(tuple(l.text for l in _split(col)[1] + _split(col)[2]) for col in section.columns)


def _prefixed(prefix, line):
    """ "Ad Laudes. " in red before a line of the commemoration (its "Ant. ...")."""
    new = copy.copy(line)
    new.runs = [dooffice.Run(text=prefix + " ", red=True, italic=True)] + list(line.runs)
    return new


def apply(offices, dump, two, lang1_is_english=False, lang2_is_english=False):
    """Print the ferias' commemorations in one table at the end of the Proper
    of the Season, and the notes in the Proper of the Saints. (ferias in the
    table, feasts given a note)."""
    import dobreviary  # its line and heading makers (it imports this module)

    data = _data(dump)
    ferias, saints = data.get("ferias") or {}, data.get("saints") or {}
    if not (ferias or saints):
        return 0, 0
    english = (lang1_is_english, lang2_is_english)
    ncols = 2 if two else 1

    def pick(la, en, c):
        return en if english[c] else la

    season = [o for o in offices if o.part.key == "tempora"]
    by_file = {o.file: o for o in season if o.file}
    order = {o.file: i for i, o in enumerate(season)}
    # The ferias whose first lesson a feast reads as its last (before 1960):
    # feria file -> the numbers of that lesson in the feasts.
    lesson_of = {}
    for e in saints.values():
        for f, n in (e.get("lesson") or {}).items():
            lesson_of.setdefault(f, set()).add(n)

    # Each feria's commemoration, read: {feria: (its office, {hour: [(section, dates)]})}.
    parsed = {}
    for f, e in ferias.items():
        o = by_file.get(_norm(f))
        if o is None:
            continue
        hours = {}
        for k in HOURS:
            for v in e.get(k) or []:
                sec = dobreviary._lines(v["l1"], v["l2"], two, lang2_is_english)
                if sec is None:
                    continue
                for col in sec.columns:
                    _strip_first(col)
                hours.setdefault(k, []).append((sec, v.get("dates") or []))
        if hours or f in lesson_of:
            parsed[f] = (o, hours)

    # The table: by season, by week, each weekday's antiphons, the week's
    # versicle and prayer once (those most of its ferias share, two at least),
    # a feria's own where it has its own (Lent's prayers), a date's under it.
    weeks = {}
    for f in sorted(parsed, key=lambda f: (order.get(parsed[f][0].file, 10 ** 6), f)):
        weeks.setdefault(_week_of(f), []).append(f)
    table_hours = []
    for w, fs in weeks.items():
        common = {}
        for k in HOURS:
            sigs = collections.Counter(_sig(sec) for f in fs for sec, dates in parsed[f][1].get(k, [])
                                       if not _dated(dates))
            if sigs and sigs.most_common(1)[0][1] >= 2:
                common[k] = sigs.most_common(1)[0][0]
        first = parsed[fs[0]][0]
        la, en = _week(first, (ferias.get(fs[0], {}).get("title") or [""])[0])
        la = re.sub(r"^Feria (infra )?", "", la).replace("Hebdomadam", "Hebdomada")
        en = re.sub(r"^(a weekday|an Ember day|a Rogation day) (of )?", "", en)  # "the 2nd week of Advent"
        cols = [[dobreviary._heading_line(pick(la[:1].upper() + la[1:], en[:1].upper() + en[1:], c))]
                for c in range(ncols)]
        cols[0][0].marks = [anchor(w + "-tabula")]
        example = {}
        for f in fs:
            o, hours = parsed[f]
            title = (ferias.get(f, {}).get("title") or [""])[0] or o.title
            m = _WEEKDAY_LA.match(title)
            day_la = title if ("Quattuor Temporum" in title or not m) else m.group(0).strip()
            day_la = _numerals(day_la)
            day_en = doordo.season_english(title) or ""
            if "Quattuor Temporum" not in title:
                day_en = day_en.split(" ")[0] if _WEEKDAY_EN.match(day_en) else day_en
            if not (_WEEKDAY_EN.match(day_en) or _EMBER_EN.match(day_en)):
                day_en = _day_english(day_la) or day_en or day_la  # never the Latin, where it can be said
            variants = [(sec, dates) for k in HOURS for sec, dates in hours.get(k, [])]
            # A row for the feria's own texts, and one for each date's (17-23
            # December), each only where the feria has such texts.
            groups = ([False] if any(not _dated(d) for _s, d in variants) or f in lesson_of else []) + \
                ([True] if any(_dated(d) for _s, d in variants) else [])
            for dated in groups:
                datesets = sorted({tuple(d) for _s, d in variants if _dated(d)}) if dated else [()]
                for ds in datesets:
                    for c in range(ncols):
                        when = " (%s)" % _date_words(list(ds), english[c]) if ds else ""
                        line = dobreviary._rubric_line(pick(day_la, day_en, c) + when)
                        if ds and c == 0:
                            line.marks = [anchor(f + " " + "-".join(ds))]
                        cols[c].append(line)
                    if f in lesson_of and not ds:
                        label = dobreviary.office_label(o)
                        for c in range(ncols):
                            line = dobreviary._rubric_line(pick(
                                "Ad Matutinum: Lectio %s Festi est Lectio I hujus Feriæ",
                                "At Matins: the feast's lesson %s is the first lesson of this feria", c)
                                % _lessons(lesson_of[f], english[c]))
                            line.ref = (label, c)
                            cols[c].append(line)
                    for k in HOURS:
                        for sec, dates in hours.get(k, []):
                            if (tuple(dates) if _dated(dates) else ()) != ds:
                                continue
                            own = _sig(sec) != common.get(k)
                            if not own:
                                example.setdefault(k, sec)
                            for c, col in enumerate(sec.columns[:ncols]):
                                ant, vers, prayer = _split(col)
                                name = pick(*HOURS[k], c) + "."
                                cols[c] += [_prefixed(name, ant[0])] + ant[1:] if ant else []
                                if own:
                                    cols[c] += vers + prayer
        for k in HOURS:
            if k in common and k in example:
                for c, col in enumerate(example[k].columns[:ncols]):
                    _ant, vers, prayer = _split(col)
                    cols[c].append(dobreviary._rubric_line("%s, %s:" % (pick(*HOURS[k], c), pick(*PER_WEEK, c))))
                    cols[c] += vers + prayer
        section = dooffice.Section(columns=cols)
        section.as_it_is = True  # in full, as it is: the table's point
        s_la, s_en = _season(w)
        if not table_hours or table_hours[-1].heading != (s_en if english[0] else s_la):
            heading = s_en if english[0] else s_la
            hour = dooffice.Hour(key=s_en if english[1] else s_la, heading=heading)
            hour.group = "X"  # the Diurnal's (book_offices), with the notes that give its pages:
            # its texts are of Lauds and Vespers
            table_hours.append(hour)
        table_hours[-1].sections.append(section)
    if table_hours and season:
        table = dobreviary.Office(part=season[0].part, key=TABLE_KEY,
                                  title=pick(*TABLE_TITLE, 0), title2=TABLE_TITLE[0] if english[0] else TABLE_TITLE[1],
                                  hours=table_hours)
        offices.insert(offices.index(season[-1]) + 1, table)

    # The feasts: a note in their Commemorations. Each week the feast can meet
    # is named once, with the page of its place in the table; a date of 17-23
    # December the feast is kept on, whose antiphons go by the date, beside it
    # with its own row's.
    noted = 0
    by_saint = {}
    for o in offices:
        if o.part.key == "sancti" and o.file:
            by_saint.setdefault(o.file, o)
    for s, e in sorted(saints.items()):
        o = by_saint.get(_norm(s))
        if o is None:
            continue
        m = re.search(r"(\d\d-\d\d)", s)
        day = m.group(1) if m else ""
        lines = []  # (Latin, English, the label it gives the page of, or None)
        named = set()
        for f in sorted(e.get("ferias") or [], key=lambda f: (order.get(_norm(f), 10 ** 6), f)):
            title = (ferias.get(f, {}).get("title") or [""])[0] or f.split("/")[-1]
            target = parsed[f][0] if f in parsed else None
            la, en = _week(target, title)
            if la not in named:
                named.add(la)
                lines.append((la, en, anchor(_week_of(f) + "-tabula") if f in parsed else None))
            if f in parsed:
                for k in HOURS:
                    for _sec, dates in parsed[f][1].get(k, []):
                        if _dated(dates) and day in dates:
                            ident = anchor(f + " " + "-".join(dates))
                            if not any(t == ident for _l, _e, t in lines):
                                lines.append(("%s (%s)" % (title, _date_words(dates, False)),
                                              "%s (%s)" % (doordo.season_english(title) or _day_english(_numerals(title)) or title,
                                                           _date_words(dates, True)), ident))
        if not lines:
            continue
        cols = []
        for c in range(ncols):
            col = [_rubric(pick("Commemoratio Feriæ occurrentis %s, ut in Proprio de Tempore:",
                                "The occurring feria is commemorated %s, as in the Proper of the Season:",
                                c) % _hours_words(e.get("hours") or ["Laudes"], english[c],
                                                  set((e.get("lesson") or {}).values())))]
            for la, en, target in lines:
                line = _rubric(pick(la, en, c))
                if target is not None:
                    line.ref = (target, c)
                col.append(line)
            cols.append(col)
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
    return len(parsed), noted


def prune(offices):
    """In a book or a volume, a list that gives pages gives them only for what
    it prints: a volume is finished and set on its own, its references to its
    own pages, and a page in another volume is never known. So a feast's note
    names the week of the ferias' table without a page where the table is in
    another volume, the Ember list (doember) an Ember Wednesday, the table a
    feria's lesson, a day of the Psalter "ut per hebdomadam" its Terce (every
    line kept, its page left out, never an empty "pag.")."""
    here = {m for o in offices for h in o.hours for s in h.sections for c in s.columns for l in c
            for m in (getattr(l, "marks", None) or ())}
    # Each office's label as dobreviary.office_label makes it, without giving
    # an office one it has not (a label is set on its heading).
    here |= {getattr(o, "anchor", None) or "rest-" + re.sub(r"[^A-Za-z0-9]+", "-", o.file or o.key).strip("-")
             for o in offices}
    for o in offices:
        for h in o.hours:
            for i, s in enumerate(h.sections):
                if not getattr(s, "as_it_is", False):
                    continue
                gone = [(c, j) for c, col in enumerate(s.columns) for j, line in enumerate(col)
                        if getattr(line, "ref", None) and str(line.ref[0]).startswith(("fer-", "rest-"))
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
