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
    Variant("jipe_curto", 2.28, 1.95, 0.96, "capota"),
    Variant("pickup", 2.95, 2.63, 0.42, "cacamba"),
    Variant("oficina_movel", 2.95, 2.63, 1.36, "oficina"),
)
WHEEL_RADIUS = 0.40
TRACK_WIDTH = 1.50
CAB_REAR = 0.25
ROW_SPACING = 4.0
FRONT_END = 2.025
PAINT_COLORS = {
    "jipe_curto": (0.28, 0.30, 0.25),
    "pickup": (0.055, 0.19, 0.36),
    "oficina_movel": (0.16, 0.22, 0.12),
}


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


def wheel_mesh(bpy, materials):
    """Build one wheel geometry shared by the twelve wheel objects."""
    vertices, faces, slots = [], [], []
    segments = 32
    # Profiles go around the tire and rim section, in (axial depth, radius).
    profiles = (
        (0, [(-0.107, 0.218), (-0.124, 0.336), (-0.110, 0.379), (-0.082, WHEEL_RADIUS),
             (0.082, WHEEL_RADIUS), (0.110, 0.379), (0.124, 0.336), (0.107, 0.218)]),
        (1, [(-0.109, 0.205), (-0.103, 0.221), (0.103, 0.221), (0.109, 0.205),
             (0.092, 0.184), (-0.092, 0.184)]),
        (2, [(-0.101, 0.058), (-0.101, 0.108), (-0.079, 0.126), (-0.073, 0.187),
             (0.073, 0.187), (0.079, 0.126), (0.101, 0.108), (0.101, 0.058)]),
    )
    for slot, profile in profiles:
        start = len(vertices)
        for x, radius in profile:
            for segment in range(segments):
                angle = math.tau * segment / segments
                vertices.append((x, radius * math.cos(angle), radius * math.sin(angle)))
        for ring in range(len(profile)):
            current = start + ring * segments
            following = start + ((ring + 1) % len(profile)) * segments
            for segment in range(segments):
                next_segment = (segment + 1) % segments
                faces.append((current + segment, current + next_segment,
                              following + next_segment, following + segment))
                slots.append(slot)
    mesh = bpy.data.meshes.new("Roda Bandeirante")
    mesh.from_pydata(vertices, [], faces)
    for material in materials:
        mesh.materials.append(material)
    for face, slot in zip(mesh.polygons, slots):
        face.material_index = slot
        face.use_smooth = slot == 0
    mesh.update()
    return mesh


