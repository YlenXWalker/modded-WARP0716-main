"""Compile the static aura factory/texture bridge and emit its WARP script."""

from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile

import pefile
from js_data_format import js_statement

ROOT = Path(__file__).resolve().parents[1]
CLIENT_SHA256 = "ead7c0a316bc6c27705a5a6876daf5093abec31677f3c1af7525c1709b201bff"
SOURCE = ROOT / "tools/native/costume_aura.cpp"
TARGET = ROOT / "Scripts/Patches/CostumeAuraNativeEffects.qjs"
HOOKS = [
    (0xAC2120, 10, "@CostumeAuraFactories@8"),
    (0xB02CA0, 6, "@CostumeAuraStart@8"),
    (0xB02D90, 11, "@CostumeAuraIsLevel99@8"),
    (0xB035A0, 6, "@CostumeAuraSimpleStart@8"),
    (0xC41CE0, 6, "@CostumeAuraApply@16"),
    (0xC6C7A0, 6, "@CostumeAuraRefresh@12"),
]
TRAMPOLINES = [(0, 0), (1, 4), (3, 8), (4, 12), (5, 16)]
TAIL_SIZE = 0x100


def build(original, tool_dir, build_dir, output=None):
    obj, exe = build_dir / "aura.obj", build_dir / "aura.exe"
    commands = [
        [
            tool_dir / "cl.exe",
            "/nologo",
            "/c",
            "/O2",
            "/Oi",
            "/GS-",
            "/GR-",
            "/Zl",
            "/W4",
            "/WX",
            "/EHs-c-",
            "/Fo" + str(obj),
            SOURCE,
        ],
        [
            tool_dir / "link.exe",
            "/nologo",
            "/nodefaultlib",
            "/machine:x86",
            "/safeseh:no",
            "/entry:CostumeAuraEntry",
            "/subsystem:windows",
            "/base:0x10000000",
            "/fixed:no",
            "/dynamicbase",
            "/opt:ref",
            "/incremental:no",
            "/brepro",
            "/out:" + str(exe),
            obj,
        ],
    ]
    for cmd in commands:
        result = subprocess.run(
            [str(x) for x in cmd],
            cwd=build_dir,
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if result.returncode:
            raise RuntimeError((result.stdout + result.stderr).decode(errors="replace"))
    pe = pefile.PE(data=exe.read_bytes())
    assert not getattr(pe, "DIRECTORY_ENTRY_IMPORT", [])
    sections = [s for s in pe.sections if not s.Name.startswith(b".reloc")]
    lo = min(s.VirtualAddress for s in sections)
    hi = max(s.VirtualAddress + s.Misc_VirtualSize for s in sections)
    blob = bytearray(hi - lo)
    for s in sections:
        raw = s.get_data()[: s.Misc_VirtualSize]
        blob[s.VirtualAddress - lo : s.VirtualAddress - lo + len(raw)] = raw
    for d in [
        pe.OPTIONAL_HEADER.DATA_DIRECTORY[0],
        pe.OPTIONAL_HEADER.DATA_DIRECTORY[6],
    ]:
        if d.Size:
            blob[d.VirtualAddress - lo : d.VirtualAddress - lo + d.Size] = bytes(d.Size)
    relocs = [
        r.rva - lo
        for b in pe.DIRECTORY_ENTRY_BASERELOC
        for r in b.entries
        if r.type == 3
    ]
    exports = {
        s.name.decode(): s.address - lo for s in pe.DIRECTORY_ENTRY_EXPORT.symbols
    }
    info = dict(
        imageBase=pe.OPTIONAL_HEADER.ImageBase + lo,
        hex=blob.hex(),
        relocations=relocs,
        exports=exports,
        source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    )
    client = pefile.PE(data=original.read_bytes())
    gates = [(va, n) for va, n, _ in HOOKS] + [
        (0x1074698, 8),
        (0xAC2186, 13),
        (0xB02CD0, 12),
        (0xB0272D, 12),
        (0xADA185, 0x4B),
    ]
    checks = [
        dict(va=va, stock=client.get_data(va - 0x400000, n).hex()) for va, n in gates
    ]

    def row(value):
        assert len(value) <= 74, "WARP banner text exceeds its border"
        return "*" + value.ljust(74) + "*"

    neighboring_header = (
        (ROOT / "Scripts/Patches/CostumeAuraReplacement.qjs").read_text().splitlines()
    )
    license_end = neighboring_header.index("|" + "*" * 74 + "|")
    header = neighboring_header[: license_end + 1] + [
        row(""),
        row("   Author(s)     : Louis T Steinhil"),
        row("   Created Date  : 2026-10-26"),
        row("   Last Modified : 2026-10-27"),
        row("   Description   : Replaces invisible colored aura fallbacks in"),
        row("                   2025-07-16 Ragexe with native level-99 geometry,"),
        row("                   item colors, and stock display/detail controls."),
        row("   Evidence      : docs/costume-aura-replacement.md"),
        row("   Verifier      : tools/verify_costume_aura_native.py"),
        row("   Generator     : tools/build_costume_aura_native.py"),
        row(""),
        "\\" + "*" * 74 + "/",
    ]
    body = r"""
CostumeAuraNativeEffects = function(_)
{
	const self = CostumeAuraNativeEffects;
	if (CACHE.get('CostumeAuraNativeEffects.v2'))
		return true;
	if (!self.validate())
		throw Error('CostumeAuraNativeEffects: requires 2025-07-16');
	for (const gate of self.checks)
	{
		const phy = Exe.Vir2Phy(gate.va);
		if (phy < 0 || Exe.GetHex(phy, gate.stock.length / 2).replace(/\s+/g, '').toLowerCase() !== gate.stock)
			throw Error('CostumeAuraNativeEffects: native bytes differ at ' + gate.va.toString(16));
	}
	const le = value => [0, 8, 16, 24].map(n => ((value >>> n) & 255).toString(16).padStart(2, '0')).join('');
	const blob = self.blob, length = blob.hex.length / 2;
	const [phy, vir] = Exe.Allocate(length + 0x100, 0x10);
	let hex = blob.hex;
	for (const off of blob.relocations)
	{
		const word = parseInt(hex.slice(off * 2, off * 2 + 8).match(/../g).reverse().join(''), 16);
		const value = word - blob.imageBase + vir;
		hex = hex.slice(0, off * 2) + le(value) + hex.slice(off * 2 + 8);
	}
	const jump = (site, target) => 'E9' + le(target - site - 5);
	const config = blob.exports.CostumeAuraConfig;
	for (let n = 0; n < self.trampolines.length; ++n)
	{
		const offset = config + self.trampolines[n][1], value = vir + length + n * 0x20;
		hex = hex.slice(0, offset * 2) + le(value) + hex.slice(offset * 2 + 8);
	}
	Exe.SetHex(phy, hex.match(/../g).join(' '));
	for (let n = 0; n < self.trampolines.length; ++n)
	{
		const index = self.trampolines[n][0], hook = self.hooks[index], original = self.checks[index].stock;
		const where = vir + length + n * 0x20;
		Exe.SetHex(phy + length + n * 0x20, (original + jump(where + original.length / 2, hook.va + original.length / 2)).match(/../g).join(' '));
	}
	for (const hook of self.hooks)
	{
		const code = jump(hook.va, vir + blob.exports[hook.entry]) + '90'.repeat(hook.size - 5);
		Exe.SetHex(Exe.Vir2Phy(hook.va), code.match(/../g).join(' '));
	}
	CACHE.put('CostumeAuraNativeEffects.v2', {base: vir, size: length + 0x100});
	return true;
};
CostumeAuraNativeEffects.validate = () => Exe.BuildDate === 20250716;
"""
    text = "\n".join(header) + "\n" + body
    for key, value in [
        ("blob", info),
        ("checks", checks),
        ("trampolines", TRAMPOLINES),
        ("hooks", [dict(va=va, size=n, entry=entry) for va, n, entry in HOOKS]),
    ]:
        text += "\n" + js_statement("CostumeAuraNativeEffects." + key, value) + "\n"
    raw = text.replace("\r\n", "\n").replace("\n", "\r\n").encode()
    if output is None:
        if TARGET.read_bytes() != raw:
            raise SystemExit("The rebuilt QJS differs from the shipped patch; use the original compiler or inspect a candidate with --output.")
        print("PASS: rebuilt QJS matches the shipped patch")
    else:
        # An explicit review output never overwrites the shipped patch.
        with output.open("xb") as stream:
            stream.write(raw)
        print(f"Wrote source rebuild candidate: {output}")
    print(json.dumps(dict(bytes=len(blob), exports=exports, relocations=len(relocs))))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("client", type=Path, help="Clean 2025-07-16 Ragexe build 175220998")
    ap.add_argument("--tool-dir", type=Path, help="Directory containing x86 MSVC cl.exe and link.exe")
    ap.add_argument("--output", type=Path, help="Write a new candidate; otherwise verify the shipped QJS")
    args = ap.parse_args()
    original = args.client.resolve(strict=True)
    if hashlib.sha256(original.read_bytes()).hexdigest() != CLIENT_SHA256:
        ap.error("the client must match the profiled 2025-07-16 build 175220998")
    compiler = shutil.which("cl.exe")
    if args.tool_dir is None and compiler is None:
        ap.error("run from an x86 Visual Studio developer prompt or supply --tool-dir")
    tool_dir = (args.tool_dir if args.tool_dir else Path(compiler).parent).resolve()
    if not all((tool_dir / name).is_file() for name in ("cl.exe", "link.exe")):
        ap.error("the tool directory must contain cl.exe and link.exe")
    with tempfile.TemporaryDirectory(prefix="warp-native-aura-") as folder:
        build(original, tool_dir, Path(folder), args.output)
