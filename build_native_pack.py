"""Build a native Dirt Town format-2 vehicle pack from the three exported GLBs."""

import argparse
import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from blockout import FRONT_END, PAINT_COLORS, TRACK_WIDTH, VARIANTS, WHEEL_RADIUS, validate_variants


PACK_ID = "toyota_bandeirante"
NAMES = {
    "jipe_curto": "Toyota Bandeirante Jipe Curto",
    "pickup": "Toyota Bandeirante Pickup",
    "oficina_movel": "Toyota Bandeirante Oficina Móvel",
}
MASSES = {"jipe_curto": 1650, "pickup": 1850, "oficina_movel": 2250}
BODY_ORIGIN_Y = 0.90
WHEEL_Y = WHEEL_RADIUS - BODY_ORIGIN_Y
AXLE_Y = WHEEL_Y + 0.08
WHEELS = ("wheel_fr", "wheel_fl", "wheel_rr", "wheel_rl")
SLOTS = {"paint": (0, (255, 255, 255)), "dark": (4, (59, 59, 59)),
         "glass": (10, (37, 50, 61)), "rubber": (2, (51, 51, 51)),
         "steel": (3, (170, 175, 175)), "lamp": (6, (235, 232, 207)),
         "baked": (10, (211, 114, 35)), "trim": (1, (220, 211, 188))}
MANIFEST = """format = 2
id = "toyota_bandeirante"
name = "Toyota Bandeirante Pack"
author = "Projeto Toyota Bandeirante Pack"
version = 1
"""


def read_glb(path):
    data = path.read_bytes()
    magic, version, size, json_size, chunk = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, chunk) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError(f"GLB inválido: {path}")
    json_end = 20 + json_size
    binary_size, chunk = struct.unpack_from("<I4s", data, json_end)
    binary = data[json_end + 8:]
    if chunk != b"BIN\0" or len(binary) != binary_size:
        raise ValueError(f"Bloco binário GLB inválido: {path}")
    return json.loads(data[20:json_end]), binary


def accessor_values(document, binary, index, formats):
    accessor = document["accessors"][index]
    view = document["bufferViews"][accessor["bufferView"]]
    component = accessor["componentType"]
    if component not in formats or accessor.get("sparse") or view["buffer"] != 0:
        raise ValueError("Accessor GLB incompatível com o exportador do pack")
    record = struct.Struct("<" + formats[component])
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride", record.size)
    return [record.unpack_from(binary, offset + i * stride) for i in range(accessor["count"])]


