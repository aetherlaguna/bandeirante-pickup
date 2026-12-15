"""Apply the local v3 revision to an existing v2 Bandeirante 1962 FS25 pack."""

import argparse
import math
import re
import shutil
import struct
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory


PACK_ID = "bandeirante_1962_fs25_local"
ITEM_ID = "bandeirante1962_fs25"
HEADER = struct.Struct("<4s5I")
PART = struct.Struct("<32si7f")
RANGE = struct.Struct("<5I")
VERTEX = struct.Struct("<6f4B")

PHYSICS = {
    "center_of_mass": "[0.0, -0.36, -0.350]",
    "inertia_box": "[{ box = [0.86, 0.49, 2.72], at = [0.0, 0.11, -0.35] }]",
    "shape": (
        "[{ box = [0.66, 0.15, 2.10], at = [0.0, -0.05, -0.39] }, "
        "{ box = [0.79, 0.11, 0.40], at = [0.0, -0.01, 2.08] }, "
        "{ box = [0.80, 0.44, 0.63], at = [0.0, 0.79, 0.20] }, "
        "{ box = [0.85, 0.09, 1.33], at = [0.0, 0.13, -2.11] }]"
    ),
    "suspension_freq": "1.75",
    "suspension_damping": "0.95",
    "lateral_friction": "1.10",
    "steer_max_deg": "27",
    "steer_rate": "1.5",
    "max_speed": "22.0",
    "eye": "[0.395, 0.83, 0.260]",
}


def mirror_layer(data, vertex_start, vertex_base, face):
    corners = [VERTEX.unpack_from(data, vertex_start + (vertex_base + i) * VERTEX.size) for i in face]
    color = corners[0][6:]
    if color not in {(126, 126, 126, 255), (255, 255, 255, 255)}:
        return None
    if not all(
        0.855 <= abs(x) <= 1.001 and 0.585 <= y <= 0.804 and 0.550 <= z <= 0.630
        and nz < -0.70 and (r, g, b, a) == color
        for x, y, z, _, _, nz, r, g, b, a in corners
    ):
        return None
    # The gray layer is closest to the cab. Remove the duplicate pale backing.
    return "glass" if color[0] == 126 else "backing"


def door_seals():
    """Model the two inner seals along the rear edge of the front doors."""
    vertices = bytearray()
    indices = []
    sections = (
        (-0.11, 0.736, -0.330, 0.033),
        (0.12, 0.733, -0.330, 0.026),
        (0.35, 0.743, -0.321, 0.034),
        (0.62, 0.750, -0.300, 0.038),
        (0.88, 0.752, -0.297, 0.036),
        (1.07, 0.744, -0.293, 0.027),
        (1.13, 0.738, -0.288, 0.025),
    )
    for side in (-1, 1):
        points = []
        for y, width, z, depth in sections:
            x = side * width
            points.extend((
                (x - 0.011, y, z - depth), (x + 0.011, y, z - depth),
                (x + 0.011, y, z + depth), (x - 0.011, y, z + depth),
            ))
        faces = [(0, 1, 2, 3), (19, 18, 17, 16)]
        for start in range(0, 16, 4):
            for i in range(4):
                j = (i + 1) % 4
                faces.append((start + i, start + i + 4, start + j + 4, start + j))
        for face in faces:
            a, b, c, d = [points[i] for i in face]
            u = tuple(b[i] - a[i] for i in range(3))
            v = tuple(c[i] - a[i] for i in range(3))
            cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
                     u[0] * v[1] - u[1] * v[0])
            length = math.sqrt(sum(n * n for n in cross))
            normal = tuple(n / length for n in cross)
            first = len(vertices) // VERTEX.size
            for point in (a, b, c, d):
                vertices += VERTEX.pack(*point, *normal, 24, 23, 21, 255)
            indices.extend(first + index for index in (0, 1, 2, 0, 2, 3))
    return vertices, indices


