from types import SimpleNamespace

import pytest

from passphrase_gen.cli import copy_to_clipboard, main


def test_default_password(capsys):
    assert main([]) == 0
    captured = capsys.readouterr()
    assert len(captured.out.rstrip("\n")) == 20
    assert captured.err == ""


def test_password_options(capsys):
    main(["-l", "30", "--no-symbols", "--no-upper", "-x"])
    password = capsys.readouterr().out.strip()
    assert len(password) == 30
    assert password.isalnum() and password == password.lower()
    assert not set(password) & set("l1o0")


def test_count(capsys):
    main(["-n", "5"])
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == len(set(lines)) == 5


def test_passphrase(capsys):
    main(["-p", "-w", "7", "-s", ".", "--capitalize"])
    words = capsys.readouterr().out.strip().split(".")
    assert len(words) == 7 and all(word.istitle() for word in words)


def test_entropy_stays_off_stdout(capsys):
    main(["-p", "--entropy"])
    captured = capsys.readouterr()
    assert "Entropy" not in captured.out
    assert captured.err == "Entropy: 64.0 bits (strong)\n"


def test_weak_settings_warn(capsys):
    main(["-p", "-w", "3"])
    assert "weak, only 24.0 bits" in capsys.readouterr().err


def test_custom_wordlist(tmp_path, capsys):
    path = tmp_path / "words.txt"
    path.write_text("11 red\n12 blue\n", encoding="utf-8")
    main(["-p", "--wordlist", str(path), "-w", "60"])
    assert set(capsys.readouterr().out.strip().split("-")) == {"red", "blue"}


@pytest.mark.parametrize(
    "argv, message",
    [
        (["-n", "0"], "--count"),
        (["-l", "2"], "length must be"),
        (["-w", "5"], "--words needs -p"),
        (["-p", "-l", "5"], "--length does not apply"),
        (["-p", "-w", "0"], "at least 1 word"),
        (["-p", "--wordlist", "/no/such/file"], "file"),
        (["--no-symbols", "--symbols", "!"], "not allowed with"),
    ],
)
def test_usage_errors(capsys, argv, message):
    with pytest.raises(SystemExit) as info:
        main(argv)
    assert info.value.code == 2
    assert message in capsys.readouterr().err


# --- clipboard -----------------------------------------------------------


def test_copy_does_not_print_the_secret(capsys):
    copied = []
    assert main(["--copy"], lambda text: copied.append(text)) == 0
    captured = capsys.readouterr()
    assert len(copied[0]) == 20
    assert captured.out == "" and copied[0] not in captured.err


def test_copy_failure_falls_back_to_printing(capsys):
    assert main(["--copy"], lambda text: "no clipboard") == 0
    captured = capsys.readouterr()
    assert len(captured.out.strip()) == 20
    assert "not copied: no clipboard" in captured.err


def test_copy_to_clipboard():
    copied = []
    module = SimpleNamespace(copy=copied.append)
    assert copy_to_clipboard("secret", lambda name: module) is None
    assert copied == ["secret"]


def test_copy_without_pyperclip():
    def missing(name):
        raise ImportError(name)

    assert "passphrase-gen[clipboard]" in copy_to_clipboard("secret", missing)


def test_copy_without_a_clipboard_tool():
    def fail(text):
        raise RuntimeError("no copy mechanism\nlong help text")

    module = SimpleNamespace(copy=fail)
    assert copy_to_clipboard("secret", lambda name: module) == "no copy mechanism"
