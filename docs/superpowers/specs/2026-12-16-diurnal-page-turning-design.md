# Fewer page turns in the Diurnal: design

## Why

The user prays every Hour from a Monastic 1963 Diurnal (Latin and English -
Coverdale, Half letter, 9 pt, every text in full: 755 pages). A scan of that
book (`Diurnale Monasticum (Monastic - 1963) 16.pdf`) found:

- a weekday's Lauds takes about four turns: the Ordinary (opening, Psalm 66),
  the Psalter (psalms, chapter, hymn), the Ordinary (Benedictus), the Proper
  (prayer), the Ordinary (conclusion); Vespers the same;
- the commemoration of the feria, what the user finds hardest, takes three:
  the feast's note, the week's commemoration under its Sunday, the feria's
  own page for its antiphon (and the Sunday's for a prayer);
- Psalms 119-127 are printed five times (Terce, Sext and None, Tuesday to
  Saturday), as the Psalter prints each day in full.

The aim: each Hour said with as few turns as possible, in a book that does
not grow by much.

## Goals

1. **The commemorations of the ferias in one place.** A section at the end
   of the Proper of the Season, *Commemorationes Feriarum*, that gives for
   each week each weekday's commemoration at Lauds and at Vespers: the
   antiphon, the versicle, the prayer, in full. A feast's note points to it.
   One turn from the feast to everything said.
2. **Terce, Sext and None as monastic diurnals print them**: under Sunday,
   under Monday, and once *per hebdomadam* for Tuesday to Saturday.
3. **Each Hour's frame in the Psalter**: the opening line, the Little
   Hours' hymns, Psalm 66 at Lauds, the Benedictus and the Magnificat,
   printed with each day's Hours, so that a weekday's Lauds or Vespers is the
   Psalter and the Proper's prayer alone. The conclusion only in the Ordinary
   and with Sunday's Hours (the user: the closing versicles are memorised as
   quickly as the Pater noster).
4. **The Ember days findable in the Proper of the Season**: September's
   under their own names, and a list of all four.

## Non-goals

- Matins (not in a Diurnal; a Matins book is unchanged by goals 2 and 3).
- Compline: already printed whole in the Ordinary.
- Prime's Tuesday-to-Saturday merging: its psalms differ every day.
- The Proper of the Saints and the Commons: their "Cetera ut in" stay.
- Reordering the parts, edge tabs, the Ordo: not chosen.

## Anti-goals

- A book much longer than now. Goal 2 saves pages; goals 1 and 3 spend
  them. Measure the whole, on the user's settings, before and after.
- A commemoration that is wrong for some date: the texts stay the engine's
  (`engine_dump.pl --part feriae`), as now; what is the date's alone (the O
  antiphons of 17-23 December, Ember days, a Lent feria's own prayers) is
  given as such, never folded into a week's.
- A frame that does not match the Ordinary's: the same texts, copied from it.

## Constraints

- Every version of the fifteen must still build; goals 2 and 3 apply where
  the version's own texts allow (goal 2 only where Tuesday-to-Saturday's
  Hours are identical, which is the monastic books); goal 1 wherever the
  feria dump has ferias.
- The references setting stays the user's: these sections print in full
  whatever it is, except what goal 1 says.
- The book's checks must pass: `tools/audit_references.py`,
  `tools/audit_sides.py` (two columns), and the feria-note checker.
- Measured numbers in the README; CHANGELOG at release.

## Approaches considered

For goal 1:

- **A table at the end of the Proper of the Season** (chosen by the user):
  one place for every feria's commemoration, week by week; antiphons
  printed a second time, but the turns go from three to one.
- Each weekday's page in the feast's note: keeps the scattered blocks, one
  turn fewer only.
- The year's Ordo pointing to the blocks: a yearly part, 14 pages, and the
  blocks still scattered.

For goals 2 and 3 (chosen together, so that the pages goal 2 saves pay for
goal 3):

- **Frames copied into the Psalter, Little Hours merged** (chosen).
- A "complete Lauds" in the Ordinary, the Psalter holding only the day's
  psalms: still two places per Hour.
- A separate card of the frames, as a custom part printed apart: no pages,
  but the book is no longer whole.

## The design

### 1. Commemorationes Feriarum

- **Where:** one office at the end of the Proper of the Season (part
  `tempora`), titled *Commemorationes Feriarum* / *The commemorations of the
  ferias*, after the last Sunday. Not a part of its own (the parts list is
  unchanged).
