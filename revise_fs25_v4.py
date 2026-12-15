"""Build the local Bandeirante 1962 v4 pack from the installed v3 assets."""

import argparse
import re
import shutil
import struct
import tomllib
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from fs25_audio import ENGINE_LOOPS, build_audio
from revise_fs25_port import HEADER, ITEM_ID, PACK_ID, PART, RANGE, VERTEX, update_keys


SUPPORT_ID = "bandeirante1962_apoio"
PAINT_PRESETS = {
    "azul": (0.055, 0.21, 0.44),
    "vermelho": (0.52, 0.065, 0.045),
    "areia": (0.67, 0.52, 0.31),
}
SUSPENSION = {
    "suspension_min": "0.035",
    "suspension_max": "0.25",
    "suspension_freq": "1.35",
    "suspension_damping": "0.78",
}
EQUIPMENT = """
[[control]]
name = "horn"
label = "Buzina"
kind = "hold"
key = "M"
pad = "d-pad right"

[[horn]]
control = "horn"
file = "horn.wav"
release_s = 0.18
pitch = 1.0

[[control]]
name = "attach"
label = "Engate traseiro"
kind = "press"
key = "T"
pad = "B"

[[control]]
name = "outlet"
label = "Hidráulica do reboque"
kind = "axis"
ends = ["lower", "raise"]
key = "O / I"

[[hitch]]
name = "pin"
body = "chassis"
at = [0.0, -0.35, -3.46]
ask_reach = 4.0
keep_reach = 8.0
couple = "attach.value"
brake = "drive.brake"
unseated = "brake"
outlet = "outlet.value"
takes = ["trailer", "bale_trailer", "forward_station"]

[[recovery]]
body = "chassis"
side = "front"
at = [0.38, -0.32, 2.57]
through = [1.0, 0.0, 0.0]
drawn = true

[[recovery]]
body = "chassis"
side = "rear"
at = [-0.34, -0.34, -3.49]
through = [1.0, 0.0, 0.0]
drawn = true

[exhaust]
part = "shell"
at = [0.67, -0.44, -2.63]
aim = [0.0, -0.24, -0.97]

[[engine_voice]]
name = "diesel"
engine = "engine"
gain = 0.20
load_lift = 0.28
cylinders = 4
strokes = 4
ignition = "compression"
firing_order = [1, 3, 4, 2]
pipe_m = 1.55
muffler_m = 0.78
stack_m = 1.1
knock = 0.55
block_modes_hz = [420, 740, 1100, 1770, 2600]
valves = 0.55
fan = 0.7
wander = 0.01
sample_gain = 1.22
sample_load_db = 3.0
start = { file = "engine_start.wav", gain = 1.08, fade_s = 0.34 }
"""

# Additional body geometry stays local to the Bandeirante's chassis frame.
WINDSHIELD_TRIM = [
    ((0.0, 1.079, 0.570), (1.28, 0.046, 0.054), 10, -1, (25, 23, 21)),
    ((-0.648, 1.066, 0.561), (0.054, 0.046, 0.073), 10, -1, (25, 23, 21)),
    ((0.648, 1.066, 0.561), (0.054, 0.046, 0.073), 10, -1, (25, 23, 21)),
]


