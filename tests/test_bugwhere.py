import json
import pathlib
import re
import subprocess
import sys

import pytest

from bugwhere import cli, page, project, rank, report
from bugwhere.words import words


def put(root, files):
    for path, text in files.items():
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return project.from_folder(root)


SHOP = {
    "shop/cart.py": "class Cart:\n    def add_item(self, item):\n        self.items.append(item)\n    def total(self):\n        return sum(i.price for i in self.items)\n",
    "shop/tax.py": "def tax_rate(country):\n    return {'de': 0.19, 'fr': 0.2}.get(country, 0)\n",
    "shop/mail.py": "def send_receipt(order, address):\n    message = build(order)\n    deliver(message, address)\n",
    "shop/admin/views.py": "def orders_page(request):\n    return render('orders', request)\n",
    "shop/public/views.py": "def front_page(request):\n    return render('front', request)\n",
    "shop/deep/money.py": "def rounded(value):\n    return round(value, 2)\n",
}


def order(tmp_path, title, body="", files=SHOP, changes=()):
    return [f.path for f in rank.rank(report.read(title, body), put(tmp_path, files), changes, top=99)]


def test_names_are_split_and_endings_dropped():
    assert words("sendReceipts") == ["sendreceipts", "send", "receipt"]
    assert set(words("uploading HTTPServer")) >= {"upload", "server"}
    assert words("the is a 42") == []


def test_plain_words_find_the_file(tmp_path):
    assert order(tmp_path, "Receipt is sent to the wrong address")[0] == "shop/mail.py"


def test_last_project_file_in_a_trace_counts_most(tmp_path):
    body = '''Traceback (most recent call last):
  File "/home/x/app/shop/cart.py", line 5, in total
    return sum(i.price for i in self.items)
  File "/home/x/app/shop/deep/money.py", line 2, in rounded
    return round(value, 2)
  File "/usr/lib/python3/site-packages/decimal_tools/views.py", line 9, in q
TypeError: bad cart total price items'''
    files = put(tmp_path, SHOP)
    trace = dict(zip(files, rank.trace_files(report.read("Cart total fails", body), list(files))))
    assert trace["shop/deep/money.py"] > trace["shop/cart.py"] > 0
    assert trace["shop/admin/views.py"] == trace["shop/public/views.py"] == 0      # views.py in a library is not ours
    assert {f.path for f in rank.rank(report.read("Cart total fails", body), files, top=2)} == {"shop/deep/money.py", "shop/cart.py"}


def test_windows_paths_in_a_trace(tmp_path):
    files = put(tmp_path, SHOP)
    rep = report.read("Crash", 'File "C:\\Users\\x\\shop\\admin\\views.py", line 2, in orders_page')
    assert rank.rank(rep, files)[0].path == "shop/admin/views.py"


def test_a_written_path_picks_the_right_one_of_two_same_names(tmp_path):
    assert order(tmp_path, "Page is blank", "See shop/public/views.py#L2")[0] == "shop/public/views.py"
    assert order(tmp_path / "b", "Page is blank", "I looked at `shop.admin.views.orders_page`")[0] == "shop/admin/views.py"


def test_named_file_that_does_not_exist_changes_nothing(tmp_path):
    files = put(tmp_path, SHOP)
    rep = report.read("Receipt problem", "in nowhere/ghost.py line 3")
    assert not any("named" in f.clues for f in rank.rank(rep, files, top=99))


def test_similar_past_change_lifts_a_file_that_shares_no_words(tmp_path):
    past = [project.Change(1000, "Fix wrong cents on invoices", ["shop/deep/money.py"]), project.Change(900, "Add front page", ["shop/public/views.py"])]
    got = rank.rank(report.read("Wrong cents on invoices"), put(tmp_path, SHOP), past)
    assert got[0].path == "shop/deep/money.py"
    assert "Fix wrong cents" in " ".join(cli.reasons(got[0]))


def test_huge_past_changes_are_ignored(tmp_path):
    past = [project.Change(1000, "Wrong cents invoices reformat", list(SHOP) + [f"x{i}.py" for i in range(40)])]
    got = rank.rank(report.read("Wrong cents invoices"), put(tmp_path, SHOP), past)
    assert not any("past" in f.clues for f in got)


