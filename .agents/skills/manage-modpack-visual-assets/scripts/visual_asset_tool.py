#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image


MODEL_FIELDS = {
    "ambientocclusion",
    "display",
    "elements",
    "gui_light",
    "loader",
    "neoforge_data",
    "overrides",
    "parent",
    "render_type",
    "textures",
    "transform",
}


class AssetError(ValueError):
    pass


def read_source(source: str) -> bytes:
    if "!" not in source:
        path = Path(source)
        if not path.is_file():
            raise AssetError(f"source does not exist: {source}")
        return path.read_bytes()

    archive_name, member = source.split("!", 1)
    archive = Path(archive_name)
    member = member.lstrip("/")
    if not archive.is_file():
        raise AssetError(f"archive does not exist: {archive}")
    if not member:
        raise AssetError("archive source requires a member after '!'")
    try:
        with zipfile.ZipFile(archive) as jar:
            return jar.read(member)
    except KeyError as error:
        raise AssetError(f"archive member does not exist: {member}") from error
    except zipfile.BadZipFile as error:
        raise AssetError(f"invalid ZIP/JAR archive: {archive}") from error


def load_png(source: str) -> Image.Image:
    try:
        image = Image.open(io.BytesIO(read_source(source)))
        image.load()
    except (OSError, ValueError) as error:
        raise AssetError(f"invalid PNG source: {source}: {error}") from error
    if image.format != "PNG":
        raise AssetError(f"source is not PNG: {source}")
    return image.convert("RGBA")


def alpha_bytes(image: Image.Image) -> bytes:
    return image.getchannel("A").tobytes()


def png_facts(source: str) -> dict[str, Any]:
    image = load_png(source)
    alpha = image.getchannel("A")
    values = list(alpha.tobytes())
    pixels = list(image.get_flattened_data())
    width, height = image.size
    bounds = alpha.getbbox()
    corners = {
        "topLeft": alpha.getpixel((0, 0)),
        "topRight": alpha.getpixel((width - 1, 0)),
        "bottomLeft": alpha.getpixel((0, height - 1)),
        "bottomRight": alpha.getpixel((width - 1, height - 1)),
    }
    return {
        "source": source,
        "width": width,
        "height": height,
        "mode": "RGBA",
        "alphaBounds": list(bounds) if bounds is not None else None,
        "alphaMaskSha256": hashlib.sha256(bytes(values)).hexdigest(),
        "transparentPixels": sum(value == 0 for value in values),
        "partialPixels": sum(0 < value < 255 for value in values),
        "opaquePixels": sum(value == 255 for value in values),
        "visibleRgbAverage": visible_rgb_average(pixels),
        "visibleLumaAverage": visible_luma_average(pixels),
        "corners": corners,
    }


def visible_rgb_average(
    pixels: list[tuple[int, int, int, int]],
) -> list[float] | None:
    alpha_total = sum(alpha for _, _, _, alpha in pixels)
    if alpha_total == 0:
        return None
    return [
        round(sum(pixel[channel] * pixel[3] for pixel in pixels) / alpha_total, 3)
        for channel in range(3)
    ]


def visible_luma_average(
    pixels: list[tuple[int, int, int, int]],
) -> float | None:
    rgb = visible_rgb_average(pixels)
    if rgb is None:
        return None
    return round(0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2], 3)


def load_model(source: str) -> dict[str, Any]:
    try:
        model = json.loads(read_source(source))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AssetError(f"invalid model JSON: {source}: {error}") from error
    if not isinstance(model, dict):
        raise AssetError(f"model root must be an object: {source}")
    return model


def model_facts(source: str) -> dict[str, Any]:
    model = load_model(source)
    elements = model.get("elements")
    return {
        "source": source,
        "sha256": hashlib.sha256(read_source(source)).hexdigest(),
        "parent": model.get("parent"),
        "textures": model.get("textures", {}),
        "elementCount": len(elements) if isinstance(elements, list) else 0,
        "hasDisplay": "display" in model,
        "display": model.get("display"),
        "guiLight": model.get("gui_light"),
        "loader": model.get("loader"),
        "ambientOcclusion": model.get("ambientocclusion"),
        "hasOverrides": "overrides" in model,
        "renderType": model.get("render_type"),
        "transform": model.get("transform"),
    }


