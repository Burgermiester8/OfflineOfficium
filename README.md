# Hosting Divinum Officium locally — lightweight

Notes, a working setup, and a self-contained offline app, from a hands-on dive
into the [divinum-officium](https://github.com/divinumofficium/divinum-officium)
repo. Everything below was measured on this machine (Windows 11), not inferred
from the docs.

**Just want to pray the office?** Double-click
`dist/DivinumOfficium/DivinumOfficium.exe`. Nothing to install, no network.
**Want it on paper or a tablet?** Click *Make a PDF…* in that window — anything
from one hour of one day to the whole liturgical year, in any version — or
*Make a breviary…* for the Office arranged as a book: Calendar, Ordinary,
Psalter, the Propers and Commons of the Seasons and of the Saints, and the
prayers before and after, in the order you choose.

## What the thing actually is

This matters, because it determines how light you can get:

| Part | Size | What it is |
|---|---|---|
| `web/cgi-bin/` | **0.6 MB**, 46 files | The whole program. Plain Perl CGI scripts. |
| `web/www/` | **190 MB**, 35,830 files | The breviary: 32,389 `.txt` files, 3,341 `.gabc` chant files, 7 reference PDFs, images. |

There is no database, no build step, no framework, no JS bundle. Each request
runs a Perl script that reads flat text files and prints HTML. That is why this
can be hosted so cheaply — and why "lightweight" is almost entirely a question
of *how you invoke Perl*.

## The real dependency set

The `cpanfile` is misleading if you only want to *serve* the site. Every `use`
and `require` across `web/cgi-bin/` resolves to:

- **Core Perl** — `POSIX`, `FindBin`, `File::Basename`, `Time::Local`, `Storable`,
  `JSON::PP`, `locale`, `utf8`, `Carp`, `Exporter`, `Attribute::Handlers`
- **`CGI.pm`** (+ `CGI::Cookie`, `CGI::Carp`) — not core since Perl 5.22
- **`URI`** — a hard `use` at the top of `CGI.pm`

That's it. The other cpanfile entries are not used by the web app:

- `Date::Calc`, `Date::Format`, `URL::Encode`, `Algorithm::Diff` → only
  `admin/divinum-get.pl` and `admin/divinum-replay.pl` (dev scraping/regression tools)
- `CGI::Session` → not referenced anywhere in the repo
- `Plack`, `Starman` → only needed for the persistent-server deployment (below)
- `HTML::Entities` → `CGI.pm` `require`s it lazily inside `escapeHTML`/`unescapeHTML`,
  which Divinum Officium never calls, so it never loads

Both `CGI.pm` and `URI` are **pure Perl** — no compiler needed.

## Options, by actual footprint

| Approach | New install | Notes |
|---|---|---|
| **Bundled offline app (`dist/DivinumOfficium/`)** | 242 MB, nothing installed | Everything packaged, double-click, works with no Perl/Python/Git present. |
| **Perl + CGI.pm + a small CGI server** | ~0–350 MB | Lightest that works from source. ~0.9 s/page. |
| Strawberry Perl + `plackup test_env.psgi` | ~350 MB + ~30 CPAN dists | The project's own dev path. Persistent workers, faster. |
| WSL2 + `python3 -m http.server --cgi` | ~1–2 GB | The officially documented route. Works, but it's a VM. |
| Docker (`ghcr.io/divinumofficium/divinum-officium:master`) | ~3–5 GB | Zero config, but Docker Desktop on Windows means WSL2 + a VM + a Debian image. |
| Apache + `mod_cgi` | ~50 MB + config | Works; the bundled `httpd.conf` is a stock macOS file, so you're writing config yourself. |

The docs recommend Docker first. On Windows that is the *heaviest* option by a
wide margin — it is the easiest, not the lightest.

## Three Windows gotchas

**1. `python -m http.server --cgi` cannot run `.pl` on Windows.** This is the
route the official download page recommends, and it fails here. Python's
`run_cgi` only prepends an interpreter for `.py` files; for anything else it
calls `CreateProcess` on the script directly, which Windows rejects:

```
OSError: [WinError 193] %1 is not a valid Win32 application
```

It works on macOS/Linux/Termux because those fork and `exec` the script via its
`#!/usr/bin/perl` shebang — a mechanism Windows does not have.

**2. `CGIHTTPRequestHandler` is going away.** It and the `--cgi` flag have been
deprecated since Python 3.13 and are
[pending removal in 3.15](https://docs.python.org/3/deprecations/pending-removal-in-3.15.html).
Don't build on it. `do-serve.py` here doesn't.

**3. `app.psgi` hardcodes `/var/www`.** It is written for the container, not for
local use. Use `test_env.psgi` instead — that one derives its paths from
`FindBin`, so it runs from anywhere.

## The setup in this folder

```
Divine Office/
  dist/
    DivinumOfficium/        the offline app -- double-click the .exe inside
    DivinumOfficium-Setup-<date>.exe   the installer, to give to others
    DivinumOfficium.exe     single-file variant (works, but slow to start)
  DivinumOfficium.py        windowed launcher (the app's entry point)
  docgi.py                  the CGI server, shared by the app and the CLI
  dooffice.py               gets the office text from the engine and parses it
  dopdf.py                  typesets that text into a PDF (Typst), also a CLI
  pdfdialog.py              the "Make a PDF" and "Make a breviary" windows
  dobreviary.py             arranges the Office as a book and typesets it
  dopsalter.py              the Ordinary, Psalter, seasons, Calendar and prayers
  engine_dump.pl            reads a part of the breviary through the engine
  do-serve.py               command-line server
  build-exe.py              rebuilds the app from the repo; --installer makes the Setup
  installer.iss             the Setup's script (Inno Setup 6)
  doupdate.py               updates: checks GitHub's newest release, verifies, installs
  licenses/                 the licences of the parts, installed with the app
  perl-lib/                 vendored pure-Perl CGI.pm 4.68 + URI 5.31 (0.6 MB)
  tools/engine-probe.pl     breviary-builder research: the engine's loader, standalone
  tools/audit_texts.py      audits every version's variable parts, Latin beside English
  repo/                     the shallow clone
```

### The offline app

`dist/DivinumOfficium/DivinumOfficium.exe` is a self-contained desktop build.
Double-click it: a small window appears and the server starts; *Open the
Office* (or *Open the Mass*) then opens it in your default browser -- the
app no longer opens the browser by itself at every start. This folder build
installs nothing (the Setup, below, installs a copy). No network connection is
used, except to check for updates when asked.

It carries its own Perl, so it does not depend on Git for Windows, Python, or
anything else being present. Verified by launching it with `PATH` cut down to
`C:\Windows\system32;C:\Windows` — the office, the Mass and the Ordo all
still served.

| | Folder build | Single-file build |
|---|---|---|
| Path | `dist/DivinumOfficium/` | `dist/DivinumOfficium.exe` |
| On disk | 242 MB (exe itself 2.3 MB; Typst is 50 MB of it) | 111 MB |
| Time to ready | **~2 s** | **125–149 s, every launch** |
| First page | ~0.5 s | ~0.5 s once up |

**Use the folder build.** The single-file exe is a genuine one-file
executable and it does work, but PyInstaller's onefile mode re-extracts the
entire 171 MB / 38,000-file payload to `%TEMP%` on *every* start, which costs
over two minutes each time. It is there if you need to move one file around;
it is not something to pray the office with. (It also leaves ~171 MB in
`%TEMP%\_MEI*` if killed rather than closed cleanly.)

The folder is portable — copy `dist/DivinumOfficium/` anywhere, including a
USB stick, and run the exe from there.

**Its look.** The windows are drawn in the manner of the Wii's menus: white
rounded cards on a pale ground, pill-shaped buttons that light up blue under
the pointer, the main window's four tasks as rounded tiles with line icons
(the Office, the Mass, a PDF, the breviary). There is a **light and a dark
mode**: the *☾ Dark* / *☀ Light* button in each window switches every open
window at once, title bar included, and the choice is kept
(`%LOCALAPPDATA%\DivinumOfficium\ui-settings.json`); until one is made the
app follows Windows' own setting. Tk has no rounded widgets, so `doui.py`
draws the shapes itself, pixel by pixel with soft edges, into small PNG
images (with `zlib` and `binascii` alone, as the app's bundle has no Pillow
drawing), and gives the themed widgets layouts made of them: buttons,
fields, check boxes, option buttons, cards, the progress bar and the scroll
bars. The plain Tk parts (the log, the page preview's backdrop) are coloured
by a walk over the windows. The samples of the printed page (the font
preview, the pages) stay white in either mode.

Each window is built out of sight and shown finished: placed in the middle
of the screen (a dialog over the main window), its title bar already in the
mode, then faded in over about a seventh of a second, while the main window
shows the waiting cursor. Drawn in view, the breviary window used to appear
empty in the screen's corner and fill in a widget at a time for about a
second (seen in a screen recording, October 2026); applying the theme also
made a hidden drop-down list for every combo box, which it no longer does.
The breviary window is now ready in about a quarter of a second.

**Windows stay above the taskbar.** A window is placed wholly inside the
screen's work area (the screen less the taskbar, on whichever monitor it
opens), title bar and border included. Placed by its inside alone, with a guess
of 48 px for the taskbar, the breviary window hung about 30 px below the
taskbar on a 1920×1080 screen (October 2026). On a smaller screen, such as a
1366×768 laptop or 1080p at 125% scaling, the PDF and breviary windows are too
tall to fit at all. Their choices then scroll, with the wheel or a scroll bar
that appears only when needed, and the row with *Make PDF…* stays in view
below them (`doui.ScrollArea`). Measured from the source:

| Window, screen | Result |
|---|---|
| Breviary, 1920×1080 (taskbar from 1,032 px) | 1314×922, bottom edge at 1,007 px; no scroll bars |
| Breviary, 1366×768 | 1326×708, inside; a vertical bar; the buttons in view |
| Breviary, 1280×720 | inside; both bars; the buttons in view |
| PDF, 1920×1080 and 1366×768 | inside; on the smaller, a vertical bar |

The wheel scrolls the choices, but not over the parts list, which scrolls by
itself, nor over the buttons below. The app does not declare itself DPI-aware,
so with scaling Windows gives it a smaller screen in scaled units. The calls
used for the placement (`GetMonitorInfo`, `GetWindowRect`) answer in those
same units.

If a launch misbehaves, the app writes a log to
`%LOCALAPPDATA%\DivinumOfficium\last-run.log` (a windowed app has no console,
so without that there is nothing to look at). `DivinumOfficium.exe --console`
attaches a console and prints the same lines.

### Giving it to others

```bash
python build-exe.py --installer
```

packs the folder build into one file, `dist/DivinumOfficium-Setup-<date>.exe`
(69 MB), with Inno Setup 6 (installed here; free from jrsoftware.org). It packs
the build as it stands, so update it first: `--quick --installer` does both.
It takes about a minute and a half. `app/previous/` (what `--rollback` swaps
back) is left out.

What the person who runs it gets:

- **Two clicks:** *Next* (with a box for a desktop shortcut) and *Finish*
  (with *Launch Divinum Officium*). No folder to choose and no administrator
  prompt: it installs for that Windows user, in
  `%LOCALAPPDATA%\Programs\Divinum Officium`.
- **The usual places:** a Start menu shortcut, and an entry in *Settings >
  Apps* to uninstall it. The wizard follows Windows' light or dark mode and
  shows the app's icon.
- **Updates:** a newer Setup run over an older one replaces the app whole. If
  the app is open, Setup asks for it to be closed first: the app holds a named
  mutex while it runs (`DivinumOfficiumApp`), which Setup and the uninstaller
  look for.
- **Uninstalling** removes everything Setup put there. The settings and log in
  `%LOCALAPPDATA%\DivinumOfficium` stay, as most programs leave them.
- **The licences** of the parts (the Divinum Officium texts, Perl, Typst,
  Python, Tcl/Tk) in `licenses/`.

Testing it the way someone else's PC would meet it found two faults, both
fixed:

- **Typst needed a DLL that Windows does not include.** `typst.exe` uses the
  Visual C++ runtime (`VCRUNTIME140.dll`). Most PCs have it from some other
  program (this one has the VC++ Redistributable), so it never showed here. On
  a PC without it, every PDF would have failed. A copy now goes beside
  `typst.exe`: a full build copies Python's, and `--installer` adds it to an
  older build. The installed Typst loads that copy, from its own folder.
- **An accent in the folder's path stopped the engine.** Installed under
  `...\Thérèse test\...`, the self-test failed with *officium.pl: Can't open
  kalendar C:/Users/.../Th�r�se test/...*. Perl opens files through Windows'
  ANSI functions, and the engine joins its paths from pieces of more than one
  encoding. The install folder sits under the Windows user name, so someone
  called Thérèse or José would have had an app that showed no office. The app
  now gives Perl such a folder by its short name (`THRSET~1`), which is plain
  ASCII (`docgi.perl_path`, used by the server, the engine and the breviary
  builder). Before the fix, the Office page from that folder was 5 bytes and the
  Mass an error page. After it, the Office, Mass, Ordo and front page all
  serve. Windows makes short names on its own drive by default. On a drive
  where they are turned off, such a folder would still fail.

| Check | Result |
|---|---|
| Install, silent, then again over it | 88 s and 90 s; nothing left of `app/previous/` |
| Its self-test, with `PATH` cut to `C:\Windows\system32;C:\Windows` | PASSED, 38 s |
| The same, installed under an accented folder, with the temp and settings folders accented too | PASSED |
| Setup while the app runs | stops: *Setup has detected that Divinum Officium is currently running* |
| The wizard, clicked through | *Next*, 38,717 files, *Finish* |
| Uninstall | 12 s: the folder, the shortcut and the *Apps* entry gone; the app's settings untouched |
| Windows Defender scan of the Setup | no threats |

On the other person's side:

- **SmartScreen:** the Setup is not code-signed, so Windows says *Windows
  protected your PC* the first time; *More info*, then *Run anyway*. A browser
  may also call it an uncommon download, which *Keep* answers. Only a
  code-signing certificate (paid) removes these. Smart App Control, which is
  on in some freshly installed Windows 11 PCs, blocks unsigned programs with no
  *Run anyway* at all.
- **Windows:** 64-bit Windows 10 or 11. Setup also allows Windows on Arm
  (which runs x64 programs by emulation), untested. There is no Mac version.
- **Sending it:** 69 MB is too large to attach to an email (Gmail takes 25 MB),
  so share a link instead. This folder is in OneDrive: right-click the Setup,
  *Share*. Or send the releases page (below), which always has the newest.

#### Updates

Installed copies update themselves from the project's GitHub releases,
<https://github.com/Burgermiester8/OfflineOfficium/releases>. To publish one:

```bash
python build-exe.py --quick --release --notes "The hymns in two columns."
```

This updates the folder build and makes the Setup. Its version is the date,
plus `.2` for a second release the same day. It then signs the Setup and
publishes it as the release `v<version>`, with two files: the Setup and
`latest.json`. The notes are what the app shows when it offers the update.
Commit and push the code first: the release's tag names the commit it is
built from (`build_exe.release_target`), which must be on GitHub, else it
stops before packing; and `--release` warns about changes not yet committed.
Until 2026-12-17 it named none, and GitHub tagged its default branch, `main`,
whatever had been built: every release from v2026.11.16 was tagged on
`main`'s `ac7cc08` (their "Source code" the older code). Each was moved to
the last commit before it was published, which has its entry in the
changelog: v2026.11.16 `8c9ded5`, v2026.11.18 `35ab32c`, v2026.11.28
`50c57c2`, v2026.12.16 `871c156`, v2026.12.17 `fbc750a`; their releases and
files kept. The earlier tags were already their own (v2026.11.13 is
`ac7cc08`, `main`'s head when it was made).

In the app, under the four tiles, there is the version, *Check for updates…*,
and *Check when the app starts*. That box is off until ticked; when ticked, the
check runs at most once a day. The check reads the newest release's
`latest.json` (`releases/latest/download/latest.json`). If that release is
newer, the app asks. On *Yes* it:

1. downloads the Setup, with a progress bar and *Cancel*;
2. checks it against the signed size and SHA-256;
3. closes itself;
4. runs the Setup with `/SILENT`, which shows only its progress, replaces the
   app whole and keeps the settings;
5. reopens the app (`/relaunch=1`, in `installer.iss`).

A copy that the Setup did not install (this folder's build, a development
copy) cannot replace itself, so it is offered the download page instead.
Without a connection the check says so; nothing else in the app needs one.
From a command line, `DivinumOfficium.exe --check-update` checks and `--update`
installs, writing what they do to the log as well.

**Signed releases.** `latest.json` names the Setup with its size and SHA-256,
and carries an Ed25519 signature over those and the notes. The private key is
`%USERPROFILE%\.offline-officium\release-signing-key.txt`, outside the project
and outside OneDrive, so it never reaches git. The app has the public half
(`doupdate.PUBLIC_KEY`). It ignores a `latest.json` that key did not sign, and
it never runs a download whose size or hash differs. So someone who got into
the GitHub account still could not send a program to the installed copies.
Python's standard library has no Ed25519, so `doupdate.py` carries RFC 8032's
reference code: checked against that RFC's test vectors, about 4 ms per check.

**Keep a copy of that key file somewhere safe** (a USB stick, a password
manager). Without it no update can be published that installed copies
accept, and everyone would have to install a new Setup by hand once.
`--new-signing-key` made it and refuses to make another while it exists.

| Check | Result |
|---|---|
| RFC 8032 test vectors 1–3 | key, signature and verification right; an altered message or signature refused |
| A release signed with the key (a local test server) | accepted: *Version 2026.10.08 is available (you have 2026.10.07)* |
| The same `latest.json` with its notes changed after signing | refused: *not signed by this app's publisher* |
| Signed, but naming the wrong hash | downloaded (69 MB), refused to run, deleted |
| The whole update, in an installed 2026.10.07 | *Yes*, then the download; the app closed 3 s later; the Setup ran and the app reopened 85 s after; the files were replaced |
| The manual check, in a copy the Setup did not install | offers the download page |
| The real release, v2026.10.07, in an installed copy marked 2026.10.06 | `--update`: downloaded from GitHub, verified, installed; the Setup reopened the app, now 2026.10.07 |

The installed copy was driven through *Check when the app starts*: Tk ignores
simulated clicks, because it reads where the real pointer is. The button runs
the same code with `manual=True`, which was tested from the source.

### The code on GitHub

<https://github.com/Burgermiester8/OfflineOfficium> is public. It holds
everything in this folder except `dist/` (the releases carry the built app)
and the signing key. `repo/` is a submodule: the upstream project, at the
commit this is built against. Its local changes are the ones `datafixes.py`
writes from `data-fixes.txt`, so git ignores them there. `.gitattributes`
keeps every file byte for byte, line endings included.

To set up a working copy somewhere else, such as another PC or a cloud
session:

```bash
git clone --recurse-submodules https://github.com/Burgermiester8/OfflineOfficium.git
cd OfflineOfficium
python datafixes.py
```

A cloud session (Claude Code on the web) runs on Linux. It needs no setting
up by hand:

- **The setup.** `tools/cloud-setup.sh` runs at every session start (a
  SessionStart hook in `.claude/settings.json`; it does nothing on Windows).
  It fetches `repo/`, writes the corrections into it, installs the Linux build
  of Typst 0.15.1 and pypdf with PyMuPDF, then prints one line that the
  session reads.
- **The project's rules.** `CLAUDE.md` gives the session the rules and the
  commands.
- **Perl.** The command-line tools give a Perl other than the app's own
  `perl-lib/` (CGI.pm, which Perl has not carried since 5.22). Tested here with
  Git's Perl, which has no CGI.pm: a Vespers PDF in 2 s, the Common of the
  Saints in 7 s.

A cloud session can change the code and the data, run the engine, and make
PDFs, though with Linux's fonts, not Cambria. It cannot build the Windows app
or the Setup, and the signing key stays on this PC, so releases are made here:
pull the session's changes, then run `python build-exe.py --quick --release
--notes "…"`.

The first cloud session (8 October 2026; Python 3.13, the system's Perl
5.38) found it working as it stands:

- **The setup** printed its one line, "ready", at the session's start. Run
  again by hand, with everything already there, it takes 1.5 s.
- **`datafixes.py --check`**: 228 lines, every correction in place, in 0.6 s.
- **Vespers of 7 October 2026**: 5 pages in 2.8 s, Latin and English side by
  side, with no word from Perl. Linux's Perl lacks CGI.pm too; `perl-lib/`
  was all it needed.
- **The Common of the Saints, Monastic 1963**: 50 offices, 144 pages, in
  10.1 s. `tools/audit_references.py` verified 506 of its 506 references in
  2.1 s, with no problems.
- **Fonts.** With no Cambria, Typst sets the text in its own Libertinus
  Serif and takes ℣ and ✠ from FreeSans (544 of the 782,000 characters in the
  Common). The pages are right, but their breaks are not Windows's.

The one change it needed: `tools/audit_references.py` and the setup now
import PyMuPDF as `pymupdf`, not `fitz`, which PyMuPDF 1.28 warns is going
away (on its standard output, so the setup's line had the warning before it).

### Is it fully offline?

Yes — and one thing had to be fixed to make that true. The one exception is
the update check (see *Updates*), which reaches github.com only when
*Check for updates…* is clicked, or at start if its box is ticked.

Measured with the browser's network inspector against the running app: loading
the index, Matins, Lauds, Vespers, Compline, the Mass and the Ordo produces
requests to `127.0.0.1` **and nothing else**. Even the Venmo and PayPal
graphics on the front page are local files; only their link targets are
external. The CGI code contains no networking module at all (no `LWP`, no
`Net::*`, no `IO::Socket`), so the server side cannot phone home either.

The exception, found by auditing the shipped tree: two of the Help > Rubrics
documents — `SacrosanctumConcilium.html` and `SacramLiturgiam.html` — carried
a **live Google Tag Manager container**, inherited from wherever those Vatican
texts were originally saved from. A `<script>` block there builds
`//www.googletagmanager.com/gtm.js?id=GTM-NR4ZZL` and injects it.

Worth knowing how that hid: the URLs are *protocol-relative* (`//host/...`),
so an audit grepping for `https://` finds nothing. Offline it would have
failed harmlessly; online, an offline copy would have been reporting page
views to Google. `build-exe.py` now strips tracker markup during staging, and
the build fails loudly if any survives. The shipped build has zero references
to googletagmanager, google-analytics, googletagservices, googlesyndication or
doubleclick, and no `src=` attribute anywhere pointing off-box. Both pages
still render (86.7 KB and 11.3 KB, bodies intact).

What does still need a connection: clicking an outbound **link**. About twenty
hosts are referenced that way — github.com, archive.org, vatican.va, the
scanned-book libraries on polona.pl and dlibra.kul.pl, the donation links.
Those are ordinary hyperlinks in the Help and credits pages, not resources the
office loads, so they simply fail to open when you are offline. Nothing in the
office, Mass or Ordo depends on any of them.

### What is inside the app, and why

- **Strawberry Perl 5.40.5.1, pruned from 291 MB to 47 MB.** The download is
  a 291 MB zip that expands to over a gigabyte; 814 MB of that is the bundled
  MinGW toolchain, which a CGI script never touches. Dropping it, the CPAN
  command-line tools and 9.8 MB of pod documentation leaves the interpreter,
  its core library, and CGI 4.72 + URI.
- **Strawberry specifically, not the Perl already on this machine.** Git for
  Windows ships an MSYS2 Perl that runs Divinum Officium perfectly well, and
  bundling it would have cost 35 MB instead of 47 MB. But a copied MSYS Perl
  still resolves `/usr/...` against the Git installation rather than against
  itself, so the copy quietly depends on Git being installed — I could not
  honestly call that self-contained. Strawberry computes `@INC` relative to
  `perl.exe`, so it genuinely runs from anywhere.
- **98.2 MB of breviary data**, with the 92.8 MB of Help > Rubrics PDFs left
  out. Pass `--keep-pdfs` to `build-exe.py` if you want them.
- **Absolute `divinumofficium.com` URLs rewritten to local paths**, the same
  thing the project's Dockerfile does. This only affects links — the Help pages
  and the `SOURCE:` URL that `ical.pl` writes into exported calendars. iCal
  identifiers (`PRODID`, UID domains) are correctly left alone.
- **Third-party tracking markup stripped** — see the offline section above.

### Rebuilding it

```bash
python build-exe.py --layout folder
```

First run downloads Strawberry Perl and caches it under `%TEMP%\do-build`;
later runs reuse it. `--layout both` also produces the single-file exe,
`--skip-stage` reuses the staged payload when you are only changing the
launcher, and `--refetch` re-downloads Perl.

Close the app before rebuilding. The build first renames the old app folder
aside — Windows refuses that while any file inside is open, whether by the
running app or by OneDrive — and if it cannot, stops with nothing changed
(it checks before the two-minute PyInstaller step too). Deleting in place, as
it used to, got halfway through `perl/`, `typst/` and `web/` before reaching a
file the open app held, and left a broken app until the next build.

#### Quick updates

A full build takes 10–15 minutes: it restages 190 MB of Perl, breviary text
and Typst, runs PyInstaller, and writes it all into this OneDrive folder.
Most changes touch only the app's own code, so the folder build runs that code
from a plain folder beside the exe, `dist/DivinumOfficium/app/`, and an update
copies just the files that changed:

```bash
python build-exe.py --quick
```

It takes seconds and the app may stay open: Windows does not lock these files,
and the update takes effect the next time the app starts. Nothing is copied
unless every source file compiles; the files it replaces are kept in
`app/previous/`, and `python build-exe.py --rollback` swaps them back (run it
again to return to the newer ones). The app's log and its self-test say which
code is running (`app code: app folder, 7 files, newest …`).

How: the exe's frozen entry point is now `launcher.py`, which puts a finder
for `app/` ahead of the copies frozen inside the exe (those remain the
fallback, so an exe without `app/` still runs). PyInstaller still analyses the
app's code at full-build time, so every library it uses is bundled. A full
build is needed only when Perl, Typst, the breviary data, Python itself,
`launcher.py` or a library the code has never used changes; `--quick` warns
when the code imports a module the last full build did not bundle (the list
is in `app/bundled-imports.txt`). The single-file exe is only refreshed by a
full build.

#### Corrections to the data

`repo/` is a copy of the GitHub project, and anything edited inside it can be
lost: a fresh download or `git checkout` puts back the project's text. So
corrections to the breviary data are kept in `data-fixes.txt`, outside
`repo/`. Each correction replaces one section of one file, with a note of why
and from what source: St George's ninth lesson; the list of languages in
`horas.dialog`, which gains *English - Coverdale psalter*; and the Latin titles of
ten feasts of the *Rubrics 1960 - 2020 USA* calendar that the Latin files had in
English. Those ten are St Peter Chanel, Our Lady of Fatima, St Christopher
Magallanes, Sts John Fisher and Thomas More, St Augustine Zhao Rong, St
Sharbel, Sts Andrew Kim Taegon and Paul Chong Hasang, Padre Pio, St Martin de
Porres and St Juan Diego. They now read *S. Petri Chanel Martyris*, *S. Pii de
Pietrelcina Confessoris*, *S. Joannis Didaci Cuauhtlatoatzin Confessoris* and
so on: the names as the Roman Missal's calendar and the Holy See's Latin acts
give them, the title after the Common the feast takes, as the calendar's other
Latin titles have it.

Nine of those feasts printed "N." in their prayers, because their files had
no `[Name]` to fill the Common's: Sts Christopher Magallanes, Charles Lwanga
(English only), John Fisher and Thomas More, Augustine Zhao Rong, Sharbel,
Andrew Kim Taegon and Paul Chong Hasang, Padre Pio, Martin de Porres and Juan
Diego. Seventeen fixes add the names: the Latin in the genitive the Common's
Latin needs (*beáti Pii Confessóris tui*), the English as its prayers take it
(*thy blessed confessor Pio*). A scan of every hour of each feast's day finds
no "N." left in either language.

Four of them took the Common of several Martyrs who were also bishops (`C3`),
whose collect calls them all bishops (*Beatórum Mártyrum paritérque
Pontíficum…*, *the blessed Martyrs and Bishops…*): St Christopher Magallanes,
St Augustine Zhao Rong, Sts Andrew Kim and Paul Chong, and Sts John Fisher and
Thomas More, of whom only St John Fisher was a bishop. They now take the Common
of several Martyrs (`C3a`, *Deus, qui nos concédis sanctórum Mártyrum tuórum…*,
*O God, who dost permit us to keep the birthday of thy holy Martyrs…*), as the
calendar's other feasts of martyrs who were not bishops do. Its Eastertide form
follows by itself. St Charles Lwanga's English took that Common's collect
where the Latin has the feast's own. It now has an English translation of the
Latin, made for this project by AI (noted in `data-fixes.txt`). Coming from the
data rather than `translations-en.json`, it carries no grey *AI* mark.

**The monastic lessons in English.** Monastic Matins has twelve lessons where
the Roman has nine, so the monastic Latin files often make two lessons out of
one Roman lesson. They cut it at Latin words: `[Lectio5]
@Commune/C2:Lectio4:s/Quod autem .*//s` ends at *Quod autem…*, and `[Lectio6]`
begins there. Many English monastic files have no such section. The engine
then takes the Latin file's definition, cuts the English text at the same
Latin words, and never finds them. So the English column printed the whole
Roman lesson beside each half, and the Latin beside it looked cut off.

- **Scripture lessons** came out right: their cuts are on verse numbers, which
  both languages share.
- **The English data's own cuts:** in some files they no longer matched
  anything either (`The..plain` where the text has one space, `”Many` for
  `“Many`).

Found by an audit of every Matins lesson of Monastic 1963 (Latin beside
English: verse numbers, lengths, endings, and lessons whose English repeats
the one before). 189 corrections give the English its own cuts, at the
sentence where the English translation begins the Latin's sentence:

| Corrections | Count |
|---|---|
| The main lessons of the Common, the Saints and the Season | 138 |
| The Commons' alternative lessons (`in 2 loco` …), which the variant Commons use for their third Nocturn | 37 |
| Broken English cuts replaced | 12 |
| Latin slips: Vigil of the Epiphany XI, St Nicholas VIII | 2 |

Each English phrase was checked by applying the substitution to the English
text it cuts: it matches, and only once. After them:

| Check (Monastic 1963) | Before | After |
|---|---|---|
| Runs of lessons repeating one undivided English text | 46 | 0 |
| Lessons with English 1.7 or more times the Latin's length | 228 | 50 |

The 50 that remain are wordier translations with their scripture references.
The few cases not changed:

- **No English at all:** some alternative lessons, whose English column falls
  back to `translations-en.json`.
- **Other rubrics' forms:** the Cistercian, 1617 and Tridentine variants.
- **Latin cuts that match nothing either:** for example 094-0, where both
  columns print the whole lesson.

A fix that adds a section the file lacks carries the note `adds:`, and its
`replaces: none` records that the project had none. If the project later adds
that section itself, `datafixes.py` says so. If the language's file does not
exist at all (`English/SanctiM/08-29.txt`), such a fix starts it with just
that section. The engine lays a language's file over the Latin section by
section, so every other section still comes from the Latin's definition, as
before. Files the project
does not have at all are kept in `data-additions/`, in the same folders as
under `web/www/horas`, and copied in whole: the Coverdale psalter's
`English-Coverdale/` (see *The Coverdale psalter*).

```bash
python datafixes.py
```

writes them into `repo/` and into the built app, and reports each one.
`--check` only reports. The full build and `--quick` write them into the app's
copy every time, so the app keeps them whatever state `repo/` is in. To
update the data from GitHub, use

```bash
python datafixes.py --pull
```

It refuses if `repo/` has an edit that is not in `data-fixes.txt`, which a pull
could lose. Otherwise it sets the corrected files aside, pulls, and writes the
corrections back. A plain `git pull` is safe too: git refuses to pull over an
edited file rather than overwrite it. If the project later changes a section
that a correction replaces (perhaps fixing it itself), `datafixes.py` says so,
so the correction can be checked or dropped. Everything else in this folder
(the app's code, `translations-en.json`, `engine_dump.pl`) is outside `repo/`,
so git never touches it.

### Verified

**Clicking through the app**, as a person would, in a real browser: an hour
link (Vespers), the date arrows plus the go button (moved to the next day's
Vespers), Sancta Missa (carried the date across; Our Lady of Ransom on
Sep 24), the Mass's Options page, the Ordo and a day within it (Sep 29 →
Michaelmas), an hour on the mobile page, and Compare (two versions shown only
there, no error). An earlier round of testing loaded every hour by typing its
URL directly, which is why it missed that none of the *links* worked — see the
bare-name note in the server section above.

GUI window appears; the Perl process it spawns is the bundled one
(`dist/DivinumOfficium/perl/bin/perl.exe`, confirmed from the process table);
`kalendar.pl` returns byte-identical output to the original repo (20,656
bytes); 38/38 requests across the office, Mass, Ordo and mobile views
returned 200, both sequentially and with 12 concurrent requests; a real
browser renders Lauds and Vespers with correct rubrics and diacritics.

One caveat worth knowing: the first test run immediately after building into
this OneDrive folder produced a 500 and two malformed responses, which then
never recurred across ~50 later requests. The likely cause is OneDrive
locking files while it uploaded the freshly written 167 MB. If you see
something similar right after a build, let sync settle — or better, keep the
app outside OneDrive.

### Running from source instead

```bash
python do-serve.py --root repo/web --port 8000
```

Then open <http://localhost:8000/>. `do-serve.py` picks up `perl-lib/`
automatically, so there are no other flags and nothing to configure.

Requirements: any `perl` on `PATH` and Python 3.8+. Both were already present
here (Git for Windows ships Perl 5.38; it lacks `CGI.pm`, which is why
`perl-lib/` is vendored). **On Strawberry Perl you can delete `perl-lib/`** —
Strawberry 5.40 bundles CGI 4.68 and URI 5.32 already, so `perl` alone is enough.

What `docgi.py` does beyond the obvious: sets the CGI environment
(`SCRIPT_NAME`, `PATH_INFO`, `QUERY_STRING`, `HTTP_COOKIE`, …), runs each
script with its own directory as the working directory (the scripts resolve
data files relatively — both of the project's `.psgi` files `chdir` too, though
they do it globally per worker, which their own comment notes is racy under
load; passing `cwd` per subprocess avoids that), honours `Status:` and
`Location:` headers, passes POST bodies through, and threads requests. It
passes `-I` on the command line rather than setting `PERL5LIB`, because MSYS
Perl splits that variable on `:` and mangles `C:\...` paths.

It also runs each script by its **bare name** (`perl officium.pl`, not
`perl C:\...\officium.pl`), and this one matters. The scripts inspect `$0` to
work out who they are:

- `officium.pl` sets its own URL with `substr($0, rindex($0, '/') + 1)`. A
  backslashed Windows path contains no `/`, so the *entire* `C:\...` path
  became the form `ACTION` and the target of `hset()`. The browser treats that
  as a URL with scheme `c:` and silently refuses it — so every hour link, the
  date button, Options and the Ordo's day links went nowhere.
- The next line, `$Ck = substr($officium, 0, 1) eq 'C'`, identifies the
  two-version comparison page, `Cofficium.pl`. The drive letter satisfied it,
  so every page rendered as the comparison view — the stray
  "Rubrics 1960 - 1960/Divino Afflatu - 1954" header and the red
  "Unknown version: Divino Afflatu" error both came from this.
- `webdia.pl` matches `$0` against `/missa/`, `/Pofficium/` and `/Cofficium/`.
  With a full path, installing under a folder whose name contained "missa"
  would have made the Office behave like the Mass.

None of this happens under Apache or Starman on Linux, where `$0` is a
`/`-separated path under `/var/www`. It is purely a Windows-hosting trap.

### Verified working

Against today's office, with correct rubrics and UTF-8 diacritics intact:

| Endpoint | Result |
|---|---|
| `/` | 200, 7.6 KB |
| `/cgi-bin/horas/officium.pl` (Office, desktop) | 200, 22 KB |
| `/cgi-bin/horas/Pofficium.pl` (mobile) | 200, 23 KB |
| `/cgi-bin/missa/missa.pl` (Mass) | 200, 15 KB |
| `/cgi-bin/horas/kalendar.pl` (Ordo) | 200, 21 KB |
| POST Vespers, with cookies | 200, 54 KB |
| POST Matins (heaviest hour) | 200, 96 KB |

All 15 rubric versions, 19 languages, the diocesan calendars and the votive
offices load. `popup.pl` returns 400 to a bare `GET` — that is the script's own
`-status => '400 Bad request'` guard for a missing `popup` param; it is
POST-driven from `document.forms[0].action`, so that is correct behaviour, not a
hosting fault.

## Making PDFs

Click **Make a PDF…** in the app's window. Choose:

- **Days** — one day, a range, a month, a liturgical year (First Sunday of
  Advent to the Saturday before the next), or a calendar year.
- **Hours** — any combination of the eight, with shortcuts for all, Lauds &
  Vespers, and Vespers & Compline.
- **Office** — any of the fifteen versions the site offers (Tridentine 1570
  through Rubrics 1960 — 2020 USA, Monastic 1617/1930/1963/Barroux,
  Cistercian, Dominican), the diocesan calendar, a votive office (the Little
  Office of Our Lady, the Office of the Dead, the commons …), and whether it
  is said by a priest.
- **Languages** — left and right, or one column.
- **Page** — Letter, A4, Crown Quarto (7.44 × 9.68 in), Executive (7 × 10
  in), US Trade (6 × 9 in), half letter, A5 or pocket breviary (4.5 × 7 in); a
  new page per day or per hour; title page; contents; rubrics in colour or
  black; optionally a tagged PDF for screen readers.
- **Type** — the font (any text font installed on the PC; the faces that set a
  breviary well — Cambria, Constantia, Georgia, Palatino, Garamond, Book
  Antiqua … — are listed first), the size, the alignment (justified, left or
  right), and the colours of the rubrics and of the text (a short list of
  named colours, or any colour from the Windows colour picker). Headings and
  titles take the rubric colour; the contents are always set flush left.

It shows an estimate before you start (pages, time, size), a progress bar,
and a Cancel button; when it finishes, *Open PDF* and *Show in folder*. Your
choices are remembered.

What you get: Latin and the translation side by side, **aligned verse by
verse**; rubrics, verse numbers and initials in red; Latin hyphenation; a
running head with the day and the hour; page numbers; PDF bookmarks for every
day and every hour (the file opens with them showing); and for more than one
day, a contents list whose entries are clickable. A psalm title or a section
heading is never left alone at the foot of a page.

### How it works — and why not a scraper

Your instinct was right that the engine should decide what is said on each
day; reimplementing the rubrics would be hopeless. Two refinements:

- **No screen-scraping.** `officium.pl` has a built-in switch, `content=1`,
  that emits only the office — no menus, forms or scripts. `dooffice.py` runs
  the script directly with the bundled Perl (no web server), asks for the whole
  day in one call when you want every hour, and runs up to seven days in
  parallel. The engine's HTML uses a tiny, regular vocabulary — about twenty
  tag forms across a whole day in every version tried — so it parses into a
  clean structure (day → hours → sections → lines → styled runs) rather than
  a blob of text. The day's title even carries its liturgical colour.
- **Typesetting, not text dumping.** `dopdf.py` writes a Typst document and
  compiles it with the bundled `typst.exe`. Typst gives real book typesetting
  (justification, Latin hyphenation, running heads, bookmarks) and is fast on
  documents thousands of pages long.

### Measured

| | Time | Pages | File |
|---|---|---|---|
| One hour (Vespers) | 0.9 s | 6 | 0.12 MB |
| One day, all hours | 3.0 s | 35 | 0.33 MB |
| One month | 24 s | 1,055 | 7.2 MB |
| **Liturgical year 2026–27** | **6 min 22 s** | **12,317** | **84 MB** |

Measured through the built app (`--make-pdf`, with PATH cut down to
`C:\Windows\system32;C:\Windows`). The year run: 364 days, 3,278 bookmarks,
364 clickable contents entries, no
failed days; Typst peaked at 1.13 GB and the machine never dropped below
4.9 GB free.

Three things had to be solved to get there, recorded here because none is
obvious:

1. **A year in one Typst document does not fit in memory.** It passed 8 GB
   and was still going. So the book is typeset in *volumes* of about three
   weeks each (≤ 1.3 GB), with page numbers carried across; the title page and
   contents are typeset last, once every page number is known; `pypdf` joins
   the parts in about ten seconds, keeping all bookmarks. The contents rows are
   made clickable by asking Typst where each row landed (`typst query`) and
   adding GoTo links after the join. PDF page labels are set so the viewer's
   page numbers match the printed ones (roman front matter, then 1, 2, 3 …).
2. **Accessibility tagging was 60% of every file.** Typst writes a tagged PDF
   by default — 153,000 structure objects in one month. It is off by default
   here (`--no-pdf-tags`) and available as an option.
3. **Cambria's `ccmp` feature doubled the rest.** It redraws precomposed
   letters like *ó* as *o* plus an accent, and Typst then has to wrap every
   plain *a* and *o* in a correction span — 17,694 of them in one day's 34
   pages. The engine's text is already precomposed, so the feature is switched
   off for Latin-script languages: pixel-identical pages, identical extracted
   text, half the size. (Kept on for Vietnamese and Hebrew, which stack marks.)

Also: a day the engine fails on does not sink a year's export — it gets a
visible note in the PDF and is listed when the export finishes.

### From the command line

```bash
dist/DivinumOfficium/DivinumOfficium.exe --make-pdf 2026-11-29 2027-11-27 --version "Monastic - 1963" -o year.pdf
```

`--hours Vespera,Completorium`, `--lang2 Latin` (one column), `--paper`,
`--size`, `--black`, `--font Georgia`, `--align justify|left|right`,
`--rubric-colour "#1f4e9c"` and `--text-colour "#222222"` also work. `DivinumOfficium.exe --selftest` checks every
bundled piece (data, Perl, Typst, the engine, the PDF window, an export, the
breviary window, a breviary from the dumped parts -- with the rule between
the languages and the first on the outside of each page, as the window makes
one at first -- and one from the rendered Ordinary) and prints what passed. From source, `python dopdf.py …` takes the same options.

### Known limits

- Typeset with **Cambria**, which ships with Windows and is one of the few
  fonts that has ℣, ℟ and ✠. Change `Layout.font` for another face; the
  fallback chain covers anything missing.
- Bilingual rows are aligned line by line. In about 1% of sections — mostly
  hymns, whose translations have a different number of lines — the two sides
  simply run top-aligned instead.
- *Cantilenæ* (chant notation) is left out of the language lists: it is
  meant for a chant renderer, not for a text breviary.

## The breviary builder

A different product from the dated export above: not *what is said on each
day*, but a **book organised like a printed breviary**, in any order you choose.
Click **Make a breviary…** in the app's window:

- **Parts** — tick the ones you want and put them in order with ▲ ▼. By
  default, in the order of a printed breviary:

  | Part | English | Pages (1960, Latin and English, Letter, 10 pt; November 2026) |
  |---|---|---|
  | *Kalendarium* | Calendar | 10 |
  | *Orationes ante et post Divinum Officium* | Prayers before and after the Office | 1 |
  | *Ordinarium Divini Officii* | Ordinary of the Office | 21 |
  | *Psalterium* | Psalter | 147 |
  | *Proprium de Tempore* | Proper of the Season | 599 |
  | *Commune de Tempore* | Common of the Seasons | 15 |
  | *Proprium Sanctorum* | Proper of the Saints | 642 |
  | *Commune Sanctorum* | Common of the Saints | 87 |
  | *Officium Defunctorum* | Office of the Dead | 18 |

  (The first book had 2, 21, 160, 838, 17, 779 and 547 pages for the parts
  from the prayers on, before repeated texts were printed once, headings run
  into their lines and the Commons printed by families. The Sunday Masses
  are a part too, unticked at first: see *The Sunday Masses*. So are the
  introduction, first, and the indexes, last, both ticked, and the Ordo of
  one year and the pages on indulgences, unticked: see *The introduction*,
  *The indexes*, *The Ordo* and *On Indulgences*.)

- **Include the alternative lessons** — on by default; off leaves out the
  Common's second and third sets of lessons (and the few "alia" forms
  elsewhere): the Common drops from 561 to 416 pages.
- **Version** — any of the fifteen. The title page follows it: *Breviarium
  Romanum*, *Breviarium Monasticum*, *Breviarium Cisterciense*, *Breviarium
  Ordinis Prædicatorum*.
- **Languages**, **page** and **type** options as for the dated PDFs (font,
  size, alignment, colours), plus whether each office starts on a new page
  (off by default: a breviary runs on). A **preview** under the font shows a
  few lines of the office in the chosen face (a heading, ℣. ℟. ✠, accents and
  æ/œ). Libertinus Serif and New Computer Modern are built into Typst, not
  installed in Windows, so the preview says it cannot show those.
- **Spacing and margins** (the window's lower right; 100% and 0% are the
  standard, which *Standard* puts back):
  - **Line spacing**: from one line to the next, 60–300%.
  - **Space between verses**: between the rows of the two columns and
    between paragraphs, 0–400%.
  - **Letter spacing**: added between letters, as a percentage of the type
    size, −10 to +30%.
  - **Word spacing**: the width of a space, 50–300%. Justified lines still
    stretch their spaces to fill the line.
  - **Margins** in inches. *Top* runs from the page's edge to the running
    head (the text starts about two lines below it); *bottom* from the text
    to the edge; *inside* is the binding side, left on right-hand pages and
    right on left-hand ones; *outside* the other side. They start at the
    paper's own (Letter, A4 and the book sizes: 0.5, 0.5, 0.75, 0.75) and
    follow a change of paper until you change them. Below 0.5 in the window
    warns that print-on-demand printers ask for more. Chosen margins set any
    paper as Letter and A4 are set: page number in the head, no foot.

  The page estimate follows these settings, roughly. As an example, the
  Monastic book at the settings of run 15 with line spacing 95%, space
  between verses 80%, letter spacing −1%, word spacing 95% and margins 0.5,
  0.5, 0.9, 0.6 is 696 pages instead of 743, every one of its 7,764
  references verified, and every page's inside margin on the binding side. **Preview pages…**
  sets two facing pages (2 and 3: Sunday Lauds as the Psalter has it) with
  the type and spacing chosen, from the engine's text, in less than a second.
  A dashed line marks 0.5 in from the edge, and the pages are set again as
  the settings change. They open in a window of their own, which can be
  resized, with a zoom: **Fit** (both pages in the window) or 25% to 300% of
  the printed size, with − and +, *Actual size*, Ctrl + mouse wheel (at the
  pointer), Ctrl + / Ctrl − and Ctrl 0 (fit). Each zoom is set again by Typst
  at its own resolution, so the type stays sharp rather than enlarged; the
  page is dragged to move about, and the wheel scrolls (Shift: sideways). The same settings are on the command line:
  `--line-spacing`, `--verse-spacing`, `--letter-spacing`, `--word-spacing`
  (percent) and `--margins TOP,BOTTOM,INSIDE,OUTSIDE`.

  Typst places a page's inside margin by the page's place in its volume's
  file, but the book is typeset in volumes, and a volume can begin on an
  even page. So each volume says which side it is bound on (*binding:
  right* when it begins on an even page); otherwise its inside margins would
  fall on the wrong side. This also corrects the smaller papers, whose
  margins were already unequal.

Several things make the book shorter, as printed breviaries were:

- **Headings on the first line.** A section's heading starts its first line
  in red bold italic at the text's size, *Lectio I.* Isa 1:1-3, *Responsorium
  II.* ℟. Aspiciébam…, *Oratio.* Excita…, instead of taking a line of its own
  (about 10,000 lines in a Monastic book). Psalm and canticle titles keep their
  own line, and the Ordinary, the prayers and the Calendar are left as they
  are. The space above the hour and office headings is a little tighter too.
- **Part of a section printed before** (with the option below). Inside a
  section that is not a repeat as a whole, a run of three or more lines
  printed before, in both languages, becomes one line when that saves at
  least three printed lines: its opening words and, where the first copy goes
  on past the run, where to stop — *℟. Immísit Dóminus sopórem in Adam, et…
  usque ad ℣. Cumque obdormísset, tulit unam de costis… pag. 55* beside *…as
  far as ℣. And while he slept He took… p. 55* — then the rest of the
  section as usual. A section that others refer to as a whole is never
  shortened this way, so a reference always lands on the text itself, never
  on another reference.

  **Checking a book's references.** `python tools/audit_references.py
  book.pdf` reads every reference from the printed pages alone — nothing from
  the build — and checks that the page exists and comes before it, that all
  its quoted words are printed on that page as text (references there don't
  count), that an *usque ad* line follows, that the Latin and English give
  the same page (or the English the next, where its text starts a row lower),
  that the page's own number in the head agrees and stands at the outer
  corner as the page prints (the right on a right-hand page, odd in the PDF;
  never by the binding), and that the
  heading a reference names is the last of its kind over the words quoted
  (the nearest responsory heading above them is *Responsorium III* for *Resp.
  III*). It exits 1 if anything fails. Until October 2026 the check of the
  head's number never ran: the rule under the head is drawn over the foot of
  its letters' box (at 47 pt against 49), and the audit took a line for the
  head only when all of it was above the rule, so it read the head as text
  and found no number. It now goes by the line's middle. On the book whose
  page 1 was a left-hand page (above) it reports *page number on the binding
  side: 117 pages*. Run on a Monastic 1963 book (A4, Times
  New Roman 7 pt, no alternative lessons) it found 63 of 7,844 references
  that landed on a first copy since turned into a reference itself (fixed:
  the rule above). With the headings named, that book checks 7,986 of 7,986
  and the 1960 book (Letter, 10 pt) 7,074 of 7,074. As controls: every
  target shifted by one page fails 7,748 of the 7,986; every numbered heading
  given the next number (*Resp. IV* for *Resp. III*) fails 4,796.
  Since the columns are paired by verse numbers, each column has its own
  bookmark and the Psalter is printed in full (see *The Coverdale psalter*,
  and below), the Monastic book checks 7,754 of 7,754, its Coverdale edition
  7,764 of 7,764, and the 1960 book 6,958 of 6,958. On the Coverdale book
  (before the Psalter was printed in full) the controls failed 7,796 and
  4,796 of 8,036.
  One reference in two half-letter volumes failed although the page was
  right: PyMuPDF joined a Latin line to the English line beside it, and the
  joined line's height put it level with the line above, the one with the
  large initial (*L*iberásti… nó-/minis), which then sorted after it. The
  audit now places each column's part of a line by its own height.

- **A repeated text printed once** (on by default; *Print a repeated text
  once…* in the window, `--full-texts` to turn it off). Where a whole section
  — a responsory, a hymn, a lesson, an antiphon set — has the same words in
  both languages as one printed earlier, it keeps its heading and becomes one
  line: its opening words, where the first copy stands and its page, *℟.
  Ego dixi, Dómine, miserére mei… Resp. III, pag. 34* beside *℟. I said:
  Lord, be merciful unto… Resp. III, p. 34* (the words to the asterisk, or six
  words; never past a ℟. or ℣. in mid-line). A set of antiphons is referred
  to by its first.

  *Where it stands* is the first copy's own heading, short in each column's
  language — *Resp. IV, Lect. VII, Hymn., Cap., Ad Magnif., Orat. mortuorum* /
  *Resp. IV, Lesson VII, Hymn, Chapter, Magnificat* — with its hour when the
  office has that heading at more than one hour (*Cap. ad Laud.*, *Chapter
  at Lauds*; *Hymn. in I Vesp.*). A heading that names several texts at once
  (*Capitulum Responsorium Hymnus Versus*) is given by the first. For part of
  a long section it is the nearest heading above the words inside it (*Ps. 50
  [3]* in a Psalmi of several pages), and none when the words quoted are a
  psalm's title themselves. It adds about half a percent to the book (a
  Monastic 1963 book in A4: 718 → 722 pages).
  Sections of one line stay as they are (a reference would save nothing):
  an antiphon, a versicle, a short lesson. A lesson of one paragraph is one
  line too, but a long one: from 200 characters it is referred to like any
  other section. Until the monastic Te Deum was moved (see *How it works*),
  a lesson qualified only by accident, when the stray *Te Deum* rubric gave
  it a second line; 225 repeated lessons of a Monastic 1963 book were
  printed in full every time. The Ordinary, the prayers, the Calendar and
  the Psalter are never replaced.

  In a book of one language this option failed outright until October
  2026: the first copy's marker (a hidden heading and its label, which the
  references count pages from) was placed with Typst's `place()`, which is
  ignored inside a paragraph, and one language sets each line as a
  paragraph, so every reference named a label that did not exist and the
  typesetting stopped. Two languages set their lines in a grid, where it
  works. Inside a paragraph the marker is now an empty inline box. Books of
  one language are now checked like the others (see *One language*).

  **The Psalter is printed in full**, as in a printed breviary: every day's
  psalms on that day, nothing replaced by a reference, so the little hours
  need no turning of pages. (In the Monastic office Tuesday to Saturday sing
  the same gradual psalms at Terce, Sext and None, and Compline is the same
  each night: each day has them all.) Its headings still run into their first
  lines. The parts after it can refer to it as before. Its own *Ut in Feria
  II* ("as on Monday") for a hymn or chapter said as on an earlier day is
  gone too: each day prints them. In a Monastic 1963 book at the settings of
  run 15 the Psalter grows from 67 to 85 pages and the book from 725 to 743
  (with the Coverdale psalter; 720 to 739 with the Douay); the 1960 book's
  Psalter from 127 to 146 pages.

  The page numbers come from the typesetting itself: the first copy carries a hidden
  bookmark, whose page is read back when its volume is typeset, for
  references in later volumes; references in the same volume ask Typst for
  the page directly. The number sits in a box of fixed width, so filling it in
  moves nothing. Each column's first line carries its own bookmark. Where the
  Latin has a line the English has not (a lesson in two paragraphs, the
  English in one beside the second), the English text starts a row lower, and
  a page can end between the two. The 1960 book had two such references,
  whose English then gave the page before its text.

- **The usual texts by their first words.** The *Glória Patri* after a psalm
  is one line, *℣. Glória Patri. ℟. Sicut erat.*, and the standard collect
  ending is *Per Dóminum. ℟. Amen.* (in English *Glory be to the Father. ℟. As
  it was.* and *Through our Lord. ℟. Amen.*). Only those exact texts are
  shortened. *Per eúndem*, *Qui vivis*, *Qui tecum*, the ending *in unitáte
  eiúsdem Spíritus Sancti*, the *Glória Patri* of a responsory and the hymns'
  doxologies all stay in full, so an unusual ending stands out. The Ordinary
  and the prayers before and after the Office keep the full texts; a book
  without the Ordinary keeps the first of each in full. A section is shortened
  only where both columns have the same texts, so the languages stay side by
  side.
- **Margins for print-on-demand** (Letter, A4 and the book sizes: Crown
  Quarto, Executive, US Trade; see *Book sizes*). Lulu and similar printers
  want everything 0.5 in from the trimmed edge, running head and page number
  included. So the page number moves into the running head, at its outer
  corner (right on odd pages, left on even), and the text runs to 0.5 in from
  the foot; the running head starts 0.5 in from the top. The dated PDFs keep
  their layout.

  **Page 1 is a right-hand page.** Odd pages are right-hand ones only if
  page 1 is, and it came straight after the title page and contents, however
  many pages they made. In the first printed copy (October 2026) they made
  an odd number, so page 1 was a left-hand page: every page number stood by
  the binding, and the wider inside margin was on the outside. A title page
  and contents of an odd number of pages are now followed by a blank page,
  as in a printed book; so are each volume's. The dated PDFs, which are not
  bound, are as they were. Measured on the 1960 book (Letter): 21 pages
  before page 1, now 22, and its 1,579 numbered pages all with the number
  outside; a book of the Calendar, the prayers and the Common, 117 pages
  with the number by the binding before and 0 after; a set of two volumes,
  each volume's page 1 a right-hand page (12 and 14 pages before it); and a
  title page alone (1 page, now 2) and no front matter (0). The audit now
  checks this on every page (below).

Each office is laid out hour by hour — *In I Vesperis, Ad Matutinum, Ad Laudes
… In II Vesperis* — and each text under its heading in both languages
(*Antiphonæ / Antiphons*, *Capitulum / Chapter*, *Hymnus / Hymn*, *Ad Magnificat
/ At the Magnificat*, *Lectio I / Lesson I*, *Responsorium I / Responsory I* …),
the antiphons of Lauds and Vespers numbered 1 to 5, one to each psalm. At
Matins the antiphons follow the Invitatory and hymn. Each Nocturn's
antiphons are under their own heading (*In I Nocturno: / In the first
Nocturn:*) and numbered within it: 1 to 3 in the Roman office, 1 to 6 and then
the canticles' antiphon in the monastic (see *The Nocturns* below).

**Hymns** are set in two columns of stanzas in each language: the Latin's
stanzas in two narrow columns on the left, the English's on the right, about
half the height. A hymn's lines are short, and set one to a row they left
most of each column empty. Details:

- **The split:** the stanzas divide as near the middle as they allow, the
  first column the longer. Both languages divide at the same stanza when they
  have as many stanzas, so each stanza stays beside its translation.
- **Where a stanza begins:** after a blank line, or at a red initial (the
  Common of the Season, where the hymn is part of a longer section and
  stanzas are not spaced).
- **When it applies:** Typst measures the lines at the book's own type, size,
  paper and margins (`hymnfit`). Only where every line (all but one in ten,
  which then wraps) fits half a language's column is the hymn split.
  Otherwise, or for a hymn of one stanza, it stays as before.
- **Page breaks:** a split hymn is kept on one page, so a column is never
  read across a page turn.
- **One-language books:** the same, in their single column or each of two.
- **The audit:** `tools/audit_references.py` reads such a hymn column by
  column, its first column being the lines just before the second's in the
  PDF's own order.
- **Measured** on a two-volume Monastic 1963 set (Latin and Coverdale
  English, Letter, 7 pt): 610 + 604 pages became 597 + 594. Hymns of long
  lines stay whole: the Sapphics (*Nocte surgéntes*, *Iste Conféssor*), and
  most English of them. All references verified in a bilingual book and in
  Latin-only books in one and two columns.
Each part opens on its own title page (the prayers, two pages, just under a
heading); bookmarks go part → office (saints with their dates); the contents
list both, clickable; running heads name the part, the office and the hour.

**The day of each feast** (October 2026; the first printed copy had it only
in the contents and the Calendar): above each office of the Proper of the
Saints, in small capitals, the day it is kept in each language, *DIE 10
AUGUSTI · 10 AUGUST*, or for a feast kept on a Sunday its Sunday, *DOMINICA
ULTIMA OCTOBRIS · LAST SUNDAY OF OCTOBER* (the transfer tables' *10-DU*; *DP*
and *DT*, the first and third, are the others). A day's later offices (a
commemoration printed as an office of its own) go under the day already
given. It is set in the heading's own block, so a page never ends between
the day and the title. The running head gives the day too, beside the
office's name, so it shows on every page of a long office: *Proprium
Sanctorum · 10 Aug. · S. Laurentii Martyris* (*25–31 Oct* for a Sunday's
feast). Measured on the 1960 book (Letter): 279 days over its 334 offices of
the Saints, 1,615 pages where it was 1,610; every reference, note and page
number checked as before, and so in a book with English first, a Latin book
in two columns and a set of two volumes.

What each of the new parts holds:

- **Prayers before and after the Office** — *Aperi, Domine* (with *Domine, in
  unione*), the *Pater noster*, the *Ave Maria*, the Apostles' Creed, and
  *Sacrosanctæ* (with *Beata viscera*), each under its own heading.
- **Calendar** — a table per month: the day, its Roman date (*Kal.*, *IV Non.*,
  *XIX Kal.* …), the dominical letter, the feast in both languages, its
  rank as the version names it (*III. classis* under the 1960 rubrics,
  *Duplex majus* before), commemorations marked *Comm.*, and the colour of
  the day.

  **The colour** is in the last column: a dot of it and its name as an Ordo
  abbreviates it, *alb.*, *rub.*, *viol.*, *nig.* (*white*, *red*, *violet*,
  *black* in a book whose first language is English). In a book of Latin and
  English a key under *Januarius* gives the English of each; a book all in
  black (*Rubrics in colour* off) has the names without the dots. The colour
  is the feast's: a commemoration does not change it, and has none of its
  own. It comes from the engine, as its own Kalendarium colours a feast's
  name (`liturgical_color()` of the name in the Latin `[Rank]`,
  `DivinumOfficium/Main.pm`), read as a vestment: the engine's *black*, which
  stands for white on a white page, is white; its *grey* is black; its
  *blue*, for the feasts of Our Lady, is white. Its patterns know martyrs by
  *Martyr*, so the Dominican calendar's *Mart* and *MM* came out white (four
  days: Bl. Francis de Capillas, Bl. William and companions, Bl. Sadoc and
  companions, St Ursula and companions), as did St John before the Latin Gate
  (6 May, in the ten versions that keep it), whose feast is red;
  `engine_dump.pl` makes these red. The 1960 Calendar has 180 days white, 93
  red, 5 violet (the vigils) and 1 black (All Souls), and 56 commemorations.
  The column makes some titles wrap: that Calendar (Latin and English,
  Letter, 10 pt) is 10 pages where it was 9, and the window's estimate
  follows. Nothing else in the dumps changed: the old and new
  `engine_dump.pl` give the same seven dumps but for the colour (the saints,
  the Common, the Season, the fixed texts and the Masses; 1960 and Monastic
  1963; Latin and English, and English alone).
- **Ordinary** — each hour's fixed frame in full (*Deus in adjutorium*, the
  hymns of Prime and the little hours, Psalm 94 of the invitatory and the
  three Gospel canticles with their antiphons left as *Ant.*, the preces, the
  Martyrology's *Pretiosa*, the chapter office of Prime, all of Compline), and
  a rubric where the day's texts go (*Ut in Psalterio vel in Proprio*). Matins
  adds *De Absolutionibus et Benedictionibus*: which absolution and which
  blessings are said, and when — in an office of nine lessons (twelve,
  monastic) nocturn by nocturn, with the *Cujus festum colimus* forms for
  feasts of Saints (one or several, men or women, Our Lady), *Per evangelica
  dicta* when the last lesson is from a Gospel, and Christmas; in an office of
  three lessons the absolution by the day of the week and the blessings of a
  feria, of a Saint, of a day whose first lesson is a homily (vigils, Ember
  days, Lent …), of the Office of Our Lady on Saturday, and of a Sunday of
  three lessons; monastic, the blessing of the summer short lesson. Then the
  Te Deum — the only place the book prints it: after the last lesson of an
  office the Propers and the Common have the rubric *Te Deum, ut in Ordinario*;
  (monastic, then *Te decet laus* and the frame of the Gospel); Compline, the
  four antiphons of Our Lady with their seasons and everything after them;
  the Incipit, *Laus tibi, Domine* for Septuagesima to Easter; monastic Prime,
  a rubric for the day's portion of the Rule and its blessing. Last, the
  **Litany of the Saints**, as said after Lauds on the Greater and Lesser
  Litanies (25 April and the Rogation days).
- **Psalter** — Sunday to Saturday, every hour: psalms and canticles in full
  with their antiphons, the invitatory antiphon, hymns, chapters, short
  responsories, versicles, the weekday Benedictus and Magnificat antiphons.
  Sunday gives both the summer and the winter hymns (*Nocte surgentes* / *Primo
  die*); the weekdays add *Ad Laudes II*, the penitential second scheme. A
  text said as on an earlier day (the hymns and chapters of the little hours)
  is printed again on each day, not referred to (*Ut in Feria II*), so a day
  is read without turning back. Each day's Matins ends with its absolution and blessings for
  whatever office is said on it — of the feria, of a Saint, of a homily day,
  on Saturday of Our Lady — and, in the monastic psalter, the short lesson of
  the first Nocturn for summer weekdays (and for Eastertide) and the chapter
  closing the second Nocturn in every season (*Per annum*, *Tempore Adventus*,
  *Nativitatis*, *Epiphaniæ*, *Quadragesimæ*, *Passionis*, *Paschali*,
  *Ascensionis*), as a printed monastic psalter gives them. Each version's
  own psalter: the Tridentine's three Sunday nocturns and Athanasian Creed at
  Prime, the 1911 distribution, the Benedictine one — and each version's own
  hymns (the pre-1632 forms for 1570, the Dominicans and the monastic books).
  Saturday is the ferial Saturday's (a Saturday through the year is kept as
  the Office of Our Lady, so its hymns and chapters are taken from the
  September Ember Saturday instead). For the monastic and Cistercian books the
  Psalter ends with the **canticles of the third Nocturn** that the Propers
  and the Common name (*Ps. 266* …), set out once in number order.
- **Common of the Seasons** — what each season says that is in neither the
  Psalter nor the Proper of the Season: for Advent, Septuagesima, Lent,
  Passiontide, Eastertide and Ascensiontide, the hymns (*Creator alme
  siderum*, *Audi benigne Conditor*, *Vexilla Regis*, *Ad regias Agni dapes*,
  *Salutis humanæ Sator* …), the invitatory, the Matins versicles, the
  chapters of the little hours, the antiphons of the little hours in Lent.
  Each season is read from a whole week, so what the whole week says comes
  first and what only some days say is marked with those days (*Feria II et
  Feria V*: the Eastertide versicles of Matins change with the weekday). A
  hymn of the year sung with the season's last verse (*Deo Patri sit gloria,
  Qui a mortuis surrexit* …) is not printed again: *De hymnis* gives the
  verse once and the hymns that take it. Eastertide adds the versicles of the
  three Nocturns for a feast or Sunday of nine lessons whose Matins are the
  Psalter's. This is where the Proper of the Season's missing seasonal hymns
  now are.

### Measured (Latin and English, Letter)

| Book | Time | Pages | Size |
|---|---|---|---|
| Common of the Saints (1960) | 15 s | 561 | 4.0 MB |
| — without the alternative lessons | 11 s | 416 | 2.9 MB |
| All eight parts, 1960 | 76 s | 2,394 | 18.0 MB |
| All eight parts, 1960, without the alternative lessons | 76 s | 2,248 | 16.8 MB |
| All eight parts, Monastic 1963 | 89 s | 2,617 | 18.9 MB |

With the print-on-demand margins and the short *Glória Patri* and *Per
Dóminum* (above), the complete 1960 book is 2,241 pages (78 s, 17.4 MB) where
it was 2,394, and a Monastic 1963 book at 7 pt in Book Antiqua 1,423 where it
was 1,523 (15.1 MB). Printing each repeated text once takes them to 1,793
(1,717 without the alternative lessons; the Common of the Saints 519 → 241)
and 1,078 pages: 3,348 and 4,260 references, every one with its page, and
each page checked to hold the text referred to. Running the headings into
their first lines, references to parts of sections and the tighter heading
spacing take the 1960 book to 1,626 pages (1,553 without the alternative
lessons; 2,089 with every text in full), and a Monastic 1963 book in A4,
Times New Roman 7 pt, without the alternative lessons, from 853 to 716
pages (4,033 references, 301 of them to part of a section; again every one
with its page, checked).

Times are from source; the app itself took 76 s for the complete 1960 book
(longer on its first run after a rebuild, while the new files are first
read; 95 s on a later day while OneDrive was busy syncing the project folder,
the busiest process on the machine then), with `PATH` cut down to
`C:\Windows\system32;C:\Windows`. A Monastic 1963 book of all eight parts
(1,990 pages at 8 pt) took 91 s. In that 1960 book
all 855 contents rows link to their page, all 856 bookmarks land on a page
carrying their title, and the full Te Deum appears once, in the Ordinary. Volumes are cut to the same size as before, so the
typesetting peak stays near the 1.12 GB measured for the first three parts.

### How it works

The engine does all of the liturgical work. The Proper of the Season, the
Proper of the Saints, the Common and the fixed texts (the prayers, the Te
Deum, the absolutions and blessings, the antiphons of Our Lady) are *files*
in its data, read through two of its own routines called outside any web
request (`engine_dump.pl`, run with the bundled Perl):

- `setupstring($lang, $file)` loads each file for the version and language:
  version conditions (the raw `[Rank]` of 29 Sep holds three variants; the
  right one comes back), the 5,402 `@` cross-references, the fall-back to
  Latin, and the Monastic / Cistercian / Dominican overlays on the Roman files.
- `resolve_refs($text, $lang)` expands the files' shorthand — the 75 `$`/`&`
  macros (`$Per Dominum` → the full conclusion and ℟. Amen; `&psalm(109)` →
  the numbered psalm), `V.`/`R.` → ℣/℟, rubric lines — into the same HTML
  `dooffice.py` already parses, so the parser and typesetter take it unchanged.
  The dumper then applies the last date-free steps of the website's display
  chain: the version's Latin spelling (`spell_var`: 1960 writes *Iesu*,
  *eúndem*; older versions *Génitrix*) and the removal of chant markers.

Even *which* files make up a part comes from the engine: the saints from the
version's calendar chain (`get_from_directorium('kalendar', …)`, which walks
1960 → 1955 → 1954 … 1570, each calendar listing only its changes); the season
from its variant table (`get_from_directorium('tempora', …)`, which maps
`Tempora/Adv1-0` to the version's own file). The Calendar's rank names come
from the engine's own table (`[Festa]` in `Psalterium/Comment.txt`, itself
conditioned by version). A part takes 6–7 s to read.

The Ordinary, the Psalter and the Common of the Seasons are not files: they
are the frame every day's office is assembled on, by the engine's code. So
they are read from **offices the engine assembles** (`dopsalter.py`): asked
for a day with the saints left out (`testmode=Temporal`), `officium.pl` gives
the office of the season, and it labels each part of each hour with where that
part came from — `{ex Psalterio secundum diem}`, `{ex Psalterio secundum
tempora}`, `{ex Proprio de Tempore}` … Sixty-two days are rendered (in
parallel, about 20 s): a week after Pentecost, a winter Sunday, the weekdays
of the first week of Advent (their Lauds are the second scheme), a week of each
season, the September Ember Saturday, and two days of the Litany (Rogation
Monday and 25 April). Then:

- the **Psalter** keeps what the engine labels as the Psalter's;
- the **Ordinary** keeps in full what has no label — it is said alike every
  day — and puts a rubric where the rest goes (texts not said on the sample
  Monday, like the ferial preces, are taken from the Advent Wednesday);
- the **Common of the Seasons** keeps what a season's day says that is new —
  compared, by a fingerprint of each line blind to accents and spelling, with
  the Psalter, the Ordinary and the Proper of the Season, so nothing is
  printed twice (in Advent the little hours take the antiphons of Lauds of
  the Sunday, so those stay in the Proper of the Season; a section that is
  mostly new, like Lauds' chapter, hymn and versicle, is printed whole).

When neither book language is Latin, each day is also rendered in Latin alone,
just to read the labels (the hours line up section for section).

What `dobreviary.py` adds for the dumped parts is only what a book needs and
the engine has no notion of: which hour each section belongs to and a heading
for it (263 distinct section names occur; the common ones are placed
explicitly, anything unrecognised is still printed under its own name in a
closing *Alia* group), one form of each hymn (the monastic one for monastic
versions), leaving out the Mass texts that share these files, and the book's
order.

Things that turned up while building it:

- **Borrowed texts.** `[Rule] ex Sancti/05-08` means "the rest as on 8 May".
  When that source is itself in the book (1 January borrows from Christmas),
  the office says so — *Cetera ut in: In Nativitate Domini · The rest as in:
  Nativity of Our Lord*. When it is not — 1960 dropped 8 May, yet Michaelmas
  still takes its Vespers, Lauds and hymns from it — the source is loaded and
  merged in, so Michaelmas is complete.
- **The page of "the rest".** Since October 2026 each *Cetera ut in* gives the
  page of the office it names, in each language, as the book's other
  references do: *Cetera ut in: Commune Apostolorum, pag. 663 · The rest as
  in: Common of Apostles, p. 663*, under the office's title, or in both
  columns where it is the office's only text. A note named the Common by its
  key alone (*vide C5*), which is now taken as the Common's file. The Proper
  of the Saints names the Common printed after it, and the Common names
  offices printed after their own, so a page can be named before it is
  typeset: the book is typeset in pieces, and a piece whose notes name a page
  of a later piece is typeset again once every page is known. The number sits
  in a box of fixed width, so the second setting moves nothing; it is checked
  (the same number of pages, or the build stops). A note whose office the
  book does not print (the Common left out) keeps its words alone. The 1960
  book (Letter): its 334 notes in each language all with their page; 84 s,
  of which 25 s setting two of its three pieces again; 1,610 pages, as
  before. `tools/audit_references.py` checks every one: the office named is
  headed on that page (its title among the page's headings or, in the second
  language, the translation under one). The 1960 book 668 of 668; the Proper
  of the Saints and the Common, Monastic 1963, 306 of 306, and with English
  first 616 of 616; a set of two volumes 382 and 444; a book without the
  Common the 16 that name a feast in it. With every note's page moved on by
  one, 576 of 616 fail; the rest name an office whose title begins a heading
  on the next page (*Commune Evangelistarum*, *Commune Evangelistarum tempore
  Paschali*).

  The audit needed three things for it. It read the note under a title only
  where a piece of it crossed the middle of the page, but PyMuPDF gives the
  red page and the second language as pieces on one side of the middle, and
  a short last line ("pag. 6" with its box) can stop short of it: a row is now
  centred when its text touches the gutter's middle, where a column's never
  is, or runs across it with no more than a space. A note's name runs to its
  page but never past "·", "—", "…" or ":", so a note without a page cannot
  take the next one's. And with English first, the English is the left
  column: the allowance for the English giving the page after the Latin's
  (its text a row lower) followed the right column, and failed 2 references
  of that book (as the audit before these changes did too).
- **Psalm references.** Antiphons end in the psalm they go with (`;;8`,
  `;;88(2-19)`, `;;14 (Alleluia.)`); they print as a small red *Ps. 8*, as in a
  breviary — 2,267 of them in the 1960 book.
- **Stanza breaks.** A line of `_` is the data's stanza break, turned into
  spacing further down the website's display chain than `resolve_refs`.
- **Ferias without propers** (the weekdays after Pentecost from August on,
  whose Matins readings come from the "readings of the month" files) are left
  out, as a printed breviary does; those monthly readings follow the Sundays
  after Pentecost as *Hebdomada I Augusti — Dominica* and so on.
- **Fonts outside a request.** The engine's display fonts come from the
  user's settings, which it cannot read outside a web request, so small red
  rubrics (*(Fit reverentia)*, *flexis genibus*) came out as plain text; the
  dumper now sets the site's defaults. This also improved the three parts
  built in the first session.
- **The engine's labels are loose in places.** It calls a weekday's
  Benedictus antiphon "of the Proper of the Season" even where it comes from
  the Psalter's own data, so the Psalter checks such antiphons against the
  Proper of the Season before leaving them out.
- **The Te Deum.** The files end the last lesson of an office with the macro
  `&teDeum`, which the engine expands into the whole hymn — 492 times in the
  data. The dumper puts a one-line rubric in its place (*Te Deum, ut in
  Ordinario* / *Te Deum, as in the Ordinary*); the hymn itself is in the
  Ordinary. The dated PDFs, which are each day's office in full, keep it.
- **Psalms of the weekday.** In the monastic and Cistercian offices of octave
  days (and Ascensiontide, the days after Epiphany …) each Nocturn has one
  antiphon and then bare `;;` lines: "the next psalm, from the Psalter's day of
  the week" — the engine's *Antiphonas per Octavam cum Psalmis de Feria*. The
  book prints the antiphon and the rubric *Psalmi de Feria currenti*; a line
  that is only a psalm number (`;;33`, one antiphon over a Nocturn in
  Eastertide) joins the antiphon before it: *Ps. 18, 33, 44*.
- **The Nocturns.** `[Ant Matutinum]` is one list for all of Matins. The
  book used to print it as one block under *Antiphonæ*, ahead of the
  Invitatory, with nothing to say where a Nocturn began. The builder now divides
  it as the engine does (`getantmatutinum`, `psalmi_matutinum_monastic`):
  - **How it divides:** three lines to a Roman Nocturn, six to a monastic
    one, then the monastic canticles' line. Where the list has its versicles
    in it, each Nocturn ends at its ℣. ℟. A list of any other length (a
    single Nocturn, as in Easter week, or a short list) is numbered through
    without Nocturn headings.
  - **The third Nocturn's antiphon:** the monastic `[Ant Matutinum 3N]` (the
    office's own, or that of the office it takes the rest from) goes in
    the third Nocturn, over the canticles. Before, its canticles' numbers
    were run onto the twelfth antiphon (*Ps. 98, 249, 250, 251*) and the
    antiphon was printed elsewhere.
  - **The chapter:** the monastic chapter in place of the third Nocturn
    (`[MM Capitulum]`) follows the versicles, as *Capitulum in fine II
    Nocturni*.
  - **One-antiphon substitutions:** `[Ant Matutinum 11]` and `[Ant Matutinum
    12]` replace one antiphon of the Common (Holy Innocents, the
    Annunciation). They are headed by its place (*In III Nocturno,
    antiphona 2*). An office whose rule does not call for one leaves it out,
    as the engine does. `[Ant Matutinum2]` and `[Ant MatutinumBMV]` are
    building blocks and are left out. All four used to go to *Alia* under
    their raw names.
  - **References:** a reference to a whole set of antiphons does not carry
    the first Nocturn's heading. A reference to part of a set neither begins
    nor ends on a Nocturn heading.

  Over every office of all fifteen versions:

  | Matins antiphon lists | Count |
  |---|---|
  | Divided into Nocturns | 1,453 |
  | Numbered through | 144 |
  | Left as they are (*Psalmi de Feria* without a Nocturn pattern) | 58 |

  The third Nocturns that show only their canticles' numbers are offices whose
  data has no antiphon for them (Barroux 30 May, the Cistercian 13 November).
- **Where the version's file is.** A Monastic or Dominican file the version's
  table names may exist only in the Roman folder (`TemporaM/Pent03-2Feria` is
  `Tempora/Pent03-2Feria`), a Cistercian one only in the Monastic folder; the
  dumper now looks for them as the engine does (`checklatinfile`). Before, it
  fell back to the octave files, so Monastic 1963 printed the octaves of the
  Sacred Heart and of St Joseph that it no longer keeps, and the Cistercian
  book took 181 offices from the Roman files instead of the Monastic ones.
- **Two columns of different length.** The engine gives the two languages
  line for line almost everywhere; where it does not (the Latin sets *Homilia
  sancti N.* on a line of its own, the English runs it into the lesson), the
  columns are lined up by the kind of each line — heading, rubric, versicle,
  text — so the one extra line leaves a gap beside it instead of pushing the
  rest of the other column out of step.
- **The monastic sections.** The monastic, Cistercian and Dominican files use
  section names of their own, which went to the closing *Alia* group under
  their raw names (770 of them in a Monastic 1963 book). Each is now placed as
  the engine reads it: the antiphon of the third Nocturn, the short
  responsories of Lauds, Vespers and the little hours (monastic Lauds and
  Vespers borrow the Roman one of Terce and of Sext when they have none of
  their own, so those move there), the First Vespers responsory (Dominican,
  Cistercian), the Gospels *in 2. loco* …, the Cistercian short lesson and
  invitatory of three lessons, the commemorations of an octave, the Dominican
  versicle before Lauds, Compline's *Nunc dimittis* antiphons, the lessons of
  Our Lady on Saturday by month. Sections the engine never reads by name —
  the data's building blocks (`AntMatutinumM`, pulled into `Ant Matutinum` by
  reference), another family's variants, switches — are left out, and the
  Ascensiontide check still finds every line.
- **What was left under *Alia*.** Every section that still went to *Alia* was
  traced to whether the engine reads it by name or the data only pulls it into
  another section (43 in a Monastic 1963 book, 26 in a 1960 one). None remain
  in Monastic 1963.
  - **Read by name, now placed:**
    - the hymns' doxology for a feast (`[Doxology]`, Transfiguration …) and
      All Souls' close of every hour (`[Conclusio]`), under a new heading at
      the head of the office: *In toto Officio / Throughout the Office*;
    - the prayer of the weekdays after Trinity Sunday (`[OratioW]`, at
      Lauds);
    - Christmas's First Vespers chapter;
    - a Common's prayer for several Popes (`[Oratio pro plurium]`);
    - the commemoration of an octave (`[Octava]`);
    - the Tridentine books' own responsories (`[ResponsoryT2]`, in place of
      the other; left out elsewhere).
  - **Left out:** building blocks such as the Saturday antiphons of Our Lady
    (`Ant VesperaBMV`) or Jude's lessons, and sections no rule reads (a
    placeholder `from tempora`, St Anselm's `AltLectio`).
  - **All Souls:** the order of each of its hours is written with
    `&special('Initial')`, `&special('Oratio mortuorum')`. The engine expands
    these against the day it is saying, and the dump's day is another, so
    they came out empty: the hours lacked their opening and their prayer, and
    the parts were printed loose under *Alia*. `engine_dump.pl` now expands
    them from the office's own sections, which are then not printed again.
  - **Other versions:** a few rare ones remain in the Barroux, Cistercian
    and Dominican books.
- **The Commons, told apart.** The data has a file for each form of a Common:
  - `C2-1` is the Common of one Martyr Bishop with the prayer and third
    Nocturn of its second Mass, *Sacerdotes Dei*;
  - `C2a` is for a martyr who was not a bishop;
  - `C10a`, `C10b` … are Our Lady on Saturday by season.

  A form that takes its parent whole takes the parent's `[Officium]` too, so
  a monastic volume printed five Commons as *Commune Unius Martyris Pontificis* and
  six as *Sanctæ Mariæ Sabbato*. The monastic Evangelists were *Commune
  Apostolorum*. Each was printed whole, about 200 pages in a monastic volume.
  Now:
  - **Names:** each Common is named as the website names it
    (`horas.dialog [communes]`), with an English name. Where two would read
    alike, the Mass is added: *Commune Unius Martyris Pontificis (Missa
    Sacerdotes Dei)*. For Our Lady on Saturday it is the season: *(in
    Adventu)*.
  - **Contents:** a form whose parent is in the book prints only what is its
    own (for `C2-1`, its prayer and lessons IX–XII), then *Cetera ut in:
    Commune Unius Martyris Pontificis (Missa Statuit)*. A form identical to
    its parent is that line alone.
  - **The saints:** their notes use the same names.
  - **Size:** the monastic Common (without the alternative lessons) went from
    15,690 lines of text to 4,531.
  - **Self-references:** C10 had pointed "the rest" at itself (`vide C10`);
    it no longer does.
- **References to nowhere.** A few references in the data lead to no text,
  and the engine prints its own "Sancti/07-02:Capitulum Sexta is missing!" (so
  does the website). The book leaves those notes out; the Dominican ones that
  mean "the first antiphon of Lauds, with these psalms" (Epiphany, the
  Apostles) are completed from the office's own antiphons.
- **A font left open.** Palm Sunday's Passion under the 1960 rubrics starts
  with `v.~`, a large initial joined to the title on the next line ("Pássio
  Dómini…"). The engine makes a `v.` line's first letter the initial before
  it joins the lines, so the initial is of nothing. Its `setfont()` then
  returns a `<FONT SIZE='+2' COLOR="red">` with no `</FONT>`, and the whole
  Passion, in both languages, was set as one huge red title (the website does
  the same). `engine_dump.pl` joins the two lines first, so the initial is
  the P of *Pássio*. A `!` line with nothing after it opens a red font the
  same way (the English Introit of the Sunday after Epiphany); such an empty
  opening tag is now dropped. No section of any version's Masses or offices
  has an unclosed font left.
- **Quotes that drew as boxes.** Some English texts were once in
  Windows-1252 and were read as Latin-1, so their curly quotes and dashes
  are control characters (U+0092 for ’, U+0094 for ”, U+0097 for —). No font
  draws those. There were eight boxes in a two-volume monastic set: "the
  lion’s mouth" in Palm Sunday's Tract, "Holy Zion’s Help" in the hymn of the
  Dedication, the Seven Sorrows hymn. `dooffice.parse` reads them as the
  characters they were.
- **Running heads** now name an office that *begins* on the page, not the
  one in force at its top (which put the Saturday of the Psalter over the
  first page of Advent). The dated PDFs share the fix.
- **The Gospel at monastic Matins.** On a day of twelve lessons the monastic
  office reads the Gospel of the day after the twelfth responsory, before the
  *Te decet laus* (monastic.pl, `lectioE`). The engine takes it from the
  office's own `[Evangelium]`, else from the day's *Mass* (the same file
  under `missa/`, without the M/Cist folder), else from the Common. The data
  keeps most of them with the Mass, where a book read from the office files
  never looked: only the Commons and 18 offices printed theirs, and 85
  Sundays and feasts (the Sundays of Advent and after Epiphany and Pentecost,
  the Epiphany, the Purification, St Joseph, Sts Peter and Paul …) went from
  Responsory XII straight to Lauds. The dumper now looks where the engine
  looks, on the days it reads a Gospel (the same test: *12 lectiones* in the
  rule, or in the older monastic versions a rank of three Nocturns), and the
  book prints it in both languages, a Gospel already printed in the same book
  or volume as a reference. Checked against the engine itself: every Gospel
  its Matins read on the 175 days of 2026–27 that have one (87 different
  Gospels) is in the book. Two Mass Gospels (the 2nd Sunday after Easter, the
  7th after Pentecost) end in `~`, the data's "joined to the next line", and
  `resolve_refs` drops a last line that waits for one; the dumper drops the
  `~`. The Gospel is placed after Responsory XII. The Commons' Gospels had
  been printed between the ninth lesson and the tenth, where a Roman Matins
  ends, and now follow Responsory XII too. So does the Te Deum. The data
  ends the last lesson with it, as a Roman Matins would, so the book printed
  *Te Deum* before Responsory XII, on days of three lessons, and not at all
  where the lessons have none (Advent I). The monastic engine takes it off
  every lesson and says it only after the twelfth responsory
  (`tedeum_required`: `$num == 12`; checked: its Matins of three lessons,
  Easter Monday or a feast of the third class, has none). The dumper now
  does the same: no lesson keeps it, and the 164 Monastic 1963 offices of
  twelve lessons get a line of their own after Responsory XII, so the order
  reads Responsory XII, *Te Deum, ut in Ordinario*, Gospel. The Roman office has no such
  reading: its Matins goes from the ninth lesson to the Te Deum, and its
  Gospel is the opening words at the head of the homily (*… Et réliqua*),
  which the book already prints. Measured on a half-letter set in four
  volumes (7 pt, alternatives off): the Gospels, Christ the King and the
  Second Sunday after Christmas (below) add 38 pages, from 626, 680, 621
  and 631 to 635, 685, 628 and 648. Referring to repeated lessons (see *A
  repeated text printed once*) then takes 84 off: 615, 662, 608 and 629
  pages, all 18,862 references checked. The same set of *Rubrics 1960 - 2020
  USA* went from 586, 659, 633 and 623 to 566, 639, 614 and 603 pages
  (15,706 references, all checked).
- **Offices only the transfer tables name.** Christ the King is kept on the
  last Sunday of October, so no calendar lists it: the version's transfer
  tables put it on 25–31 October year by year (`10-29=10-DU`), and the Proper
  of the Saints, read from the calendar, never had it, in any version. The
  dumper now reads the transfer tables over four hundred years (every
  dominical letter with every date of Easter) and adds the feasts they put on
  a Sunday after the last day they can fall on, dated *25–31 Oct* in the
  contents (Christ the King; in the Tridentine versions also the Precious
  Blood, the Seven Sorrows and the Rosary on their Sundays). The Proper of
  the Season likewise gains the offices only those tables name, unless the
  file is another office of the book over again with a change or two (the
  Sunday within the Octave on 29 December). In Monastic 1963 that is the
  Second Sunday after Christmas (*Dominica Secunda Nativitatis*, between 2
  and 5 January), with its own lessons and Gospel.

From the command line: `DivinumOfficium.exe --make-breviary --parts
kalendarium,ordinarium,psalterium --version "Monastic - 1963" -o breviary.pdf`
(the parts: `kalendarium orationes ordinarium psalterium tempora temporis sancti
commune missa`; also `--lang2`, `--paper`, `--size`, `--black`, `--font`, `--align`,
`--rubric-colour`, `--text-colour`,
`--new-page-per-office`, `--no-alternatives`).

### The English the data lacks

Where the English files have no text for a section, the engine gives the
Latin, and the English column printed it: 813 sections of a Monastic 1963
book, about 190 of a 1960 or Divino Afflatu one (Matins lessons of the
monastic feasts, their responsories and antiphons, homily titles, a few
hymns). `translations-en.json` (beside the exe) supplies the English for those
lines, and both the breviary and *Make a PDF* use it. It has 7,495 lines from
three sources, marked on each entry (1,342 of them before the audit of all
fifteen versions, below):

- `do` (606): the same Latin translated elsewhere in the English data — the
  Roman office's copy of a responsory a monastic feast repeats, the Gospel of
  Matins whose English is only in another Mass (Palm Sunday's from the
  blessing of palms, St Gregory's from the Mass of a Coronation), and so on.
  Pairs that turned out to be misaligned in the data, metrical hymn versions
  that do not follow the Latin line by line, and citations with other numbers
  were left out and translated instead. Each pair found by the audit was
  checked against its Latin by the translator before it was kept.
- `dr` (1,295): Bible verses in the Douay-Rheims (Challoner), which is the
  translation the English data uses for the psalms, lessons and Gospels: the
  first 37 read from drbo.org, the rest from the Project Gutenberg text of it
  (as JSON, github.com/isaacronan/douay-rheims-json), whose verses are the
  English data's own in 11,376 of the 11,889 the data has (96%; most of the
  others are verses a lesson shortens). A verse is taken whole only where its
  length fits the Latin line; a shortened one was translated, the verse beside
  it.
- `ai` (5,593): the rest, translated for this project literally, in the
  "prayerbook English" of the other texts (thee and thou, *Holy Ghost*,
  *Homily by St. N., Bishop*).

**The AI translations are marked.** Each `ai` line ends with a small grey
superscript *AI* — in the breviary and in *Make a PDF*, and on a reference
to such a text — and the title page says what the mark means (*English
marked AI was translated for this edition by AI, where the Divinum Officium
English has none*). The `do` and `dr` lines are existing translations and are
not marked. The mark takes no room: the Monastic 1963 book above is 716 pages
with it and without it, carrying 1,321 marks. *Mark English translated by AI*
under Page (on by default) or `--no-ai-mark` turns it off, note included.

A line is found by its Latin, ignoring accents, j/i, æ/ae, the labels the book
adds (℟., ℣., *Ant.*, numbers) and an antiphon's psalm, so one entry serves
every version that has the text. All fifteen versions are now covered (see
*Every version's texts, audited*); what is left is not missing English:
*Conclusio specialis* is a directive, and *Alleluia* is the same in both. St
George's ninth lesson (`Lectio94`) was
English in the Latin file as well. It now has the Latin: the historical
lesson approved for the dioceses of England, as Guéranger's *Liturgical Year*
prints it (one full stop after *fuisset* made a comma). The correction is kept
in `data-fixes.txt` (see *Corrections to the data*). To add a line, add an
entry under `entries` (the key is what `dotranslate.key()` gives for the
Latin) and run `build-exe.py --quick`.

### Every version's texts, audited

`tools/audit_texts.py` reads what the breviary prints of the variable parts --
the Proper of the Season, the Common of the Seasons, the Proper of the Saints
and the Common of the Saints, Latin beside English -- for each of the fifteen
versions, through the builder itself and without typesetting (3 min 30 s for
all fifteen in a cloud session, four at a time). It counts:

- Latin left in the English column, and English in the Latin column;
- references the engine left as they are (`@Sancti/12-25:Octava`);
- what the engine prints where it finds no text (*Psalm not found*,
  *Commune/C1a:Lectio8 is missing!*);
- letters of other alphabets among the Latin ones;
- lessons whose English is more than 2.2 times the Latin's length, or less
  than 0.45 of it.

Its exit status is 1 if anything but lesson lengths is found.

Distinct lines of Latin in the English column, before:

| Version | Lines | Version | Lines |
|---|---|---|---|
| Tridentine 1570 | 159 | Monastic 1617 | 196 |
| Tridentine 1888, 1906 | 87 each | Monastic 1930 | 368 |
| Divino Afflatu 1939 | 36 | Monastic 1963 | 30 |
| Divino Afflatu 1954 | 34 | Monastic 1963 Barroux | 353 |
| Reduced 1955 | 30 | Cistercian 1951 | 2,254 |
| Rubrics 1960, 2020 USA | 30 each | Cistercian Altovadensis | 2,322 |
| | | Dominican 1962 | 3,294 |

Together, 6,176 distinct lines (760,000 letters), most of them the Dominican
and Cistercian offices' own lessons, responsories, antiphons and hymns. After:
none in any version. They were filled in `translations-en.json`: 1,023 from
the English data's own translation of the same Latin, 1,257 Douay-Rheims
verses, the rest translated by AI in 22 parts, each line of the project's own
English that was paired automatically checked against its Latin (534 of the
1,023 were a neighbouring line, a metrical hymn or a looser rendering, and were
translated instead).

**Lessons cut at Latin words.** The Cistercian and Dominican Latin make many
lessons by cutting a Roman lesson at Latin words or Latin punctuation, as the
monastic files do (see *Corrections to the data*); with no English section,
the engine applies the same pattern to the English, which it does not fit. Of
2,896 such cuts in the data, 341 left the English with a different part of the
lesson from the Latin (the whole lesson beside a third of it, or verses 8b to
10 of Habacuc lost to a semicolon). 847 English sections in `data-fixes.txt`
now cut the English where the English translation begins the Latin's sentence,
each checked with the engine's own substitution code (`do_inclusion_substitutions`)
against the Latin's cut: the same start, the same end. After them, none differ
by more than 15% of the text; the 443 that differ at all differ by less:
capitals, a † the English has not, and the like.

**Other corrections**, in `data-fixes.txt`, each with its reason and source:

| Correction | Count |
|---|---|
| Latin slips the translators met: *homo cenæ* for *hora cenæ* (Luke 14:17), *ex femine* for *ex semine*, *Spíritus* for *Spíritu*, OCR misreadings (*conteraptum*, *amixit*, *dliis*), a clause lost by eye-skip between two *in hoc mundo* (restored from the same lesson in `Sancti/02-01`) | 51 sections, 76 slips |
| Cyrillic, Arabic or Greek letters inside Latin words (*oсcisiónem*, *exsultࢱtio*, *Носest*, *Aρόstolos*) | 8 |
| A Latin reference naming no section (`CommuneOP/C5`, printed *is missing!*), a substitution without its closing slash (`TemporaOP/Quad4-3`), *qui{us* | 3 |
| The Cistercian Sts Peter and Paul's Gospel, read from a file the data has nowhere | 2 (Latin, English) |
| English: a citation in parentheses at a line's start, which the engine reads as a condition and so dropped St Januarius's homily; a malformed cut that left the monastic Purification's eleventh lesson empty; St Francis Borgia's fifth lesson half in his fourth; a St Theodore commemoration the Latin has not; the old long life of St Denis beside the new short Latin (translated by AI); the Barroux Holy Family's English taken from another Sunday; braces for parentheses, a stray `s/$/~/`, a word cut short | 18 |

**In the code.** `engine_dump.pl` follows a commemoration's references as the
engine's `getrefs` does: `:Octava` and `:Commemoratio` are the section numbered
for the hour (*Octava 2* at Lauds, *Octava 3* at second Vespers), `:Oratio` the
antiphon and versicle of the hour with its collect, `:Oratio proper` without
it, titled only where the text gives no title. The Christmas octave's
commemorations (Tridentine, Divino Afflatu, Monastic 1617 and 1930,
Cistercian) printed as
`@Sancti/12-25:Octava`; they are now the antiphon, versicle and collect. It
also reads a path with a space in it (`Sancti/aliquibus locis/…`), *9-12* as
*09-12* (the Mass of the Rosary names it so), and a reference inside a Mass
text among the Masses first. `dotranslate.py` no longer keeps the Latin of a
line that is one small red run (*Sine intervallo sequitur*), taking it for a
psalm number after the text; `dopsalter.py` drops a season's versicle that is
the engine's *Psalm not found* (the monastic Friday before Pentecost, 1617 and
1930); the Dominican *Ant Completorium1* and *3* are Compline's antiphons after
first and second Vespers, not loose under *Alia*.

After it all, `tools/audit_texts.py` finds nothing in any version: no Latin in
the English column, no reference, no engine message, no other alphabet, no
lesson out of proportion. Whole books, built in a cloud session (Linux fonts,
so not Windows's page counts):

| Book | Pages | Built in | References verified |
|---|---|---|---|
| Monastic 1963, all parts | 1,511 | 1 min 31 s | 5,566 of 5,566 |
| Rubrics 1960, all parts | 1,560 | 1 min 26 s | 4,074 of 4,074 |
| Cistercian 1951, all parts | 1,683 | 1 min 37 s | 7,260 of 7,260 |
| Dominican 1962, the Propers and the Common | 1,141 | 57 s | 3,720 of 3,720 |

**The missing lessons, from their source.** The second day in the octave of
the Assumption (`Sancti/08-16bmv`, read by the Tridentine versions and
Monastic 1617) gave lessons VII to IX, St Augustine on Martha and Mary, only
by their first and last words, in Divinum Officium's own repository too. They
are now whole: St Augustine's Sermon 104 (*de Verbis Domini* 27), §§2-3, from
augustinus.it, whose words begin and end each lesson exactly where the data's
did; the breviary's own first and last words are kept (*Quid autem putamus
nos…*, *cur non omnes*, *uni instet scientiæ*), the spelling is the file's
(æ, j), and the citation, which was "...", is *Sermo 27 de Verbis Domini*.
Their English, by AI, is in `translations-en.json`.

**Garbled passages settled from their sources** (la.wikisource.org), 9
sections more: St Leo's Passion sermon (*postquam tatis susceptione
infirmicata virtutis* is *postquam per susceptiónem infirmitátis poténtia est
clarificáta virtútis*, Sermo 60), St Ambrose on Luke (*minus usu clausa* is
*impérvia usu clausa*; *Talem déxteram sibi locat, Pater ad déxteram locat* is
*Talem sibi Pater ad déxteram locat*), St Maximus of Turin (*Si sanctitatis
imaginadam pro stítiam* is *Si pro quadam sanctitátis imágine tristítiam*), a
lesson of St Hilary cited as a homily of St Gregory, and St Gregory's homily
printed with u for v throughout (*conujuio*, *ujuendo*). The English of those
lines was brought into line with the corrected Latin.

**From printed breviaries** (archive.org's scans, with the internet open), 10
sections more, each reading found in the printed books, most in several
editions:

| Passage | The data had | The books have |
|---|---|---|
| St Thérèse, Vespers hymn (monastic) | *Quæ casta vir ut ángelus* | *Quæ casta virgo, ut ángelus* (Subiaco 1957, Lille 1950, Versailles 1962) |
| St Margaret Mary, lessons VII and VIII (monastic) | *petierat, illustria*; *cætum inscripsit* | *petierat, ut illustria*; *cœtui adscripsit* (Breviarium Romanum 1850-1904, Monasticum 1930) |
| Sts Bernard, Mary and Grace of Alzira (Cistercian) | *utrámque aggrehis compértis* | *utrámque aggregávit. Impius vero frater his compértis* (Officia propria, 1703) |
| St Mary Magdalene (Dominican) | *astans, incessánte, crine solúto* | *incessánter* (Breviarium O.P. 1894, 1909, 1962) |
| St Hyacinth, Matins hymn (Dominican) | *Dum frangit hostis róbor* | *róbora* (Breviarium O.P. 1909, 1962; Analecta hymnica 43) |
| Bl. Vincent Kadłubek (Cistercian) | *ita insectátus est, ut pravos populórum mores, et collápsam pietátem* | *ita insectátus est pravos populórum mores, ut collápsam pietátem* (Polish propers 1770, 1780, 1880) |
| St William (monastic) | *in solículo Monte* | *in Solículo Monte* (Officia propria O.S.B., 1715; the Roman file's *solículo monte* is the Breviarium Romanum's) |
| St Gabriel, Lauds antiphon and sixth responsory | *qui asto ante Dóminum*; *Gábriel Angelus … loqui te* | *ante Deum* (Luke 1:19); *Gábriel, qui asto ante Deum: et missus sum loqui ad te* (Bréviaire Romain, Propre des Saints) |

The English of the lines whose sense changed was brought into line. St Joan of
Arc's Matins hymn, which seemed to lack its end, was whole: a blank line stood
between its third and fourth stanzas where the data marks a stanza with `_`,
so the two printed run together; it is marked now.

**Not done:**

- One antiphon has no printed source: the monastic Lauds antiphon of Our Lady
  of Guadalupe (`SanctiM/12-12b`), *Laudemus * laudaverunt in terra nostra, et
  laudamus super Dei Genitrix*, added to Divinum Officium in November 2025 with
  no source given. It looks like the Roman office's *Flores apparuérunt * in
  terra nostra: te laudámus, Sancta Dei Génetrix*, but nothing printed shows
  that antiphon in this place. It is printed as the data has it.
- The *Cantilenæ* (sung) copy of St Thérèse's hymn,
  `Latin-gabc/SanctiM/10-03b.txt`, has the same *vir*; the breviary does not
  use it.
- 31 of the English cuts include a line the translators translated from the
  Latin's own words (the Latin adds a sentence that no English file has); that
  English is by AI, in `data-fixes.txt`, and so carries no grey *AI* mark.

### The Coverdale psalter

*English - Coverdale psalter*, in the language lists of the breviary, *Make a
PDF* and the site, is the English with the psalms of the Book of Common Prayer
(Miles Coverdale's, pointed for singing) in place of the Douay's: all 150
psalms, the Venite at the invitatory, and the Magnificat and Benedictus.
Everything else is the English as before: antiphons, lessons, the other
canticles (the Nunc dimittis among them). So an antiphon may quote its psalm
in the Douay's words beside the Coverdale.

It is a language of its own to the engine, `English-Coverdale`, whose folder
holds only these files; whatever a folder like that lacks, the engine takes
from the language before the dash (as `Polski-Newer`, a Polish psalter, does
already). `tools/make_coverdale.py` makes the files, into
`data-additions/English-Coverdale/`, from

- `sources/coverdale/psalter.txt`: the Prayer Book's thirty-day psalter, as
  given;
- `sources/coverdale/canticles.txt`: the Magnificat and Benedictus, with the
  verse numbers (Luke 1), a `*` at the Prayer Book's colon and a `+` for the
  sign of the cross added.

`datafixes.py` copies `data-additions/` into the data with the corrections
(see *Corrections to the data*), and an entry in `data-fixes.txt` adds the
language to `horas.dialog`: the engine accepts only the languages listed
there. After changing a source:

```bash
python tools/make_coverdale.py
python datafixes.py
```

What the script does with the psalter:

- **Takes the psalms and verses only.** It leaves out the day headings,
  *Morning/Evening Prayer*, and the Gloria and Amen after each psalm (the engine
  adds its own Gloria). It joins the psalms the thirty days divide into parts
  (Psalm 119's twenty-two; I. and II. of 18, 37, 78, 89, 105–107), numbers the
  first verse of each psalm or part, and joins verses broken over two lines.
- **Numbers the psalms as the Latin does.** The Prayer Book's 110 is the
  Latin's 109. The Latin's 9 is the Prayer Book's 9 and 10, its 113 is 114
  and 115, its 114 and 115 are 116, and its 146 and 147 are 147.
- **Numbers the verses as the Latin does.** The Prayer Book divides verses
  its own way: 86 psalms have a different number of verses from the Latin.
  So each psalm is lined up against the Douay English, which follows the Latin
  line for line, by the words they share, and each Coverdale verse takes the
  number of the Latin line beside it:
  - one verse beside one line: 2,232;
  - one verse holding two of the Latin's lines: 155;
  - two verses sharing one line: 52 (the second takes the number printed inside
    that line, "(9)", or else b);
  - other groupings: 4.

  One place the two divide too differently to line up by words (Latin
  111:5–7) is numbered by hand in the script.
- **Checks the result.** Every place the Latin's schedule divides a psalm
  (`118(33-48)`, `36(27-40)`, 173 in all) must fall between two Coverdale
  verses, so each part has the right verses, and every verse must have one `*`.
- **Corrects the source:**
  - the `*` three verses lacked (4:1, 5:3, 11:1; the accents show where);
  - the parentheses of 7:4 and 49:8, since the engine prints anything in
    parentheses as a red rubric;
  - two stray letters (*LŐRD*, *İ*).

  The pointing's accents and `†` are kept.
- **Fits the Venite to the invitatory's five parts.** It carries the marks at
  which the engine cuts the invitatory on some days, so in Passiontide it
  begins at *As in the provocation*. The same text, in the Latin's divisions,
  is Psalm 94 (Epiphany).

**Pairing the columns.** The book sets each Coverdale verse beside the Latin
verse with the same number. Where one Coverdale verse is the Latin's 50:3a
and 50:3b, the 3b line has space beside it, and the reverse where two
Coverdale verses share one Latin line. This pairing by verse numbers is used
wherever a psalm's two columns differ, and the references to repeated text
(*usque ad*…) work on the same rows. The Douay psalms pair line for line, as
before. The 1960s versions print no verse letters, so a Latin verse in two
lines shows its number twice.

**Measured** on the Monastic 1963 book at the settings of run 15 (A4, Times
New Roman 7 pt, alternatives off):

- **Pages:** 743 with the Coverdale psalter, 739 with the Douay. The 4 extra
  pages are the space beside verses the two divide differently.
- **References:** `tools/audit_references.py` verifies all 7,764 of the
  Coverdale book and all 7,754 of the English one.

The pairing by verse numbers also helps the Douay English. Where it joins two
of the Latin's lines (Isaiah 33:9, Ecclesiasticus 36:18), the rest of the
canticle no longer slips out of step. Since references now work on paired
rows as well, the English book gained 36 references and lost 2 pages (722 to
720).

### One language

*Right: — none (one column) —* makes a book of one language, the left one.
Its text runs the width of the page unless **Two columns per page (one
language)** is ticked (under the languages; `--two-columns` on the command
line): then the text flows in two columns, as printed breviaries set it. Most
of a breviary is short lines -- verses, antiphons, versicles -- that leave the
right half of a wide line empty, so two columns save a third of the pages on
Letter or A4, and about a sixth on half letter, where the columns are narrow.
The title page, the contents and each part's title page stay across the page,
and so does the Calendar (its table is the page's width); a part's title page
is set in one column and the part begins on the next page in two. An office's
title is a little smaller in a column (1.12em against 1.25em), so a long one
breaks less often.

**In English**, the book is labelled in English: an English book (English or
English - Coverdale psalter on the left) used to print the English texts
under the Latin headings the two-language book gives the left column
(*Lectio I*, *Responsorium*, *Ad Laudes*, *Capitulum*). The first column's
labels now follow its language: section headings (*Lesson I*, *Responsory*,
*Chapter*, *At the Benedictus*), the hours (*At Lauds*, *At Second
Vespers*), the parts (*Proper of the Season*, in the contents, bookmarks,
running heads and title page), the Psalter's days and the Calendar's months,
the notes (*The rest as in*, *Commemoration*), the Sunday Masses (*Introit*,
*Epistle*, *Collect, as in the Office*), and the references (*Ant. at I
Vespers, p. 8*). A book with English on the left and Latin on the right gets
the same, with the Latin beneath. The names of the offices are the English
data's own, which keeps some in Latin (*Feria II infra Hebdomadam I
Adventus*).

Things that turned up on the way:
- **The Martyrology of 14 January in All Souls.** All Souls' own order of
  Prime (and the monastic commemoration of the Order's dead) says the
  Martyrology at its place: `&special('#Martyrologium')`, which the engine
  fills with the day's entry -- the day the dumper sets, 14 January 2026. Every
  book printed that date's martyrology in the office of the dead. The dumper
  now puts a rubric there (*Martyrologium, ut in Ordinario · The Martyrology,
  as in the Ordinary*).
- **A reference naming "Martyrology {anticipated}".** The engine's note after
  a heading was taken into the name a reference gives (*Martyrology
  {anticipated}, p. 472*); the name is now the heading alone.
- **Orémus beside the English prayer.** Where the English has no *Let us
  pray*, the two columns, the same length, were paired straight across: the
  English collect beside the Latin's *Orémus*, and the Latin collect a line
  lower, beside a blank -- and where a page ended between them, the English
  referred a page earlier than the Latin (found at the settings of
  October 2026, Letter, 7 pt; the same in the app's code before these
  changes). *Orémus* and *Let us pray* now pair only with each other, or with
  a gap.
- **Checking a book of one language.** `tools/audit_references.py` read
  every page as a Latin column and an English one. A book with only "pag." or
  only "p." in it (or `--one-language`) is now read as one text -- a page in
  two columns, its left column and then its right; a page across its width,
  line by line -- with every check but the pairing of the two languages.

**Measured** on Monastic 1963 (the Monastic Ordinary and Psalter, Commons and
Propers, alternatives off, 7 pt; the Coverdale psalter for the English), every
reference checked:

| Book | Letter | Half letter |
|---|---|---|
| Latin and English | 693 pages | 1,361 |
| Latin, one column | 490 | 768 |
| Latin, two columns | 330 | 639 |
| English, one column | 514 | 836 |
| English, two columns | 362 | 707 |
| Latin, two columns, 4 volumes | | 293, 313, 290, 299 |
| English, two columns, 4 volumes | | 319, 343, 316, 324 |

The window's estimate takes one language as 76% of two on Letter and A4 and
50% on the smaller papers (against its own estimate of two languages), and
two columns as 69% and 84% of one.

### The Sunday Masses

*Proprium Missarum Dominicalium — Proper of the Sunday Masses* is a part like
the others: ticked in the list (it starts unticked, at the end of the list:
it is an addition to the breviary, not part of it) and moved with ▲ ▼ to the
start or the end of the book, or of each volume. Measured on four volumes
with it first: every one of the 19,026 references checked. For each Sunday of the Season, and for Christ the
King, it prints the proper of the Mass in the order it is said: Introit, a
rubric for the Collect (*Oratio, ut in Officio · Collect, as in the
Office*: the Mass's Collect is the office's own, printed with the Sunday),
Epistle, Gradual (with the Alleluia, or the Tract in Lent), the Sequence at
Easter and Pentecost, Gospel, Offertory, Secret, Communion, Postcommunion.
The Kyrie, Gloria, Credo and the rest of the Ordinary of the Mass are not
proper and are not printed.

The texts are the project's own Mass data (`web/www/missa`), read through the
engine like the office's: `engine_dump.pl --part missa` loads each Sunday's
Mass file with `setupstring()` (version conditions, `@` references,
language fall-back) and expands it with `resolve_refs()`. The file is the one
the engine reads the monastic Gospel from (`lectioE`: the office's file under
`missa/`, without the M/Cist folder), so every version finds its Masses:
55 Sundays in Monastic 1963 (the Second Sunday after Christmas and Christ
the King among them), 54 under the 1960 rubrics and in the USA calendar. Each
Sunday is named as in the Proper of the Season. The English of the Mass data
is a modern one (*You, Your*), not the breviary's *thee* and *thy*. The
Glória Patri of the Introit and the Per Dóminum of the Secret and
Postcommunion are printed by their first words, as in the rest of the book,
and a text printed earlier in the volume (the Sunday's Gospel, already read
at monastic Matins) by its first words and page.

**In volumes**, each Sunday's Mass goes into the volume(s) its Sunday can
fall in, exactly as its office does in the Proper of the Season: the winter
volume has the Masses of Advent to Septuagesima, the autumn volume those of
the late Sundays after Pentecost, with the Sundays after Epiphany said again
in November, and Christ the King by the days it can take (25 to 31
October). A Sunday that can fall in two volumes is in both.

Two things turned up on the way:
- Reading a Sunday's office file just after its Mass file made the engine go
  round its references for ever (the 3rd Sunday after Pentecost, Monastic
  1963): `setupstring()` keeps its caches by file name, and a Mass with no
  file of its own is read from the office's under that name. The dumper reads
  every Sunday's title before any Mass file.
- Palm Sunday's Passion has lines that open with ✠, which the book sets as
  a line's large initial; the cross's own larger size was added to the
  initial's, and Typst refused the duplicate. A cross now keeps the size of
  the run it is in when that run has one.

**Measured** alone at the estimate's settings (1960, Letter, 10 pt, two
languages): 79 pages, built in 4 s.

### Headings in the day's colour

Each office of the Proper of the Season and the Proper of the Saints is
headed in its liturgical colour (*Propers' headings in the day's colour* in
the Page box, on by default; `--plain-headings` keeps them in the rubric
colour). Violet, green and black are themselves; red is the breviary red
(`#a31621`, the rubrics' own unless another is chosen); white is gold, since
white type would not show; and rose is for Gaudete and Laetare Sundays. The
hours' headings, the labels and every other rubric keep the rubric colour,
and in a book all in black (*Rubrics in colour* off) the headings are black
too and the box is greyed. The colour is in the heading's own text, so the
bookmarks and the contents read as before.

The colour is the engine's, as in the Calendar (above), with two additions
by `dobreviary.office_colour()`: rose for Gaudete and Laetare (the engine
has violet; the Roman rubrics give rose for those two Sundays), and green
for the Matins readings of August to November, the weeks after Pentecost,
whose files have no rank to read a colour from. A commemoration printed as
an office of its own takes its own saint's colour. Read for all fifteen
versions' Proper of the Season: Advent and Septuagesima to Holy Week violet,
but Gaudete and Laetare rose, Holy Thursday white and Good Friday black;
Eastertide white, but the Rogation days violet; Pentecost, its octave and
its Ember days red; Trinity, Corpus Christi and the Sacred Heart, with their
octaves, white; the September Ember days violet; the rest of the time after
Epiphany and after Pentecost green. The 1960 Propers (Latin and English,
Letter, 10 pt: 1,255 pages, 94 s) have 754 office headings, every one with
its colour: 265 green, 242 white, 147 red, 96 violet, 2 rose, 2 black. All
3,322 of their references verified.

### Matins and the Diurnal

**Book**, in the window's Office box (`--book` on the command line): *The
whole breviary* (as before), *Matins alone (Matutinale)*, *The Diurnal: the
other hours*, or *Matins and the Diurnal, as two books*. They are titled
*Matutinale Romanum* and *Diurnale Romanum* (*Monasticum*, *Cisterciense*,
*Ordinis Prædicatorum*). Two books are named after the file chosen, with
*- Matutinale* and *- Diurnale* added, and in volumes after those (*… -
Matutinale - I. Pars Prima.pdf*). They are typeset from one reading of the
engine's text, and each is finished on its own: a text repeated within it is
printed once, and its references, notes and pages are its own.

What goes where (`dobreviary.book_offices`):

- Every part keeps its place, and each office the hours of its book. The
  Propers and the Common know each text's hour (their groups): Matins and
  the alternative lessons go in the Matins book; First Vespers, Lauds, the
  little hours, Second Vespers, Compline and the commemorations in the
  Diurnal; what is said throughout the office (the doxology of the hymns)
  and other texts in both.
- Matins end with the day's prayer, which the book prints at First Vespers
  or Lauds. The Matins book gives it again at the end of an office's Matins
  where Matins are said of that office: it has Matins of its own, or says
  where they are (*Cetera ut in*). Not for a saint only commemorated, whose
  prayer is said at Lauds.
- The Psalter, the Ordinary and the Common of the Seasons by their hours:
  their Matins (the Psalter's with each day's absolutions and blessings, the
  monastic canticles; the Ordinary's with the Te Deum) in the Matins book,
  the other hours (the Litany too, said after Lauds) in the Diurnal; *De
  hymnis* in both.
- The Calendar, the prayers before and after the Office and custom parts in
  both books; the Sunday Masses in the Diurnal.
- An office left with nothing of its book is left out, unless it says where
  its texts are, with the page. A feria whose only text in the Diurnal is
  its week's prayer stays, as one line referring to it with its page, so
  that every day has its entry: in the 1960 book the Saturday of the third
  week after Easter (*Orat., pag. 182*) and the Monday to Wednesday after
  Trinity (*Orat. per hebdomadam, pag. 194*, under Trinity Sunday's Lauds).
  Their other texts are the Psalter's, as on any feria; they are in the
  Proper of the Season for their Matins lessons. (A first version left these
  four out; they are kept at the user's asking.)

Measured on the 1960 book (Latin and English, Letter, 10 pt, every part,
the Sunday Masses included), pages by part:

| Part | Breviary | Matins | Diurnal |
|---|---|---|---|
| Calendar | 10 | 10 | 10 |
| Prayers before and after the Office | 1 | 1 | 1 |
| Ordinary | 20 | 5 | 16 |
| Psalter | 146 | 40 | 108 |
| Proper of the Season | 588 | 530 (420 offices) | 77 (204 offices) |
| Common of the Seasons | 15 | 5 | 11 |
| Proper of the Saints | 649 | 570 (334 offices) | 136 (322 offices) |
| Common of the Saints | 89 | 69 | 29 |
| Sunday Masses | 75 | — | 75 |
| **The book** | **1,615** | **1,250** | **478** |

The two were made together in 95 s, where the breviary alone takes about
85. Every reference, note and page number checked: Matins 3,262 references
and 668 notes, the Diurnal 736 and 668; a Diurnal with English first; and
Monastic 1963 in two volumes each (Matins 766 and 777 pages, the Diurnal 319
and 278), all with every reference verified and every page number outside.
The window's estimate takes each part's share of these (`BOOK_SHARE`):
Matins about 1,250 pages, the Diurnal about 400 (without the Sunday Masses,
which the window leaves out at first); made from the window with the
prayers, the Ordinary and the Common, 99 and 51 pages against 100 and 60
estimated.

### The two languages on the page

Three changes made after the first Diurnal was printed (November 2026). The
last two are boxes in the breviary window's Page box, ticked at first;
`dopdf.Layout` has them off, so the dated PDFs are set as before.

**The rule under the running head** was set a paragraph's space under the
head's words, and that space follows *Space between verses*: at 90% the rule
touched the words, and at a large setting it left them. It is now a fixed
0.32 em under them whatever the spacing (`Writer.HEAD_RULE`, a stack), the
head's band is 2.2 em instead of 1.9, and the text begins 0.9 em under the
rule instead of 0.8. The dated PDFs' head has the same rule.

**Rule between the two languages** (`--no-rule` leaves it out): a line of
0.4 pt in the rubrics' colour down the middle of the space between the
columns. It runs through each run of rows and a little below it, to meet the
next across a blank line or a section's end; a heading set across the page
interrupts it. In a book all in black it is black.

**First language on the outside of each page** (`--no-mirror`): the first
language (Latin) at the left of a left-hand page and at the right of a
right-hand one, the second next to the binding, as a printed Diurnal has
them. The window's *Left* and *Right* beside the languages then read
*Outside* and *Inside*, and the preview's two pages show it. What is set
across the page stands as it is: headings, the notes under them, the
Calendar, a custom part. Both boxes are greyed for a book of one language.

How the sides are found. The two columns are equally wide, so which stands
at the left changes no line and no page. Each volume is therefore set twice
(`dopdf.mirrored_source`): once with the first language at the left of every
row, only to read back the page each row begins and ends on (a marker at its
first line and at each language's end, `typst query`); then with each row's
order written into the source — `#bi(c: 4031, o: "LLRT", …)`: L the first
language at the left, R at the right, T a row that goes over a page turn. A
T row is set in both orders at once, one upon the other, and each word is
shown in the one its page wants and hidden in the other (hidden text is not
in the PDF at all). Its text is looked through sixteen words at a time for
the turn: a group that ends on the page where the one before it ended is on
that page, and shown or hidden whole; only the group over the turn is taken
word by word, and a word cut over the turn in two pieces, cut where the piece
on the new page is as wide as what stands before the word's end. A check in
the source stops the typesetting if any row begins on another page than the
one it was measured on (it would then be measured again, up to three times).
A volume set again for the pages of its forward references (above) keeps its
rows' orders.

Two earlier ways were measured and given up, on the Monastic 1963 Matins
book at the settings of the first printed copy (Latin and English -
Coverdale, US Trade, Bookman Old Style 8 pt; 1,434 pages in two volumes,
whose typesetting takes 35 s unmirrored). Each row asking for its own page
while it is set makes Typst set the whole volume again and again: 103 s for
the second volume against 12 s, and 4.4 GB of memory; two such books at once
took 13 minutes each. With the rows' orders given, that volume takes 14 s
without its rows over a turn; those 330 rows, word by word, brought it to
137 s (a third of a second each: long lessons), and sixteen words at a time
to 30 s. The whole book: 271 s word by word, 111 s now. In the rows over a
turn the words now stand exactly where the unmirrored book has them, a
column across; word by word, each line of such a row was justified 2 pt short
(a marker after a line's last comma keeps it from hanging into the margin).
That is left only in the lines of the sixteen words over the turn.

From the engine's text to the PDF, the whole Monastic breviary as the window
makes it (nine parts, 1,751 pages) takes 2 min 53 s with the first language
outside and 1 min 30 s without; the 1960 book (Letter, 10 pt, 1,560 pages),
its text already read, 208 s and 82 s. The window's estimate of the time
takes half a minute for the engine's text and then 0.10 s a page for a
mirrored book, 0.04 s otherwise (it took 10 s and 0.02 s a page, and said
*under a minute* of books that took a minute and a half).

Made from the window itself with the choices saved after the first printed
copy (Letter, Bookman Old Style 8 pt, margins 0.5 in, the parts in another
order -- the Common before the Proper of the Saints -- with the Sunday
Masses, three custom PDFs and four blank pages at each end; *Matins and the
Diurnal, as two books*): 854 and 350 pages in 141 s, 3,952 and 926
references and 380 notes in each, all verified. The window estimated 700 and
280 pages: its estimate does not know a font's width, and Bookman Old Style
is a wide one.

`tools/audit_sides.py plain.pdf mirrored.pdf` checks the sides from the two
PDFs alone, against the same book made with `--no-mirror`: each page has the
same words; on a left-hand page every word stands where the plain book has
it; on a right-hand page every word has changed columns, or stands where it
did in a row set across the page (a word upon the page's middle, or a word's
space there); and no word is printed over another. The Calendar's pages are
compared word for word only, and so are pages the two books break at another
line (*Known limits*): they have the same words between them and are counted,
not compared. Two controls: the plain book against itself
(*No right-hand page has a word in the other column*), and a mirrored Common
with two right-hand pages put back from the plain one (both reported, *a
right-hand page's column not exchanged*). `tools/audit_references.py` knows a
mirrored book by its *pag.* being at one side on left-hand pages and at the
other on right-hand ones, and reads the columns accordingly.

### The Common of the Saints by families

The engine's Common is a tree of small files: C2 one Martyr Bishop (Mass
*Statuit*), C2-1 the same with the Mass *Sacerdotes Dei*, C2a not a Bishop,
C2b a Pope, C2p in Paschaltide and so on, most of them their parent's office
with another prayer or other lessons of the third Nocturn. Printed one by
one they made fifty Commons in the Monastic book, four of them the same
prayer for a Pope under four titles. The book now prints them by families,
as a printed breviary does (`dobreviary.merge_commons`, `COMMON_FAMILIES`):
the Monastic book's 50 files are 16 Commons, the 1960 book's 55 are 17.

| Common | Files (Monastic 1963) |
|---|---|
| Commune Apostolorum | C1 |
| Commune Evangelistarum | C1a |
| Commune Apostolorum et Evangelistarum tempore Paschali | C1p, C1ap |
| Commune unius Martyris | C2, C2-1, C2a, C2a-1 |
| Commune unius aut plurium Summorum Pontificum | C2b, C2b-1, C2bp, C2b-1p, C3b, C3bp, C4b, C4b-1, C4b-2 |
| Commune unius aut plurium Martyrum tempore Paschali | C2p, C2-1p, C2ap, C2a-1p, C3p, C3ap, C3a-1p |
| Commune plurium Martyrum | C3, C3a, C3a-1 |
| Commune Confessoris Pontificis | C4, C4-1 |
| Commune Doctorum | C4a, C5a |
| Commune Confessoris non Pontificis | C5, C5-1 |
| Commune Abbatum | C5b |
| Commune Virginum | C6, C6-1, C6a, C6a-1, C6b |
| Commune non Virginum | C7, C7a, C7b |
| Commune Dedicationis Ecclesiæ | C8 |
| Officium Beatæ Mariæ Virginis in Sabbato | C10 and its seasons |
| Commune Beatæ Mariæ Virginis | C11 |

A family is one office: its head's text, and in each hour, after it, what the
family's other files have of their own there, each under its name in red
(*Commune Unius Martyris non Pontificis (Missa In virtute):* and its
prayer).

- A file with nothing of its own, or with the same texts and the same rest
  as one printed before it, is not printed; a note that names it names that
  one.
- One with the same texts but another rest (a Pope in Paschaltide) is a
  line: its name, *ut supra*, and where the rest is.
- What a file takes the rest from is said after its name unless that is the
  family's own text, with the page when it is another family's.
- A file changes only what it has: where it changes all that the file it
  rests on changes, its rest is that file's own rest (a Pope's prayer and
  lessons are his own, whichever Mass his Martyr's Common had).
- This is done on each book's own offices, after its hours are chosen: two
  files that differ only in their lessons are one in a Diurnal.

**A saint's Common, with its page.** The note under an office's title
(*Cetera ut in: …, pag. N*) was made only from the office's rule (*ex C2*,
*vide C5*). An office whose rule names none — St Luke, Sts Simon and Jude —
had no note, though the engine does know its Common: the fourth field of
its rank (*ex C1a*, *vide C1*), which `engine_dump.pl` now gives too. St Luke
reads *Cetera ut in: Commune Evangelistarum, pag. N* and Sts Simon and Jude
*Commune Apostolorum*; 152 of the Monastic book's 194 offices of saints have
a note (the others have every text of their own, or are commemorations).
Every note is worded by what is printed: the family's name for its head, a
file's own name for one printed within a family. The page is the family's
first, where its office begins. `tools/audit_references.py` checks each note:
the name is a heading on that page, or (a Common within its family) a red
label on that page or the 25 after it.

In the second language the name is the translation under the heading, which
the audit finds among the page's centred text: a row whose words run over the
middle of the page, or leave less than 0.45em there (a column's words keep
the gutter's width apart). On a small page the note under a title can be
justified from margin to margin, and its stretched word space at the middle
was wider than that: in the Monastic 1963 diurnal at Half letter, Bookman 10
pt, the Conversion of St Paul's *The rest as in: Commemoration of St. Paul
the Apostle, p. 287* was reported as not headed there, though June 30's
heading and its translation are on that page (4.7 pt at the middle, against
the gutter's 11, never under 8.4 with a comma hanging into it). A row now
counts as centred too where its gap is under 0.6 of the page's own gutter
(the commonest gap of its full lines, if three rows and more agree). The
book was right; in that diurnal the notes found and verified went from 376 of
377 to 380 of 380, and in the 1960 and Monastic 1963 Propers and Common at
Letter the audit's report is unchanged (634 and 382 notes, all verified).

### The Office of the Dead

A part of its own, *Officium Defunctorum — Office of the Dead*, after the
Common of the Saints and ticked at first; it can be unticked or moved like
any part (`--parts … ,defunctorum`). The engine has no file for it to dump
whole: its texts are spread over the Common C9 and the Psalter. So the engine
says it, as the votive Office of the Dead on a free day (9 November 2026,
`dopsalter.render_dead`), and the part is that: Vespers, Matins with its
three Nocturns and Lauds, each psalm in full, the lessons numbered as in a
book. Nothing in it is replaced by a reference, so that it can be prayed
without turning pages. All Souls (2 November) and the other offices that rest
on it point to its first page (*Cetera ut in: Officium Defunctorum, pag.
N*). In two books, Vespers and Lauds are in the Diurnal and Matins in the
Matins book.

### The invitatories in the Ordinary

Where the Ordinary's Matins says *Invitatorium: Antiphona ut in Psalterio vel
in Proprio*, the book now lists them, as a Nocturnale does under
*Invitatoria* (`dopsalter.invitatory_table`), in three groups: *Per
hebdomadam* (each weekday's, from the Psalter), *In Officio de Tempore* (each
season's) and *In Officio de Sanctis* (each Common's, by the names of the
Commons as printed; Commons with the same invitatory share a line). In the
Monastic book: 7, 6 and 11 lines. The seasons' are read from the days the
engine is asked for to make the Common of the Seasons, not from that part as
printed, which leaves out what the Proper prints (Paschaltide's *Surréxit
Dóminus vere* is printed at Easter; a first version of the table had only
Advent, Lent and Passiontide): Advent, Septuagesima (*Dominica*), Lent
(*Dominica*: its ferias have the weekday's), Passiontide, Paschaltide, and
from the Ascension to Pentecost. A feast's own invitatory stays with the
feast. The table needs the Ordinary among the parts, and the Common of the
Seasons for its second group; the Common of the Saints is read for it even
when it is not printed. It is in the whole breviary and in a Matins book,
not in a Diurnal.

### The responsories of Matins

*Responsories of Matins:* **in full after each lesson**, or **repeated ones
by first words and page**, under the parts (`--responsories full` or
`refer`). It is its own choice, whatever *Print a repeated text once* says:
with that box ticked and the responsories in full, everything else repeated
is still printed once; with it unticked and the responsories by reference,
they alone are referred to. (On the command line, with neither given, they
go with the other texts as before; choices saved before this keep what they
had.) It covers the sections of Matins headed *Responsorium* (the short one
after a short lesson too), whole and in part; a responsory in full can still
be what a later text refers to. Greyed for a Diurnal, which has none.

Measured on the Monastic 1963 Matins book (as above): 1,973 sections are
references, 1,601 of them responsories of Matins. With the responsories in
full the book is 1,627 pages instead of 1,433: the Proper of the Season 868
for 695 (its ferias repeat their Sunday's responsories), the Proper of the
Saints 512 for 497, the Common 89 for 83. The window's estimate takes those
three ratios for each part's Matins (`RESPONSORIES_FULL`).

### Christ the King in the Proper of the Season

The feast is on the last Sunday of October, and the engine keeps it with the
saints (`Sancti/10-DU`), where a book by the calendar has no date to put it
under. It is now in the Proper of the Season (`dobreviary.season_feasts`):
after the Saturday of the fifth week of October and before the first Sunday
of November, under the day *Dominica ultima Octobris*. The Proper of the
Saints keeps a line in its place, at the end of October, with the page (*In
Proprio de Tempore, pag. N*). In volumes it goes where the end of October
goes.

### The Tables

A part of its own, *Tabulae — Tables*, after the Calendar and ticked at
first; it can be unticked or moved like any part (`--parts … ,tabulae`).
Four tables, each on a page of its own (`dotables.py`):

- **The Moveable Feasts**, for 101 years from the year the book is made:
  each year's Golden Number, Epact (\* for none, *25* in figures where the
  Golden Number is above 11), Indiction and Dominical Letter (two in a leap
  year), and the days of Septuagesima, Ash Wednesday, Easter, the Ascension,
  Pentecost, Corpus Christi, the first Sunday after Pentecost and the first
  Sunday of Advent. They are reckoned, not read: Easter by the Gregorian
  algorithm, and again from the Calendar's column of epacts (the paschal
  new moon the day from 8 March to 5 April bearing the year's epact). The two
  agree for every year from 1583 to 4099 (`python dotables.py` checks).
- **Occurrence** and **Concurrence**, as the Monastic Diurnal of 1963 prints
  them (pp. xxvi–xxvii), number for number: the offices in rows, the
  columns' names turned beneath them, the rules beside the names. Only in a
  book of *Monastic - 1963*, whose tables they are; the other versions'
  rules differ.
- **The Calendar of Feasts, with the Epacts**: every day of each month with
  its epacts and letter, as a Kalendarium sets them (the thirty epacts run
  backwards from \* on 1 January, through lunations of 30 and 29 days in
  turn; in the hollow ones *xxv* and *xxiv* share a day and *25* stands with
  *xxvi*), and the feasts kept on it with their class (I, II, III classis; a
  monastic IV classis is a *Memoria*; *Commemoratio*), in both languages.
  The feasts are the version's (the engine's Proper of the Saints, as the
  Calendar prints them); the days after the Epiphany, ferias, are left out.
  24 feasts of the Monastic Calendar have no English title in the data;
  their English is in `dotables.CALENDAR_EN`.

Headings and keys are in the book's first language, in Latin or in English.
A table too wide for the page is set smaller to fit, and Occurrence also to
fit the page's height with its key: on the Pocket size, at 10 pt, the
Moveable Feasts are set in 4.9 pt (measured), on Letter at their own 8.6. The Tables are set across the page in
a book of one language in two columns, as the Calendar is, and go in both
books (Matins and the Diurnal) and in every volume. Each table begins a page;
the Calendar's months run on, one under another (and so do those of the
Calendar part, now even with *New page for each office*). Measured on the
Monastic book, Latin and English, Letter, 10 pt: 12 pages with the part's
title (the Moveable Feasts 2, Occurrence 1, Concurrence 1, the Calendar 7;
it was 12 with a page to each month).

### The psalms of the seasons' antiphons

The Common of the Seasons prints a season's antiphons without their psalms,
which are the Psalter's (*Psalmi cum lectionibus*, Lauds, the Little Hours):
they had no sign of the psalm each goes with. Each is now followed, as in the
Psalter, by a small red *Ps. 20, 21*: the psalms whose titles follow it in the
day the engine says, up to the next antiphon (`dopsalter._number_antiphons`).
A psalm said in parts under one antiphon is named once (*Ps. 67*), a part
under an antiphon of its own with its verses (*Ps. 67 (2-19)*); the canticles of the third Nocturn
by name, *Cant. Isaiæ, Oseæ, Sophoniæ* / *Cant. of Isaias, of Osee, of
Sophonias* (the English from `CANTICLE_EN` where the data heads an English
column in Latin). Lamentations, whose Latin title has no name, is named in
English only. The fingerprints the book compares texts by leave the
reference out, as they did the Psalter's. In the Monastic book (the Psalter,
the Proper and the Common of the Seasons, Latin and English) the seasons' pages
gain 28 *Ps.* and 6 *Cant.* references, the two columns counted (580 *Ps.* in
the book before, 608 now); the invitatories and the antiphon of the Benedictus,
which go with no psalm of their own, are left as they were. References
audited: 3,564, no problems; 856 pages, as before.

### The Ordo

A part of its own, *Ordo Divini Officii — Ordo of the Divine Office*,
unticked at first (it is of one year): every day of the year chosen beside
the responsories (*Ordo for the year*, from November the next year;
`--ordo-year` on the command line), a month to a table as in the Calendar,
the months running on. Each day has its weekday, the office said, its class
and colour, its commemorations and a note on Vespers where they are of the
next day or carry a commemoration of it (*Vespera de sequenti*), in both
languages, and the page where the book prints that office.

Nothing in it is decided here. `engine_dump.pl --part ordo --year Y` runs,
for each day, the steps of the engine's own Ordo page (`kalendar/ordo.pl`,
`ordo_entry`): `occurrence()` for the office and its commemorations, with
that page's limits (1960: one commemoration on a II class day), and
`concurrence()` for Vespers; it returns the facts instead of HTML, among
them each office's file. The book looks that file up among the offices it
prints (`doordo.anchor_ordo`); a weekday with no office of its own is given
its week's Sunday, a variant file (*Nat2-0r*, *01-14cc*) its plain one, and
a commemoration the engine names without a file is found by its title in the
Proper of the Saints. A volume gives the pages of its own copies. The days
of the season are named in Latin in the engine's English too; the English
column translates their regular forms (*Feria III infra Hebdomadam II post
Epiphaniam* → *Tuesday of the 2nd week after Epiphany*, `doordo.season_english`),
and a title of any other form gets none rather than a wrong one: 149 of the
159 such titles of 2027 in the Monastic and 1960 Ordos; the other 10 are
saints, which take the book's own English title. A monastic IV class day is
a *Memoria* only when it is a saint's. Measured: 365 days in 48 s (the
engine, Monastic 1963), 14 pages (Latin and English, Letter, 10 pt). In a
whole Monastic book 281 of its rows land on a page printing their office's
title; the Saturdays of Our Lady land on the Common's *Officium Beatæ Mariæ
Virginis in Sabbato*, the weekdays on their Sundays, and 12 have no page
(their office is in no part of that book). The September Ember days have no
office of their own in the Monastic Proper of the Season, so they get the
week's Sunday.

### Pages in the Calendar

Each feast of the Calendar now ends with the page of its office, small and
red in a column of its own (`anchor_calendar`): the row carries the engine's
file, and the volume's copy of that office gets a label. In a volume only
the saints it prints have one. Checked on a Monastic book of the Calendar,
Psalter and Saints: every one of 165 rows lands on a page printing its feast.

### The indexes

A part at the end, *Indices — Indexes*, ticked at first (`doindex.py`):
the psalms and canticles by number with their opening words in both
languages, the hymns by their first line in alphabetical order, and the
feasts (the Proper of the Saints and the feasts of the Proper of the Season)
in alphabetical order with their date, *S.* and *In* not counted. Each
gives the page where the book first prints it, the Psalter's copy of a psalm
first. The first line of each is given a marker as the first copy of a
repeated text is (`_mark`), so its page is found the same way, in the volume
or across volumes. A hymn the Common of the Seasons gives by its day
(*Hymnus. Dominica:*, the hymn on the next line) was at first indexed by
that label; a heading that ends in a colon is now passed over. Checked by
reading the pages, on a whole Monastic book (the introduction, Calendar,
Ordo, Ordinary, Psalter, both Propers, both Commons, the Office of the Dead):
all 170 psalms and canticles and all 200 feasts land on a page printing
them, and, on a book of the Psalter, the Common of the Seasons and the
Common, all 56 hymns. 13 pages in the whole Monastic book, Latin and
English, Letter, 10 pt. On that book `audit_references` verified 5,330 of
5,330 references, and `audit_sides` (with the Ordo, the indexes and the
introduction across the page, as the Calendar is) found both languages on
their sides on all 746 right-hand pages: no problems.

### The introduction

*De Usu hujus Breviarii — How to Use This Breviary*, the first part, ticked
at first (`dointro.py`): in English, what the book contains with each part's
page, how to find the day's Office (the Ordo, the Calendar, the Tables), how
an Hour is said from the Ordinary, the Psalter, the Propers and the Common,
three examples, and the signs. The examples are offices of the book itself:
its first Sunday of the Proper of the Season, the first saint whose office
names a Common for the rest (*S. Titi*: its page and the Common's), and the
Psalter's Wednesday. A sentence about a part the book leaves out is left
out. One page in the Monastic book; every page it names was checked against
the page printed.

### On Indulgences

*De Indulgentiis — On Indulgences* (`doindulgences.py`), a part of two pages,
unticked at first and placed in the list like any other. In English: what an
indulgence is; the teaching (Clement VI, Trent); plenary and partial, for
oneself or for the dead; the conditions; the kinds the older books name (days
and years, personal, real and local, *toties quoties*, apostolic, the Jubilee,
at the hour of death, the Papal Blessing) and what became of each in 1967; the
texts of this book that carry an indulgence, each with its page here; and the
documents, from Boniface VIII (1300) to the Catechism, with their dates and
Denzinger numbers.

The norms are cited by the fourth edition of the *Enchiridion
Indulgentiarum* (16 July 1999), with the canons of both Codes and the norms of
*Indulgentiarum doctrina* (1967) beside them; the grants for texts of the
Office (the Te Deum and the Veni Creator, conc. 26; the Magnificat and the
Salve Regina, conc. 17; the Miserere and the De profundis, conc. 9; the Creed,
conc. 28; Lauds and Vespers of the Dead, conc. 29) are that edition's, read
in its English translation (*Manual of Indulgences*, 2006). The grants of
1933 for the prayers before and after the Office are the breviary's own
rubric. The Denzinger numbers were checked against Denzinger's text; the bull
of 1343, whose number was not, is given without one.

Each text's page is its first full printing in the book or volume, found by
its opening words in either language (a psalm by its title) and given a
marker, as the indexes do; a text the book does not print is named without a
page, and one whose part is left out (the Veni Creator, without the Proper of
the Season) is left out. Every page it named was checked against the page
printed, in four books (1960 Latin and English, 1960 English first, Monastic
1963, and 1960 with the Proper of the Season): 45 of 45. Two pages in each.
The references audit found nothing in the last (2,554 of 2,554), nor the
audit of the two sides in the first (91 right-hand pages).

### The commemoration of the feria

A feast kept on a privileged feria (of Advent, of Lent, an Ember day, a
Rogation day, a vigil of the Season) commemorates the feria: at Lauds, and at
Vespers as the version's rubrics have it, with the feria's antiphon, the
season's versicle and the feria's prayer, often its Sunday's; before 1960, in
Lent, its last lesson at Matins is the feria's first, with its Gospel. On
3 December in the 1960 office, St Francis Xavier commemorates *Feria V infra
Hebdomadam I Adventus* (or whichever weekday of that week it is).

Which feasts do, and on which ferias, changes from year to year, and the rules
differ from version to version; so the engine says it (`engine_dump.pl --part
feriae`, `doferiae.py`). For every date of 1900-2099 that falls on a weekday
of Advent, of Lent from Ash Wednesday, of the Ember days of September, of the
Rogations or a vigil of the Season, its occurrence is asked once for each
date, week and weekday, as its Ordo does: the
feast that wins, and the feria it commemorates (the version's own file:
*Adv1-1o* in 1570, *Quad5-5Feria* in the monastic books; the Ember days of
September, which the engine names by their week after Pentecost, as the
September file the book prints, *093-3*). Whether the feria is
commemorated at Vespers too is what the engine's `concurrence` leaves of the
day's commemorations: not on the Ember days of September or the Rogations
(*ad Laudes tantum*), nor on a Saturday whose Vespers are the Sunday's. The
text is the engine's own `getcommemoratio`, at Lauds and at Vespers, asked on
a day that commemorates that feria with the day's own occurrence set again
(concurrence looks to the next day: on the Saturday before Passion Sunday it
gave Passiontide's versicle, *Éripe me*, where Lauds say Lent's, *Ángelis
suis*), and on each of 17-23 December apart, whose O antiphons go by the date;
the lesson at Matins is its own `precedence` and `lectio`, which head it
*Commemoratio Feriae*. The dates are asked in six windows of the year at once
(Advent, Lent in three, the Rogations, September) and put together, which
gives the same answer as one process asking all of them (compared in four
versions: no difference).

The book prints it twice:

- **In the Proper of the Season**, in one table at its end, *Commemorationes
  Feriarum* (`doferiae.apply`): by season (Advent, Lent, Passiontide, after
  Pentecost), then by week, a heading for the week (*Hebdomada II
  Adventus*), then each weekday a feast can meet, its name and a line for
  each Hour, *Ad Laudes. Ant. ...*, *Ad Vesperas. Ant. ...*; then the week's
  versicle and prayer once, under *Ad Laudes, per hebdomadam* (*Ad
  Vesperas*), where most of its weekdays share them (two at least: Advent's,
  the Sunday's prayer). A weekday with a versicle or prayer of its own (every
  feria of Lent, the Ember days) has them under its own lines; a text said on
  a date (17-23 December: *Nolíte timére*, the O antiphons) a row of its own,
  *Feria V (die 21 Decembris)*. Before 1960, a weekday whose first lesson a
  feast reads as its last says so, with the page of that lesson. Everything
  in full, whatever the book's references: the table's point is that nothing
  said in a commemoration is looked for elsewhere. It replaces a
  commemoration printed with each feria, its parts by reference to their
  first printing (release 2026.12.16; `doferiae.shorten`, removed), and
  after it, briefly and unreleased, one under each week's Sunday: both took
  the reader to two or three places for one commemoration.
- **In the Proper of the Saints**, in each such feast's *Commemorationes*, a
  note: *Commemoratio Feriæ occurrentis ad Laudes et Vesperas, ut in Proprio
  de Tempore*, with the lesson at Matins where there is one, and a line for
  each week the feast can fall in (*Feria infra Hebdomadam I Adventus, pag.
  N*), the page of that week in the table; where the feast's date is one of
  17-23 December, a line too for that date's row (St Thomas, 21 December:
  *Feria V infra Hebdomadam III Adventus (die 21 Decembris)*). The note is
  never itself turned into a reference (many feasts say much the same); the
  table's labels are fixed (`fer-Tempora-Adv2-tabula`, and for a date's row
  the feria and its dates, `fer-Tempora-Adv3-4-12-21`).

Measured, the engine's answer for each version (feasts with a note; ferias
given a commemoration): Tridentine 1570 27, 58; 1888 78, 59; 1906 82, 59;
Divino Afflatu 1939 85, 59; 1954 86, 59; 1955 63, 57; 1960 16, 56; 1960 USA
26, 56; Monastic 1617 38, 58; 1930 29, 58; 1963 12, 56; Barroux 16, 57;
Cistercian 1951 26, 58; Altovadensis 29, 58; Dominican 1962 37, 56. In 1960
the ferias of Lent outrank the feasts of the third class (St Casimir, kept in
Lent in 1954 with the feria commemorated, is himself the commemoration), and
the Ember days of Advent St Eusebius on 16 December: he meets them only as
the commemoration, and they are not among the ferias his note's weeks give.

The time: each version asks the engine some 2,500 to 3,000 times (the days,
then the lessons at Matins). One process asking all of it took 52 s for 1960
and 81-143 s for the monastic books (all fifteen versions, four at once, the
processor at 1.2 GHz); in the book's six windows at once, Monastic 1963 took
17 s against 29 one after another. In a whole book it is read beside the
other parts, and adds to the reading of the text, measured four times each:
1960 7-20 s, Monastic 1963 31-40 s. The window's estimate counts 10 s and 35
s (`pdfdialog.read_seconds`).

A volume is finished and set on its own, its references to its own pages
only: a feast's note gives the page of a week's commemoration where the same
volume prints it, and names the week without a page where another does
(`doferiae.prune`). In the 1960 Propers in two volumes, the second's notes on
St Andrew and St Bibiana name the first week of Advent, printed in the first.

Checked, from the printed pages: 1960, the two Propers (1,284 pages): 16 notes
and their 38 week lines, each page holding that week's commemoration; Divino
Afflatu 1954 (1,394 pages): 85 notes, 210 week lines and 39 lines at Matins,
each page holding the commemoration or the feria's *Lectio I*; Monastic 1963
(1,191 pages): 12 notes, 39 week lines; the 1960 Propers in two volumes (668
and 722 pages): 15 and 3 notes. The references audit found nothing in any
(3,458, 3,674, 4,522, 1,452 and 2,036 references), nor the audit of the two
sides in the 1960 book (631 right-hand pages).

### Fewer page turns in the Diurnal

A reading of the user's Monastic 1963 diurnal (Latin and Coverdale, Half
letter, 9 pt, every text in full: 755 pages) for the turns of the page an
Hour costs found a weekday's Lauds at about four (the Ordinary for its
opening, Psalm 66 and the Benedictus, the Psalter, the Proper), a feast's
commemoration of the feria at three, Psalms 119-127 printed five times
(Terce, Sext and None of each weekday) and the September Ember days not
named as such. Four changes, designed with the user
(`docs/superpowers/specs/2026-12-16-diurnal-page-turning-design.md`):

