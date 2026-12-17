"""Fewer page turns in the Diurnal (docs/superpowers/specs/2026-12-16-diurnal-page-turning-design.md):
the Ember days, the Psalter's frames, Terce/Sext/None per hebdomadam, the
commemorations of the ferias in one table -- on the builder's own offices.

    python -m unittest tests.test_diurnal -v

The engine's text (gather_text, about a minute a book) is kept between runs
in the temporary folder, renewed when engine_dump.pl or the corrections to
the data change; gather() itself, the code under test, runs every time.
"""
import copy
import hashlib
import os
import pickle
import re
import sys
import tempfile
import unittest

# Never the user's own settings (%LOCALAPPDATA%\DivinumOfficium).
os.environ["LOCALAPPDATA"] = os.path.join(tempfile.gettempdir(), "do-tests-localappdata")
os.makedirs(os.environ["LOCALAPPDATA"], exist_ok=True)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import dobreviary  # noqa: E402
import dopdf  # noqa: E402

CACHE = os.path.join(tempfile.gettempdir(), "do-tests-cache")
MON = ROMAN = None


def _text(version, lang1, lang2, parts):
    """(dumps, renders) of the engine for these parts, from the cache if it is current."""
    stamp = hashlib.sha1()
    for name in ("engine_dump.pl", "data-fixes.txt", "dopsalter.py"):
        with open(os.path.join(HERE, name), "rb") as fh:
            stamp.update(fh.read())
    key = hashlib.sha1(repr((version, lang1, lang2, sorted(parts), stamp.hexdigest())).encode()).hexdigest()
    path = os.path.join(CACHE, key + ".pkl")
    if os.path.isfile(path):
        with open(path, "rb") as fh:
            return pickle.load(fh)
    web, perl = dopdf._default_paths()
    text = dobreviary.gather_text(parts, version, lang1, lang2, perl, dobreviary._default_dumper(), web,
                                  tempfile.mkdtemp(prefix="do-tests-"), perl_libs=dopdf._default_libs(perl))
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "wb") as fh:
        pickle.dump(text, fh)
    return text


def gathered(version, lang1, lang2, parts):
    """The offices of these parts, as dobreviary.gather makes them."""
    dumps, renders = _text(version, lang1, lang2, parts)
    return dobreviary.gather(parts, version, lang1, lang2, dumps, renders)


def office(offices, key_or_file):
    """The office with this key, or printed from this file ("Tempora/093-3")."""
    return next(o for o in offices if key_or_file in (o.key, o.file))


def setUpModule():
    global MON, ROMAN
    MON = gathered("Monastic - 1963", "Latin", "English-Coverdale",
                   ["tempora", "sancti", "ordinarium", "psalterium"])
    ROMAN = gathered("Rubrics 1960 - 1960", "Latin", "English", ["psalterium", "ordinarium"])


class EmberDays(unittest.TestCase):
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


def lines(hour, c=0):
    """An hour's printed lines in one column, their text, blank lines left out."""
    return [l.text.strip() for s in hour.sections for l in s.columns[c] if not l.is_blank]


def hour(o, key):
    return next(h for h in o.hours if h.key == key)


