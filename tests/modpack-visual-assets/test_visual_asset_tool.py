from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = (
    ROOT
    / ".agents"
    / "skills"
    / "manage-modpack-visual-assets"
    / "scripts"
    / "visual_asset_tool.py"
)
SPEC = importlib.util.spec_from_file_location("visual_asset_tool", TOOL_PATH)
assert SPEC and SPEC.loader
visual_asset_tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(visual_asset_tool)


def save_rgba(path: Path, pixels: list[tuple[int, int, int, int]], size=(2, 2)) -> None:
    image = Image.new("RGBA", size)
    image.putdata(pixels)
    image.save(path)


class VisualAssetToolTest(unittest.TestCase):
    def call(self, *arguments: str) -> tuple[int, dict]:
        output = io.StringIO()
        with redirect_stdout(output):
            result = visual_asset_tool.main(list(arguments))
        return result, json.loads(output.getvalue())

    def test_inspects_exact_alpha_bounds_and_corners(self):
        with tempfile.TemporaryDirectory() as parent:
            path = Path(parent) / "texture.png"
            save_rgba(
                path,
                [
                    (1, 2, 3, 255),
                    (1, 2, 3, 0),
                    (1, 2, 3, 128),
                    (1, 2, 3, 255),
                ],
            )

            result, report = self.call("png-inspect", str(path))

            self.assertEqual(result, 0)
            self.assertEqual(report["alphaBounds"], [0, 0, 2, 2])
            self.assertEqual(report["transparentPixels"], 1)
            self.assertEqual(report["partialPixels"], 1)
            self.assertEqual(report["visibleRgbAverage"], [1.0, 2.0, 3.0])
            self.assertAlmostEqual(report["visibleLumaAverage"], 1.86, places=2)
            self.assertEqual(
                report["corners"],
                {"bottomLeft": 128, "bottomRight": 255, "topLeft": 255, "topRight": 0},
            )

    def test_compose_preserves_reference_mask_and_material_rgb(self):
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent)
            material = root / "material.png"
            mask = root / "mask.png"
            output = root / "output.png"
            save_rgba(material, [(10, 20, 30, 255)] * 4)
            save_rgba(
                mask,
                [
                    (0, 0, 0, 255),
                    (0, 0, 0, 0),
                    (0, 0, 0, 64),
                    (0, 0, 0, 255),
                ],
            )

            result, _ = self.call(
                "png-compose-mask", str(material), str(mask), str(output)
            )
            compare_result, compare = self.call(
                "png-compare-mask", str(mask), str(output)
            )

            self.assertEqual(result, 0)
            self.assertEqual(compare_result, 0)
            self.assertTrue(compare["sameAlphaMask"])
            self.assertEqual(Image.open(output).convert("RGBA").getpixel((0, 0))[:3], (10, 20, 30))
            self.assertEqual(output.stat().st_mode & 0o777, 0o644)

    def test_mask_comparison_rejects_shape_drift(self):
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent)
            reference = root / "reference.png"
            candidate = root / "candidate.png"
            save_rgba(reference, [(0, 0, 0, 255)] * 4)
            save_rgba(
                candidate,
                [
                    (0, 0, 0, 255),
                    (0, 0, 0, 255),
                    (0, 0, 0, 255),
                    (0, 0, 0, 0),
                ],
            )

            result, report = self.call(
                "png-compare-mask", str(reference), str(candidate)
            )

            self.assertEqual(result, 1)
            self.assertFalse(report["sameAlphaMask"])

    def test_reads_model_from_exact_jar_member_and_compares_selected_fields(self):
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent)
            archive = root / "example.jar"
            candidate = root / "candidate.json"
            reference = {"parent": "minecraft:item/generated", "textures": {"layer0": "a:b"}}
            candidate.write_text(
                json.dumps({"parent": "minecraft:item/generated", "textures": {"layer0": "c:d"}})
            )
            with zipfile.ZipFile(archive, "w") as jar:
                jar.writestr("assets/example/models/item/reference.json", json.dumps(reference))
            source = f"{archive}!assets/example/models/item/reference.json"

            result, report = self.call(
                "model-compare", source, str(candidate), "--field", "parent"
            )

            self.assertEqual(result, 0)
            self.assertTrue(report["valid"])

    def test_model_comparison_rejects_replacing_generated_item_with_cuboids(self):
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent)
            reference = root / "reference.json"
            candidate = root / "candidate.json"
            reference.write_text(
                json.dumps(
                    {
                        "parent": "minecraft:item/generated",
                        "textures": {"layer0": "example:item/reference"},
                    }
                )
            )
            candidate.write_text(
                json.dumps(
                    {
                        "elements": [
                            {
                                "from": [1, 1, 7],
                                "to": [15, 15, 9],
                                "faces": {},
                            }
                        ],
                        "display": {"gui": {"scale": [0.9, 0.9, 0.9]}},
                    }
                )
            )

            result, report = self.call(
                "model-compare", str(reference), str(candidate)
            )

            self.assertEqual(result, 1)
            self.assertFalse(report["comparisons"]["parent"]["same"])
            self.assertFalse(report["comparisons"]["elements"]["same"])
            self.assertFalse(report["comparisons"]["display"]["same"])

    def test_fire_clay_molds_preserve_generated_item_representation(self):
        model_root = (
            ROOT
            / "stacks"
            / "1.21.1"
            / "pack"
            / "kubejs"
            / "assets"
            / "kubejs"
            / "models"
            / "item"
        )
        blank = visual_asset_tool.load_model(
            str(model_root / "blank_fire_clay_mold.json")
        )
        ingot = visual_asset_tool.load_model(
            str(model_root / "ingot_fire_clay_mold.json")
        )

        self.assertEqual(blank["parent"], "minecraft:item/generated")
        self.assertEqual(
            blank["textures"]["layer0"],
            "productivemetalworks:block/fire_clay",
        )
        self.assertNotIn("elements", blank)
        self.assertNotIn("display", blank)
        self.assertEqual(ingot["parent"], "minecraft:item/generated")
        self.assertEqual(
            ingot["textures"]["layer0"],
            "kubejs:item/ingot_fire_clay_mold",
        )
        self.assertNotIn("elements", ingot)
        self.assertNotIn("display", ingot)

        startup_script = (
            ROOT
            / "stacks"
            / "1.21.1"
            / "pack"
            / "kubejs"
            / "startup_scripts"
            / "progression_items.js"
        ).read_text()
        self.assertNotIn(".color(0, '#FFCEAC')", startup_script)

        texture = (
            ROOT
            / "stacks"
            / "1.21.1"
            / "pack"
            / "kubejs"
            / "assets"
            / "kubejs"
            / "textures"
            / "item"
            / "ingot_fire_clay_mold.png"
        )
        facts = visual_asset_tool.png_facts(str(texture))
        self.assertEqual((facts["width"], facts["height"]), (16, 16))
        self.assertEqual(facts["transparentPixels"], 96)
        self.assertEqual(facts["opaquePixels"], 160)
        self.assertEqual(
            facts["alphaMaskSha256"],
            "20f5fd7814e1228864a9c3f11f1b4cfa29d660021cd9f1d0651d2212c241cb58",
        )
        self.assertGreater(facts["visibleLumaAverage"], 100)


if __name__ == "__main__":
    unittest.main()