- **The Psalter's frames** (`doframes.add_frames`). Each Hour of each day,
  Lauds to Vespers, opens with the opening's first line only, *℣. Deus, in
  adiutórium meum inténde.* (as the Farnborough Abbey diurnal prints it: the
  rest is said by heart, as the *Pater noster*), then the Little Hours' hymn
  where the day has none of its own, at Lauds Psalm 66, and after the
  chapter the Benedictus (the Magnificat) with its rubric, but not its
  antiphon, which is the day's. The conclusion (*Dómine, exáudi*, *Benedicámus
  Dómino*, *Fidélium ánimæ*) only on Sunday, and in the Ordinary as before.
  Every section is copied from the Ordinary as the engine gives it for the
  version, so the two never differ, whether or not the book prints the
  Ordinary (a Psalter on its own has its frames too). Before 1955 the
  Ordinary's opening begins with the *Pater noster* and *Ave Maria* said
  silently: the frame's line is still its versicle. All fifteen versions
  gathered with the four (Season, Saints, Ordinary, Psalter): each Hour of
  the Psalter opens so, and the table and the Ember list are made in each.
- **Terce, Sext and None per hebdomadam** (`doframes.per_hebdomadam`).
  Where Tuesday's to Saturday's are one text (the monastic books: Psalms
  119-127 every weekday; the Roman before 1911: Psalm 118), they are printed once, after Monday, as *Ad Tertiam,
  Sextam et Nonam per hebdomadam*, as the monastic diurnals do; Tuesday to
  Saturday each say *Ad Tertiam, Sextam et Nonam, ut per hebdomadam*, with
  the page. Sunday's and Monday's stay their own. A version whose weekdays
  differ (the Roman Psalter of 1911 and after) keeps each day's.
