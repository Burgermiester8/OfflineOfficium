"""
The Ember days (Quattuor Tempora) in the Proper of the Season.

Those of Advent, Lent and Pentecost are printed under their own names; those
of September stand in the weeks of the month, whose files (Tempora/093-3)
the book titles by the week ("Hebdomada III Septembris — Feria IV",
dobreviary.month_file_title), so nothing called them Ember days. apply()
gives them their own names (the file's, "Feria Quarta Quattuor Temporum
Septembris") and puts at the head of the Proper of the Season a list of the
four, each with when they fall and the page of its Ember Wednesday.

When September's fall is the engine's: the third week of the month as it
counts September's weeks (Date.pm monthday: the first is the Sunday on or
nearest the 1st), the week the book itself calls "Hebdomada III Septembris".
"""

import re

import doordo

LIST_KEY = "quattuor-tempora"
TITLE = ("Quattuor Tempora", "The Ember days")
# (the words of its Ember Wednesday's title, Latin line, English line)
SEASONS = (
    (r"Quattuor Temporum (Adventus|in Adventu)",
     "Tempore Adventus: Feria IV, VI et Sabbato post Dominicam III Adventus.",
     "In Advent: the Wednesday, Friday and Saturday after the Third Sunday of Advent."),
    (r"Quattuor Temporum Quadragesim",
     "Tempore Quadragesimæ: Feria IV, VI et Sabbato post Dominicam I Quadragesimæ.",
     "In Lent: the Wednesday, Friday and Saturday after the First Sunday of Lent."),
    (r"Quattuor Temporum Pentecost",
     "Infra octavam Pentecostes: Feria IV, VI et Sabbato.",
     "In the octave of Pentecost: the Wednesday, Friday and Saturday."),
    (r"Quattuor Temporum Septembris",
     "Mense Septembri: Feria IV, VI et Sabbato hebdomadæ III Septembris.",
     "In September: the Wednesday, Friday and Saturday of the third week of September."),
)
_WEDNESDAY = re.compile(r"^(Feria IV|Feria Quarta)\b")


def apply(offices, dump, two, english):
    """Name the Ember days of September, and head the Proper of the Season
    with the list of the four (in place). dump: the engine's tempora dump,
    whose offices keep their files' own titles. How many were renamed."""
    import dobreviary

    season = [o for o in offices if o.part.key == "tempora"]
    if not season:
        return 0
    own = {}
    for d in (dump or {}).get("offices", []):
        t = (d.get("title") or [""])[0]
        if t and "Quattuor Temporum" in t:
            own[dobreviary._norm(d.get("file") or "")] = (t, (d.get("title") or ["", ""])[1])
    renamed = 0
    for o in season:
        name = own.get(o.file)
        if name is None or "Quattuor Temporum" in (o.title or "") + (o.title2 or ""):
            continue
        la = name[0]
        en = doordo.season_english(la) or (name[1] if name[1] != la else la)
        old2 = o.title2
        o.title, o.title2 = (en, la) if english[0] else (la, en if english[1] else la)
        if o.note and o.note == old2:  # the translation under the title follows
            o.note = o.title2
        renamed += 1

    def pick(la, en, c):
        return en if english[c] else la

    lines = [[] for _c in range(2 if two else 1)]
    for words, la, en in SEASONS:
        wednesday = next((o for o in season if _WEDNESDAY.match(_latin(o, english))
                          and re.search(words, _latin(o, english))), None)
        for c, col in enumerate(lines):
            line = dobreviary._rubric_line(pick(la, en, c))
            if wednesday is not None:
                line.ref = (dobreviary.office_label(wednesday), c)
            col.append(line)
    import dooffice

    section = dooffice.Section(columns=lines)
    section.as_it_is = True  # as it is: a list, never a reference
    first = season[0]
    head = dobreviary.Office(part=first.part, key=LIST_KEY,
                             title=pick(TITLE[0], TITLE[1], 0), title2=TITLE[1] if not english[0] else TITLE[0],
                             hours=[dooffice.Hour(key="", heading="", sections=[section])])
    head.part_start, first.part_start = first.part_start, False
    offices.insert(offices.index(first), head)
    return renamed


def _latin(office, english):
    """The office's Latin title, whichever language the book has first."""
    return (office.title2 if english[0] else office.title) or ""
