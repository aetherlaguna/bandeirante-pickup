"""Open the Bandeirante color picker, or set exact RRGGBB colors with the CLI."""

import argparse
import os
import re
import tempfile
import tomllib
from pathlib import Path


ITEM_ID = "bandeirante1962_fs25"
PACK_ID = "bandeirante_1962_fs25_local"
PANELS = {"body": "Carroceria", "roof": "Teto", "module": "Contêiner"}


def default_pack():
    if "APPDATA" not in os.environ:
        raise ValueError("Indique a pasta do mod com --package.")
    matches = list((Path(os.environ["APPDATA"]) / "Dirt Town").glob(f"*/mods/{PACK_ID}"))
    if len(matches) != 1:
        raise ValueError("Indique a pasta do Bandeirante com --package.")
    return matches[0]


def read_vehicle(package):
    manifest = tomllib.loads((package / "mod.toml").read_text(encoding="utf-8"))
    if manifest.get("id") != PACK_ID:
        raise ValueError("A pasta indicada não é o mod local do Bandeirante.")
    item = next(row for row in manifest["item"] if row["id"] == ITEM_ID)
    path = package / item["file"]
    content = path.read_text(encoding="utf-8")
    colors = tomllib.loads(content)["model"]["paint"]
    return path, content, {key: colors[key] for key in PANELS if key in colors}


def rgb(text):
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", text):
        raise ValueError("Use uma cor com seis dígitos hexadecimais, como #185A8C.")
    return [round(x / 255, 6) for x in bytes.fromhex(text.removeprefix("#"))]


def as_hex(color):
    return "#" + "".join(f"{round(channel * 255):02x}" for channel in color)


def save_colors(path, original, selected):
    text = original
    for area, color in selected.items():
        value = str(rgb(color))
        pattern = rf"(?m)(^\[model\.paint\][^\S\n]*\n(?:(?!\[)[^\n]*\n)*?^{area}\s*=\s*)\[[^\n]*\]"
        text, found = re.subn(pattern, rf"\g<1>{value}", text)
        if found != 1:
            raise ValueError(f"A área {PANELS[area]} não foi encontrada.")
        if area == "body":
            pattern = r"(?m)(^\[model\][^\S\n]*\n(?:(?!\[)[^\n]*\n)*?^color\s*=\s*)\[[^\n]*\]"
            text, found = re.subn(pattern, rf"\g<1>{value}", text)
            if found != 1:
                raise ValueError("A cor padrão da carroceria não foi encontrada.")

    tomllib.loads(text)
    if path.read_text(encoding="utf-8") != original:
        raise ValueError("O arquivo do veículo mudou. Reabra o seletor.")
    fd, name = tempfile.mkstemp(prefix=".pintura-", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def open_picker(package):
    import tkinter as tk
    from tkinter import colorchooser, messagebox, ttk

    window = tk.Tk()
    window.title("Pintura do Bandeirante 1962")
    window.resizable(False, False)
    try:
        path, original, allowed = read_vehicle(package)
    except (OSError, ValueError, KeyError, StopIteration) as error:
        messagebox.showerror("Pintura do Bandeirante", str(error), parent=window)
        window.destroy()
        return

    frame = ttk.Frame(window, padding=22)
    frame.grid(sticky="nsew")
    ttk.Label(frame, text="Pintura do Bandeirante", font=("Segoe UI", 16, "bold")).grid(
        row=0, column=0, columnspan=3, sticky="w", pady=(0, 13)
    )

    fields = {area: tk.StringVar(value=as_hex(color)) for area, color in allowed.items()}

    def choose(area):
        initial = as_hex(allowed[area])
        try:
            current = as_hex(rgb(fields[area].get()))
        except ValueError:
            current = initial
        _, hex_code = colorchooser.askcolor(initialcolor=current, title=PANELS[area], parent=window)
        if hex_code:
            fields[area].set(hex_code)

    for row, (area, field) in enumerate(fields.items(), 1):
        ttk.Label(frame, text=PANELS[area]).grid(row=row, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=field, width=10).grid(row=row, column=1, padx=12, pady=4)
        ttk.Button(frame, text="Escolher cor…", command=lambda a=area: choose(a)).grid(
            row=row, column=2, pady=4, sticky="ew"
        )

    def apply():
        try:
            save_colors(path, original, {area: field.get() for area, field in fields.items()})
        except (OSError, ValueError) as error:
            messagebox.showerror("Pintura do Bandeirante", str(error), parent=window)
            return
        messagebox.showinfo(
            "Pintura do Bandeirante", "Cor salva. Use Mods → Recarregar no Dirt Town.", parent=window
        )
        window.destroy()

    ttk.Button(frame, text="Salvar pintura", command=apply).grid(
        row=len(fields)+1, column=0, columnspan=3, sticky="ew", pady=(14, 0)
    )
    window.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, help="Pasta de instalação local do mod")
    for area, label in PANELS.items():
        parser.add_argument(f"--{area}", metavar="RRGGBB", help=label)
    args = parser.parse_args()
    try:
        package = args.package if args.package else default_pack()
        requested = {area: getattr(args, area) for area in PANELS if getattr(args, area) is not None}
        if requested:
            path, original, allowed = read_vehicle(package)
            if not requested.keys() <= allowed.keys():
                raise ValueError("O modelo instalado não tem todas as áreas selecionadas.")
            save_colors(path, original, requested)
            print("Pintura salva. Use Mods → Recarregar no Dirt Town.")
        else:
            open_picker(package)
    except (OSError, ValueError, KeyError, StopIteration) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
