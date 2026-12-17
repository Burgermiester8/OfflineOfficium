"""
The Psalter, each Hour as it is said: fewer turns to the Ordinary.

add_frames() puts into each day's Hours in the Psalter what the Ordinary
gives every day around them, copied from the Ordinary's own sections:

  * the opening, by its first line alone ("℣. Deus ✠ in adiutórium meum
    inténde."), as the Farnborough Abbey Diurnal prints it, the rest known
    by heart (the Ordinary keeps it whole);
  * at Prime, Terce, Sext and None, the Hour's hymn, which the day's Hour in
    the Psalter does not give;
  * at Lauds, Psalm 66;
  * at Lauds and Vespers, the Gospel canticle (Benedictus, Magnificat),
    after the day's antiphon for it (or, where the Psalter has none -- a
    Sunday's is the Proper's -- after the chapter, with the Ordinary's rubric);
  * on Sunday only, the conclusion.

per_hebdomadam() prints Terce, Sext and None once for Tuesday to Saturday,
where those days' are one (the monastic books), as monastic diurnals do.
"""

import copy

import dooffice

FRAMED = ("Laudes", "Prima", "Tertia", "Sexta", "Nona", "Vespera")
HYMNED = ("Prima", "Tertia", "Sexta", "Nona")
CANTICLE = {"Laudes": "Canticum: Benedictus", "Vespera": "Canticum: Magnificat"}


def _heads(section):
    """A section's heading texts, one a column (its first line's, when that is a
    heading or rubric): the Latin's is in the second column of a book with
    English first ("Incipit" beside "Start")."""
    return [col[0].text.strip() for col in section.columns
            if col and (col[0].is_heading or col[0].is_rubric)]


def _copy(section, columns=None):
    new = copy.copy(section)
    new.columns = [list(c) for c in (columns if columns is not None else section.columns)]
    return new


def _find(sections, start):
    return next((i for i, s in enumerate(sections) if any(h.startswith(start) for h in _heads(s))), None)


def add_frames(psalter, ordinary):
    """Put each Hour's frame into the days of the Psalter (in place)."""
    ordo = {o.key[len("ordo-"):]: o for o in ordinary if o.key.startswith("ordo-")}
    for o in psalter:
        if not o.key[len("psalter-"):].isdigit():
            continue
        sunday = o.key == "psalter-0"
        for h in o.hours:
            if h.key not in FRAMED or h.key not in ordo:
                continue
            frame = ordo[h.key].hours[0].sections
            secs = list(h.sections)
            front = []
            i = _find(frame, "Incipit")
            if i is not None:
                # The opening's versicle alone, in each column: "℣. Deus in
                # adiutórium" (before 1955 the opening begins with the Pater
                # noster and Ave said silently, which stay in the Ordinary).
                cols = []
                for col in frame[i].columns:
                    said = [l for l in col if not (l.is_heading or l.is_rubric or l.is_blank)]
                    cols.append([next((l for l in said if l.text.lstrip().startswith(("℣", "V."))),
                                      said[0])] if said else [])
                front.append(_copy(frame[i], cols))
            if h.key in HYMNED and _find(secs, "Hymnus") is None:
                j = _find(frame, "Hymnus")
                if j is not None:
                    front.append(_copy(frame[j]))
            if h.key == "Laudes":
                j = _find(frame, "Psalmus 66")
                if j is not None:
                    front.append(_copy(frame[j]))
            if h.key in CANTICLE:
                k = _find(frame, CANTICLE[h.key])
                text = frame[k + 1] if k is not None and k + 1 < len(frame) else None
                at = _find(secs, CANTICLE[h.key])
                if text is not None and at is not None:
                    # After the day's antiphon: the canticle, without the
                    # Ordinary's placeholder for the antiphon.
                    cols = [[l for l in col if not (l.is_rubric and l.text.strip() == "Ant.")]
                            for col in text.columns]
                    secs.insert(at + 1, _copy(text, cols))
                elif text is not None:
                    # No antiphon of the day here (a Sunday's is the Proper's):
                    # the Ordinary's rubric and the canticle, after the chapter.
                    last = max((n for n, s in enumerate(secs) if any(h.startswith("Capitulum") for h in _heads(s))),
                               default=len(secs) - 1)
                    secs[last + 1:last + 1] = [_copy(frame[k]), _copy(text)]
            if sunday:
                j = _find(frame, "Conclusio")
                if j is not None:
                    secs.append(_copy(frame[j]))
            h.sections = front + secs


LITTLE = (("Tertia", "Ad Tertiam", "Terce"), ("Sexta", "Ad Sextam", "Sext"), ("Nona", "Ad Nonam", "None"))
WEEK_KEY = "psalter-hebdomada"


def _words(names, english):
    """ "Ad Tertiam, Sextam et Nonam" / "Terce, Sext and None", of the Hours merged."""
    if english:
        return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    first, rest = names[0], [n[3:] for n in names[1:]]  # "Ad Sextam" -> "Sextam"
    return first if not rest else ", ".join([first] + rest[:-1]) + " et " + rest[-1]


def per_hebdomadam(psalter, part, two, english):
    """Terce, Sext and None once for Tuesday to Saturday, where those days'
    are one in every line (the monastic books): an office of their own after
    Monday's, and in each of those days, where Terce stood, a line with its
    page. Sunday's and Monday's stay with their days; a Roman Psalter, whose
    days differ, is returned as it is. The new list of offices."""
    import dobreviary

    days = {o.key: o for o in psalter}
    week = [days.get("psalter-%d" % wd) for wd in range(2, 7)]
    if None in week or "psalter-1" not in days:
        return psalter

    def text(h):
        return tuple(tuple(l.text for l in col) for s in h.sections for col in s.columns)

    merged = []
    for key, la, en in LITTLE:
        hours = [next((h for h in o.hours if h.key == key), None) for o in week]
        if None not in hours and len({text(h) for h in hours}) == 1:
            merged.append((key, la, en, hours[0]))
    if not merged:
        return psalter
    ncols = 2 if two else 1
    names = ([la for _k, la, _e, _h in merged], [en for _k, _l, en, _h in merged])
    title = ("%s per hebdomadam" % _words(names[0], False), "%s through the week" % _words(names[1], True))
    # Latin first, English second, as the Psalter's days are: gather turns
    # them round for a book with English first.
    new = dobreviary.Office(part=part, key=WEEK_KEY, title=title[0], title2=title[1],
                            hours=[h for _k, _l, _e, h in merged])
    label = dobreviary.office_label(new)
    keys = {k for k, _l, _e, _h in merged}
    for o in week:
        at = next(i for i, h in enumerate(o.hours) if h.key == merged[0][0])
        o.hours = [h for h in o.hours if h.key not in keys]
        cols = []
        for c in range(ncols):
            words = ("%s, as through the week" % _words(names[1], True) if english[c]
                     else "%s, ut per hebdomadam" % _words(names[0], False))
            line = dooffice.Line(runs=[dooffice.Run(text=words, red=True, italic=True)])
            line.ref = (label, c)
            cols.append([line])
        section = dooffice.Section(columns=cols)
        section.as_it_is = True
        heading = _words(names[1], True) if english[0] else _words(names[0], False)
        o.hours.insert(at, dooffice.Hour(key=merged[0][0], heading=heading, sections=[section]))
    out = list(psalter)
    out.insert(out.index(days["psalter-1"]) + 1, new)
    return out
