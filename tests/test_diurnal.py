"""Fewer page turns in the Diurnal (docs/superpowers/specs/2026-12-16-diurnal-page-turning-design.md):
the Ember days, the Psalter's frames, Terce/Sext/None per hebdomadam, the
commemorations of the ferias in one table -- on the builder's own offices.

    python -m unittest tests.test_diurnal -v

The engine's text (gather_text, about a minute a book) is kept between runs
in the temporary folder, renewed when engine_dump.pl or the corrections to
the data change; gather() itself, the code under test, runs every time.
"""
import hashlib
import os
import pickle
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
    global MON
    MON = gathered("Monastic - 1963", "Latin", "English-Coverdale",
                   ["tempora", "sancti", "ordinarium", "psalterium"])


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


if __name__ == "__main__":
    unittest.main()
