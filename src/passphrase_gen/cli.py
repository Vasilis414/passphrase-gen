"""Command-line interface.

Only the generated secrets go to stdout; everything else goes to stderr, so
the output can be piped safely.
"""

from __future__ import annotations

import argparse
import importlib
import string
import sys
from pathlib import Path
from typing import Any, Callable, Optional, Sequence, Union

from passphrase_gen import __version__
from passphrase_gen.generator import (
    AMBIGUOUS,
    PassphrasePolicy,
    PasswordPolicy,
    parse_wordlist,
    strength,
)
from passphrase_gen.words import WORDS

PASSWORD_ONLY = ("length", "no_lower", "no_upper", "no_digits", "no_symbols", "symbols",
                 "exclude_ambiguous")
PASSPHRASE_ONLY = ("words", "separator", "capitalize", "number", "wordlist")


def build_parser() -> argparse.ArgumentParser:
    # Unset options are left out of the namespace: this keeps the defaults in
    # the policies and shows which options were really given.
    parser = argparse.ArgumentParser(
        prog="passphrase-gen",
        description="Generate strong passwords, or passphrases with -p.",
        argument_default=argparse.SUPPRESS,
        allow_abbrev=False,
    )
    parser.add_argument("-p", "--passphrase", action="store_true", default=False,
                        help="generate a passphrase instead of a password")
    parser.add_argument("-n", "--count", type=int, default=1, metavar="N",
                        help="how many to generate (default: 1)")
    parser.add_argument("-e", "--entropy", action="store_true", default=False,
                        help="show the entropy on stderr")
    parser.add_argument("-c", "--copy", action="store_true", default=False,
                        help="copy to the clipboard instead of printing (needs pyperclip)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    password = parser.add_argument_group("passwords")
    password.add_argument("-l", "--length", type=int, metavar="N",
                          help=f"number of characters (default: {PasswordPolicy.length})")
    password.add_argument("--no-lower", action="store_true", help="no lower-case letters")
    password.add_argument("--no-upper", action="store_true", help="no upper-case letters")
    password.add_argument("--no-digits", action="store_true", help="no digits")
    symbols = password.add_mutually_exclusive_group()
    symbols.add_argument("--no-symbols", action="store_true", help="no symbols")
    symbols.add_argument("--symbols", metavar="CHARS", help="use only these symbols")
    password.add_argument("-x", "--exclude-ambiguous", action="store_true",
                          help=f"leave out look-alikes: {' '.join(AMBIGUOUS)}")

    phrase = parser.add_argument_group("passphrases (with -p)")
    phrase.add_argument("-w", "--words", type=int, metavar="N",
                        help=f"number of words (default: {PassphrasePolicy.words})")
    phrase.add_argument("-s", "--separator", metavar="TEXT",
                        help=f"text between words (default: {PassphrasePolicy.separator})")
    phrase.add_argument("--capitalize", action="store_true", help="capitalise every word")
    phrase.add_argument("--number", action="store_true", help="add a two-digit number at the end")
    phrase.add_argument("--wordlist", type=Path, metavar="FILE",
                        help=f"use your own word list (built-in: {len(WORDS)} words)")
    return parser


def make_policy(args: argparse.Namespace) -> Union[PasswordPolicy, PassphrasePolicy]:
    """Build the policy for the parsed options, raising ValueError if invalid."""
    foreign = PASSWORD_ONLY if args.passphrase else PASSPHRASE_ONLY
    for name in foreign:
        if hasattr(args, name):
            option = "--" + name.replace("_", "-")
            raise ValueError(
                f"{option} does not apply to passphrases"
                if args.passphrase
                else f"{option} needs -p/--passphrase"
            )
    if args.passphrase:
        settings = {name: getattr(args, name) for name in PASSPHRASE_ONLY if hasattr(args, name)}
        if "wordlist" in settings:
            text = settings["wordlist"].read_text(encoding="utf-8-sig")
            settings["wordlist"] = parse_wordlist(text.splitlines())
        return PassphrasePolicy(**settings)
    symbols = getattr(args, "symbols", string.punctuation)
    return PasswordPolicy(
        length=getattr(args, "length", PasswordPolicy.length),
        lower=not hasattr(args, "no_lower"),
        upper=not hasattr(args, "no_upper"),
        digits=not hasattr(args, "no_digits"),
        symbols="" if hasattr(args, "no_symbols") else symbols,
        exclude_ambiguous=hasattr(args, "exclude_ambiguous"),
    )


def copy_to_clipboard(
    text: str, import_module: Callable[[str], Any] = importlib.import_module
) -> Optional[str]:
    """Copy ``text`` and return None, or return the reason it was not possible."""
    try:
        pyperclip = import_module("pyperclip")
    except ImportError:
        return 'pyperclip is not installed (pip install "passphrase-gen[clipboard]")'
    try:
        pyperclip.copy(text)
    except Exception as exc:  # pyperclip's errors depend on the platform
        lines = str(exc).strip().splitlines()
        return lines[0] if lines else type(exc).__name__
    return None


def main(
    argv: Optional[Sequence[str]] = None,
    copy: Callable[[str], Optional[str]] = copy_to_clipboard,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.count < 1:
            raise ValueError("--count must be at least 1")
        policy = make_policy(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    output = "\n".join(policy.generate() for _ in range(args.count))
    problem = copy(output) if args.copy else None
    if args.copy and problem is None:
        print("Copied to the clipboard.", file=sys.stderr)
    else:
        if problem:
            print(f"passphrase-gen: warning: not copied: {problem}", file=sys.stderr)
        print(output)

    bits = policy.entropy_bits
    if args.entropy:
        each = " each" if args.count > 1 else ""
        print(f"Entropy: {bits:.1f} bits{each} ({strength(bits)})", file=sys.stderr)
    elif strength(bits) == "weak":
        print(f"passphrase-gen: warning: weak, only {bits:.1f} bits of entropy", file=sys.stderr)
    return 0
