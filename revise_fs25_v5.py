"""Build the v5 local Bandeirante pack from the previous native game package."""

import argparse
import math
import re
import shutil
import struct
import tomllib
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from revise_fs25_port import HEADER, ITEM_ID, PACK_ID, PART, RANGE, VERTEX, update_keys
from revise_fs25_v4 import SUPPORT_ID, add_item, box_geometry


OPEN_BED_ID = "bandeirante1962_cacamba"
PIN = (0.0, -0.365, -3.57)
BALL = ((-0.076, 0.206), (-0.499, -0.253), (-3.334, -3.063))
MIRROR_BODY = ((0.804, 1.001), (0.525, 0.806), (0.545, 0.675))
DOOR_DECALS = (
    ((0.78, 0.803), (-0.084, 0.026), (0.102, 0.401)),
    ((-0.812, -0.789), (-0.084, 0.027), (-0.221, 0.064)),
)
HITCH_BOXES = [
    ((0.0, -0.365, -3.365), (0.245, 0.195, 0.074), 10, -1, (46, 49, 52)),
    ((0.0, -0.365, -3.438), (0.125, 0.133, 0.115), 10, -1, (48, 51, 56)),
    ((0.0, -0.421, -3.547), (0.176, 0.039, 0.190), 10, -1, (49, 52, 57)),
    ((0.0, -0.309, -3.547), (0.176, 0.039, 0.190), 10, -1, (49, 52, 57)),
    ((0.047, -0.277, -3.568), (0.090, 0.018, 0.022), 10, -1, (107, 111, 114)),
]


def bounds_match(points, bounds):
    return all(all(lo <= coord <= hi for (lo, hi), coord in zip(bounds, point)) for point in points)


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def subtract(a, b):
    return tuple(x-y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def unit(vector):
    size = math.sqrt(dot(vector, vector))
    return tuple(value/size for value in vector)


def append_face(vertices, indices, points, color):
    normal = unit(cross(subtract(points[1], points[0]), subtract(points[2], points[0])))
    start = len(vertices)//VERTEX.size
    for point in points:
        vertices.extend(VERTEX.pack(*point, *normal, *color, 255))
    for i in range(1, len(points)-1):
        indices.extend((start, start+i, start+i+1))


def append_loft(vertices, indices, rings, color):
    """Join convex rings that face away from the first cap."""
    append_face(vertices, indices, list(reversed(rings[0])), color)
    append_face(vertices, indices, rings[-1], color)
    for first, second in zip(rings, rings[1:]):
        for i in range(len(first)):
            j = (i+1) % len(first)
            append_face(vertices, indices, [first[i], first[j], second[j], second[i]], color)


def cab_jambs(vertices, indices):
    # A shallow cover on the cabin side of the original curved door jamb.
    sections = (
        (-0.19, 0.712, -0.347, 0.055),
        (0.02, 0.714, -0.340, 0.063),
        (0.33, 0.725, -0.331, 0.062),
        (0.61, 0.728, -0.315, 0.067),
        (0.87, 0.726, -0.306, 0.066),
        (1.04, 0.718, -0.295, 0.065),
        (1.15, 0.706, -0.284, 0.050),
        (1.19, 0.690, -0.276, 0.037),
    )
    for sign in (-1, 1):
        rings = []
        for y, x, z, dz in sections:
            x *= sign
            rings.append([
                (x-0.017, y, z-dz), (x-0.017, y, z+dz),
                (x+0.017, y, z+dz), (x+0.017, y, z-dz),
            ])
        append_loft(vertices, indices, rings, (32, 26, 24))


def convex_hull(points):
    """Return the outer contour of an existing mirror in its local 2D plane."""
    points = sorted(set(points))

    def half(sequence):
        outline = []
        for p in sequence:
            while len(outline) >= 2:
                a, b = outline[-2:]
                if (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]) > 1e-8:
                    break
                outline.pop()
            outline.append(p)
        return outline

    return half(points)[:-1] + half(reversed(points))[:-1]