class Frames(unittest.TestCase):
    def test_every_hour_opens_with_the_one_line(self):
        # Each Hour a day prints itself (Tuesday's to Saturday's Terce, Sext
        # and None are a line pointing to the week's: PerHebdomadam), and the
        # week's own.
        for key in ["psalter-%d" % wd for wd in range(7)] + ["psalter-hebdomada"]:
            for h in office(MON, key).hours:
                if h.key not in ("Laudes", "Prima", "Tertia", "Sexta", "Nona", "Vespera"):
                    continue
                if any(getattr(s, "as_it_is", False) for s in h.sections):
                    continue  # the line pointing to the week's
                first = lines(h)[0]
                self.assertTrue(first.startswith("℣. Deus ✠ in adiutórium meum inténde"), (key, h.key, first))

    def test_opening_is_the_line_alone(self):
        text = lines(hour(office(MON, "psalter-1"), "Laudes"))
        self.assertNotIn("℟. Dómine, ad adiuvándum me festína.", text)

    def test_little_hours_hymn_follows(self):
        self.assertEqual(lines(hour(office(MON, "psalter-1"), "Tertia"))[1:3],
                         ["Hymnus", "Nunc, Sancte, nobis, Spíritus,"])

    def test_psalm_66_at_lauds(self):
        self.assertTrue(any(t.startswith("Psalmus 66") for t in lines(hour(office(MON, "psalter-3"), "Laudes"))))

    def test_gospel_canticles(self):
        self.assertTrue(any(t.startswith("1:68 Benedíctus") for t in lines(hour(office(MON, "psalter-2"), "Laudes"))))
        # Sunday Vespers: no Magnificat section of its own in the Psalter; the frame gives it
        self.assertTrue(any(t.startswith("1:46 Magníficat") for t in lines(hour(office(MON, "psalter-0"), "Vespera"))))

    def test_conclusion_on_sunday_only(self):
        self.assertIn("Conclusio", lines(hour(office(MON, "psalter-0"), "Laudes")))
        self.assertNotIn("Conclusio", lines(hour(office(MON, "psalter-4"), "Laudes")))


class PerHebdomadam(unittest.TestCase):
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
            self.assertTrue({"Tertia", "Sexta", "Nona"} <= {h.key for h in office(MON, "psalter-%d" % wd).hours})

    def test_roman_unchanged(self):
        self.assertFalse(any(o.key == "psalter-hebdomada" for o in ROMAN))
        for wd in range(2, 7):
            self.assertTrue({"Tertia", "Sexta", "Nona"} <= {h.key for h in office(ROMAN, "psalter-%d" % wd).hours})


def note_refs(offices, key_or_file=None):
    """The labels the feasts' notes of the feria give pages of (one feast's, or all)."""
    return [l.ref[0] for o in offices if o.part.key == "sancti" and key_or_file in (None, o.key, o.file)
            for h in o.hours for s in h.sections if getattr(s, "as_it_is", False)
            for l in s.columns[0] if getattr(l, "ref", None)]


class Table(unittest.TestCase):
    def table(self):
        return office(MON, "feriae-tabula")

    def text(self):
        return " ".join(l.text for h in self.table().hours for s in h.sections for l in s.columns[0])

    def test_table_ends_the_proper_of_the_season(self):
        season = [o for o in MON if o.part.key == "tempora"]
        self.assertEqual(season[-1].key, "feriae-tabula")

    def test_no_scattered_blocks(self):
        self.assertFalse(any(getattr(h, "feria_block", False) for o in MON for h in o.hours))

    def test_a_week_has_its_weekdays_antiphons(self):
        self.assertIn("Hebdomada II Adventus", self.text())
        self.assertIn("De cælo véniet * Dominátor Dóminus", self.text())  # Monday of that week, at Lauds

    def test_notes_point_into_the_table(self):
        marks = {m for h in self.table().hours for s in h.sections for c in s.columns
                 for l in c for m in (getattr(l, "marks", None) or ())}
        refs = note_refs(MON)
        self.assertTrue(refs)
        self.assertTrue(set(refs) <= marks, set(refs) - marks)

    def test_o_antiphon_date_has_its_row(self):  # Review Focus 3
        # A date's own row is labelled by the feria and its dates ("...-12-21").
        self.assertTrue(any(r.endswith("12-21") for r in note_refs(MON, "Sancti/12-21")))

    def test_weekdays_by_numeral(self):
        """ "Feria II" throughout, as the Psalter's days: never "Feria Secunda"."""
        rows = [l.text for h in self.table().hours for s in h.sections for l in s.columns[0]]
        self.assertFalse([r for r in rows if re.match(r"^Feria (Secunda|Tertia|Quarta|Quinta|Sexta)\b", r)])

    def test_english_week_headings(self):
        heads = [s.columns[1][0].text for h in self.table().hours for s in h.sections]
        self.assertIn("The 2nd week of Advent", heads)
        self.assertFalse([x for x in heads if x.startswith("Of ")])

    def test_saints_only_book_has_no_dangling_page(self):  # Review Focus 4
        offs = gathered("Monastic - 1963", "Latin", "English-Coverdale", ["sancti"])
        dobreviary.doferiae.prune(offs)
        self.assertEqual(note_refs(offs), [])


