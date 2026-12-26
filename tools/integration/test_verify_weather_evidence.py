import tempfile
import unittest
from pathlib import Path
from verify_weather_evidence import COMPACT, sha, verify, select, run

class ReviewEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.full = self.root / "full"
        self.compact = self.root / "compact"
        self.full.mkdir()
        self.compact.mkdir()
        for n in COMPACT:
            data = b"abc" if n == "source-commit.txt" else n.encode()
            (self.full / n).write_bytes(data)
            (self.compact / n).write_bytes(data)
        (self.full / "extra.png").write_bytes(b"frame")
        (self.full / "SHA256SUMS.txt").write_text("".join(f"{sha(p)}  ./{p.name}\n" for p in sorted(self.full.iterdir())))
    def test_valid(self):
        self.assertEqual(len(verify(self.full,self.compact,"abc")),5)
        run(self.full,self.compact,self.root / "report","abc","motion")
        self.assertTrue((self.root / "report/verification.json").is_file())
    def test_corruption(self):
        (self.compact / "snow.mp4").write_bytes(b"wrong")
        with self.assertRaises(ValueError):
            verify(self.full,self.compact,"abc")
    def test_unlisted(self):
        (self.full / "unlisted").touch()
        with self.assertRaises(ValueError):
            verify(self.full,self.compact,"abc")
    def test_wrong_commit(self):
        with self.assertRaises(ValueError):
            verify(self.full,self.compact,"other")
    def test_profiles(self):
        self.assertEqual(len(select("snapshot")),8)
        self.assertEqual(len(select("motion")),3)
        self.assertEqual(len(select("comparison")),21)
        with self.assertRaises(ValueError):
            select("arbitrary")

    def test_full_corruption(self):
        (self.full / "extra.png").write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            verify(self.full,self.compact,"abc")
    def test_missing_profile_files(self):
        with self.assertRaises(ValueError):
            run(self.full,self.compact,self.root / "report","abc","snapshot")
        self.assertFalse((self.root / "report").exists())
    def test_all_profiles_actual_files(self):
        for profile in ("snapshot","motion","comparison"):
            for name in select(profile):
                path=self.full / name
                if not path.exists():
                    path.parent.mkdir(parents=True,exist_ok=True)
                    path.write_bytes(name.encode())
        (self.full / "SHA256SUMS.txt").write_text("".join(
            f"{sha(p)}  ./{p.relative_to(self.full).as_posix()}\n"
            for p in sorted(self.full.rglob("*")) if p.is_file() and p.name!="SHA256SUMS.txt"))
        for profile in ("snapshot","motion","comparison"):
            out=self.root / profile
            run(self.full,self.compact,out,"abc",profile)
            for name in select(profile):
                self.assertEqual(sha(out/name),sha(self.full/name))
    def test_symlink(self):
        (self.full / "link").symlink_to(self.full / "extra.png")
        with self.assertRaises(ValueError):
            verify(self.full,self.compact,"abc")
