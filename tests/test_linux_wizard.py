import os, sys, tarfile, tempfile, unittest, zipfile, stat
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import linux_wizard as lw

class DetectTests(unittest.TestCase):
    def test_types(self):
        cases = {
            "qbittorrent-5.3.0_x86_64.AppImage": "appimage",
            "something.deb": "deb",
            "installer.run": "script",
            "setup.sh": "script",
            "Godot_v4.7.2-stable_linux.x86_64.zip": "archive_zip",
            "x.tar.gz": "archive_tar",
            "x.tgz": "archive_tar",
            "x.tar.xz": "archive_tar",
            "x.tar.bz2": "archive_tar",
            "x.7z": "archive_7z",
            "photo.jpg": "unknown",
            "notes.txt": "unknown",
        }
        for name, kind in cases.items():
            self.assertEqual(lw.detect_type(name)["kind"], kind, name)

    def test_clean_name(self):
        self.assertEqual(lw.clean_app_name("qbittorrent-5.3.0_x86_64.AppImage"), "qBittorrent")
        self.assertEqual(lw.clean_app_name("Godot_v4.7.2-stable_linux.x86_64.zip"), "Godot")
        self.assertTrue(lw.clean_app_name("my-tool-1.2.3.AppImage"))

class ZipPeekTests(unittest.TestCase):
    def test_godot_zip(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            p = os.path.join(d, "Godot_v4.7.2-stable_linux.x86_64.zip")
            with zipfile.ZipFile(p, "w") as z:
                info = zipfile.ZipInfo("Godot_v4.7.2-stable_linux.x86_64")
                info.external_attr = (0o100755) << 16
                z.writestr(info, b"fake binary")
                z.writestr("README.txt", "hi")
            peek = lw.peek_zip(p)
            self.assertIsNone(peek["error"])
            self.assertEqual(peek["candidate"], "Godot_v4.7.2-stable_linux.x86_64")
            # extraction
            target = lw.extraction_target(p)
            self.assertTrue(target.endswith("-extracted"))
            lw.extract_archive(p, target)
            cand = os.path.join(target, peek["candidate"])
            self.assertTrue(os.path.exists(cand))
            lw.make_runnable(cand)
            self.assertTrue(os.stat(cand).st_mode & stat.S_IXUSR)

    def test_appimage_in_zip(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            p = os.path.join(d, "bundle.zip")
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("MyApp-1.0.AppImage", b"x")
            self.assertEqual(lw.peek_zip(p)["candidate_kind"], "appimage")

class TarPeekTests(unittest.TestCase):
    def test_tar_gz(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            src = os.path.join(d, "myprog")
            with open(src, "wb") as f: f.write(b"bin")
            os.chmod(src, 0o755)
            p = os.path.join(d, "prog.tar.gz")
            with tarfile.open(p, "w:gz") as t:
                t.add(src, arcname="myprog")
            peek = lw.peek_tar(p)
            self.assertEqual(peek["candidate"], "myprog")
            target = lw.extraction_target(p)
            lw.extract_archive(p, target)
            self.assertTrue(os.path.exists(os.path.join(target, "myprog")))

class DesktopTests(unittest.TestCase):
    def test_content(self):
        c = lw.desktop_file_content("Godot", "/home/x/Applications/Godot")
        self.assertIn("[Desktop Entry]", c)
        self.assertIn("Name=Godot", c)
        self.assertIn("Exec=/home/x/Applications/Godot", c)
        self.assertIn("Terminal=false", c)
    def test_write_launcher(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            path = lw.write_desktop_launcher("Godot", "/tmp/Godot", desktop_dir=d)
            self.assertTrue(os.path.exists(path))
            self.assertTrue(path.endswith("godot.desktop"))

class ExtractionTargetTests(unittest.TestCase):
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            arc = os.path.join(d, "thing.zip")
            open(arc, "wb").close()
            first = lw.extraction_target(arc)
            os.makedirs(first)
            second = lw.extraction_target(arc)
            self.assertNotEqual(first, second)
            self.assertTrue(second.endswith("-extracted-2"))

class InstallTests(unittest.TestCase):
    def test_install_appimage(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            src = os.path.join(d, "qbittorrent-5.3.0_x86_64.AppImage")
            with open(src, "wb") as f: f.write(b"app")
            apps = os.path.join(d, "Applications"); desk = os.path.join(d, "desktop")
            r = lw.install_program_file(src, applications_dir=apps, desktop_dir=desk)
            self.assertEqual(r["name"], "qBittorrent")
            self.assertTrue(os.path.exists(r["installed_path"]))
            self.assertTrue(os.stat(r["installed_path"]).st_mode & stat.S_IXUSR)
            self.assertTrue(os.path.exists(r["launcher"]))

if __name__ == "__main__":
    unittest.main(verbosity=2)