class Books(unittest.TestCase):
    """The final review's findings: the Matins book, and a volume."""

    def test_table_in_the_diurnal_only(self):
        # Its antiphons are of Lauds and Vespers, and the notes that give its
        # pages are in the Diurnal: the Matins book has nothing to look up there.
        def keys(book):
            return {o.key for o in dobreviary.book_offices(MON, book)}
        self.assertIn("feriae-tabula", keys("diurnal"))
        self.assertNotIn("feriae-tabula", keys("matins"))

    def test_a_volume_gives_no_page_it_does_not_print(self):
        # A volume of Advent to Lent (with the Saints and the Psalter): the
        # Ember list names Pentecost's and September's without a page.
        season = [o for o in MON if o.part.key == "tempora"]
        cut = next(i for i, o in enumerate(season) if "Pasc" in (o.file or ""))
        later = {id(o) for o in season[cut:]}
        vol = copy.deepcopy([o for o in MON if id(o) not in later])
        dobreviary.doferiae.prune(vol)
        here = {dobreviary.office_label(o) for o in vol} | {
            m for o in vol for h in o.hours for s in h.sections for c in s.columns for l in c
            for m in (getattr(l, "marks", None) or ())}
        dangling = [l.ref[0] for o in vol for h in o.hours for s in h.sections
                    if getattr(s, "as_it_is", False) for c in s.columns for l in c
                    if getattr(l, "ref", None) and l.ref[0] not in here]
        self.assertEqual(dangling, [])


class Before1955(unittest.TestCase):
    def test_opening_is_the_versicle_not_the_silent_pater(self):
        # Before 1955 the Ordinary's opening begins with the Pater noster and
        # Ave said silently: the frame's one line is still "Deus in adiutorium".
        offs = gathered("Divino Afflatu - 1954", "Latin", "English", ["psalterium", "ordinarium"])
        first = hour(office(offs, "psalter-1"), "Laudes").sections[0]
        self.assertTrue(first.columns[0][0].text.startswith("℣. Deus"), first.columns[0][0].text[:40])
        self.assertTrue(first.columns[1][0].text.startswith("℣. O God"), first.columns[1][0].text[:40])


class TableEnglish(unittest.TestCase):
    def test_no_latin_weekday_in_the_english_column(self):
        # Divino Afflatu's Rogation Wednesday (the Vigil of the Ascension) has
        # no weekday in its English title: its row is "Wednesday" still.
        # Reduced 1955's is "Feria in Rogationibus in Vigilia Ascensionis".
        for v in ("Divino Afflatu - 1954", "Reduced - 1955"):
            offs = gathered(v, "Latin", "English", ["tempora", "sancti", "ordinarium", "psalterium"])
            t = office(offs, "feriae-tabula")
            english = [l.text for h in t.hours for s in h.sections for l in s.columns[1]]
            english += [l.text for o in offs if o.part.key == "sancti" for h in o.hours for s in h.sections
                        if getattr(s, "as_it_is", False) for l in s.columns[1] if getattr(l, "ref", None)]
            self.assertFalse([x for x in english if re.match(r"^(Feria|Sabbato)\b", x)], v)


class EnglishFirst(unittest.TestCase):  # Review Focus 5
    def test_english_first_columns(self):
        offs = gathered("Monastic - 1963", "English-Coverdale", "Latin", ["tempora", "psalterium", "ordinarium"])
        first = [l.text for s in hour(office(offs, "psalter-1"), "Laudes").sections[:1] for l in s.columns[0]]
        self.assertTrue(first[0].startswith("℣. O God"), first)
        self.assertEqual(office(offs, "quattuor-tempora").title, "The Ember days")
        self.assertEqual(office(offs, "feriae-tabula").title, "The commemorations of the ferias")
        self.assertEqual(office(offs, "Tempora/093-3").title, "Ember Wednesday of September")
        self.assertEqual(office(offs, "psalter-hebdomada").title, "Terce, Sext and None through the week")


if __name__ == "__main__":
    unittest.main()