def support_boxes():
    matt = (39, 43, 37)
    metal = (107, 113, 103)
    glass = (37, 53, 61)
    white = (228, 223, 194)
    paint = (255, 255, 255)
    boxes = [
        ((0, 0.218, -2.105), (1.62, 0.15, 2.43), 10, -1, matt),
        ((0, 0.825, -2.105), (1.58, 1.18, 2.36), 0, 2, paint),
        ((0, 1.435, -2.105), (1.70, 0.10, 2.49), 0, 2, paint),
        ((0, 0.37, -3.297), (1.61, 0.10, 0.08), 10, -1, metal),
        ((0, 0.238, -3.405), (0.93, 0.075, 0.25), 10, -1, matt),
        ((-0.826, 0.83, -1.67), (0.072, 0.91, 0.88), 0, 2, paint),
        ((-0.865, 1.06, -1.67), (0.020, 0.30, 0.53), 10, -1, glass),
        ((-0.87, 0.72, -1.97), (0.035, 0.038, 0.12), 10, -1, metal),
        ((0, 1.363, -3.37), (0.48, 0.055, 0.06), 6, -1, white),
    ]
    for sign in (-1, 1):
        boxes.extend((
            ((sign * 0.399, 0.844, -3.32), (0.767, 0.89, 0.084), 0, 2, paint),
            ((sign * 0.399, 1.044, -3.371), (0.40, 0.32, 0.026), 10, -1, glass),
            ((sign * 0.092, 0.76, -3.383), (0.055, 0.18, 0.036), 10, -1, metal),
            ((sign * 0.796, 0.852, -3.29), (0.085, 1.14, 0.095), 10, -1, metal),
            ((sign * 0.81, 0.91, -2.33), (0.050, 0.60, 0.79), 0, 2, paint),
        ))
    for z in (-3.04, -2.85, -2.66, -2.47, -2.28, -2.09, -1.90, -1.71, -1.52, -1.33, -1.14):
        boxes.append(((0.812, 0.86, z), (0.045, 0.65, 0.036), 0, 2, paint))
    return boxes


def box_geometry(boxes):
    vertices = bytearray()
    groups = {}
    for center, size, slot, paint_group, color in boxes:
        x, y, z = center
        dx, dy, dz = [v / 2 for v in size]
        lo, hi = (x-dx, y-dy, z-dz), (x+dx, y+dy, z+dz)
        points = [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]),
                  (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2]),
                  (lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2]),
                  (hi[0], hi[1], hi[2]), (lo[0], hi[1], hi[2])]
        faces = (
            ((0, 3, 2, 1), (0, 0, -1)), ((4, 5, 6, 7), (0, 0, 1)),
            ((0, 4, 7, 3), (-1, 0, 0)), ((1, 2, 6, 5), (1, 0, 0)),
            ((0, 1, 5, 4), (0, -1, 0)), ((3, 7, 6, 2), (0, 1, 0)),
        )
        indices = groups.setdefault((slot, paint_group), [])
        for face, normal in faces:
            base = len(vertices) // VERTEX.size
            for i in face:
                vertices.extend(VERTEX.pack(*points[i], *normal, *color, 255))
            indices.extend(base+i for i in (0, 1, 2, 0, 2, 3))
    return vertices, groups


def classify_face(corners):
    def within(bounds):
        return all(all(lo <= v <= hi for (lo, hi), v in zip(bounds, corner))
                   for corner in corners)

    if within(((-0.78, 0.78), (1.098, 1.29), (-0.67, 0.63))) and all(
        min(corner[6:9]) >= 170 and corner[4] > 0.15 for corner in corners
    ):
        return "roof"
    instrument_decal = ((-0.179, -0.039), (0.429, 0.492), (0.584, 0.608))
    rear_decals = (
        ((-0.501, -0.346), (0.912, 1.069), (-0.583, -0.562)),
        ((0.036, 0.499), (0.710, 1.109), (-0.599, -0.554)),
    )
    colors = {corner[6:9] for corner in corners}
    dash_colors = {(0, 0, 0), (211, 209, 211), (211, 211, 211), (203, 201, 203),
                   (52, 47, 52), (40, 42, 40), (216, 216, 216), (199, 200, 199),
                   (66, 60, 66)}
    rear_colors = {(0, 0, 0), (174, 19, 24), (118, 33, 33), (13, 162, 244),
                   (119, 81, 2), (247, 253, 255), (241, 199, 36), (247, 243, 212),
                   (118, 121, 124), (30, 20, 22)}
    if within(instrument_decal) and colors <= dash_colors:
        return "decal"
    if colors <= rear_colors and any(within(box) for box in rear_decals):
        return "decal"
    return "original"