def pack_mesh(source, target, variant, cab_z):
    document, binary = read_glb(source)
    scene = document["scenes"][document["scene"]]
    nodes = {document["nodes"][i]["name"]: document["nodes"][i] for i in scene["nodes"]}
    for name in ("shell", "wheel"):
        node = nodes[name]
        if "mesh" not in node or not document["meshes"][node["mesh"]]["primitives"]:
            raise ValueError(f"Peça {name} sem geometria em {source}")

    parts = [("shell", -1, (0, 0, 0))]
    for name in WHEELS:
        x = TRACK_WIDTH / 2 if name.endswith("l") else -TRACK_WIDTH / 2
        z = variant.wheelbase / 2 if name.startswith("wheel_f") else -variant.wheelbase / 2
        parts.append((name, -1, (x, WHEEL_Y, z)))
    parts.append(("cab_seat", 0, (0.37, 0.10, cab_z)))
    if variant.rear_style == "oficina":
        x, y, z = nodes["spawn_point"]["translation"]
        parts.append(("spawn_point", 0, (x, y - BODY_ORIGIN_Y, z)))

    ranges = []
    vertices = bytearray()
    indices = bytearray()
    paint_groups = []
    for part_index, (name, _, _) in enumerate(parts):
        source_name = "wheel" if name in WHEELS else name
        node = nodes.get(source_name)
        if node is None or "mesh" not in node:
            continue
        y_offset = BODY_ORIGIN_Y if name == "shell" else 0
        for primitive in document["meshes"][node["mesh"]]["primitives"]:
            if primitive.get("mode", 4) != 4:
                raise ValueError(f"{name} precisa usar triângulos")
            material = document["materials"][primitive["material"]]["name"]
            slot, color = SLOTS[material]
            attributes = primitive["attributes"]
            positions = accessor_values(document, binary, attributes["POSITION"], {5126: "3f"})
            normals = accessor_values(document, binary, attributes["NORMAL"], {5126: "3f"})
            faces = accessor_values(
                document, binary, primitive["indices"], {5121: "B", 5123: "H", 5125: "I"}
            )
            if len(positions) != len(normals) or len(faces) % 3 or not faces:
                raise ValueError(f"Geometria incompleta em {name}")
            ranges.append((part_index, slot, len(indices) // 4, len(faces), len(vertices) // 28))
            paint_groups.append(0 if slot == 0 else -1)
            for (x, y, z), normal in zip(positions, normals):
                vertices += struct.pack("<6f4B", x, y - y_offset, z, *normal, *color, 255)
            for (index,) in faces:
                if index >= len(positions):
                    raise ValueError(f"Índice de triângulo inválido em {name}")
                indices += struct.pack("<I", index)

    # DIGM v4 stores the paint-group names and one group index per primitive range.
    with target.open("wb") as packed:
        packed.write(struct.pack(
            "<4s5I", b"DIGM", 4, len(parts), len(ranges), len(vertices) // 28, len(indices) // 4
        ))
        for name, parent, pivot in parts:
            packed.write(struct.pack("<32si7f", name.encode("ascii"), parent, *pivot, 0, 0, 0, 1))
        for mesh_range in ranges:
            packed.write(struct.pack("<5I", *mesh_range))
        packed.write(vertices)
        packed.write(indices)
        packed.write(struct.pack("<I32s", 1, b"body"))
        packed.write(struct.pack(f"<{len(ranges)}i", *paint_groups))


def vehicle_toml(variant, cab_z):
    name = variant.name
    axle_z = variant.wheelbase / 2
    rear_z = 0.25 - variant.rear_length - (1.25 - axle_z)
    front_z = FRONT_END - (1.25 - axle_z)
    half_length = (front_z - rear_z) / 2
    center_z = (front_z + rear_z) / 2
    color = list(PAINT_COLORS[name])
    return f'''name = "{NAMES[name]}"

[model]
file = "{name}.mesh"
rig = "road_wheels.toml"
offset = [0.0, 0.0, 0.0]
color = {color}
trim = [0.58, 0.58, 0.47]
see = false

[model.paint]
body = {color}

[[body]]
name = "chassis"
part = "shell"
mass = {MASSES[name]}
hull = true
center_of_mass = [0.0, -0.16, {center_z:.3f}]
inertia_box = [{{ box = [0.81, 0.60, {half_length:.3f}], at = [0.0, 0.23, {center_z:.3f}] }}]
shape = [{{ box = [0.81, 0.18, {half_length:.3f}], at = [0.0, -0.08, {center_z:.3f}] }}]

[wheels]
radius = {WHEEL_RADIUS}
width = 0.23
mass = 31
rim_radius = 0.19
suspension_min = 0.04
suspension_max = 0.19
suspension_freq = 1.5
suspension_damping = 0.85
tyre_freq = 3.3
tyre_damping = 0.8
friction = 1.0
longitudinal_friction = 1.5
lateral_friction = 1.35
tyre_pressure = 155

[[axle]]
name = "front_axle"
body = "chassis"
z = {axle_z:.3f}
y = {AXLE_Y:.3f}
track = {TRACK_WIDTH}
mount = "strut"

[[axle]]
name = "rear_axle"
body = "chassis"
z = {-axle_z:.3f}
y = {AXLE_Y:.3f}
track = {TRACK_WIDTH}
mount = "strut"

[[seat]]
name = "cab"
body = "chassis"
part = "cab_seat"
eye = [0.37, 0.81, {cab_z:.3f}]
fov_deg = 80
spring = {{ hz = 1.6, damping = 0.35, travel = 0 }}
chase_set = "drive"
chase_speed_full = 22

[[control]]
name = "throttle"
label = "Acelerar / Re"
kind = "axis"
ends = ["reverse", "forward"]
key = "W / S"
pad = "RT / LT"

[[control]]
name = "steer"
label = "Direcao"
kind = "axis"
ends = ["right", "left"]
key = "A / D"
pad = "-LS x"

[[control]]
name = "handbrake"
label = "Freio"
kind = "hold"
key = "Space"
pad = "d-pad left"

[[engine]]
name = "engine"
seat = "cab"
start_s = 1.0
idle_rpm = 720
rated_rpm = 3600

[[road_drive]]
name = "drive"
engine = "engine"
axles = ["front_axle", "rear_axle"]
throttle = "throttle.value"
park = "handbrake.value"
steer = "steer.value"
engine_torque = 285
gear_ratios = [3.54, 2.15, 1.37, 1.0, 0.85]
reverse_ratios = [-3.3]
differential_ratio = 4.56
four_wheel_drive = true
limited_slip = 1.0
steer_max_deg = 32
steer_rate = 2.0
brake_torque = 2150
max_speed = 30.0
torque_curve = [0.72, 1.0, 0.8]
torque_peak_at = 0.5
shift_up_frac = 0.93
shift_down_idle = 1.5
engine_inertia = 0.32
'''


def build_pack(source, output):
    validate_variants()
    with TemporaryDirectory(prefix=".bandeirante-native-", dir=output.parent) as workspace:
        staging = Path(workspace) / PACK_ID
        staging.mkdir()
        manifest = MANIFEST
        rig = "".join(
            f'\n[[road_wheel]]\npart = "{name}"\nwheel = {index}\n'
            for index, name in enumerate(WHEELS)
        )
        (staging / "road_wheels.toml").write_text(rig, encoding="utf-8")
        for variant in VARIANTS:
            name = variant.name
            cab_z = 0.55 - (1.25 - variant.wheelbase / 2)
            pack_mesh(source / f"{name}.glb", staging / f"{name}.mesh", variant, cab_z)
            (staging / f"{name}.toml").write_text(vehicle_toml(variant, cab_z), encoding="utf-8")
            manifest += f'\n[[item]]\nid = "bandeirante_{name}"\nfile = "{name}.toml"\n'
        (staging / "mod.toml").write_text(manifest, encoding="utf-8")
        if output.exists():
            raise FileExistsError(output)
        staging.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glbs", type=Path)
    parser.add_argument("output", type=Path, help="Nova pasta do pacote nativo")
    args = parser.parse_args()
    if not args.glbs.is_dir() or args.output.exists() or not args.output.parent.is_dir():
        parser.error("Indique a pasta dos GLBs e um destino novo com pai existente.")
    build_pack(args.glbs, args.output)
    print(f"Pacote nativo gerado em {args.output}")


if __name__ == "__main__":
    main()
