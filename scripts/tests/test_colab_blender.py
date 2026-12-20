import ast
import base64
import hashlib
import runpy
import unittest
import zlib
from pathlib import Path

build = runpy.run_path(str(Path(__file__).resolve().parents[1] / "colab-blender"))[
    "build"
]


class NotebookTests(unittest.TestCase):
    def test_ranges(self):
        original = b"BLENDER" + bytes(range(256))
        for first, last in [(1, 1), (30, 35), (9999, 9999)]:
            nb = build(original, first, last, 30)
            self.assertEqual(nb["metadata"]["accelerator"], "GPU")
            code = "".join(nb["cells"][0]["source"])
            scope = {}
            for item in ast.parse(code.split("import base64,")[0]).body:
                scope[item.targets[0].id] = ast.literal_eval(item.value)
            self.assertEqual(
                zlib.decompress(base64.b64decode(scope["payload"])), original
            )
            self.assertEqual(scope["digest"], hashlib.sha256(original).hexdigest())
            self.assertEqual(
                scope["frames"], str(first) if first == last else f"{first}..{last}"
            )
            self.assertIn("--disable-autoexec", code)
            self.assertIn("GPU required", code)

    def test_reject(self):
        for args in [(1, 0, 1), (0, 1, 30), (1, 1, 0), (1, 1, 1201), (1, 10000, 40)]:
            with self.assertRaises(ValueError):
                build(b"a", *args)
        with self.assertRaises(ValueError):
            build(b"", 1, 1, 30)