- **What:** by season (Advent; Lent from Ash Wednesday; Passiontide; the
  Ember days of September; the Rogations and vigils), then by week: a
  heading for the week (*Hebdomada I Adventus*), and for each weekday a
  feast can meet: its name, *Ad Laudes* the antiphon, *Ad Vesperas* the
  antiphon. The week's versicles and prayer once, after its weekdays, where
  all of them share them (Advent); else each weekday with its own (Lent,
  Ember days). The O antiphons of 17-23 December under their dates. Before
  1960, a weekday whose first lesson a feast reads at Matins says so, with
  the page of that lesson.
- **Full texts:** antiphons, versicles and prayers in full here, the table's
  point being that nothing is looked for elsewhere; it is exempt from
  `doferiae.shorten`.
- **Replaces** the per-feria blocks and the weekly blocks under the Sundays
  (not committed yet), which are removed.
- **Feasts' notes:** each week line points to that week's place in the
  table (its heading carries the label); a weekday printed on its own line
  (a date of 17-23 December) points to that weekday's row.
- **Source:** the same feria dump and merge as now; the table is laid out
  from `doferiae`'s parsed commemorations (antiphon, versicle, prayer per
  feria and Hour, with dates).

### 2. Terce, Sext and None per hebdomadam

- In the Psalter, where Tuesday's to Saturday's Terce (Sext, None) are
  identical in every section, they are left out of those days and printed
  once, after Monday, as *Ad Tertiam, Sextam et Nonam per hebdomadam* / *At
  Terce, Sext and None through the week*, each Hour headed as now. Sunday's
  and Monday's stay with their days. Where they are not identical (the Roman
  books), nothing changes.
- Each of Tuesday's to Saturday's days says, where those Hours stood, one
  line: *Ad Tertiam, Sextam et Nonam, ut per hebdomadam, pag. N*.

### 3. The frames in the Psalter

- Into each day's Hours in the Psalter, from the Ordinary's own sections:
- **The opening, by its first line** (the user's answer): every Hour opens
  with the one line *℣. Deus in adiutórium meum inténde…* (*℣. O God, come
  to my assistance…*), as the Farnborough Abbey Diurnal prints it, the rest
  known by heart, as the Pater noster is given by its first words; the full
  opening stays in the Ordinary.
- **The Little Hours' fixed hymns** (the user's answer): at Prime (*Iam
  lucis*), Terce, Sext and None (*Nunc Sancte*, *Rector potens*, *Rerum
  Deus*), straight after that line, from the Ordinary, where the day's Hour
  has no hymn of its own; so Terce, Sext and None per hebdomadam are whole in
  one place.
- At Lauds, Psalm 66 after the opening line; at Lauds and Vespers the Gospel
  canticle (Benedictus, Magnificat) after the day's antiphon for it.
- The conclusion (*Conclusio*) with Sunday's Hours only (and in the Ordinary,
  where it is).
- Printed in full whatever the references setting (the copies are the point);
  the Ordinary keeps its own.

### 4. The Ember days in the Proper of the Season

The scan found the Ember days of Advent, Lent and Pentecost printed under
their names (*Feria IV Quattuor Temporum Adventus* ...), but those of
September only under their month's week (*Hebdomada III Septembris —
Feria IV*), which is how the data names the monthly files (Tempora/093-3):
nothing in the book calls them Ember days. (My call, as the user left the
place to me:)

- **Their own names:** the three offices of the third week of September
  that are the Ember days (their rank names them *Quattuor Temporum
  Septembris*) are titled so, *Feria IV Quattuor Temporum Septembris* /
  *Ember Wednesday of September*, and so the Friday and Saturday, where they
  stand; the contents and bookmarks follow.
- **A list at the head of the Proper of the Season**, before the First
  Sunday of Advent: *Quattuor Tempora* / *The Ember days*, four lines, each
  when they fall and the page of the first: in Advent, the Wednesday, Friday
  and Saturday after the Third Sunday; in Lent, after the First Sunday; at
  Pentecost, in its octave; in September, in the third week of September (as
  the engine counts its weeks: `monthday`, the Sunday on or nearest the 1st
  its first). A few lines, no page of its own.

## Left to the builder

- The table's typography (rows of a weekday's two antiphons; two columns as
  the book's other texts).
- The labels for the table's weeks and rows, and the notes' pointing.
- Where exactly in each Psalter Hour the frame's sections go, keeping the
  book's order.
- Measuring the pages each goal adds or saves on the user's settings, and
  recording them in the README.

## Settled with the user

- The opening at every Hour, by its first line only, the Little Hours' hymn
  straight after it.
- The Little Hours' hymns in the Psalter.
- The calls above (the table's place, full texts in it, what it replaces,
  the merging only where identical, the frames copied in full, measuring the
  whole book before and after) accepted as they stand.
- The Ember days listed in the Proper of the Season, the place left to the
  builder (section 4).