def print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def command_png_inspect(arguments: argparse.Namespace) -> int:
    print_json(png_facts(arguments.source))
    return 0


def command_png_compare_mask(arguments: argparse.Namespace) -> int:
    reference = load_png(arguments.reference)
    candidate = load_png(arguments.candidate)
    same_dimensions = reference.size == candidate.size
    same_alpha = same_dimensions and alpha_bytes(reference) == alpha_bytes(candidate)
    result = {
        "reference": png_facts(arguments.reference),
        "candidate": png_facts(arguments.candidate),
        "sameDimensions": same_dimensions,
        "sameAlphaMask": same_alpha,
        "valid": same_dimensions and same_alpha,
    }
    print_json(result)
    return 0 if result["valid"] else 1


def command_png_compose_mask(arguments: argparse.Namespace) -> int:
    material = load_png(arguments.material)
    mask = load_png(arguments.mask)
    if material.size != mask.size:
        raise AssetError(
            f"material and mask dimensions differ: {material.size} != {mask.size}"
        )
    output = Path(arguments.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    result = material.copy()
    result.putalpha(mask.getchannel("A"))
    with tempfile.NamedTemporaryFile(
        prefix=f".{output.name}.", suffix=".tmp", dir=output.parent, delete=False
    ) as temporary:
        temporary_path = Path(temporary.name)
    try:
        result.save(temporary_path, format="PNG", optimize=False)
        temporary_path.chmod(0o644)
        os.replace(temporary_path, output)
    finally:
        temporary_path.unlink(missing_ok=True)
    print_json(png_facts(str(output)))
    return 0


def command_model_inspect(arguments: argparse.Namespace) -> int:
    print_json(model_facts(arguments.source))
    return 0


def command_model_compare(arguments: argparse.Namespace) -> int:
    fields = arguments.field or ["parent", "elements", "display"]
    unknown = sorted(set(fields) - MODEL_FIELDS)
    if unknown:
        raise AssetError(f"unsupported model field(s): {', '.join(unknown)}")
    reference = load_model(arguments.reference)
    candidate = load_model(arguments.candidate)
    comparisons = {
        field: {
            "same": reference.get(field) == candidate.get(field),
            "reference": reference.get(field),
            "candidate": candidate.get(field),
        }
        for field in fields
    }
    valid = all(comparison["same"] for comparison in comparisons.values())
    print_json(
        {
            "reference": arguments.reference,
            "candidate": arguments.candidate,
            "comparisons": comparisons,
            "valid": valid,
        }
    )
    return 0 if valid else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect and compare reference-derived Minecraft visual assets."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    png_inspect = commands.add_parser("png-inspect", help="Inspect PNG alpha geometry.")
    png_inspect.add_argument("source")
    png_inspect.set_defaults(handler=command_png_inspect)

    png_compare = commands.add_parser(
        "png-compare-mask", help="Require equal dimensions and alpha channels."
    )
    png_compare.add_argument("reference")
    png_compare.add_argument("candidate")
    png_compare.set_defaults(handler=command_png_compare_mask)

    png_compose = commands.add_parser(
        "png-compose-mask", help="Apply one PNG's alpha channel to another PNG's RGB."
    )
    png_compose.add_argument("material")
    png_compose.add_argument("mask")
    png_compose.add_argument("output")
    png_compose.set_defaults(handler=command_png_compose_mask)

    model_inspect = commands.add_parser("model-inspect", help="Inspect raw model fields.")
    model_inspect.add_argument("source")
    model_inspect.set_defaults(handler=command_model_inspect)

    model_compare = commands.add_parser(
        "model-compare", help="Require selected raw model fields to remain equal."
    )
    model_compare.add_argument("reference")
    model_compare.add_argument("candidate")
    model_compare.add_argument(
        "--field", action="append", choices=sorted(MODEL_FIELDS), help="Field to preserve."
    )
    model_compare.set_defaults(handler=command_model_compare)
    return parser


def main(arguments: list[str] | None = None) -> int:
    parser = build_parser()
    parsed = parser.parse_args(arguments)
    try:
        return parsed.handler(parsed)
    except AssetError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