def add_trim_and_paint(source, target, *, support):
    data = source.read_bytes()
    magic, version, p, r, v, i = HEADER.unpack_from(data)
    if (magic, version) != (b"DIGM", 4) or data[HEADER.size:HEADER.size + 6] != b"shell\0":
        raise ValueError("A revisão espera o DIGM v4 do Bandeirante.")
    part_end = HEADER.size + PART.size * p
    vert_start = part_end + RANGE.size * r
    idx_start = vert_start + VERTEX.size * v
    tail = idx_start + 4 * i
    group_count, group_name = struct.unpack_from("<I32s", data, tail)
    if group_count != 1 or group_name.rstrip(b"\0") != b"body" or len(data) != tail + 36 + 4*r:
        raise ValueError("Tabela de pintura v3 inesperada.")
    original_groups = struct.unpack_from(f"<{r}i", data, tail + 36)
    indices = bytearray()
    ranges, paint = [], []
    counts = Counter()

    def add_range(part, slot, base, group, values):
        if values:
            ranges.append((part, slot, len(indices)//4, len(values), base))
            paint.append(group)
            indices.extend(struct.pack(f"<{len(values)}I", *values))

    for j in range(r):
        part, slot, start, count, base = RANGE.unpack_from(data, part_end + j * RANGE.size)
        values = struct.unpack_from(f"<{count}I", data, idx_start + 4*start)
        if (part, slot) != (0, 10):
            add_range(part, slot, base, original_groups[j], values)
            continue
        kept, roof = [], []
        for at in range(0, count, 3):
            tri = values[at:at+3]
            corners = [VERTEX.unpack_from(data, vert_start + (base+k)*VERTEX.size) for k in tri]
            kind = classify_face(corners)
            if kind == "roof":
                roof.extend(tri)
                counts[kind] += 1
            elif kind == "decal":
                counts[kind] += 1
            else:
                kept.extend(tri)
        add_range(part, slot, base, original_groups[j], kept)
        add_range(part, 0, base, 1, roof)

    if not counts["roof"]:
        raise ValueError("Não foram encontrados os triângulos da área pintável do teto.")
    boxes = WINDSHIELD_TRIM + (support_boxes() if support else [])
    new_vertices, new_groups = box_geometry(boxes)
    for (slot, group), values in new_groups.items():
        add_range(0, slot, v, group, values)

    names = [b"body", b"roof"] + ([b"module"] if support else [])
    with target.open("wb") as output:
        output.write(HEADER.pack(magic, version, p, len(ranges), v+len(new_vertices)//VERTEX.size, len(indices)//4))
        output.write(data[HEADER.size:part_end])
        for mesh_range in ranges:
            output.write(RANGE.pack(*mesh_range))
        output.write(data[vert_start:idx_start])
        output.write(new_vertices)
        output.write(indices)
        output.write(struct.pack("<I", len(names)))
        for name in names:
            output.write(struct.pack("<32s", name))
        output.write(struct.pack(f"<{len(paint)}i", *paint))
    print(f"{target.name}: {counts['roof']} faces pintaveis no teto; {counts['decal']} faces de adesivos removidas.")


def configure(body, *, body_color, roof_color, support=False):
    config = update_keys(body, SUSPENSION | {"color": str(list(body_color))})
    marker = "[model.paint]\n"
    original_body = tomllib.loads(config)["model"]["paint"]["body"]
    body_livery = f'{marker}body = {original_body}\n'
    if body_livery not in config:
        raise ValueError("Esperava a pintura de fábrica do pacote v3.")
    paint = f"body = {list(body_color)}\nroof = {list(roof_color)}\n"
    if support:
        paint += "module = [0.34, 0.38, 0.26]\n"
        config = update_keys(config, {
            "file": '"bandeirante_1962_apoio.mesh"',
            "center_of_mass": "[0.0, -0.28, -0.49]",
            "inertia_box": "[{ box = [0.86, 0.58, 2.72], at = [0.0, 0.17, -0.44] }]",
            "max_speed": "19.5",
        })
        config = re.sub(r'^name\s*=.*', 'name = "Toyota Bandeirante 1962 - Posto de Apoio"', config, count=1)
        config = re.sub(r"(?m)^mass\s*=.*$", "mass = 2015", config, count=1)
        shape = re.search(r"(?m)^shape = (.+)$", config).group(1)
        shape = shape[:-1] + ", { box = [0.81, 0.64, 1.22], at = [0.0, 0.85, -2.10] }]"
        config = update_keys(config, {"shape": shape})
    config = config.replace(body_livery, marker + paint, 1)
    samples = ", ".join(f'{{ file = "{filename}", rpm = {rpm} }}' for filename, rpm in ENGINE_LOOPS)
    config += EQUIPMENT + f"samples = [{samples}]\n"
    tomllib.loads(config)
    return config


def add_item(manifest, item_id, filename):
    return manifest + f'\n[[item]]\nid = "{item_id}"\nfile = "{filename}"\n'


def build(source, output, fs25_zip, ffmpeg, body_color, roof_color):
    manifest = (source / "mod.toml").read_text(encoding="utf-8")
    metadata = tomllib.loads(manifest)
    if metadata.get("id") != PACK_ID or metadata.get("version") != 3 or len(metadata.get("item", [])) != 1:
        raise ValueError("Use o pacote local do Bandeirante na versão 3.")
    item = metadata["item"][0]
    if item.get("id") != ITEM_ID:
        raise ValueError("Identificador de veículo incompatível.")
    body = (source / item["file"]).read_text(encoding="utf-8")
    model = tomllib.loads(body)["model"]
    manifest = update_keys(manifest, {"version": "4"})
    with TemporaryDirectory(prefix=".bandeirante-v4-", dir=output.parent) as workspace:
        stage = Path(workspace) / PACK_ID
        stage.mkdir()
        (stage / item["file"]).write_text(
            configure(body, body_color=body_color, roof_color=roof_color), encoding="utf-8"
        )
        add_trim_and_paint(source / model["file"], stage / model["file"], support=False)
        add_trim_and_paint(source / model["file"], stage / "bandeirante_1962_apoio.mesh", support=True)
        support_file = "bandeirante_1962_apoio.toml"
        (stage / support_file).write_text(
            configure(body, body_color=body_color, roof_color=roof_color, support=True), encoding="utf-8"
        )
        manifest = add_item(manifest, SUPPORT_ID, support_file)
        for color_name, rgb in PAINT_PRESETS.items():
            item_id = f"{ITEM_ID}_{color_name}"
            filename = f"{item_id}.toml"
            colored = configure(body, body_color=rgb, roof_color=roof_color)
            colored = re.sub(r'^name\s*=.*', f'name = "Toyota Bandeirante 1962 - {color_name.title()}"', colored, count=1)
            (stage / filename).write_text(colored, encoding="utf-8")
            manifest = add_item(manifest, item_id, filename)
        (stage / "mod.toml").write_text(manifest, encoding="utf-8")
        shutil.copyfile(source / model["rig"], stage / model["rig"])
        thumbnail = source / f"{ITEM_ID}.jpg"
        if thumbnail.is_file():
            shutil.copyfile(thumbnail, stage / thumbnail.name)
        build_audio(fs25_zip, ffmpeg, stage)
        if output.exists():
            raise FileExistsError(output)
        stage.rename(output)


def hex_color(text):
    value = text.removeprefix("#")
    try:
        rgb = bytes.fromhex(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use uma cor hexadecimal RRGGBB.") from exc
    if len(value) != 6 or len(rgb) != 3:
        raise argparse.ArgumentTypeError("Use uma cor hexadecimal RRGGBB.")
    return tuple(round(c/255, 5) for c in rgb)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Pacote local v3 instalado")
    parser.add_argument("output", type=Path, help="Nova pasta para o pacote local v4")
    parser.add_argument("--fs25-zip", type=Path, required=True)
    parser.add_argument("--ffmpeg", type=Path, required=True)
    parser.add_argument("--body-color", type=hex_color, default=(0.17, 0.28, 0.21))
    parser.add_argument("--roof-color", type=hex_color, default=(0.91, 0.90, 0.86))
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Escolha um destino novo com pasta pai existente.")
    build(args.source, args.output, args.fs25_zip, args.ffmpeg, args.body_color, args.roof_color)


if __name__ == "__main__":
    main()
