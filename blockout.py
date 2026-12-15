"""Generate original Bandeirante blockouts in a single Blender scene.

Validate the variant data with: python blockout.py --check
Build with: blender -b --factory-startup --python-exit-code 1 --python blockout.py -- bandeirante-blockout.blend

Dimensions are approximate meters for visual development. The mobile workshop
contains a spawn marker for future integration. The scene is not a game export.
"""

import argparse
import math
from dataclasses import dataclass
from pathlib import Path
import sys


@dataclass(frozen=True)
class Variant:
    name: str
    wheelbase: float
    rear_length: float
    rear_height: float
    rear_style: str


VARIANTS = (
    Variant("jipe_curto", 2.28, 1.55, 0.96, "capota"),
    Variant("pickup", 2.95, 2.07, 0.42, "cacamba"),
    Variant("oficina_movel", 2.95, 2.07, 1.30, "oficina"),
)
WHEEL_RADIUS = 0.40
TRACK_WIDTH = 1.50
BODY_WIDTH = 1.62
CAB_REAR = 0.25
ROW_SPACING = 4.0


def validate_variants():
    if len({variant.name for variant in VARIANTS}) != len(VARIANTS):
        raise ValueError("Variant names must be unique.")
    for variant in VARIANTS:
        if variant.rear_style not in {"capota", "cacamba", "oficina"}:
            raise ValueError(f"Unknown rear style for {variant.name}")
        rear_axle = 1.25 - variant.wheelbase
        if not 0 < variant.rear_height or not (
            CAB_REAR - variant.rear_length < rear_axle < CAB_REAR
        ):
            raise ValueError(f"Invalid rear body dimensions for {variant.name}")


def build_scene(bpy):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"

    def material(name, color):
        result = bpy.data.materials.new(name)
        result.diffuse_color = (*color, 1)
        return result

    paint = material("Carroceria", (0.22, 0.32, 0.16))
    dark = material("Pneus e chassi", (0.08, 0.08, 0.08))
    glass = material("Vidros", (0.16, 0.28, 0.36))

    for row, variant in enumerate(VARIANTS):
        collection = bpy.data.collections.new(variant.name)
        scene.collection.children.link(collection)
        offset = row * ROW_SPACING
        rear_end = CAB_REAR - variant.rear_length
        front_end = 1.86

        def place(name, surface):
            part = bpy.context.object
            part.name = f"{variant.name}_{name}"
            part.data.materials.append(surface)
            collection.objects.link(part)
            for other_collection in tuple(part.users_collection):
                if other_collection != collection:
                    other_collection.objects.unlink(part)

        def box(name, location, dimensions, surface):
            x, y, z = location
            bpy.ops.mesh.primitive_cube_add(size=1, location=(offset + x, y, z))
            bpy.context.object.scale = dimensions
            place(name, surface)

        center = (front_end + rear_end) / 2
        length = front_end - rear_end
        box("chassi", (0, center, 0.60), (1.16, length, 0.22), dark)
        box("assoalho", (0, center, 0.79), (BODY_WIDTH, length, 0.22), paint)
        box("capo", (0, 1.21, 1.10), (BODY_WIDTH, 1.25, 0.40), paint)
        box("cabine", (0, 0.43, 1.29), (BODY_WIDTH, 0.88, 0.78), paint)
        box("para_brisa", (0, 0.88, 1.47), (1.37, 0.03, 0.36), glass)
        if variant.rear_style == "cacamba":
            wall_z = 0.90 + variant.rear_height / 2
            for side, sign in (("esq", -1), ("dir", 1)):
                box(f"lateral_{side}", (sign * 0.76, (CAB_REAR + rear_end) / 2, wall_z),
                    (0.10, variant.rear_length, variant.rear_height), paint)
            box("tampa_traseira", (0, rear_end + 0.05, wall_z),
                (1.42, 0.10, variant.rear_height), paint)
        else:
            box(variant.rear_style, (0, (CAB_REAR + rear_end) / 2, 0.90 + variant.rear_height / 2),
                (BODY_WIDTH, variant.rear_length, variant.rear_height), paint)

        for axle, y in (("dianteiro", 1.25), ("traseiro", 1.25 - variant.wheelbase)):
            for side, sign in (("esq", -1), ("dir", 1)):
                bpy.ops.mesh.primitive_cylinder_add(
                    vertices=24, radius=WHEEL_RADIUS, depth=0.23,
                    location=(offset + sign * TRACK_WIDTH / 2, y, WHEEL_RADIUS),
                    rotation=(0, math.pi / 2, 0),
                )
                place(f"roda_{axle}_{side}", dark)

        if variant.rear_style == "oficina":
            marker = bpy.data.objects.new("oficina_movel_spawn_point", None)
            marker.empty_display_type = "ARROWS"
            marker.location = (offset, rear_end - 3.5, 0)
            marker.rotation_euler.z = math.pi
            collection.objects.link(marker)


def main():
    in_blender_cli = "--" in sys.argv
    args = sys.argv[sys.argv.index("--") + 1:] if in_blender_cli else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("output", nargs="?", type=Path)
    options = parser.parse_args(args)
    validate_variants()
    if options.check:
        print(f"{len(VARIANTS)} variantes validadas.")
        return
    if not in_blender_cli:
        parser.error("Gere o arquivo .blend pelo Blender em modo background.")
    import bpy

    output = options.output.resolve()
    if not bpy.app.background or output.suffix.lower() != ".blend":
        parser.error("Use o Blender em modo background e indique um arquivo .blend.")
    if output.exists() or not output.parent.is_dir():
        parser.error("Indique um novo arquivo em uma pasta existente.")
    build_scene(bpy)
    if bpy.ops.wm.save_as_mainfile(filepath=str(output)) != {"FINISHED"}:
        raise RuntimeError(f"Falha ao salvar {output}")


if __name__ == "__main__":
    main()
