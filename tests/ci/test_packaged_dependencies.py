"""Check the shipped JAR, including versions selected by transitive dependencies."""
from pathlib import Path
import re
import unittest
from zipfile import ZipFile


class PackagedDependenciesTest(unittest.TestCase):
    def test_patched_framework_and_reactor_in_packaged_server(self):
        with ZipFile(Path(__file__).resolve().parents[2] / "target/curator.jar") as jar:
            for artifact, minimum in (("reactor-core", (3, 8, 7)), ("spring-beans", (7, 0, 9))):
                with self.subTest(artifact=artifact):
                    prefix = "BOOT-INF/lib/" + artifact + "-"
                    versions = [name[len(prefix):].removesuffix(".jar")
                                for name in jar.namelist() if name.startswith(prefix)]
                    self.assertEqual(len(versions), 1)
                    self.assertIsNotNone(re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", versions[0]))
                    self.assertGreaterEqual(tuple(map(int, versions[0].split("."))), minimum)