def mirror_case(vertices, indices, surface):
    center = tuple(sum(p[k] for p in surface)/len(surface) for k in range(3))
    normal = unit(tuple(sum(p[k] for p in surface) for k in range(3, 6)))
    horizontal = unit(cross((0, 1, 0), normal))
    vertical = cross(normal, horizontal)
    contour = convex_hull([(dot(subtract(p[:3], center), horizontal),
                            dot(subtract(p[:3], center), vertical)) for p in surface])
    if len(contour) < 5:
        raise ValueError("Contorno de retrovisor incompleto.")

    rings = []
    for distance, scale in ((0.026, 0.87), (0.001, 1.002)):
        rings.append([
            tuple(center[i] + scale*(u*horizontal[i]+v*vertical[i])-distance*normal[i]
                  for i in range(3)) for u, v in contour
        ])
    # Omit the face immediately behind the reflective pane so it cannot cover the glass.
    append_face(vertices, indices, list(reversed(rings[0])), (35, 37, 38))
    for i in range(len(contour)):
        j = (i+1) % len(contour)
        append_face(vertices, indices, [rings[0][i], rings[0][j], rings[1][j], rings[1][i]],
                    (35, 37, 38))


def tow_pin(vertices, indices):
    x, y, z = PIN
    for radius, bottom, top, color in (
        (0.022, y-0.088, y+0.092, (116, 120, 123)),
        (0.037, y+0.092, y+0.113, (107, 111, 114)),
    ):
        rings = [
            [(x+radius*math.cos(a*math.tau/16), h, z-radius*math.sin(a*math.tau/16))
             for a in range(16)]
            for h in (bottom, top)
        ]
        append_loft(vertices, indices, rings, color)


