"""
ScriptOpenFigure — Open a Figure in Inkscape
============================================
Opens the canonical SVG of one figure in Inkscape, straight from the vault.
Optionally opens the SVG produced by ``svg-production`` as well, so both can
be compared or copied from one to the other. When the figure name is not
found, nothing is opened: a warning lists the closest names, each as a
command ready to be called again.

Subclasses :class:`catchy.core.Script` for the paths and the console logging
(INFO / STEP / WARN). It works on one figure, so the chapter loop and the
write gate are not used and the script never prompts.

Usage
-----
    python open_figure.py --figure <NAME> [--produced]

Arguments
---------
    --figure        Figure name, e.g. "C10-mtx-equilibrium". Any collection
                    works (mtx, box, bio, cov). Upper or lower case, outer
                    blanks and a trailing ".svg" or ".md" do not matter.
    --produced      Also open the produced SVG, in a second window.

Behaviour
---------
    1. Lists the figure names from the notes in the vault
       (FIGURES_DIR / chapter<NN> / C*-*-*.md). SVG files without a note,
       such as old versions, are not figures and are ignored.
    2. Looks for the given name. If it is missing, warns with up to
       MAX_OPTIONS close names and stops. A close name is never opened
       by itself.
    3. Starts Inkscape with the canonical SVG, detached from the terminal.
    4. Only if --produced was passed: does the same with the produced SVG,
       or warns if there is none. The canonical SVG is opened anyway.

Exit codes
----------
    0   Every requested file was opened.
    1   Something was missing: the figure, an SVG or Inkscape.

Key paths (resolved from config.local.json at import time)
-----------------------------------------------------------
    Canonical:  FIGURES_DIR / chapter<NN> / <name>.svg
    Produced:   src/catchy/svg-production/outputs / <name> / <name>_produced.svg

Dependencies
------------
    catchy.core       Script, LOG_PREFIX, NOTE_PATTERN, FIGURES_DIR, HERE
    Inkscape          ``inkscape`` must be on PATH
    Standard library: difflib, re, shutil, subprocess, sys

Notes
-----
    - The script writes nothing, but the canonical SVG is opened in place:
      saving in Inkscape changes the file in the vault.
"""

# native
import difflib
import re
import shutil
import subprocess
import sys

# local
from catchy.core import *

PRODUCED_DIR = HERE / "src/catchy/svg-production/outputs"
MAX_OPTIONS = 5
MIN_SIMILARITY = 0.6

# chapter, collection and short name; the first two may be missing
NAME_PARTS = re.compile(r"^(?:c(\d+)-)?(?:(mtx|box|bio|cov)-)?(.*)$")


class ScriptOpenFigure(Script):
    """
    Opens one figure in Inkscape, by name.

    :ivar figure: Figure name, as given by the user.
    :vartype figure: str or None
    :ivar produced: Whether to open the produced SVG too.
    :vartype produced: bool
    """

    TITLE = "OPEN FIGURE"
    LOG_NAME = LOG_PREFIX.format("open-figure")

    def __init__(self):
        super().__init__()
        self.figure = None
        self.produced = False

    def get_parser(self):
        """Returns a parser with --figure and --produced only."""
        parser = argparse.ArgumentParser(
            description="Open the canonical SVG of a figure in Inkscape.",
            epilog='Usage example: python open_figure.py --figure "C10-mtx-equilibrium" --produced',
        )
        parser.add_argument(
            "--figure",
            required=True,
            help='Figure name, e.g. "C10-mtx-equilibrium".',
        )
        parser.add_argument(
            "--produced",
            action="store_true",
            default=False,
            help="Also open the SVG produced by svg-production.",
        )
        return parser

    def set_arguments(self, args):
        """Reads --figure and --produced."""
        self.figure = args.figure
        self.produced = args.produced

    @staticmethod
    def clean_name(name):
        """Returns the name in lower case, without outer blanks or extension."""
        return re.sub(r"\.(svg|md)$", "", name.strip().lower())

    @staticmethod
    def get_notes():
        """Returns the note path of every figure in the vault, by name."""
        return {p.stem: p for p in sorted(FIGURES_DIR.glob(f"chapter*/{NOTE_PATTERN}"))}

    @classmethod
    def get_options(cls, name, names):
        """
        Returns the names closest to a name that was not found.

        The short names are compared ("equilibrium"), so a wrong or missing
        chapter does not hide the right figure. The chapter and the
        collection only decide between similar candidates.

        :param name: Name given by the user.
        :type name: str
        :param names: Existing figure names.
        :type names: iterable of str
        :returns: Up to ``MAX_OPTIONS`` names, best first.
        :rtype: list of str
        """
        chapter, collection, short = NAME_PARTS.match(cls.clean_name(name)).groups()
        if not short:
            return []
        scores = []
        for option in names:
            c, k, s = NAME_PARTS.match(option.lower()).groups()
            score = difflib.SequenceMatcher(None, short, s).ratio()
            if len(short) > 2 and short in s:
                score = max(score, 0.9)
            if score < MIN_SIMILARITY:
                continue
            if chapter and c and int(chapter) == int(c):
                score += 0.1
            if collection == k:
                score += 0.05
            scores.append((-score, option))
        return [option for _, option in sorted(scores)[:MAX_OPTIONS]]

    @staticmethod
    def get_inkscape():
        """Returns the path of the Inkscape program, or None."""
        found = shutil.which("inkscape")
        if found is None:
            return None
        # on Windows, inkscape.com is the console version of inkscape.exe
        window = Path(found).with_suffix(".exe")
        return window if window.is_file() else Path(found)

    @staticmethod
    def launch(program, file):
        """Starts Inkscape with a file, independent of this terminal."""
        if os.name == "nt":
            detach = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
        else:
            detach = {"start_new_session": True}
        subprocess.Popen(
            [str(program), str(file)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            **detach,
        )

    def warn_not_found(self, names):
        """Warns that the figure was not found and prints the close names."""
        self.print_warn(f"figure not found: {self.figure}")
        options = self.get_options(self.figure, names)
        if not options:
            self.print_info("no close names found")
            return
        self.print_info("did you mean:")
        flag = " --produced" if self.produced else ""
        for option in options:
            print(f'        python {sys.argv[0]} --figure "{option}"{flag}')

    def run(self):
        """
        Finds the figure and opens its files.

        :returns: Exit code, 0 if every requested file was opened.
        :rtype: int
        """
        self.set_arguments(args=self.get_arguments())

        notes = self.get_notes()
        if not notes:
            self.print_warn(f"no figure notes found in {FIGURES_DIR}")
            return 1
        lowered = {n.lower(): n for n in notes}
        name = lowered.get(self.clean_name(self.figure))
        if name is None:
            self.warn_not_found(notes)
            return 1

        program = self.get_inkscape()
        if program is None:
            self.print_warn("Inkscape not found: add its folder to PATH")
            return 1

        files = {"canonical": notes[name].with_suffix(".svg")}
        if self.produced:
            files["produced"] = PRODUCED_DIR / name / f"{name}_produced.svg"

        code = 0
        for kind, file in files.items():
            if not file.is_file():
                self.print_warn(f"{kind} SVG not found: {file}")
                code = 1
                continue
            self.print_step(f"opening {kind} SVG: {file}")
            self.launch(program, file)
        return code


if __name__ == "__main__":

    s = ScriptOpenFigure()
    sys.exit(s.run())
