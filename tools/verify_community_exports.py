"""Export the 2025 community patch combinations in a disposable WARP checkout."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import yaml

from verify_item_grade_color_contract import parse_case, verify_pe_case


ROOT = Path(__file__).resolve().parents[1]
PROFILE = "ead7c0a316bc6c27705a5a6876daf5093abec31677f3c1af7525c1709b201bff"
PATCHES = {
    "item": "CustomColoredItemName",
    "grade": "CustomColoredEnchantGradeName",
    "labels": "CustomEnchantGradeLabels",
}
PROBE = "CommunityExportProbe"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_exports(source, work):
    for name in ("win32", "Scripts", "Tables", "Patches", "Languages", "Styles"):
        shutil.copytree(ROOT / name, work / name)
    for name in ("Patches.yml", "Extensions.yml", "Settings.yml"):
        shutil.copy2(ROOT / name, work / name)
    for folder in ("Inputs", "Outputs"):
        (work / folder).mkdir()
    shutil.copy2(ROOT / "Inputs/enchant_grade.yml", work / "Inputs/enchant_grade.yml")

    catalog = work / "Patches/CommunityMods.yml"
    data = yaml.safe_load(catalog.read_text(encoding="utf-8"))
    options = data["CommunityTextMods"]["patches"]
    by_name = {next(iter(row)): row for row in options}
    table = work / "Tables/Patch.yml"
    ids = yaml.safe_load(table.read_text(encoding="utf-8-sig"))
    assert 65023 not in ids
    with table.open("a", encoding="utf-8") as stream:
        stream.write(f"\n65023 : {PROBE}\n")
    data["CommunityExportChecks"] = {
        "title": "Export checks",
        "mutex": False,
        "patches": [{PROBE: {"title": "Export probe", "desc": "Record applied patch order.",
                             "recommend": False, "author": "WARP test"}}],
    }
    marker = work / "Outputs/order.json"
    probe = (
        "/* Isolated export probe */\n"
        f"{PROBE} = function(_) {{\n"
        f"\tconst file = new TextFile({json.dumps(marker.as_posix())}, 'w');\n"
        "\tif (!file.Valid) throw Error('Cannot write export probe');\n"
        "\tfile.WriteLine(JSON.stringify(CACHE.get('CommunityExportOrder') || []));\n"
        "\tfile.Close();\n\treturn true;\n};\n"
    )
    (work / f"Scripts/Patches/{PROBE}.qjs").write_bytes(probe.replace("\n", "\r\n").encode())
    for name in PATCHES.values():
        path = work / f"Scripts/Patches/{name}.qjs"
        code = path.read_bytes()
        entry = f"{name} = function(_)\r\n{{".encode()
        assert code.count(entry) == 1, name
        trace = (
            "\r\n\tconst exportOrder = CACHE.get('CommunityExportOrder') || [];"
            f"\r\n\texportOrder.push('{name}');"
            "\r\n\tCACHE.put('CommunityExportOrder', exportOrder);"
        )
        path.write_bytes(code.replace(entry, entry + trace.encode(), 1))

    def export(stem, selected, order):
        data["CommunityTextMods"]["patches"] = [by_name[name] for name in order] + [
            row for row in options if next(iter(row)) not in order
        ]
        catalog.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
        marker.unlink(missing_ok=True)
        target = work / f"Outputs/{stem}.exe"
        profile = {
            "from": source.as_posix(), "to": target.as_posix(),
            "inputs": {"$enchantGradeMap": {"data": "", "display": "Inputs/enchant_grade.yml", "type": 10}},
            "patches": [*selected, PROBE],
        }
        session = work / "verify.yml"
        session.write_text(yaml.safe_dump(profile, sort_keys=False), encoding="utf-8")
        result = subprocess.run([str(work / "win32/WARP_console.exe"), "-using", str(session)],
                                cwd=work, capture_output=True, timeout=120)
        log = (result.stdout + result.stderr).decode(errors="replace")
        if (result.returncode or not target.is_file() or not marker.is_file()
                or re.search(r"patch error|cancelled", log, re.IGNORECASE)):
            raise RuntimeError(f"{stem}: WARP export failed\n{log}")
        if json.loads(marker.read_text(encoding="utf-8")) != order:
            raise RuntimeError(f"{stem}: WARP did not execute the requested item/grade order")
        return target

    for mode, labels, selection in (("item", "stock", ("item",)),
                                    ("item", "custom", ("item", "labels")),
                                    ("grade", "stock", ("item", "grade")),
                                    ("grade", "custom", ("item", "grade", "labels"))):
        for keys in itertools.permutations(selection):
            order = [PATCHES[key] for key in keys]
            label = f"2025/{mode}/{labels}/{'-'.join(keys)}"
            path = export(label.replace("/", "_"), ["CustomExtName", *order], order)
            verify_pe_case(parse_case(f"{label}={path}"))
            print(f"PASS {label} {digest(path)}", flush=True)

    order = list(PATCHES.values())
    for stem, selection, trace in (
        ("colors-stock-names", ["CustomPlayerNameColor", *order], order),
        ("auras", ["CostumeAuraReplacement"], []),
        ("combined", ["CustomExtName", "CustomPlayerNameColor", *order, "CostumeAuraReplacement"], order),
    ):
        path = export(stem, selection, trace)
        print(f"PASS {stem} {digest(path)}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", type=Path)
    args = parser.parse_args()
    source = args.client.resolve(strict=True)
    if digest(source) != PROFILE:
        parser.error("provide the clean profiled 2025-07-16 build 175220998 client")
    with tempfile.TemporaryDirectory(prefix="warp-community-check-") as directory:
        check_exports(source, Path(directory))