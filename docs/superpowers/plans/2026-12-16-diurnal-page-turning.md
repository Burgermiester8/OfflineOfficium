# Fewer Page Turns in the Diurnal — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Each Hour of a Diurnal said with as few page turns as possible: the ferias' commemorations in one table, Terce/Sext/None printed once per week, each Hour's frame in the Psalter, the Ember days findable.

**Architecture:** All four changes are made on the builder's offices in `dobreviary.gather` (before `finish` shortens or refers anything), as the existing parts are: two new focused modules (`doframes.py` for the Psalter, `doember.py` for the Ember days) and a rewrite of the block-building half of `doferiae.py`. Texts are the engine's own (the Ordinary's sections, the feria dump), never retyped.

**Tech Stack:** Python 3.14 (`C:\Users\jacob\AppData\Local\Programs\Python\Python314\python.exe`), the project's engine through `dobreviary.gather_text`, Typst via `dobreviary.py` for PDFs, `unittest` (stdlib; pytest is not installed).

**Spec:** `docs/superpowers/specs/2026-12-16-diurnal-page-turning-design.md`

## Global Constraints

- Every one of the fifteen versions must still build; goals 2 and 3 only where the version's own texts allow (goal 2 only where Tuesday-to-Saturday's Terce/Sext/None are identical).
- Texts copied from the engine's output (the Ordinary's sections, the feria dump); none retyped.
- The references setting stays the user's: the frames and the table print in full whatever it is.
- Tests never touch the user's `%LOCALAPPDATA%\DivinumOfficium`: the test module sets `LOCALAPPDATA` to a temporary folder before importing the project.
- Line endings kept (`pdfdialog.py` is CRLF; use the Edit tool, not scripted rewrites, on it).
- README records each change with measured numbers; no CHANGELOG entry until a release.
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **A Hour the Psalter has no canticle section for** (Sunday Vespers' Magnificat comes from the Proper): the frame must still give the canticle, with the Ordinary's antiphon rubric, after the chapter. Test in Task 2.
2. **The Roman books** (Tuesday-to-Saturday Terce differ): no per-hebdomadam office, every day's Little Hours unchanged. Test in Task 3.
3. **A feast whose possible ferias include an O-antiphon date** (St Thomas, 21 December): its note must point to that date's row, not only the week. Test in Task 4.
4. **A book without the Proper of the Season** (Saints only): notes name the weeks with no page (no dangling `pag.`), and nothing crashes. Test in Task 4.
5. **English first** (`--lang1 English --lang2 Latin`): the opening line, the table's headings and the Ember list in the right column order. Test in Task 5 (a gather with English first, asserting column 0 is English).

---

## File structure

- Create `doember.py`: the Ember days (retitle September's; the list at the head of the Proper of the Season).
- Create `doframes.py`: the Psalter's frames (opening line, Little Hours' hymns, Psalm 66, Gospel canticles, Sunday's conclusion) and Terce/Sext/None per hebdomadam.
- Modify `doferiae.py`: `apply` builds the table office instead of per-feria and weekly blocks; notes point into the table; `shorten` and its call in `dobreviary.finish` removed (nothing left for it).
- Modify `dobreviary.py`: `gather` calls the three; `build-exe.py` `APP_SOURCES`; `CLAUDE.md` file list.
- Create `tests/test_diurnal.py`: one module, a shared fixture (Monastic 1963, Latin / English-Coverdale, parts `tempora,sancti,ordinarium,psalterium`, gathered once in `setUpModule`, about a minute).
- Modify `README.md`.

---

### Task 1: The test fixture and the Ember days

**Files:**
- Create: `tests/__init__.py` (empty), `tests/test_diurnal.py`, `doember.py`
- Modify: `dobreviary.py` (`gather`: call `doember.apply` after `doferiae.apply`), `build-exe.py` (`APP_SOURCES` += `"doember.py", "doframes.py"`), `CLAUDE.md` (file list)

**Interfaces:**
- Produces: `tests/test_diurnal.py` with `setUpModule()` filling module globals `MON` (offices of Monastic 1963 from `dobreviary.gather`, parts as above, `lang1="Latin"`, `lang2="English-Coverdale"`) and a helper `office(offices, key_or_file) -> Office`; the helper `gathered(version, lang1, lang2, parts) -> list[Office]` (calls `gather_text` then `gather`, as `scratchpad/exp/gather.py` does).
- Produces: `doember.apply(offices: list[Office], dump: dict, two: bool, english: tuple[bool, bool]) -> int` (the number of offices retitled); `doember.LIST_KEY = "quattuor-tempora"`.

- [ ] **Step 1: Write the failing tests** (`class EmberDays(unittest.TestCase)`)

```python
def test_september_ember_days_named(self):
    for f, la in (("Tempora/093-3", "Feria Quarta Quattuor Temporum Septembris"),
                  ("Tempora/093-5", "Feria Sexta Quattuor Temporum Septembris"),
                  ("Tempora/093-6", "Sabbato Quattuor Temporum Septembris")):
        self.assertEqual(office(MON, f).title, la)

def test_list_heads_the_proper_of_the_season(self):
    season = [o for o in MON if o.part.key == "tempora"]
    self.assertEqual(season[0].key, "quattuor-tempora")
    self.assertTrue(season[0].part_start)
    self.assertFalse(any(o.part_start for o in season[1:]))
    lines = [l for s in season[0].hours[0].sections for l in s.columns[0] if getattr(l, "ref", None)]
    self.assertEqual(len(lines), 4)  # Advent, Lent, Pentecost, September, each with its page
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -m unittest tests.test_diurnal.EmberDays -v`
Expected: FAIL (`093-3`'s title is "Hebdomada III Septembris — Feria IV"; no `quattuor-tempora` office).

- [ ] **Step 3: Implement `doember.apply`**

The September files' own name is the first field of their `[Rank]`, as `engine_dump.ordo_title` reads it: take it from the dumped office (`dumps["tempora"]` office dicts carry `file` and the rank; check `load_office`'s output and add `rank` there if it is not given) or, failing that, read it with `engine_dump.pl --part feriae`'s `title` for those files. Retitle a tempora office when that name contains `Quattuor Temporum` and its current title does not; English from `doordo.season_english` (it gives "Ember Wednesday of September"). The list office: `Office(part=<tempora part>, key="quattuor-tempora", title="Quattuor Tempora" / "The Ember days", untitled=False)`, one hour, one section, a heading-less rubric line per season, in this wording (Latin / English), each `line.ref = (dobreviary.office_label(<that season's Ember Wednesday office>), c)`:

```
Tempore Adventus: Feria IV, VI et Sabbato post Dominicam III Adventus.
  In Advent: the Wednesday, Friday and Saturday after the Third Sunday of Advent.
