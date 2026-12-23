#!/usr/bin/python3
"""BroCal unit and live GTK3 smoke tests. Run under xvfb-run."""
import datetime as dt
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src", "brocal")
loader = importlib.machinery.SourceFileLoader("brocal", SRC)
spec = importlib.util.spec_from_loader("brocal", loader)
bc = importlib.util.module_from_spec(spec)
loader.exec_module(bc)


class GridMath(unittest.TestCase):
    def test_dec_2026_monday_first(self):
        g = bc.month_grid(2026, 12)
        self.assertEqual(len(g), 5)
        self.assertEqual(g[0][0], dt.date(2026, 11, 30))
        self.assertEqual(g[0][0].weekday(), 0)
        self.assertEqual(g[-1][-1], dt.date(2027, 1, 3))

    def test_six_rows(self):
        self.assertEqual(len(bc.month_grid(2026, 3)), 6)  # starts Sunday, 31 days

    def test_all_months_contiguous(self):
        for y in (2024, 2026, 2027):
            for m in range(1, 13):
                flat = [d for w in bc.month_grid(y, m) for d in w]
                for a, b in zip(flat, flat[1:]):
                    self.assertEqual((b - a).days, 1)
                self.assertIn(dt.date(y, m, 1), flat)
                self.assertTrue(all(w[0].weekday() == 0 for w in bc.month_grid(y, m)))

    def test_iso_week(self):
        self.assertEqual(bc.iso_week(dt.date(2026, 12, 22)), 52)
        self.assertEqual(bc.iso_week(dt.date(2027, 1, 1)), 53)
        self.assertEqual(bc.iso_week(dt.date(2026, 1, 1)), 1)

    def test_shift_and_years(self):
        self.assertEqual(bc.shift_month(2026, 12, 1), (2027, 1))
        self.assertEqual(bc.shift_month(2026, 1, -1), (2025, 12))
        r = bc.year_range(2026)
        self.assertEqual(len(r), 12)
        self.assertIn(2026, r)


class Notes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "sub", "notes.json")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_crud_and_persist(self):
        s = bc.NotesStore(self.path)
        d = dt.date(2026, 12, 22)
        self.assertIsNone(s.add(d, "   "))
        n1 = s.add(d, "Install BroTerm")
        s.add(d, "Tape delivery")
        self.assertTrue(s.has(d))
        data = json.load(open(self.path))
        self.assertEqual([n["text"] for n in data["2026-12-22"]], ["Install BroTerm", "Tape delivery"])
        s2 = bc.NotesStore(self.path)
        self.assertEqual(len(s2.get(d)), 2)
        self.assertTrue(s2.delete(d, n1["id"]))
        self.assertFalse(s2.delete(d, "nope"))
        self.assertEqual(len(bc.NotesStore(self.path).get(d)), 1)
        s2.delete(d, s2.get(d)[0]["id"])
        self.assertNotIn("2026-12-22", json.load(open(self.path)))
        leftovers = [f for f in os.listdir(os.path.dirname(self.path)) if f.startswith(".notes-")]
        self.assertEqual(leftovers, [])

    def test_corrupt_file(self):
        os.makedirs(os.path.dirname(self.path))
        open(self.path, "w").write("{broken")
        self.assertEqual(bc.NotesStore(self.path).data, {})

    def test_preview_no_write(self):
        s = bc.NotesStore(self.path, persist=False)
        s.add(dt.date.today(), "x")
        self.assertFalse(os.path.exists(self.path))


class SingleInstance(unittest.TestCase):
    def test_toggle(self):
        path = os.path.join(tempfile.mkdtemp(), "brocal.sock")
        self.assertFalse(bc.toggle_existing(path))
        srv = bc.bind_instance(path)
        got = []
        t = threading.Thread(target=lambda: got.append(srv.accept()[0].recv(64)))
        t.start()
        self.assertTrue(bc.toggle_existing(path))
        t.join(3)
        srv.close()
        self.assertEqual(got, [b"toggle\n"])
        self.assertEqual(oct(os.stat(path).st_mode & 0o777), "0o600")