- **The ferias' commemorations in one table** (`doferiae.apply`; see *The
  commemoration of the feria* above): the antiphons of a week's weekdays
  together, its versicle and prayer once, everything in full, at the end
  of the Proper of the Season, 22 pages; a feast's note gives the page of
  its week there, and of a date's row (17-23 December). A commemoration is
  now in one place: before, its antiphon, versicle and prayer could be on
  three pages.
- **The Ember days** (`doember.py`). September's, titled by the month in
  the monthly weeks (*Hebdomada III Septembris — Feria IV*), are titled as
  Ember days, *Feria Quarta Quattuor Temporum Septembris*, *Ember Wednesday
  of September*; and the Proper of the Season opens with *Quattuor Tempora*,
  a few lines naming the four seasons' and when they fall, each with the
  page of its Wednesday.

Measured on this PC, each book made from the commit before the work and
after it, with the same settings and fonts:

- The user's diurnal (as above, with their own parts): 759 pages to 776.
  The Proper of the Season 170 to 175 (the table, less the commemorations
  it replaces), the Psalter 120 to 130 (Sunday 16 to 20, Monday 16 to 21,
  the new *per hebdomadam* 4, Tuesday to Saturday each the same or a page
  shorter: the Little Hours they no longer print pay for their frames),
  the Contents 13 to 15 (three lines more, and a blank page to keep the next
  part on the right). All 380 *Cetera ut in* verified; the 12 notes' 44
  lines and the 5 *ut per hebdomadam* each land on their text.