Tempore Quadragesimæ: Feria IV, VI et Sabbato post Dominicam I Quadragesimæ.
  In Lent: the Wednesday, Friday and Saturday after the First Sunday of Lent.
Infra octavam Pentecostes: Feria IV, VI et Sabbato.
  In the octave of Pentecost: the Wednesday, Friday and Saturday.
Mense Septembri: Feria IV, VI et Sabbato hebdomadæ III Septembris.
  In September: the Wednesday, Friday and Saturday of the third week of September.
```

A season whose Ember Wednesday the book does not print keeps its line without a `ref`. Insert the office before the first tempora office and move `part_start` to it. Call it in `gather` right after `doferiae.apply`. `section.as_it_is = True` on its section.

- [ ] **Step 4: Run the tests to see them pass**

Run: `python -m unittest tests.test_diurnal.EmberDays -v`
Expected: 2 tests OK.

- [ ] **Step 5: Commit**

```bash
git add tests/__init__.py tests/test_diurnal.py doember.py dobreviary.py build-exe.py CLAUDE.md
git commit -m "The Ember days: September's by name, a list at the head of the Proper of the Season"
```

---

### Task 2: The frames in the Psalter

**Files:**
- Create: `doframes.py`
- Modify: `dobreviary.py` (`gather`, the `psalterium` branch)
- Test: `tests/test_diurnal.py` (`class Frames`)

**Interfaces:**
- Consumes: `dopsalter.ordinary_offices(part, renders, fixed, langs, family) -> list[Office]` (keys `ordo-Laudes`, `ordo-Prima`, `ordo-Tertia`, `ordo-Sexta`, `ordo-Nona`, `ordo-Vespera`); its sections are found by their heading line's text: `Incipit`, `Psalmus 66` (a rubric line, not a heading), `Hymnus`, `Canticum: Benedictus` / `Canticum: Magnificat` (the rubric section) followed by the canticle section (first line the rubric `Ant.`), `Conclusio`.
- Produces: `doframes.add_frames(psalter: list[Office], ordinary: list[Office]) -> None` (changes the psalter offices `psalter-0` .. `psalter-6` in place).

- [ ] **Step 1: Write the failing tests**

```python
def lines(hour, c=0):
    return [l.text.strip() for s in hour.sections for l in s.columns[c] if not l.is_blank]

