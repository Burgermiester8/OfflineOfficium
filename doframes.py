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


def _head(section):
    """A section's heading text (its first line's, when that is a heading or rubric)."""
    col = section.columns[0] if section.columns else []
    return col[0].text.strip() if col and (col[0].is_heading or col[0].is_rubric) else ""


def _copy(section, columns=None):
    new = copy.copy(section)
    new.columns = [list(c) for c in (columns if columns is not None else section.columns)]
    return new


def _find(sections, start):
    return next((i for i, s in enumerate(sections) if _head(s).startswith(start)), None)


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
                # The opening's first line, in each column: its versicle alone.
                cols = [[next(l for l in col if not (l.is_heading or l.is_rubric or l.is_blank))]
                        for col in frame[i].columns]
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
                    last = max((n for n, s in enumerate(secs) if _head(s).startswith("Capitulum")),
                               default=len(secs) - 1)
                    secs[last + 1:last + 1] = [_copy(frame[k]), _copy(text)]
            if sunday:
                j = _find(frame, "Conclusio")
                if j is not None:
                    secs.append(_copy(frame[j]))
            h.sections = front + secs
