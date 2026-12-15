"""Check the three exported GLBs without Blender."""

import argparse
import json
import struct
import unittest
from pathlib import Path

from blockout import VARIANTS, WHEEL_RADIUS


def read_glb(path):
    data = path.read_bytes()
    magic, version, size, json_size, chunk_type = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, chunk_type) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError(f"Cabeçalho GLB inválido em {path}")
    return json.loads(data[20:20 + json_size])


class ExportTest(unittest.TestCase):
    def test_variants(self):
        self.assertEqual(
            {path.stem for path in self.output.glob("*.glb")},
            {variant.name for variant in VARIANTS},
        )
        for variant in VARIANTS:
            with self.subTest(variant=variant.name):
                document = read_glb(self.output / f"{variant.name}.glb")
                scene = document["scenes"][document["scene"]]
                nodes = {document["nodes"][i]["name"]: document["nodes"][i] for i in scene["nodes"]}
                names = {"shell", "wheel"}
                if variant.rear_style == "oficina":
                    names.add("spawn_point")
                self.assertEqual(nodes.keys(), names)
                self.assertEqual(len(document["nodes"]), len(names))
                self.assertFalse(document.get("textures"))

                for name in ("shell", "wheel"):
                    self.assertEqual(nodes[name].get("translation", [0, 0, 0]), [0, 0, 0])
                    self.assertEqual(nodes[name].get("rotation", [0, 0, 0, 1]), [0, 0, 0, 1])
                    self.assertEqual(nodes[name].get("scale", [1, 1, 1]), [1, 1, 1])
                    self.assertNotIn("matrix", nodes[name])

                def positions_by_material(node):
                    primitives = document["meshes"][node["mesh"]]["primitives"]
                    return {
                        document["materials"][primitive["material"]]["name"]:
                        document["accessors"][primitive["attributes"]["POSITION"]]
                        for primitive in primitives
                    }

                shell = positions_by_material(nodes["shell"])
                self.assertEqual(shell.keys(), {"paint", "dark", "glass", "steel", "lamp", "baked", "trim"})
                self.assertGreater(shell["lamp"]["min"][2], 0)
                self.assertLess(shell["lamp"]["min"][0], 0)
                self.assertGreater(shell["lamp"]["max"][0], 0)
                wheel = positions_by_material(nodes["wheel"])
                self.assertEqual(wheel.keys(), {"rubber", "steel", "dark"})
                for axis in (1, 2):
                    self.assertAlmostEqual(wheel["rubber"]["min"][axis], -WHEEL_RADIUS, places=6)
                    self.assertAlmostEqual(wheel["rubber"]["max"][axis], WHEEL_RADIUS, places=6)
                self.assertLess(wheel["rubber"]["max"][0], WHEEL_RADIUS)

                if "spawn_point" in nodes:
                    marker = nodes["spawn_point"]
                    self.assertNotIn("mesh", marker)
                    self.assertAlmostEqual(marker["translation"][0], 0, places=6)
                    self.assertAlmostEqual(marker["translation"][1], 0, places=6)
                    self.assertLess(marker["translation"][2], shell["paint"]["min"][2])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    ExportTest.output = parser.parse_args().output
    unittest.main(argv=[__file__])