def hour(o, key):
    return next(h for h in o.hours if h.key == key)

def test_every_hour_opens_with_the_one_line(self):
    for wd in range(7):
        for hk in ("Laudes", "Prima", "Tertia", "Sexta", "Nona", "Vespera"):
            first = lines(hour(office(MON, "psalter-%d" % wd), hk))[0]
            self.assertTrue(first.startswith("℣. Deus ✠ in adiutórium meum inténde"), (wd, hk, first))

def test_opening_is_the_line_alone(self):
    text = lines(hour(office(MON, "psalter-1"), "Laudes"))
    self.assertNotIn("℟. Dómine, ad adiuvándum me festína.", text)

def test_little_hours_hymn_follows(self):
    self.assertEqual(lines(hour(office(MON, "psalter-1"), "Tertia"))[1:3], ["Hymnus", "Nunc, Sancte, nobis, Spíritus,"])

def test_psalm_66_at_lauds(self):
    self.assertTrue(any(t.startswith("Psalmus 66") for t in lines(hour(office(MON, "psalter-3"), "Laudes"))))

def test_gospel_canticles(self):
    self.assertTrue(any(t.startswith("1:68 Benedíctus") for t in lines(hour(office(MON, "psalter-2"), "Laudes"))))
    # Sunday Vespers: no Magnificat section of its own in the Psalter; the frame gives it
    self.assertTrue(any(t.startswith("1:46 Magníficat") for t in lines(hour(office(MON, "psalter-0"), "Vespera"))))