- 1960, Latin and English, the Propers, Psalter and Ordinary (references
  on): 1,447 pages to 1,468, nearly all in the Psalter, 147 to 163, its
  weekdays' Little Hours differing (no *per hebdomadam*). All 3,322
  references verified, the 16 notes' 43 lines on their pages, and the two
  languages' sides on all 723 right-hand pages (against the same book made
  `--no-mirror`).

`tests/test_diurnal.py` (21 tests, `python -m unittest tests.test_diurnal`)
checks each on the builder's own offices, in the Monastic 1963 with Latin
first and with English first, and the Roman Psalter left as it was.

### The Psalter's running head in both languages

The Psalter's head named the day in the first language, *Psalterium · Feria
III*; with two languages it now gives both, *Psalterium · Feria III ·
Tuesday*.

### The estimate, measured again

The page estimate counted every version as the 1960 book and left out the
title page, the contents, the face and *New page for each office*. Each is
now measured (November 2026, Latin and English, Letter, 10 pt):

- **The version.** Whole books of four more versions, each part against the
  1960 book's (`VERSION_PAGES`): the Monastic (1,521 pages), Divino Afflatu
  1954 (1,673), Tridentine 1570 (1,361) and the Dominican 1962 (1,379). The
  Monastic 1617 (1,529) goes with the Monastic 1963, the others by the
  nearest (`version_group`).
