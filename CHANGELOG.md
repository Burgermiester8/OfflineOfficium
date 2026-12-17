# Changelog

What changed in each release, newest first. The README has the details and
the measurements.

## 2026.12.17

**Fewer page turns in the Breviary Builder**

- **Each Hour in the Psalter as it is said.** It opens with *Deus, in
  adiutórium* alone; Prime, Terce, Sext and None have their hymn, Lauds
  Psalm 66, Lauds and Vespers the Benedictus and Magnificat; the conclusion
  on Sunday. No turning to the Ordinary.
- **Terce, Sext and None through the week.** Where Tuesday's to Saturday's
  are the same (the monastic books, the Roman before 1911), they are printed
  once, after Monday, and each day gives their page.
- **The commemorations of the ferias in one table**, at the end of the
  Proper of the Season, by week and in full; each feast's note gives the
  page of its week (and of 21 December's own row). It replaces the
  commemorations printed with each feria.
- **The Ember days.** September's are named as Ember days, and the Proper of
  the Season opens with a list of the four, each with its page.

The Monastic diurnal at 9 pt is 17 pages longer (759 to 776).

## 2026.12.16

**New in the Breviary Builder**

- **The commemoration of the feria.** Each feria of Advent, Lent, the Ember
  days and the Rogations that a feast can fall on now gives its
  commemoration at Lauds and Vespers (and before 1960 the lesson at Matins),
  and each such feast in the Proper of the Saints notes it, with the page
  of each week it can meet. In every version, as the engine has it.
- **Shorter commemorations.** Their antiphon, versicle and prayer, where the
  book prints them before, are given by their first words and that page,
  even with every other text in full (the Monastic diurnal: 16 pages fewer).

**Fixed**

- The time estimate counts the reading of the ferias' commemorations.

## 2026.11.28

**Fixed**

- The Canticle of Anna (Wednesday Lauds) is headed *1 Reg 2:1-10* (*1 Sam
  2:1-10* in English) instead of *3 Reg 2:1-16*, and its lines carry their
  true verse numbers, in Latin and English alike.

## 2026.11.18

**New in the Breviary Builder**

- **How to Use This Breviary**, a first page: what the book holds, finding
  the day's Office, saying an Hour, examples and the signs, with this book's
  pages.
- **An Ordo of one year** (unticked; the year beside *Responsories*): every
  day's Office, class, colour, commemorations and page.
- **Indexes** at the end: psalms and canticles, hymns, feasts, with pages.
- **On Indulgences** (unticked): the teaching, the kinds and conditions, the
  texts of the book that carry one with their pages, and the documents.
- **Pages in the Calendar** for each feast.
- **The Psalter's running head in both languages** (*Feria III · Tuesday*).
- **A truer page estimate**: it now counts the version, *New page for each
  office*, the contents and the typeface (within 2% of six measured books).

**Fixed**

- The Breviary Builder window could hang on opening, its scroll bars
  appearing and disappearing in turn.

## 2026.11.16

**New in the Breviary Builder**

- **Tables**, a part of its own: the moveable feasts for 101 years (Golden
  Number, Epact, Indiction, Dominical Letter and the feasts), the tables of
  Occurrence and Concurrence (Monastic 1963), and a Calendar of the feasts
  with their class, Dominical Letter and Epact.

**Fixed**

- The antiphons of the Common of the Seasons now show their psalm or
  canticle (*Ps. 20, 21*, *Cant. Isaiæ, Oseæ, Sophoniæ*), as in the Psalter.
- The months of the Calendar follow one another instead of each starting a
  new page, even with *New page for each office*.

## 2026.11.13

**New in the Breviary Builder**

- **Latin on the outside of each page.** The first language stands at the
  outer edge of both pages and the second by the binding. A box in the Page
  options turns it off.
- **A rule between the two languages**, in the rubric colour. Its own box.
- **The Common of the Saints by families.** 16 Commons instead of 50 in the
  Monastic book (17 instead of 55 in 1960), with nothing printed twice.
- **Every saint points to its Common, with the page.** St Luke and Sts Simon
  and Jude had none.
- **The Office of the Dead**, as a part of its own that can be ticked,
  unticked and moved.
- **A table of invitatories in the Ordinary:** each weekday's, each season's
  and each Common's.
- **Matins responsories:** in full after each lesson, or the repeated ones by
  their first words and page, whatever *Print a repeated text once* says.
- **Christ the King** is in the Proper of the Season.

**Fixed**

- The line under the running head no longer touches the text at a tight
  spacing.
- Monastic and Cistercian feasts printed a leftover Roman fourth or ninth
  lesson, the same text as the lessons after it (115 offices).
- Coverdale psalter: verses in five psalms (13, 48, 51, 100, 138) were beside
  the wrong Latin line; three verses of Psalm 13 were missing; two Latin
  lines with no Coverdale now have the Douay's.
- Canticles: *wails* for *walls* (Isaias 62:6), two verses with the wrong
  chapter number, and half a verse the canticle does not have.
- A long title in the Contents overprinted the line under it.
- The Office of the Dead's running head showed the hour of the part before.
- The window's estimate of the time was far too short.

**For checking a book**

- `tools/audit_sides.py`: which side each language is on, page by page.
- `tools/audit_psalms.py`: every skipped or repeated verse number in the
  psalms. No Latin verse is missing.

A book with the first language outside takes two to three times as long to
make as one without.

## 2026.10.24

- Breviaries print as a bound book should: page 1 is a right-hand page, the
  page numbers on the outer edge, the wide margin on the binding side.
- Every *The rest as in* note gives the page to turn to.
- Each feast of the Proper of the Saints shows its date, above its title and
  in the running head.
- A **Book** choice: the whole breviary, Matins alone, a Diurnal, or both as
  two books.

## 2026.10.11

- The Calendar shows each day's liturgical colour, and the headings of the
  Propers are printed in the day's colour (a box turns this off).
- Three new book sizes: Crown Quarto, Executive and US Trade.
- The texts of all fifteen versions checked and corrected: three lessons of
  St Augustine restored, garbled passages settled from printed breviaries.

## 2026.10.07.2

- Windows stay above the taskbar, and the PDF and breviary windows scroll on
  small screens.

## 2026.10.07

- The first release: the Office, the Mass, PDFs and printable breviaries,
  all offline. The app can update itself (*Check for updates*).