def test_conclusion_on_sunday_only(self):
    self.assertIn("Conclusio", lines(hour(office(MON, "psalter-0"), "Laudes")))
    self.assertNotIn("Conclusio", lines(hour(office(MON, "psalter-4"), "Laudes")))
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -m unittest tests.test_diurnal.Frames -v`
Expected: FAIL (the Psalter's Lauds begins with `Psalmi`).

- [ ] **Step 3: Implement `doframes.add_frames`**

For each psalter office's hour whose key has an `ordo-<key>` office: insert at the front a one-line section, the Incipit section's first non-heading line in each column (`℣. Deus ✠ in adiutórium meum inténde.` / its English); for Prime, Terce, Sext and None, when the hour has no `Hymnus` section, the Ordinary's `Hymnus` section after it; at Lauds the `Psalmus 66` section after those. At Lauds and Vespers: if the hour has a `Canticum: Benedictus` / `Canticum: Magnificat` section, append after it a copy of the Ordinary's canticle section without its rubric-only `Ant.` lines (the day's antiphon is above); else insert the Ordinary's two canticle sections (rubric and canticle, as they are) after the hour's `Capitulum …` section. For `psalter-0` only, append the Ordinary's `Conclusio` section at the end of each hour. Copy every section (`copy.copy` with new column lists), never share. Call it in `gather`'s `psalterium` branch with `dopsalter.ordinary_offices(PARTS["ordinarium"], renders, dumps["fixed"], langs, family_of(version))`.

- [ ] **Step 4: Run the tests to see them pass**

Run: `python -m unittest tests.test_diurnal.Frames -v`
Expected: 6 tests OK.

- [ ] **Step 5: Commit**

```bash
git add doframes.py dobreviary.py tests/test_diurnal.py
git commit -m "The Psalter: each Hour's opening line, the Little Hours' hymns, Psalm 66, the Gospel canticles; the conclusion on Sunday"
```

---

### Task 3: Terce, Sext and None per hebdomadam

**Files:**
- Modify: `doframes.py`, `dobreviary.py` (`gather`, after `add_frames`)
- Test: `tests/test_diurnal.py` (`class PerHebdomadam`; adds a second fixture `ROMAN`: Rubrics 1960, Latin / English, parts `psalterium,ordinarium`)

**Interfaces:**
- Consumes: `add_frames` output (the merged Hours carry their frames).
- Produces: `doframes.per_hebdomadam(psalter: list[Office], part: Part, two: bool, english: tuple[bool, bool]) -> list[Office]`; the new office's key `"psalter-hebdomada"`, title `"Ad Tertiam, Sextam et Nonam per hebdomadam"` / `"Terce, Sext and None through the week"`.

- [ ] **Step 1: Write the failing tests**

```python
def test_merged_after_monday(self):
    keys = [o.key for o in MON if o.part.key == "psalterium"]
    self.assertEqual(keys.index("psalter-hebdomada"), keys.index("psalter-1") + 1)
    merged = office(MON, "psalter-hebdomada")
    self.assertEqual([h.key for h in merged.hours], ["Tertia", "Sexta", "Nona"])

def test_tuesday_to_saturday_point_to_it(self):
    for wd in range(2, 7):
        o = office(MON, "psalter-%d" % wd)
        self.assertFalse(any(h.key in ("Sexta", "Nona") for h in o.hours))
        pointer = [l for h in o.hours if h.key == "Tertia" for s in h.sections for l in s.columns[0]
                   if getattr(l, "ref", None)]
        self.assertEqual(len(pointer), 1)
        self.assertEqual(pointer[0].ref[0], dobreviary.office_label(office(MON, "psalter-hebdomada")))

def test_sunday_and_monday_keep_theirs(self):
    for wd in (0, 1):
        self.assertEqual({"Tertia", "Sexta", "Nona"} <= {h.key for h in office(MON, "psalter-%d" % wd).hours}, True)

def test_roman_unchanged(self):
    self.assertFalse(any(o.key == "psalter-hebdomada" for o in ROMAN))
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -m unittest tests.test_diurnal.PerHebdomadam -v`
Expected: FAIL (no `psalter-hebdomada`).

- [ ] **Step 3: Implement `doframes.per_hebdomadam`**

For each of `Tertia`, `Sexta`, `Nona`: if `psalter-2` .. `psalter-6` all have it and their sections' line texts (every column) are equal, move Tuesday's into the new office and drop it from the five days. If at least one Hour merged: the new `Office(part=part, key="psalter-hebdomada", title=…, title2=…)` (English-first books swap them, as `gather` does for the part's other offices) is inserted after `psalter-1`; in each of Tuesday-Saturday, where its Terce stood, an hour `Hour(key="Tertia", heading="Ad Tertiam, Sextam et Nonam")` holding one `as_it_is` section of one rubric line per column, `Ad Tertiam, Sextam et Nonam, ut per hebdomadam` / `Terce, Sext and None, as through the week`, with `ref = (dobreviary.office_label(new_office), c)`. Return the new list. Only the Hours that merged are named in that line and in the title (a version merging Terce only says so).

- [ ] **Step 4: Run the tests to see them pass**

Run: `python -m unittest tests.test_diurnal.PerHebdomadam -v`
Expected: 4 tests OK.

- [ ] **Step 5: Commit**

```bash
git add doframes.py dobreviary.py tests/test_diurnal.py
git commit -m "Terce, Sext and None printed once per hebdomadam where Tuesday to Saturday's are one"
```

---

### Task 4: Commemorationes Feriarum

**Files:**
- Modify: `doferiae.py` (`apply`: the table; notes; delete `shorten`, `_items`, `_key`'s now-unused callers, `WEEK_ANT`, `_rest`, `_own_antiphon`, the weekly and per-feria block code), `dobreviary.py` (`finish`: drop the `doferiae.shorten` call), `README.md` (the commemoration section's *In the Proper of the Season* bullet, its `doferiae.shorten` paragraph and the uncommitted *By the week* paragraph become the table's description)
- Note: the working tree holds the uncommitted weekly-block version of `doferiae.py` and its README paragraph (2026-12-16); this task replaces both, so they are never committed as they are.
- Test: `tests/test_diurnal.py` (`class Table`)

**Interfaces:**
- Consumes: the merged feria dump (`doferiae.merge`), unchanged; `anchor(file)`, `_week_of(file)`, `_week(office, title)`, `_date_words`, `_strip_first`, `prune` as now.
- Produces: the table office, key `"feriae-tabula"`, title `"Commemorationes Feriarum"` / `"The commemorations of the ferias"`, last of the tempora part; each week's first line marked `anchor(<week> + "-tabula")` (week as `_week_of`: `"Tempora/Adv1"`); a dated row's first line marked `anchor(<feria file> + "@" + <dates joined by ",">)`; `apply` returns `(rows, notes)`.

- [ ] **Step 1: Write the failing tests**

```python
def test_table_ends_the_proper_of_the_season(self):
    season = [o for o in MON if o.part.key == "tempora"]
    self.assertEqual(season[-1].key, "feriae-tabula")