class DataFiles(unittest.TestCase):
    def test_desktop(self):
        p = os.path.join(ROOT, "data", "brocal.desktop")
        txt = open(p).read()
        self.assertIn("Categories=Utility;Calendar;GTK;", txt)
        self.assertIn("StartupWMClass=brocal", txt)
        if shutil.which("desktop-file-validate"):
            self.assertEqual(subprocess.run(["desktop-file-validate", p]).returncode, 0)

    def test_metainfo(self):
        p = os.path.join(ROOT, "data", "org.tuxbros.BroCal.metainfo.xml")
        txt = open(p).read()
        self.assertIn('version="1.0.0" date="2026-12-22"', txt)
        self.assertIn("<name>Tux Bros</name>", txt)
        if shutil.which("appstreamcli"):
            r = subprocess.run(["appstreamcli", "validate", "--no-net", p], capture_output=True)
            self.assertEqual(r.returncode, 0, r.stdout)

    def test_credits(self):
        for root, _d, files in os.walk(ROOT):
            if "/build" in root or "/tests" in root or "__pycache__" in root:
                continue
            for f in files:
                if f.endswith(".png"):
                    continue
                txt = open(os.path.join(root, f), errors="ignore").read()
                for bad in ("Gymbor", "Dalibor", "IronBro", "BulkBro", "DeutschBro", "Tux Boss"):
                    self.assertNotIn(bad, txt, f)


@unittest.skipUnless(os.environ.get("DISPLAY"), "needs X display")
class LiveGtk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.Gtk, cls.GLib, cls.BroCal = bc.build_app()

    def make(self):
        s = bc.NotesStore(persist=False)
        w = self.BroCal(s, today=dt.date(2026, 12, 22))
        w.fixed_today = True
        w.show_all()
        return w

    def pump(self):
        while self.Gtk.events_pending():
            self.Gtk.main_iteration_do(False)

    def test_window_flags_and_views(self):
        Gtk = self.Gtk
        w = self.make()
        self.pump()
        self.assertTrue(w.get_skip_taskbar_hint())
        self.assertTrue(w.get_skip_pager_hint())
        self.assertFalse(w.get_decorated())
        self.assertEqual(w.title_lbl.get_text(), "December 2026")
        self.assertIn("Week 52", w.sub_lbl.get_text())
        x, y = w.compute_position(460, 640)
        self.assertGreater(x, 0)
        self.assertGreater(y, 0)
        # navigation
        w.step(1)
        self.assertEqual(w.title_lbl.get_text(), "January 2027")
        w.step(-2)
        self.assertEqual((w.year, w.month), (2026, 11))
        w.go_today()
        self.assertEqual((w.year, w.month), (2026, 12))
        # months / years
        w.set_view("months")
        self.assertEqual(w.title_lbl.get_text(), "2026")
        w.on_month(None, 2)
        self.assertEqual((w.view(), w.month), ("days", 3))
        w.years_base = 2026
        w.set_view("years")
        self.assertIn("2016", w.title_lbl.get_text())
        w.step(1)
        self.assertEqual(w.year_cells[0].get_label(), "2028")
        w.on_year(w.year_cells[3], 3)
        self.assertEqual((w.view(), w.year), ("months", 2031))
        w.go_today()
        # notes via UI
        w.entry.set_text("Live note")
        w.on_add()
        self.assertEqual(w.store.get(dt.date(2026, 12, 22))[0]["text"], "Live note")
        cell = [c for r in w.day_cells for c in r if c._date == dt.date(2026, 12, 22)][0]
        self.assertEqual(cell._dot.get_text(), "\u25cf")
        self.assertIn("today", cell.get_style_context().list_classes())
        # select another day
        other = [c for r in w.day_cells for c in r if c._date == dt.date(2026, 12, 24)][0]
        w.on_day(other)
        self.assertIn("Thursday, Dec 24", w.notes_title.get_text())
        self.assertIn("selected", other.get_style_context().list_classes())
        # pin
        w.pin_btn.set_active(True)
        self.assertTrue(w.pinned)
        w._maybe_close()
        self.assertTrue(w.get_realized())
        w.pin_btn.set_active(False)
        w.server = None
        w.disconnect_by_func(w.on_destroy)
        w.destroy()

    def test_screenshot_cli(self):
        out = os.path.join(tempfile.mkdtemp(), "shot.png")
        r = subprocess.run([sys.executable, SRC, "--screenshot", out], timeout=30, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreater(os.path.getsize(out), 10000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