def revise_mesh(source, output):
    data = source.read_bytes()
    magic, version, part_count, range_count, vert_count, index_count = HEADER.unpack_from(data)
    if (magic, version) != (b"DIGM", 4) or data[HEADER.size:HEADER.size+6] != b"shell\0":
        raise ValueError("A revisão espera a malha DIGM v4 do Bandeirante local.")
    part_end = HEADER.size + PART.size * part_count
    vert_start = part_end + RANGE.size * range_count
    idx_start = vert_start + VERTEX.size * vert_count
    tail = idx_start + 4 * index_count
    group_count = struct.unpack_from("<I", data, tail)[0]
    group_end = tail+4+32*group_count
    if len(data) != group_end+4*range_count:
        raise ValueError("Tabela de pintura da malha incompatível.")
    groups = struct.unpack_from(f"<{range_count}i", data, group_end)
    ranges, paint_groups, indices = [], [], bytearray()
    counts = Counter()
    mirrors = defaultdict(set)

    def write_range(part, slot, base, group, values):
        if values:
            ranges.append((part, slot, len(indices)//4, len(values), base))
            paint_groups.append(group)
            indices.extend(struct.pack(f"<{len(values)}I", *values))

    for j in range(range_count):
        part, slot, start, size, base = RANGE.unpack_from(data, part_end+j*RANGE.size)
        values = struct.unpack_from(f"<{size}I", data, idx_start+start*4)
        group = groups[j]
        if part != 0 or slot not in (3, 10, 11):
            write_range(part, slot, base, group, values)
            continue
        kept = []
        for k in range(0, size, 3):
            face = values[k:k+3]
            pts = [VERTEX.unpack_from(data, vert_start+(base+i)*VERTEX.size) for i in face]
            colors = {p[6:9] for p in pts}
            if slot == 11:
                side = 1 if pts[0][0] > 0 else -1
                mirrors[side].update(tuple(p[:6]) for p in pts)
            elif colors == {(204, 204, 204)} and bounds_match(
                [(abs(p[0]), p[1], p[2]) for p in pts], MIRROR_BODY
            ):
                counts["rim"] += 1
                continue
            elif colors == {(255, 255, 255)} and bounds_match(pts, BALL):
                counts["ball"] += 1
                continue
            elif colors == {(24, 23, 21)}:
                counts["old_seal"] += 1
                continue
            elif colors <= {(0, 0, 0), (255, 20, 33)} and any(
                bounds_match(pts, bounds) for bounds in DOOR_DECALS
            ):
                counts["door_decal"] += 1
                continue
            kept.extend(face)
        write_range(part, slot, base, group, kept)

    if set(mirrors) != {-1, 1} or not all(counts[key] for key in ("rim", "ball", "old_seal")):
        raise ValueError(f"Peças esperadas da v4 não localizadas: {counts}.")

    arms = []
    for sign in (-1, 1):
        arms.extend((
            ((sign*0.856, 0.568, 0.645), (0.148, 0.025, 0.029), 10, -1, (43, 45, 46)),
            ((sign*0.919, 0.600, 0.637), (0.029, 0.082, 0.037), 10, -1, (43, 45, 46)),
        ))
    vertices, added_groups = box_geometry(HITCH_BOXES+arms)
    added = added_groups[(10, -1)]
    cab_jambs(vertices, added)
    for surface in mirrors.values():
        mirror_case(vertices, added, sorted(surface))
    tow_pin(vertices, added)
    write_range(0, 10, vert_count, -1, added)

    with output.open("wb") as target:
        target.write(HEADER.pack(magic, version, part_count, len(ranges),
                                 vert_count+len(vertices)//VERTEX.size, len(indices)//4))
        target.write(data[HEADER.size:part_end])
        for row in ranges:
            target.write(RANGE.pack(*row))
        target.write(data[vert_start:idx_start])
        target.write(vertices)
        target.write(indices)
        target.write(data[tail:group_end])
        target.write(struct.pack(f"<{len(ranges)}i", *paint_groups))
    print(f"{output.name}: aro {counts['rim']}, bola {counts['ball']}, vedações {counts['old_seal']}, "
          f"adesivos da porta {counts['door_decal']} triângulos substituídos ou retirados.")


def revise_config(text):
    pin = str(list(PIN))
    text, hitch = re.subn(r"(?m)(^\[\[hitch\]\]\n(?:[^\n]+\n)*?^at = )\[[^\n]+\]", rf"\g<1>{pin}", text)
    text, rear = re.subn(
        r'(?m)(^side = "rear"\n)at = \[[^\n]+\]\nthrough = \[[^\n]+\]\ndrawn = true',
        rf"\g<1>at = {pin}\nthrough = [0.0, 1.0, 0.0]\ndrawn = false",
        text,
    )
    if (hitch, rear) != (1, 1):
        raise ValueError("Engate e ponto traseiro não encontrados na configuração v4.")
    return text


def rename_vehicle(text, name):
    return re.sub(r'^name\s*=.*', f'name = "{name}"', text, count=1)


def build(source, output):
    raw_manifest = (source/"mod.toml").read_text(encoding="utf-8")
    manifest = tomllib.loads(raw_manifest)
    if manifest.get("id") != PACK_ID or manifest.get("version") != 4:
        raise ValueError("Use o pacote local v4 do Bandeirante.")
    items = {item["id"]: item["file"] for item in manifest["item"]}
    configs = {i: revise_config((source/file).read_text(encoding="utf-8")) for i, file in items.items()}
    base_config, support_config = configs[ITEM_ID], configs[SUPPORT_ID]
    base = tomllib.loads(base_config)
    support = tomllib.loads(support_config)
    with TemporaryDirectory(prefix=".bandeirante-v5-", dir=output.parent) as workspace:
        stage = Path(workspace)/PACK_ID
        stage.mkdir()
        for filename in {base["model"]["file"], support["model"]["file"]}:
            revise_mesh(source/filename, stage/filename)
        configs[OPEN_BED_ID] = rename_vehicle(base_config, "Toyota Bandeirante 1962 - Caçamba aberta")
        items[OPEN_BED_ID] = f"{OPEN_BED_ID}.toml"
        configs[ITEM_ID] = rename_vehicle(support_config, "Toyota Bandeirante 1962 - Contêiner")
        for item_id in items.keys() - {ITEM_ID, SUPPORT_ID, OPEN_BED_ID}:
            old = tomllib.loads(configs[item_id])
            # Reuse the loaded body geometry/physics while retaining the customer's paint preset.
            tint = old["model"]["paint"]["body"]
            colored = support_config.replace(
                f'color = {support["model"]["color"]}', f"color = {tint}", 1
            ).replace(f'body = {support["model"]["paint"]["body"]}', f"body = {tint}", 1)
            configs[item_id] = rename_vehicle(colored, old["name"] + " com Contêiner")
        for item_id, config in configs.items():
            tomllib.loads(config)
            (stage/items[item_id]).write_text(config, encoding="utf-8")
        manifest = add_item(update_keys(raw_manifest, {"version": "5"}), OPEN_BED_ID, items[OPEN_BED_ID])
        (stage/"mod.toml").write_text(manifest, encoding="utf-8")
        for file in source.glob("*.wav"):
            shutil.copyfile(file, stage/file.name)
        rig = base["model"]["rig"]
        shutil.copyfile(source/rig, stage/rig)
        for target_id, source_id in [(item_id, item_id) for item_id in items] + [(OPEN_BED_ID, ITEM_ID)]:
            thumbnail = source/f"{source_id}.jpg"
            if thumbnail.is_file():
                shutil.copyfile(thumbnail, stage/f"{target_id}.jpg")
        if output.exists():
            raise FileExistsError(output)
        stage.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Pasta do pacote local v4")
    parser.add_argument("output", type=Path, help="Nova pasta para o pacote local v5")
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Escolha um destino novo com pasta pai existente.")
    build(args.source, args.output)


if __name__ == "__main__":
    main()
