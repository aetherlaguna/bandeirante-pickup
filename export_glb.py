"""Export the generated Bandeirante collections as Dirt Town-oriented GLBs."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix

# Blender does not add the directory of --python scripts to sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from blockout import VARIANTS, build_scene, validate_variants


def make_export_parts(collection):
    prefix = collection.name + "_"
    shell = collection.objects[prefix + "chassi"]
    wheel = collection.objects[prefix + "roda_dianteiro_esq"]
    rear_wheel = collection.objects[prefix + "roda_traseiro_esq"]
    shell_parts = [
        obj for obj in collection.objects
        if obj.type == "MESH" and not obj.name.startswith(prefix + "roda_")
    ]

    bpy.ops.object.select_all(action="DESELECT")
    for obj in shell_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = shell
    if bpy.ops.object.join() != {"FINISHED"}:
        raise RuntimeError(f"Falha ao unir a carroceria de {collection.name}")

    axle_center = (wheel.location.y + rear_wheel.location.y) / 2
    # The GLB exporter adds Y-up conversion. Face -Y here so GLB forward is +Z.
    flip = Matrix.Diagonal((-1, -1, 1, 1))
    vehicle_space = flip @ Matrix.Translation((-shell.location.x, -axle_center, 0))
    shell.data.transform(vehicle_space @ shell.matrix_world)
    shell.matrix_world = Matrix.Identity(4)
    shell.name = "shell"

    # Dirt Town reuses one left wheel from its own origin at every axle position.
    wheel_basis = wheel.matrix_world.to_3x3().to_4x4()
    wheel.data = wheel.data.copy()
    wheel.data.transform(flip @ wheel_basis)
    wheel.matrix_world = Matrix.Identity(4)
    wheel.name = "wheel"

    export_parts = [shell, wheel]
    marker = collection.objects.get(prefix + "spawn_point")
    if marker is not None:
        marker.matrix_world = vehicle_space @ marker.matrix_world
        marker.name = "spawn_point"
        export_parts.append(marker)
    return export_parts


def export_variants(output):
    validate_variants()
    build_scene(bpy)
    bpy.context.view_layer.update()
    for original, slot in (
        ("Pneus e chassi", "dark"),
        ("Vidros", "glass"),
        ("Metal", "steel"),
        ("Faróis", "lamp"),
        ("Luzes âmbar", "baked"),
        ("Acabamento claro", "trim"),
        ("Borracha", "rubber"),
    ):
        bpy.data.materials[original].name = slot

    with TemporaryDirectory(prefix=".bandeirante-", dir=output.parent) as workspace:
        staging = Path(workspace) / "glb"
        staging.mkdir()
        for variant in VARIANTS:
            collection = bpy.data.collections[variant.name]
            paint = bpy.data.materials[f"Carroceria_{variant.name}"]
            original_paint_name = paint.name
            paint.name = "paint"
            parts = make_export_parts(collection)
            bpy.ops.object.select_all(action="DESELECT")
            for obj in parts:
                obj.select_set(True)
            path = staging / f"{variant.name}.glb"
            result = bpy.ops.export_scene.gltf(
                filepath=str(path), export_format="GLB", use_selection=True
            )
            if result != {"FINISHED"} or not path.is_file():
                raise RuntimeError(f"Falha ao exportar {variant.name}")
            paint.name = original_paint_name
            # Free the exported names for the next file.
            for obj in parts:
                bpy.data.objects.remove(obj, do_unlink=True)
        if output.exists():
            raise FileExistsError(output)
        staging.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Nova pasta para os três GLBs")
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    output = parser.parse_args(args).output.resolve()
    if not bpy.app.background or output.exists() or not output.parent.is_dir():
        parser.error("Use o Blender em modo background e indique uma nova pasta com pai existente.")
    export_variants(output)
    print(f"{len(VARIANTS)} variantes exportadas para {output}")


if __name__ == "__main__":
    main()