- **New page for each office**: each part against the same book run on
  (`NEW_PAGE`; the 1960 book 1,560 → 1,911, the Monastic 1,521 → 1,800).
- **The title page and contents**: a line for each office, 44 a page
  (`CONTENTS_LINES`; 675 lines in 15 pages, 816 in 19), to an even number.
- **The face**: the 1960 Common in each book face, against Cambria's 107
  pages (`FONT_PAGES`): from Perpetua 0.86, Garamond 0.93 and Times New
  Roman 0.96 to Bookman Old Style 1.18 and Lucida Bright 1.22.

The estimate now gives 1,570 pages for the 1960 book (1,560 printed), 1,890
with a new page for each office (1,911), 1,530 for the Monastic (1,521),
1,840 (1,800), 1,680 for Divino Afflatu (1,673) and 1,370 for Tridentine
(1,361); before, each was about 1,540 whatever the version or the setting.
At settings far from the standard it is rougher: a Monastic book in two
volumes, Times New Roman 9 pt, line spacing 90%, verses 80%, words 80%,
margins 0.3 in, with the Tables, the Masses and three custom parts printed
761 and 755 pages, against an estimate of 700 and 740 (720 and 760 before
these changes, when its errors happened to cancel).

### A Roman lesson left in monastic feasts