def revise_mesh(source, output):
    data = source.read_bytes()
    magic, version, part_count, range_count, vertex_count, index_count = HEADER.unpack_from(data)
    if (magic, version) != (b"DIGM", 4):
        raise ValueError("A revisão espera uma malha DIGM versão 4.")
    part_end = HEADER.size + PART.size * part_count
    vertex_start = part_end + RANGE.size * range_count
    index_start = vertex_start + VERTEX.size * vertex_count
    tail_start = index_start + 4 * index_count
    if data[HEADER.size:HEADER.size + 6] != b"shell\0":
        raise ValueError("A primeira peça precisa ser a carroceria shell do Bandeirante.")

    group_count = struct.unpack_from("<I", data, tail_start)[0]
    group_end = tail_start + 4 + group_count * 32
    if len(data) != group_end + 4 * range_count:
        raise ValueError("Tabela de pintura DIGM incompatível.")
    original_groups = struct.unpack_from(f"<{range_count}i", data, group_end)

    new_ranges, new_groups = [], []
    new_indices = bytearray()
    reflective = removed = 0

    def append_range(part, slot, base, group, indices):
        if indices:
            new_ranges.append((part, slot, len(new_indices) // 4, len(indices), base))
            new_groups.append(group)
            new_indices.extend(struct.pack(f"<{len(indices)}I", *indices))

    for i in range(range_count):
        part, slot, first, count, base = RANGE.unpack_from(data, part_end + i * RANGE.size)
        indices = struct.unpack_from(f"<{count}I", data, index_start + 4 * first)
        group = original_groups[i]
        if (part, slot) != (0, 10):
            append_range(part, slot, base, group, indices)
            continue

        kept, mirror = [], []
        for j in range(0, count, 3):
            face = indices[j:j + 3]
            layer = mirror_layer(data, vertex_start, base, face)
            if layer == "glass":
                mirror.extend(face)
            elif layer == "backing":
                removed += 1
            else:
                kept.extend(face)
        reflective += len(mirror) // 3
        append_range(part, slot, base, group, kept)
        append_range(part, 11, base, -1, mirror)

    if reflective != 192 or removed != 192:
        raise ValueError(f"Retrovisores inesperados no pacote v2: {reflective} faces, {removed} duplicadas.")

    seal_vertices, seal_indices = door_seals()
    append_range(0, 10, vertex_count, -1, seal_indices)
    with output.open("wb") as target:
        target.write(HEADER.pack(
            magic, version, part_count, len(new_ranges),
            vertex_count + len(seal_vertices) // VERTEX.size, len(new_indices) // 4
        ))
        target.write(data[HEADER.size:part_end])
        for mesh_range in new_ranges:
            target.write(RANGE.pack(*mesh_range))
        target.write(data[vertex_start:index_start])
        target.write(seal_vertices)
        target.write(new_indices)
        target.write(data[tail_start:group_end])
        target.write(struct.pack(f"<{len(new_groups)}i", *new_groups))


def update_keys(content, values):
    for key, value in values.items():
        content, count = re.subn(rf"(?m)^{re.escape(key)}\s*=.*$", f"{key} = {value}", content)
        if count != 1:
            raise ValueError(f"Esperava uma ocorrência de {key} no arquivo de configuração.")
    return content


def revise_pack(source, output):
    manifest = (source / "mod.toml").read_text(encoding="utf-8")
    metadata = tomllib.loads(manifest)
    if metadata.get("id") != PACK_ID or metadata.get("version") != 2:
        raise ValueError("Use o pacote local bandeirante_1962_fs25_local na versão 2.")
    [item] = metadata["item"]
    if item["id"] != ITEM_ID:
        raise ValueError("O identificador do veículo não corresponde ao pacote esperado.")
    config = (source / item["file"]).read_text(encoding="utf-8")
    model = tomllib.loads(config)["model"]
    thumbnail = f"{ITEM_ID}.jpg"

    with TemporaryDirectory(prefix=".bandeirante-v3-", dir=output.parent) as workspace:
        staging = Path(workspace) / PACK_ID
        staging.mkdir()
        (staging / "mod.toml").write_text(update_keys(manifest, {"version": "3"}), encoding="utf-8")
        (staging / item["file"]).write_text(update_keys(config, PHYSICS), encoding="utf-8")
        revise_mesh(source / model["file"], staging / model["file"])
        shutil.copyfile(source / model["rig"], staging / model["rig"])
        if (source / thumbnail).is_file():
            shutil.copyfile(source / thumbnail, staging / thumbnail)
        if output.exists():
            raise FileExistsError(output)
        staging.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Pasta do pacote local v2")
    parser.add_argument("output", type=Path, help="Nova pasta para o pacote local v3")
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Indique um destino novo com pasta pai existente.")
    revise_pack(args.source, args.output)
    print(f"Revisão v3 gerada em {args.output}")


if __name__ == "__main__":
    main()