def test_no_scattered_blocks(self):
    self.assertFalse(any(getattr(h, "feria_block", False) for o in MON for h in o.hours))

def test_a_week_has_its_weekdays_antiphons(self):
    text = " ".join(l.text for h in office(MON, "feriae-tabula").hours for s in h.sections for l in s.columns[0])
    self.assertIn("Hebdomada II Adventus", text)
    self.assertIn("Ecce in núbibus", text)  # an antiphon of a weekday of that week (check the dump for the exact one)

def test_notes_point_into_the_table(self):
    marks = {m for h in office(MON, "feriae-tabula").hours for s in h.sections for c in s.columns
             for l in c for m in (getattr(l, "marks", None) or ())}
    refs = [l.ref[0] for o in MON if o.part.key == "sancti" for h in o.hours for s in h.sections
            if getattr(s, "as_it_is", False) for l in s.columns[0] if getattr(l, "ref", None)]
    self.assertTrue(refs)
    self.assertTrue(set(refs) <= marks)

def test_o_antiphon_date_has_its_row(self):  # Review Focus 3
    note = [l for h in office(MON, "Sancti/12-21").hours for s in h.sections if getattr(s, "as_it_is", False)
            for l in s.columns[0] if getattr(l, "ref", None)]
    self.assertTrue(any("@" in l.ref[0] for l in note))

def test_saints_only_book_has_no_dangling_page(self):  # Review Focus 4
    offs = gathered("Monastic - 1963", "Latin", "English-Coverdale", ["sancti"])
    for o in offs:
        for h in o.hours:
            for s in h.sections:
                if getattr(s, "as_it_is", False):
                    self.assertFalse(any(getattr(l, "ref", None) for c in s.columns for l in c))
