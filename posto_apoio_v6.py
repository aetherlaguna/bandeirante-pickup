"""Prepare a single Bandeirante with the rear support controls."""

import argparse
import re
import shutil
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from revise_fs25_port import ITEM_ID, PACK_ID


def build(source, output):
    original = (source / "mod.toml").read_text(encoding="utf-8")
    manifest = tomllib.loads(original)
    if manifest.get("id") != PACK_ID or manifest.get("version") != 5:
        raise ValueError("Use o pacote local v5 do Bandeirante.")
    item = next(i for i in manifest["item"] if i["id"] == ITEM_ID)
    path = source / item["file"]
    content = path.read_text(encoding="utf-8")
    model = tomllib.loads(content)["model"]
    if "module" not in model.get("paint", {}):
        raise ValueError("A variante principal precisa incluir o contêiner.")
    if "scripts" in tomllib.loads(content):
        raise ValueError("A variante já tem uma configuração de scripts.")

    manifest_text = original.split("[[item]]", 1)[0]
    manifest_text = re.sub(r"(?m)^version\s*=.*$", "version = 6", manifest_text)
    manifest_text += f'[[item]]\nid = "{ITEM_ID}"\nfile = "{path.name}"\n'
    config = re.sub(r'^name\s*=.*', 'name = "Toyota Bandeirante 1962 - Posto de Apoio"', content, count=1)
    config += '\n[scripts]\nstep = "posto_traseiro.luau"\n'

    with TemporaryDirectory(prefix=".bandeirante-v6-", dir=output.parent) as workspace:
        stage = Path(workspace) / PACK_ID
        stage.mkdir()
        (stage / "mod.toml").write_text(manifest_text, encoding="utf-8")
        (stage / path.name).write_text(config, encoding="utf-8")
        for name in (model["file"], model["rig"], f"{ITEM_ID}.jpg"):
            shutil.copyfile(source / name, stage / name)
        for sound in source.glob("*.wav"):
            shutil.copyfile(sound, stage / sound.name)
        shutil.copyfile(Path(__file__).with_name("posto_traseiro.luau"), stage / "posto_traseiro.luau")
        if output.exists():
            raise FileExistsError(output)
        stage.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Pacote local v5")
    parser.add_argument("output", type=Path, help="Nova pasta para o pacote v6")
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Escolha um destino novo com pasta pai existente.")
    build(args.source, args.output)


if __name__ == "__main__":
    main()