def test_only_real_code_files_are_read(tmp_path):
    files = put(tmp_path, {**SHOP, "tests/test_cart.py": "x", "shop/cart_test.py": "x", "venv/lib/a.py": "x", ".hidden/b.py": "x",
                           "node_modules/c.js": "x", "notes.txt": "x", "big.py": "a = 1\n" * 200_000})
    (tmp_path / "outside.py").symlink_to("/etc/hostname")
    (tmp_path / "shop/bytes.py").write_bytes(b"\xff\xfe\x00 receipt")
    files = project.from_folder(tmp_path)
    assert set(files) == {*SHOP, "shop/bytes.py"}
    assert "tests/test_cart.py" in project.from_folder(tmp_path, tests=True)


def test_project_code_is_never_run(tmp_path):
    trap = f"open({str(tmp_path / 'ran')!r}, 'w')\n"
    put(tmp_path / "p", {"setup.py": trap, "conftest.py": trap, "pkg/__init__.py": trap, "json.py": trap})
    (tmp_path / "r.txt").write_text("open json setup")
    p = subprocess.run([sys.executable, "-c", "import sys; from bugwhere.cli import main; sys.exit(main())", "find", str(tmp_path / "r.txt"),
                        "--project", str(tmp_path / "p")], capture_output=True, text=True, cwd=tmp_path)
    assert p.returncode == 0 and "json.py" in p.stdout
    assert not (tmp_path / "ran").exists()


def test_git_log_text_is_read_and_a_plain_folder_has_no_history(tmp_path):
    log = "\x01200\x02Fix tax\n\nmore\x03\nshop/tax.py\nshop/cart.py\n\x01100\x02First\x03\n"
    got = project.parse_log(log)
    assert [(c.when, c.message.split("\n")[0], c.files) for c in got] == [(200, "Fix tax", ["shop/tax.py", "shop/cart.py"]), (100, "First", [])]
    assert project.history(tmp_path) == []


def test_chances_add_up_and_order_is_stable(tmp_path):
    files = put(tmp_path, SHOP)
    got = rank.rank(report.read("price of items in cart"), files, top=99)
    assert sum(f.chance for f in got) == pytest.approx(1)
    back = rank.rank(report.read("price of items in cart"), dict(reversed(files.items())), top=99)
    assert [f.path for f in got] == [f.path for f in back]


def test_command_line_errors(tmp_path, capsys):
    (tmp_path / "r.txt").write_text("Cart is broken")
    (tmp_path / "blank.txt").write_text(" \n")
    assert cli.main(["find", str(tmp_path / "none.txt")]) == 2
    assert cli.main(["find", str(tmp_path / "r.txt"), "--project", str(tmp_path / "none")]) == 2
    assert cli.main(["find", str(tmp_path / "blank.txt"), "--project", str(tmp_path)]) == 2
    (tmp_path / "empty").mkdir()
    assert cli.main(["find", str(tmp_path / "r.txt"), "--project", str(tmp_path / "empty")]) == 1
    capsys.readouterr()
    put(tmp_path / "p", SHOP)
    assert cli.main(["find", str(tmp_path / "r.txt"), "--project", str(tmp_path / "p"), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["path"] == "shop/cart.py"


def test_demo_finds_the_made_up_bug_and_the_page_stands_alone(tmp_path, capsys):
    out = tmp_path / "x/index.html"
    assert cli.main(["demo", "--out", str(out)]) == 0
    assert "lantern/images/shrink.py" in capsys.readouterr().out.split("Chance")[0]
    text = out.read_text()
    assert not re.search(r"(?:src|href)\s*=\s*[\"']?(?:https?:)?//", text)
    assert text.count("class=file ") == 15 and "viewport" in text


def test_page_escapes_a_hostile_report(tmp_path):
    files = put(tmp_path, SHOP)
    title, body = "Cart <script>alert(1)</script>", "</script><img src=x onerror=alert(2)> total"
    found = rank.rank(report.read(title, body), files, top=99)
    text = page.build(title, body, files, found, cli.reasons, tmp_path)
    assert "<script>alert" not in text and "<img" not in text
    assert text.count("</script>") == 2


def test_weights_are_plain_and_never_negative():
    w = rank.weights()
    assert set(w) == set(rank.CLUES) and all(v >= 0 for v in w.values())