```

(The exact antiphon in `test_a_week_has_its_weekdays_antiphons`: read it from `doferiae.merge` output for `Tempora/Adv2-1` Laudes before writing the test.)

- [ ] **Step 2: Run them to see them fail**

Run: `python -m unittest tests.test_diurnal.Table -v`
Expected: FAIL (no `feriae-tabula`; `feria_block` hours exist).

- [ ] **Step 3: Implement the table in `doferiae.apply`**

From the parsed commemorations (as `apply` parses them now: per feria, per Hour, `(section, dates)` variants), build one office after the last tempora office. Group the ferias by week (`_week_of`), weeks in book order, under a season heading line where the season changes (Advent; Lent; Passiontide; September; Rogations — from the week's file stem). Per week one `as_it_is` section, both columns:

- heading line: the week's name (`_week(office, title)`'s Latin / English, without "Feria"), its first line marked `anchor(week + "-tabula")`;
- per feria (weekday order), per variant: a rubric line with the weekday's name (and the variant's `_date_words` when more than one), then `Ad Laudes` / `Ad Vesperas` each followed by the antiphon line(s), and, where that feria's versicle or prayer differs from the week's common one, its versicle and prayer lines; before 1960 the Matins line as now (`Lectio … Festi est Lectio I hujus Feriæ`, ref to the feria's `office_label`);
- after the weekdays, the week's common versicle and prayer per Hour (the one most ferias of the week share, two at least; as now), under `Ad Laudes` / `Ad Vesperas`.

Texts come from the parsed sections' lines (antiphon lines start with `Ant.`; the versicle is the `℣`/`℟` pair; the prayer is `Orémus` and what follows), so nothing is retyped. The notes: a week line points to `anchor(week + "-tabula")`; a feria that has more than one variant gets, besides its week, a line by its own name and dates pointing to that row's mark. Remove the per-feria and weekly blocks, `shorten` and its call in `finish`. `prune` keeps working (it drops refs to marks not in the volume).

- [ ] **Step 4: Run the tests to see them pass**

Run: `python -m unittest tests.test_diurnal.Table -v`
Expected: 6 tests OK.

- [ ] **Step 5: Commit**

```bash
git add doferiae.py dobreviary.py tests/test_diurnal.py
git commit -m "The ferias' commemorations in one table at the end of the Proper of the Season"
```

---

### Task 5: The whole book: checks, measures, English first, README

**Files:**
- Modify: `tests/test_diurnal.py` (`class EnglishFirst`), the notes checker `scratchpad/check_fer.py` (now: notes' pages hold the table's week), `README.md`

- [ ] **Step 1: Write the failing English-first test** (Review Focus 5)

```python
def test_english_first_columns(self):
    offs = gathered("Monastic - 1963", "English-Coverdale", "Latin", ["tempora", "psalterium", "ordinarium"])
    first = [l.text for s in hour(office(offs, "psalter-1"), "Laudes").sections[:1] for l in s.columns[0]]
    self.assertTrue(first[0].startswith("℣. O God"))
    self.assertEqual(office(offs, "quattuor-tempora").title, "The Ember days")
    self.assertEqual(office(offs, "feriae-tabula").title, "The commemorations of the ferias")
```

- [ ] **Step 2: Run the whole test module**

Run: `python -m unittest tests.test_diurnal -v`
Expected: all OK (fix what fails in the owning task's code).

- [ ] **Step 3: Build the user's diurnal and the references books, and check them**

Run, with `LOCALAPPDATA` at the scratch folder: the user's diurnal (the `dobreviary.py` command from the 2026-12-16 session, Half letter, Bookman 9 pt as the user's latest settings `size 9.0`, spacing 80, `--full-texts --responsories full --no-alternatives`, custom PDFs, parts as saved); a 1960 `tempora,sancti,psalterium,ordinarium` book with references on; its `--no-mirror` twin.
Expected: `tools/audit_references.py` PROBLEMS 0 on each; `tools/audit_sides.py` PROBLEMS 0 on the 1960 pair; the notes checker problems 0.

- [ ] **Step 4: Measure and record**

Pages of the user's diurnal before (the same command on `git stash`ed code, or the user's `… 16.pdf` at 755 pages if the settings match) and after, by part (the Psalter and the Proper of the Season); write the README section *Fewer page turns in the Diurnal* with those numbers, the turns per Hour before and after, and the four changes.

- [ ] **Step 5: Update the app and commit**

Run: `python build-exe.py --quick`, then the self-test (`dist\DivinumOfficium\DivinumOfficium.exe --selftest` with `LOCALAPPDATA` at scratch).
Expected: `selftest: PASSED`.

```bash
git add tests/test_diurnal.py README.md
git commit -m "Fewer page turns in the Diurnal: checked, measured"
```