Seen while reading St Luke in a test book: his Matins had a *Lectio IV* from
St Jerome, and then lessons V and VI, which are the same text again. The
monastic file takes the Roman one whole (`@Sancti/10-18`) and cuts the Roman
lessons IV to VI anew into its own V to VIII; the Roman `[Lectio4]` is left
behind in the office. The engine never says it: a monastic first Nocturn is
of Scripture (for that day it gives Ezekiel as lessons I to IV), and
`specmatins.pl` has a rule for just this, *accidental Lectio4 or Lectio9 from
Roman version* — in an office of twelve lessons, a fourth lesson where there
is no first, a ninth where there is no tenth. The book reads the files, not
the day, so it never passed that rule; `engine_dump.pl` now applies the same
one (`load_office`, and names what it left out in the office's `accidental`).

Offices that printed such a lesson, counted for every version (Proper of the
Season, Proper of the Saints and Common):

| Version | Offices |
|---|---|
| Monastic 1617 | 24 |
| Monastic 1930 | 22 |
| Monastic 1963 | 5 (St James, St Bartholomew, St Matthew, St Luke, St Thomas) |
| Monastic 1963 Barroux | 12 |
| Cistercian 1951 | 25 |
| Cistercian Altovadensis | 27 |
| The eight Roman versions, Dominican 1962 | none |

115 in all: a fourth lesson in 113 of them, a ninth in 13 (both in 11). The
Monastic 1963 Matins book is a page shorter for it (1,433 for 1,434: the
Proper of the Saints 497 for 498), and `tools/audit_texts.py` still finds
nothing in any of the fifteen versions (7 min 37 s on the Windows PC).

### The psalms' verses, audited

Asked of a printed page where Psalm 119 goes from verse 5 to verse 7 in the
Latin and from 3 to 5 in the English: is a verse missing? No. The numbers
are the Vulgate's, and a psalm file is its verses as they are sung, one line
each, so the page's numbers skip and repeat by design:

- a psalm whose title is its first verse or two begins at 2 or 3 (66 psalms);
- a verse sung as two lines has its number twice (293 verses);
- two verses sung as one line have one number. The data marks the second
  inside the line -- `119:5 Heu mihi … * (6) multum íncola fuit ánima mea` --
  in 74 lines, and the engine does not print the mark (`$noinnumbers`); 30
  more lines hold a second verse with no mark at all;
- a canticle takes the verses its title names (18 left out, as they say), and
  on the Epiphany the antiphon stands for Psalm 94's sixth verse.

`tools/audit_psalms.py` counts all of these in the 151 psalm files and 50
canticles (3,173 lines) and reports any number skipped in another way; with
`--details` it prints every place. **No Latin verse is missing.** The 30
unmarked lines were each read against the Vulgate and hold their second
verse whole (the tool lists them, `JOINED`, and would report a new one). The
Douay English has the Latin's numbers line for line in all 151 psalms and 45
canticles; five canticles' English joins two of the Latin's lines.

**The Coverdale psalter** divides its verses its own way, and each is set
beside the Latin line whose number it was given (above): 2,232 of its verses
beside one line, 155 holding two of the Latin's lines, 52 pairs sharing one
line, 4 otherwise; so 154 Latin lines (152 since the two below) and 52
Coverdale verses have nothing beside them, as on that page. Those 211 places were all read against the
Latin, and 29 one-beside-one verses that shared more words with a
neighbouring line than with their own. The lining up had set a verse one
line too low in five psalms, where the two translations share too few words
to tell (`LABELS` in `tools/make_coverdale.py` now numbers them by hand):

| Psalm | Was | Now |
|---|---|---|
| 13 | *Have they no knowledge…* beside the last line of the Latin's verse 3 | beside verse 4, *Nonne cognoscent* |
| 48 | *For it cost more to redeem their souls* alone, above verse 9 | beside verse 9, *Et pretium redemptionis animæ suæ* |
| 51 | *Whereas the goodness of God endureth yet daily* beside verse 4 | between 3 and 4; *Thy tongue imagineth wickedness* beside 4 |
| 100 | *Whoso leadeth a godly life* beside verse 7 | after verse 6, which ends *hic mihi ministrabat* |
| 138 | *Which day by day were fashioned* beside verse 17, *How dear are thy counsels* above 18 | after 16, and beside 17 (*Mihi autem nimis honorificati sunt amici tui*) |

**Three verses added.** The Latin's Psalm 13 goes on in verse 3 with the
lines St Paul quotes (*Sepulcrum patens est guttur eorum* …, Rom 3:13-18).
Coverdale translated them and the Prayer Book of 1662 prints them (Psalm
14:5-7); the American book of 1928, which the source follows, left them out,
so three Latin lines had no English. They are added from 1662 (`ADDED`):
their words are the Prayer Book's, their pointing ours, after the verses
beside them.

**Two lines from the Douay.** Two other Latin lines have no Coverdale because
the Hebrew has no such verse: 117:28b, *Confitebor tibi quoniam exaudisti
me*, and 144:13b, *Fidelis Dominus in omnibus verbis suis*. At the user's
asking they have the Douay's own line beside them, read from the data when
the files are made (`DOUAY`): *I will praise thee, because thou hast heard
me, and art become my salvation*, and *The Lord is faithful in all his
words: and holy in all his works*. With them 152 Latin lines have nothing
beside them, each because the Coverdale verse above it holds its words too.

**The canticles' English**, three slips the audit met, corrected in
`data-fixes.txt` (a psalm file has no sections, so it is fixed whole, under
`[*]`, which `datafixes.py` now takes): *Upon thy wails, O Jerusalem* for
*walls* (Isaias 62:6); the first verse of Ecclesiasticus 14:22 numbered
4:22, and a line of Jeremias 7:3 numbered 4:3, both printed so; and the
half of Jeremias 7:2 that the canticle leaves out.

**The Canticle of Anna** (Psalm223: Wednesday's Lauds, the second Lauds in
the Roman Psalter; in the monastic one also among the canticles of the third
Nocturn) was headed *3 Reg 2:1-16* in the Latin
and *1 Sam 2:1-16* in the English, and the book printed both. It is 1 Reg
2:1-10, the first book of Kings (the Hebrew's 1 Samuel), not the third; and
its sixteen lines were numbered 2:1 to 2:16 in turn as if each were a verse.
Both are corrected in `data-fixes.txt`: the heading gives *1 Reg 2:1-10*
(*1 Sam 2:1-10*), and each line has the number of its verse in the Vulgate,
a verse of two or three lines repeating it as the psalms do (2:1, 2:1, 2:2,
2:3, 2:3 …), Latin and English alike. The other languages of the data have
the same *2:1-16* (the German and the Bea Latin *3 Reg* too); the Danish,
the Hebrew and the Vietnamese already have *2:1-10*.

### Checked, November 2026

Every book below was made with all of the above, its references and notes
read from its pages (`tools/audit_references.py`), and, where the same book
was also made with `--no-mirror`, each page's sides (`tools/audit_sides.py`).
In every one all the references were verified, every *Cetera ut in* found its
office on the page it gives, and no page had a column on the wrong side or a
word over another.

Monastic 1963, Latin and English - Coverdale, at the settings of the first
printed copy (US Trade, Bookman Old Style 8 pt, line and verse spacing 90%,
word spacing 80%, margins 0.5 in, no alternative lessons), the window's nine
parts:

| Book | Pages | References | Notes with a page | Right-hand pages exchanged |
|---|---|---|---|---|
| The whole breviary | 1,751 | 5,054 | 385 | 860 |
| Matins | 1,433 | 3,952 | 379 | 701 |
| The Diurnal | 418 | 1,032 | 379 | 196 |
| Matins, the responsories in full | 1,627 | 750 | 379 | |
| Matins in two volumes | 878, 880 | 1,802, 2,440 | 224, 205 | |
| The Diurnal in two volumes | 318, 279 | 666, 452 | 224, 205 | |
| The Diurnal, Latin alone | 257 | 531 | 190 | (one language) |
| The Diurnal, English first | 420 | 1,020 | 380 | 195 |

Rubrics 1960, Latin and English, Letter, 10 pt, the same parts with the
alternative lessons:

| Book | Pages | References | Notes with a page | Right-hand pages exchanged |
|---|---|---|---|---|
| The whole breviary | 1,560 | 4,010 | 636 | 762 |
| Matins | 1,266 | 3,212 | 622 | |
| The Diurnal | 407 | 706 | 624 | |

A Common all in black (`--black`) has its 802 rules black. In the notes, 115
(Monastic) and 228 (1960) name a Common printed within its family, and are
found as a red label after the family's heading. The sides audit showed one
thing that was not about sides: in the Contents a title too long for its line
(Sts Jerome Emiliani, Joseph Calasanctius and John Baptist de la Salle, 20
July) was broken, and at a line spacing under 100% the top of its second
line showed under the cut, over the next row. A title is now never broken
there (`Writer.front`, a box wider than any title inside the one that cuts
it). And the Office of the Dead's pages had *In II Vesperis* in their running
head, the hour of the Common before it: an office whose hours have no
headings now has no hour in the head.

### Book sizes

Between Letter and half letter, three sizes of book that print-on-demand
printers make, by Lulu's names: **Crown Quarto** (7.44 × 9.68 in, 189 × 246
mm), **Executive** (7 × 10 in) and **US Trade** (6 × 9 in). In a breviary they
are set as Letter and A4 are, for those printers: everything 0.5 in from the
trimmed edge, the page number in the running head, and the same standard
margins (0.5, 0.5, 0.75, 0.75), which the window's margins change as on any
paper. The dated PDFs set the two wider ones as Letter (0.75 in at the sides,
the page number in the foot) and US Trade as half letter: a page under 6.5
in wide takes the narrow margins.

**Measured** in October 2026, two books at a time, the same books on each
size (pages; the 1960 book's times beside them):

| Book | Letter | Crown Quarto | Executive | US Trade |
|---|---|---|---|---|
| 1960, all eight parts, Latin and English, 10 pt | 1,609 (115 s) | 2,120 (128 s) | 2,180 (121 s) | 2,990 (139 s) |
| Monastic 1963 (as in *One language*), Latin and English - Coverdale, 7 pt | 752 | 1,003 | 1,030 | 1,352 |
| — Latin, one column | 478 | 583 | 579 | 718 |
| — Latin, two columns | 350 | 464 | 476 | 633 |
| A week of dated PDFs (4–10 October 2026, every hour) | 244 | 307 | 315 | 363 |

Against Letter the breviary grows 1.32, 1.35 and 1.86 times (the Monastic
book 1.33, 1.37 and 1.80), which the window's estimate takes; the dated PDFs
grow less (1.26, 1.29 and 1.49; half letter 1.79), so their estimate on these
sizes runs high. One language is 60%, 58% and 52% of the window's estimate of
two, and two columns 80%, 82% and 88% of one: a narrower page gains more from
one language and less from two columns, as before. On Letter the same book
gave 65% and 73%, where the window still takes 76% and 69%, measured before
the Psalter was printed in full; its estimate of a book of one language on
Letter is now about a sixth high.

On US Trade at 10 pt the two languages' columns are 2.2 in wide, as on half
letter with its own margins; the pages of St Lawrence read well, the page
number at the outer corner of the head and the wider margin on the binding
side.

**Every reference checked** in all sixteen books: the 1960 book 4,074 of
4,074 on each size, the Monastic book 5,150, 2,642 and 2,642. On US Trade
`tools/audit_references.py` first found 13 problems in the 1960 book, none of
them in the book; the narrow column showed it three things it read wrongly:

- A red heading broken at a space -- *Commemoration of the Octave (at* /
  *First Vespers).* (ten references), *Lesson III* / *(alternative).* -- was
  two runs, so the heading over the text was not the one named. It is now one
  run where the break is at its parenthesis, as a heading broken at a hyphen
  already was; not at every line's end, which joined an hour to the label
  under it (*In I Vesperis* / *Antiphonæ.*) and a red initial to the heading
  after a reference, and failed 186 references of the Monastic books on the
  way.
- A stretched line's red words come from PyMuPDF as lines of their own,
  each ending in its space (*Lesson* , *III* , *(alternative).*): joined, never
  past a stop (*Lesson I.* and its *Isa 1:1-3* stay apart).
- A reference's row broken at the page's end (a Latin reference of four
  lines beside an English one of three: the English on p. 726, the Latin's
  last lines on p. 727, both to p. 704) read as the two languages differing.
  It is counted apart: *A reference's row broken at a page's end*: 1.

As controls, on the 1960 book every page moved on by one and every numbered
heading given the next number: on Letter the old and new audit fail the same
(4,039 and 2,634 of 4,074); on US Trade the new one 2 and 13 fewer, the false
problems above.

### Blank pages

*Blank pages: front … back …* in the Page box (`--blank-front N`,
`--blank-back N`) adds empty pages to each book or volume: at the front,
before the title page, and at the back, after the last page -- for
end-papers, or a page count a printer asks for. The front ones come in pairs
(an odd number is taken down by one): one page more would put the title page
on a left-hand page and every page's binding margin on the wrong side. They
are added when the volume is put together, so the printed page numbers do not
change; the bookmarks and the contents' links move with them, and in the
viewer the pages before the title take roman numbers with the title and
contents. Checked on a small book (front 3, back 3: 2 and 3 pages; 320 pages
to 325): every bookmark and contents link one page further on by two, all
5,046 references verified as before.

### Custom parts

**Add custom part…** (beside *Include the alternative lessons*, under the
parts list) asks for a `.txt`, `.md` or `.pdf` file and adds it to the list as
a part of its own, ticked, at the end. It can then be moved with ▲ ▼ like any
other part, unticked, given another file (**Change…**) or taken out (**✕**).
There can be as many as wanted. The list scrolls once it is longer than eight
rows, with the mouse wheel or its scroll bar. The files are remembered with
the other settings. A file that has since been moved or deleted is shown as
*file missing*, and while it is ticked the PDF can't be made until the
file is changed or the part is removed.

- **A PDF** is put in page by page, each page scaled to fit the book's page
  (centred, keeping its proportions). Its bookmark and contents entry take
  the file's name.
- **A Markdown file** is named by its first heading (`# Prayers before Mass`),
  or by the file's name if it does not open with one. Paragraphs are set as
  prose. Headings are set in the book's heading style. Lists are set with
  • or 1. 2. 3. Quotations are set in italic. `**bold**` and `*italic*` are
  set as such. `` `code` ``, links and images keep only their text.
- **A plain text file** is named by its file name, and each line is set as it
  is written. A blank line leaves a line's space.

A text part is set in the book's type and size, and in its two columns when
it has them. It is not translated, shortened or cross-referenced. **In
volumes**, a custom part goes into every volume, in its place. The estimate
counts a PDF's pages and gives a text file its pages roughly by its length.

From the command line, `--custom FILE` (repeatable) adds the parts `custom1`,
`custom2` … in that order. Name them in `--parts` to place them, otherwise they
come last:

```
python dobreviary.py --custom "Graces.txt" --custom "Prayers.md" --parts custom2,orationes,psalterium,custom1 -o out.pdf
```

Checked with three at once (a 2-page PDF first, a Markdown file after the
prayers, a text file last) in a book of two volumes: each part in both
volumes, in the order given, with its bookmark.

### A breviary in volumes

**Volumes** (the window's lower left) makes the breviary as two, three or four
books, divided by the liturgical year, as printed breviaries were. Each volume
is a book of its own, with its own title page, contents, page numbers and
references; a reference never sends you to another volume. Every volume has
the parts not ordered by season (the Calendar, the prayers, the Ordinary, the
Psalter, the Common of the Saints) entire, and of the Proper of the Season, the
Proper of the Saints and the Common of the Seasons what falls in its time.

Volume I always begins with Advent. Where each of the others begins is chosen
from: Christmas, the Epiphany, Septuagesima, the first Sunday of Lent, Passion
Sunday, Easter, Pentecost, Trinity Sunday, and the first Sunday of August,
September, October or November. The usual division for each number:

| Volumes | Begin at | Names |
|---|---|---|
| 4 | Advent, Lent I, Trinity Sunday, first Sunday of September | *Pars Hiemalis, Verna, Æstiva, Autumnalis* |
| 3 | Advent, Easter, first Sunday of September | *Pars Prima, Secunda, Tertia* |
| 2 | Advent, Trinity Sunday | *Pars Prima, Secunda* |

Four is the Roman Breviary's division, which the [EWTN introduction to the
Roman Breviary](https://ewtn.com/catholicism/library/introduction-to-the-roman-breviary-11837)
describes. It is also the most even of all the four-volume divisions; the two-
and three-volume ones are the most even for those numbers, measured on the
Monastic book. The window warns if the chosen points are out of the year's
order (Lent I before Septuagesima can never be). Volumes are saved beside the
name chosen, as *Breviarium Monasticum (Monastic - 1963) - I. Pars
Hiemalis.pdf* and so on: one complete PDF each, every font embedded, to send to
a printer (Lulu and the like) as a book by itself. The save dialog says how
many files it will make and how they are named. *Open PDF* opens the first
and *Show in folder* the folder with all of them. On the command line: `--volumes 4`, or `--divide
lent,trinity,september`.

**What goes in which volume** (`dovolumes.py`). Many points move with Easter,
so a fixed feast near one falls in one volume some years and in the next in
others. A printed breviary gives such a feast in both volumes, and so does
this. Likewise for the Sundays after Pentecost against a volume that begins
on the first Sunday of a month, and for the Sundays after Epiphany said again
in November when there are more than twenty-four Sundays after Pentecost
(given there, before the last Sunday). It is not a table: every day of every
kind of year is walked through, its office named as the engine names it (a
port of `Date.pm`'s `getweek` and `monthday`), and each office goes in every
volume its days can fall in. A year's offices depend only on the weekday it
begins on, whether it is a leap year and the date of Easter: seventy kinds,
each taken from a real Gregorian year. The months' first Sundays follow the
version: the Sunday nearest the first, or under the 1960 rubrics the first
Sunday on or after it.

For the four Roman volumes this gives what the printed ones have:

| | Proper of the Season | Saints | Printed |
|---|---|---|---|
| *Hiemalis* | Advent to the Saturday before Lent I | 27 Nov – 13 Mar | 26 Nov – 12 Mar |
| *Verna* | Lent I to the Ember Saturday of Pentecost | 8 Feb – 19 Jun | 7 Feb – 19 Jun |
| *Æstiva* | Sundays I–XV after Pentecost, August's weeks | 17 May – 3 Sep | 18 May – 2 Sep |
| *Autumnalis* | Sundays XI–XXIV after Pentecost, September–November | 29 Aug – 2 Dec | 28 Aug – 2 Dec |

That is with the older reckoning of the first Sunday of September. Under the
1960 rubrics the autumn volume begins at Sunday XII after Pentecost, with the
saints from 1 September, and the summer one runs to Sunday XVI and 6
September. Each volume's saints are in the order of its
time: the winter volume's from late November through December into March.

**Measured** on the Monastic 1963 book at the settings of run 15 (Coverdale
psalter; one book: 743 pages):

| Volumes | Pages of each | In all | Time |
|---|---|---|---|
| 4 (Roman) | 344, 374, 341, 346 | 1,405 | 135 s |
| 3 | 414, 429, 346 | 1,189 | 122 s |

And *Rubrics 1960 - 2020 USA* (Letter, 10 pt, Latin and English, the
alternative lessons in; one book: 1,671 pages):

| Volumes | Pages of each | In all | Time |
|---|---|---|---|
| 4 (Roman) | 725, 809, 785, 764 | 3,083 | 86 s |

Its calendar adds the American feasts (St Peter Chanel, Padre Pio, St
Martin de Porres and others, the data's `MM-DDn` files), which fall in their
volumes by date like the rest. Under the 1960 rubrics the second week of
November never comes, but its office is in the data and the book prints it;
it goes where the older reckoning puts it, in the autumn volume.

Each volume's references were checked with `tools/audit_references.py` and
all were verified, 4,182 to 5,104 a volume, none wrong. The engine's text is
gathered once for all the volumes, and each is then shortened, referred and
typeset by itself.

### Known limits

- The seasons are sampled on one week each (the octaves and Ember days are
  kept out of the sample weeks, since they would put their own texts there);
  a season's text that belongs to a single feast of the season is in the
  Proper of the Season instead.
- The Common of the Saints prints *N.* where the day names its saint
  (*beátum N.*, in the *O Doctor óptime* antiphon and some collects); those
  offices of the Proper of the Saints that only refer to the Common
  (*Oratio ut in Communi*) therefore read with *N.*, as in a printed book.
- Christmastide and Epiphanytide have no entry in the Common of the Seasons:
  their texts are in the Proper of the Season.
- The Calendar gives the Holy Innocents (28 December) red in every version,
  as the engine does. That is the 1960 rubrics' colour; before them the day
  was violet unless it fell on a Sunday, which a calendar of every year
  cannot show.
- The Ordinary's rubrics are the builder's own, in Latin (and English beside
  an English column); the engine has no such rubrics to give. The rules for
  the absolutions and blessings are the engine's code (`specmatins.pl`,
  `monastic.pl`) written out; checked against what the engine itself says on
  each day of the sample week, they agree for all 21 days (1960, Divino
  Afflatu, Monastic 1963). The Cistercian ferial blessings follow its own
  lists, less closely checked.
- With the first language on the outside of each page, a book takes about
  three times as long to typeset (each volume is set twice, and its rows
  over a page turn cost the most): see *The two languages on the page*. In
  those rows, the line or two of the sixteen words at the turn can end 2 pt
  short of the column's edge, where a comma would have hung into the margin.
- An unmirrored book and the same book mirrored are not set by the same
  means, and where a line fits a page by a hair one of them takes it over
  the page: the two then differ by a line for some pages, until an office
  begins a page (7 of the Monastic Matins book's 1,434 pages).
- The rows' pages are read back with `typst query`, as the contents' are;
  Typst 0.15 calls that command deprecated. A later Typst will want another
  way.
- The monastic chapter for Ascensiontide is not kept with the other seasons'
  (in `Matutinum Special.txt`) but in the offices after the Ascension
  (`TemporaM/`), and it differs by version — *Dignus est Agnus* (Apoc 5:12)
  in 1963, 1 Pet 4:7-8 in 1930 — so it is read from the rendered weekday
  after the Ascension, as the engine says it.

**Checked for Ascensiontide.** Every line the engine says on each hour of
5–15 May 2027 (the Ascension, its octave, the Sunday after, St Robert
Bellarmine, Pentecost's eve …) was looked for in the book built for the same
version, for all fifteen versions — 9,000 to 12,000 lines each, hymn stanzas
included. Everything is found except the saint's name in texts the Common
gives with *N.* (above), the Evangelist's name in the monastic Gospel after
the Te Deum (the Ordinary has *secundum N.*), and three things of the
Cistercian and Dominican books: the Cistercian invitatory psalm, which the
engine breaks into lines differently on those days, the Dominican festal
versicle before Lauds, and the Dominican Eastertide invitatory of 8 May.

## Performance

Plain CGI means a fresh Perl process per request. Measured here (from a OneDrive
folder, which does not help):

| | |
|---|---|
| Vespers, 10 runs | min 0.77 s, **avg 0.86 s**, max 0.96 s |
| Matins | 0.90 s |
| Full-year Ordo (`kmonth=14`) | **6.1 s** |

Where that 0.86 s goes: 0.05 s bare interpreter, 0.08 s with the CGI stack
loaded, 0.15 s to compile `officium.pl`. So only ~0.15 s is process overhead —
the remaining ~0.7 s is the liturgical calculation and reading dozens of `.txt`
files. Fine for one person praying the office. If you want it faster:

- **Persistent workers.** `plackup test_env.psgi` compiles the scripts once,
  which removes the 0.15 s and lets the modules' in-memory caches survive
  between requests. Needs `cpanm Plack Plack::App::CGIBin CGI::Compile
  CGI::Emulate::PSGI` (~30 dists; Strawberry's bundled gcc handles it).
  Note `test_env.psgi` mounts only `/cgi-bin/horas`, `/cgi-bin/missa` and
  `/www`, and redirects `/` straight to `officium.pl` — it does not serve
  `index.html`.
- **The full-year Ordo is the only genuinely slow page.** Production doesn't
  solve this with more workers; `app.psgi` intercepts `kmonth=14` and serves a
  pre-rendered file from `web/ordo-cache/`, warmed nightly by
  `warm-ordo-cache.sh`. If you use that page, pre-render it once rather than
  paying 6 s each time.
- **Build the lexicon Storable** if you want the interlinear gloss:
  `perl lexicon-tools/build_lexicon_storable.pl`. Without it, `Lexicon.pm`
  falls back to parsing a 2.5 MB JSON file per request; with neither file it
  degrades silently to no glosses.

## Slimming the data

`web/` is 190 MB, but not all of it is liturgy:

- **7 PDFs in `web/www/horas/Help/Rubrics/` are 92.8 MB** — half the install.
  They're reference literature (`EnglishDORubrics.pdf` alone is 41.8 MB), linked
  only from the Help pages. Deleting them takes `web/` to **~98 MB** and breaks
  nothing but those links.
- **3,341 `.gabc` files, 10.6 MB** — Gregorian chant notation for the
  `Cantilenæ` option. Drop only if you don't want chant.
- `.git` is another 143.6 MB even shallow-cloned. Once you have the files you
  can delete it; re-clone when you want updates.

Floor for a working install: **~98 MB** of data plus 0.6 MB of program.

Two practical notes: clone with `--depth 1` (full history is much larger), and
**move this out of OneDrive** — 36,000 small files in a synced folder means
constant sync churn, and directory traversal here was measurably slow.

## If you want zero server at all

`standalone/tools/epubgen2/` generates static/eBook versions of the office. The
top-level `standalone/README` is a placeholder, but the generator has its own
README. That's the right answer if you want the text offline on a reader rather
than a site you can click around.

## Sources

- [Download / install page](https://www.divinumofficium.com/www/horas/Help/download.html)
- [GitHub repo](https://github.com/divinumofficium/divinum-officium)
- [Python: pending removal in 3.15](https://docs.python.org/3/deprecations/pending-removal-in-3.15.html)
- [Strawberry Perl 5.40.2.1 release notes](https://strawberryperl.com/release-notes/5.40.2.1-64bit.html) (bundled module list)