def build_scene(bpy):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"

    def material(name, color):
        result = bpy.data.materials.new(name)
        result.diffuse_color = (*color, 1)
        return result

    dark = material("Pneus e chassi", (0.08, 0.08, 0.08))
    glass = material("Vidros", (0.16, 0.28, 0.36))

    steel = material("Metal", (0.40, 0.42, 0.42))
    lamp = material("Faróis", (0.77, 0.78, 0.67))
    amber = material("Luzes âmbar", (0.65, 0.27, 0.055))
    roof = material("Acabamento claro", (0.58, 0.58, 0.47))
    rubber = material("Borracha", (0.045, 0.046, 0.047))
    wheels = wheel_mesh(bpy, (rubber, steel, dark))

    for row, variant in enumerate(VARIANTS):
        paint = material(f"Carroceria_{variant.name}", PAINT_COLORS[variant.name])
        collection = bpy.data.collections.new(variant.name)
        scene.collection.children.link(collection)
        offset = row * ROW_SPACING
        rear_end = CAB_REAR - variant.rear_length
        front_axle = 1.25
        rear_axle = front_axle - variant.wheelbase

        def place(name, surface):
            part = bpy.context.object
            part.name = f"{variant.name}_{name}"
            part.data.materials.append(surface)
            collection.objects.link(part)
            for other_collection in tuple(part.users_collection):
                if other_collection != collection:
                    other_collection.objects.unlink(part)

        def box(name, location, dimensions, surface, bevel=0.0):
            x, y, z = location
            bpy.ops.mesh.primitive_cube_add(size=1, location=(offset + x, y, z))
            part = bpy.context.object
            part.scale = dimensions
            if bevel:
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
                modifier = part.modifiers.new("Cantos arredondados", "BEVEL")
                modifier.width = bevel
                modifier.segments = 2
                bpy.ops.object.modifier_apply(modifier=modifier.name)
            place(name, surface)

        def side_panel(name, limits, profile):
            """Extrude the side profile in X, including the cutout around each tire."""
            count = len(profile)
            vertices = [(offset + x, y, z) for x in limits for y, z in profile]
            faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
            for i in range(count):
                j = (i + 1) % count
                faces.append((i, j, j + count, i + count))
            mesh = bpy.data.meshes.new(f"{variant.name}_{name}")
            mesh.from_pydata(vertices, [], faces)
            mesh.update()
            part = bpy.data.objects.new(mesh.name, mesh)
            part.data.materials.append(paint)
            collection.objects.link(part)

        def panel_with_arch(name, back, front, axle, bottom, top, limits):
            radius = 0.46
            arch = [
                (axle + radius * math.cos(math.pi * segment / 8),
                 WHEEL_RADIUS + radius * math.sin(math.pi * segment / 8))
                for segment in range(9)
            ]
            profile = [(back, bottom), (axle - radius, bottom), *reversed(arch),
                       (axle + radius, bottom), (front, bottom), (front, top), (back, top)]
            side_panel(name, limits, profile)

        frame_center = (rear_end + FRONT_END) / 2
        frame_length = FRONT_END - rear_end
        box("chassi", (0, frame_center, 0.56), (0.74, frame_length, 0.16), dark)
        for side, sign in (("esq", -1), ("dir", 1)):
            box(f"longarina_{side}", (sign * 0.43, frame_center, 0.54),
                (0.12, frame_length, 0.16), dark)
        box("assoalho", (0, frame_center, 0.76), (1.20, frame_length, 0.15), paint)
        box("capo", (0, 1.20, 1.17), (1.21, 1.16, 0.21), paint, 0.055)
        box("ressalto_capo", (0, 1.18, 1.265), (0.84, 0.97, 0.065), paint, 0.025)
        box("painel_dianteiro", (0, 1.76, 1.015), (1.61, 0.13, 0.30), paint, 0.034)
        box("moldura_grade", (0, 1.835, 1.035), (1.07, 0.055, 0.247), steel, 0.03)
        box("grade", (0, 1.868, 1.035), (0.56, 0.035, 0.199), dark, 0.015)
        for bar in range(-3, 4):
            box(f"barra_grade_{bar + 4}", (bar * 0.071, 1.888, 1.035),
                (0.018, 0.018, 0.158), steel)
        box("para_choque_dianteiro", (0, 1.94, 0.635), (1.72, 0.17, 0.15), dark, 0.028)
        box("painel_traseiro", (0, rear_end, 0.68), (1.62, 0.11, 0.15), dark, 0.018)

        box("travessa_para_brisa", (0, 0.63, 1.27), (1.51, 0.10, 0.14), paint, 0.02)
        box("para_brisa", (0, 0.565, 1.53), (1.37, 0.035, 0.43), glass, 0.017)
        box("teto_cabine", (0, 0.15, 1.78), (1.55, 0.98, 0.10), roof, 0.036)
        box("painel", (0, 0.43, 1.28), (1.35, 0.22, 0.11), dark, 0.015)
        for side, sign in (("esq", -1), ("dir", 1)):
            outside = tuple(sorted((sign * 0.61, sign * 0.85)))
            panel_with_arch(f"paralama_dianteiro_{side}", 0.71, 1.77, front_axle,
                            0.65, 1.085, outside)
            box(f"moldura_farol_{side}", (sign * 0.413, 1.869, 1.035),
                (0.235, 0.04, 0.187), dark, 0.018)
            box(f"farol_{side}", (sign * 0.413, 1.893, 1.039),
                (0.183, 0.025, 0.132), lamp, 0.014)
            box(f"seta_{side}", (sign * 0.683, 1.84, 1.04),
                (0.15, 0.05, 0.12), amber, 0.012)

            box(f"porta_{side}", (sign * 0.722, 0.16, 1.04),
                (0.12, 0.86, 0.44), paint, 0.035)
            box(f"vidro_porta_{side}", (sign * 0.714, 0.14, 1.50),
                (0.036, 0.77, 0.44), glass, 0.016)
            for pillar, y in (("a", 0.56), ("b", -0.253)):
                box(f"coluna_{pillar}_{side}", (sign * 0.727, y, 1.49),
                    (0.10, 0.08, 0.47), paint, 0.015)
            box(f"macaneta_{side}", (sign * 0.794, -0.10, 1.206),
                (0.027, 0.13, 0.033), dark, 0.006)
            box(f"braco_retrovisor_{side}", (sign * 0.827, 0.52, 1.45),
                (0.20, 0.028, 0.028), steel)
            box(f"retrovisor_{side}", (sign * 0.924, 0.52, 1.45),
                (0.087, 0.08, 0.13), dark, 0.014)
            box(f"lanterna_traseira_{side}", (sign * 0.671, rear_end - 0.072, 0.70),
                (0.14, 0.038, 0.08), amber, 0.008)

        rear_center = (rear_end + CAB_REAR) / 2
        if variant.rear_style == "cacamba":
            top = 0.81 + variant.rear_height
            for side, sign in (("esq", -1), ("dir", 1)):
                limits = tuple(sorted((sign * 0.72, sign * 0.82)))
                panel_with_arch(f"lateral_cacamba_{side}", rear_end, CAB_REAR, rear_axle,
                                0.67, top, limits)
                box(f"borda_cacamba_{side}", (sign * 0.768, rear_center, top),
                    (0.10, variant.rear_length, 0.07), paint, 0.016)
                box(f"caixa_roda_{side}", (sign * 0.62, rear_axle, 0.855),
                    (0.20, 0.85, 0.24), paint, 0.045)
            box("tampa_traseira", (0, rear_end + 0.042, 0.99),
                (1.44, 0.087, 0.47), paint, 0.024)
            box("painel_tampa", (0, rear_end - 0.01, 1.03), (0.87, 0.025, 0.19), roof, 0.02)
        elif variant.rear_style == "capota":
            top = 1.24
            canopy_front = -0.265
            canopy_center = (canopy_front + rear_end) / 2
            canopy_length = canopy_front - rear_end
            for side, sign in (("esq", -1), ("dir", 1)):
                limits = tuple(sorted((sign * 0.66, sign * 0.82)))
                panel_with_arch(f"lateral_capota_{side}", rear_end, -0.28, rear_axle,
                                0.66, top, limits)
                box(f"vidro_capota_{side}", (sign * 0.746, canopy_center, 1.51),
                    (0.051, canopy_length - 0.20, 0.41), glass, 0.025)
                box(f"coluna_c_{side}", (sign * 0.736, rear_end + 0.07, 1.50),
                    (0.13, 0.14, 0.50), paint, 0.025)
            box("teto_capota", (0, canopy_center, 0.825 + variant.rear_height),
                (1.57, canopy_length, 0.12), roof, 0.038)
            box("porta_traseira", (0, rear_end, 1.08), (1.48, 0.11, 0.32), paint, 0.025)
            box("vidro_traseiro_capota", (0, rear_end - 0.055, 1.47),
                (1.31, 0.045, 0.42), glass, 0.022)
        else:
            box_back = rear_end + 0.045
            box_front = -0.36
            box_center = (box_front + box_back) / 2
            box_length = box_front - box_back
            box("bau_oficina", (0, box_center, 0.88 + variant.rear_height / 2),
                (1.76, box_length, variant.rear_height), paint, 0.035)
            box("teto_bau", (0, box_center, 0.88 + variant.rear_height),
                (1.82, box_length + 0.06, 0.098), paint, 0.021)
            box("degrau_oficina", (0, rear_end - 0.16, 0.63),
                (1.52, 0.26, 0.095), dark, 0.021)
            for side, sign in (("esq", -1), ("dir", 1)):
                box(f"porta_bau_{side}", (sign * 0.408, box_back - 0.026, 1.47),
                    (0.79, 0.07, 1.12), paint, 0.023)
                box(f"janela_porta_bau_{side}", (sign * 0.417, box_back - 0.067, 1.69),
                    (0.38, 0.036, 0.40), glass, 0.037)
                box(f"dobradica_bau_{side}", (sign * 0.756, box_back - 0.072, 1.36),
                    (0.066, 0.027, 0.22), steel, 0.008)
            box("janela_lateral_bau", (-0.895, box_center - 0.18, 1.72),
                (0.037, 0.60, 0.39), glass, 0.028)

        for axle, y in (("dianteiro", front_axle), ("traseiro", rear_axle)):
            for side, sign in (("esq", -1), ("dir", 1)):
                wheel = bpy.data.objects.new(f"{variant.name}_roda_{axle}_{side}", wheels)
                wheel.location = (offset + sign * TRACK_WIDTH / 2, y, WHEEL_RADIUS)
                collection.objects.link(wheel)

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
