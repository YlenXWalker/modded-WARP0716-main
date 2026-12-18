# Community mods for WARP0716

Use a clean `2025-07-16_Ragexe_175220998_clientinfo.exe` and this repository's
WARP patcher. Open **Community Name and Item Mods** or **Community Costume
Auras** and select the features you need. These patches are not enabled by the
upstream recommended profile. No custom runtime DLL or game executable is
included by this release.

| Feature | WARP selection | What the server must provide |
| --- | --- | --- |
| Custom player name color | `CustomPlayerNameColor` | The `0x0BB7` player color from the paired server, which supports this feature with either name width. |
| Custom item color | `CustomColoredItemName` | Enable `feature.custom_item_color_packet` and configure item IDs and RGB values. |
| Custom enchant grade color | `CustomColoredItemName` and `CustomColoredEnchantGradeName` | Enable the server's item and grade color settings. Graded dropped items also use the optional floor-item grade setting. |
| Custom enchant grade name | `CustomEnchantGradeLabels` | No custom packet is required for labels alone. Edit `Inputs/enchant_grade.yml` before applying this patch. Grade numbers, not server label strings, govern matching. |
| 128-byte entity names | `CustomExtName` | A matching extended-name build of the server. This means at most 127 encoded bytes plus NUL, not 128 visible characters. Do not enable it on a stock-width server. |
| iRO-style item auras | `CostumeAuraReplacement` | Equip effects 100–109, already bound to Renewal costumes 20549–20558. The WARP selection automatically installs `CostumeAuraNativeEffects`; do not select that helper separately. |

The matching server and its setup instructions are in
[modded-rathena-master](https://github.com/YlenXWalker/modded-rathena-master).
Use [profiles/community_mods.yml](profiles/community_mods.yml) as a patch-list
example alongside your working connection profile. In WARP, build from the
clean input each time you change the patch set. Custom
grade coloring takes precedence over an item-ID color for the same item. The
client keeps the stock `[D]`, `[C]`, `[B]`, `[A]` labels unless you select the
label patch.

## Costume aura assets

Select **Costume auras replace the level aura (2025-07-16)** in WARP. If your
connection profile selects `CostumeAuraNativeEffects` on its own, replace that
selection with `CostumeAuraReplacement` and export from the clean executable.
The helper alone does not suppress and restore the ordinary level aura.

The patch uses the existing 2025 client data. Your legally obtained client
archives must provide `HatEffectIDs`/`HatEffectInfo` and the standard HatEffect
loader with the effective mapping 100–109 → native effects 1326–1335. Check any
higher-priority Lua overrides. It also expects `texture/effect/ring_white.tga`,
`texture/effect/whitelight.tga` for reduced detail, and the ten
`texture/effect/pikapika_*.tga` files named in
[`tools/native/costume_aura.cpp`](tools/native/costume_aura.cpp). The assets are
not redistributed here. The same costume-slot equip/unequip lifecycle restores
the normal level aura; `/aura` sets detail and `/aura2` controls visibility.

The native payload is shipped as part of the QJS patch. To rebuild it from
source, run `python tools/build_costume_aura_native.py <path-to-clean-client>
--output <new-candidate.qjs>` from an x86 Visual Studio developer prompt with
`pefile` installed. The command without `--output` checks for a byte-for-byte
match to the shipped patch. Different compiler versions can emit different
native code; do not substitute a rebuilt candidate without testing it.

## Validation

Run `python tools/verify_item_grade_color_contract.py --source-only` to check
the item/grade source contract. With `PyYAML` and `pefile` installed, run
`python tools/verify_community_exports.py <path-to-clean-client>` to export
and check the 2025 patch combinations in a temporary directory. The verifier
does not modify the input or keep patched executables. All 11 item/grade
selection orders and three release profiles passed the offline checks.
The shipped aura export also passed emulated checks for the ten native effect
factories, equip/unequip transitions and the stock display options.

Local in-game testing confirmed item colors, enchant grade labels and colors,
extended names, and costume auras on the paired setup. This does not confirm
every rendering surface, floor-drop case, or aura option in-game.

Test with a matching server before deployment: create/select/rename a long-name
character, check name colors after relogging, compare plain and graded copies
of an item in Inventory and Item Description, drop graded gear, and equip or
remove each aura with both display options. An EXE export is not a live gameplay
or visual test.

The transferred WARP patches retain their original authorship and license
headers. This release targets the profiled 2025-07-16 client, not 2026 builds.