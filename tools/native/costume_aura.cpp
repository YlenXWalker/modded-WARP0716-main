// Copyright (c) 2026 Louis T Steinhil - Licensed under GNU GPL
// For more information, see LICENSE in the project root.

/**
 * Static native aura bridge for 2025-07-16 Ragexe.
 * Stock: effects 1326..1335 have no native factories.
 * Patched: reuse native level-99 geometry, per-instance colors and options.
 * Factory, effect and actor ownership remain with the native client.
 * Evidence: docs/costume-aura-replacement.md
 * Verifiers: tools/verify_costume_aura_native.py,
 *            tools/verify_costume_aura_options.py
 */
using uint8 = unsigned char;
using uint16 = unsigned short;
using uint32 = unsigned int;
extern "C" {
void CostumeAuraEntry() {
}
struct Configuration {
	uint32 factories;
	uint32 start;
	uint32 simple;
	uint32 apply;
	uint32 refresh;
};
__declspec(dllexport) Configuration CostumeAuraConfig = {};
}
using Initialize = bool (__thiscall*)(void*);
using Start = void (__thiscall*)(void*);
using Allocate = void* (__cdecl*)(uint32);
using Register = bool (__thiscall*)(void*, int, void*);
using Bitmap = void (__thiscall*)(void*, const char*);
using Option = bool (__cdecl*)(int);
using Create = void* (__cdecl*)();
using Apply = void (__thiscall*)(void*, int, bool);
using Refresh = void (__thiscall*)(void*, bool);
static uint32& field(void* p, int n) {
	return *reinterpret_cast<uint32*>(static_cast<uint8*>(p) + n);
}
static int aura_index(void* p) {
	return static_cast<int>(field(p, 4)) - 1326;
}
extern "C" __declspec(dllexport) void* __fastcall CostumeAuraCreate(void*, void*) {
	// Native /aura: TT_FULL_AURA_ON_OFF (106). Do not cache the setting.
	return reinterpret_cast<Create>(reinterpret_cast<Option>(0x0068EA70)(106) ? 0x00ABC660 : 0x00ABC6E0)();
}
static const uint32 factory_vtable[] = {0x00ABF270, reinterpret_cast<uint32>(&CostumeAuraCreate)};
struct Spec {
	const char* particle;
	uint16 r;
	uint16 g;
	uint16 b;
};
static const Spec specs[] = {
	{"effect\\pikapika_royal_guard_blue.tga", 60, 130, 255},
	{"effect\\pikapika_warlock_violet.tga", 175, 55, 230},
	{"effect\\pikapika_sorcerer_light_blue.tga", 60, 205, 255},
	{"effect\\pikapika_ranger_green.tga", 60, 205, 90},
	{"effect\\pikapika_minstrel_pink.tga", 255, 105, 185},
	{"effect\\pikapika_archbishop_white.tga", 255, 255, 255},
	{"effect\\pikapika_guillotine_cross_silver.tga", 185, 205, 220},
	{"effect\\pikapika_shadow_chaser_black.tga", 24, 16, 32},
	{"effect\\pikapika_mechanic_gold.tga", 255, 195, 50},
	{"effect\\pikapika_genetic_yellowgreen.tga", 190, 245, 55},
};

extern "C" __declspec(dllexport) bool __fastcall CostumeAuraFactories(void* manager, void*) {
	if (!reinterpret_cast<Initialize>(CostumeAuraConfig.factories)(manager))
		return false;
	for (int id = 1326; id <= 1335; ++id) {
		void* factory = reinterpret_cast<Allocate>(0x00DBBC4F)(4);
		if (!factory)
			return false;
		// Distinct factory objects retain the stock owning destructor. Reuse
		// only its class, never one shared pointer under ten owning map keys.
		field(factory, 0) = reinterpret_cast<uint32>(factory_vtable);
		if (!reinterpret_cast<Register>(0x00AD4AF0)(manager, id, factory))
			return false;
	}
	return true;
}

static void paint(void* parent, int list, const char* texture, uint16 r, uint16 g, uint16 b) {
	auto begin = reinterpret_cast<void**>(field(parent, list));
	auto end = reinterpret_cast<void**>(field(parent, list + 4));
	for (int n = 0; begin != end && n < 128; ++n, ++begin) {
		void* prim = *begin;
		if (!prim)
			continue;
		reinterpret_cast<Bitmap>(0x00ADA4E0)(prim, texture);
		auto color = reinterpret_cast<uint16*>(static_cast<uint8*>(prim) + 0x3C);
		color[0] = r;
		color[1] = g;
		color[2] = b;
		// Alpha, animation, topology, blend flags and world depth stay native.
	}
}

extern "C" __declspec(dllexport) void __fastcall CostumeAuraStart(void* parent, void*) {
	reinterpret_cast<Start>(CostumeAuraConfig.start)(parent);
	int choice = aura_index(parent);
	if (choice < 0 || choice >= 10)
		return;
	const Spec& spec = specs[choice];
	paint(parent, 0xE4, spec.particle, 255, 255, 255);
	paint(parent, 0xF0, "effect\\ring_white.tga", spec.r, spec.g, spec.b);
}

extern "C" __declspec(dllexport) bool __fastcall CostumeAuraIsLevel99(void* parent, void*) {
	return field(parent, 4) == 200 || static_cast<uint32>(aura_index(parent)) < 10;
}

extern "C" __declspec(dllexport) void __fastcall CostumeAuraSimpleStart(void* parent, void*) {
	reinterpret_cast<Start>(CostumeAuraConfig.simple)(parent);
	int choice = aura_index(parent);
	if (choice < 0 || choice >= 10)
		return;
	const Spec& spec = specs[choice];
	// Stock reduced aura: 16 whitelight primitives, including native fading.
	paint(parent, 0x18C, "effect\\whitelight.tga", spec.r, spec.g, spec.b);
}

extern "C" __declspec(dllexport) void __fastcall CostumeAuraApply(void* actor, void*, int effect, bool enabled) {
	// CActor's Lua-native effect route receives 2450 + HatEffectID.
	// /aura2 is TT_HIDE_AURA_ON_OFF (107), with true meaning hidden.
	if (static_cast<uint32>(effect - 2542) < 10 && enabled)
		enabled = !reinterpret_cast<Option>(0x0068EA70)(107);
	reinterpret_cast<Apply>(CostumeAuraConfig.apply)(actor, effect, enabled);
}

static bool owns(void* actor, int effect) {
	uint32 head = field(actor, 0x3FC);
	if (!head)
		return false;
	uint32 node = field(reinterpret_cast<void*>(head), 4);
	while (node != head) {
		int key = static_cast<int>(field(reinterpret_cast<void*>(node), 0x10));
		if (key == effect)
			return true;
		node = field(reinterpret_cast<void*>(node), effect < key ? 0 : 8);
	}
	return false;
}

static void refresh_actor(void* actor) {
	if (!actor)
		return;
	for (int effect = 2542; effect <= 2551; ++effect) {
		if (!owns(actor, effect))
			continue;
		// This visual operation does not modify the persistent equipment set.
		reinterpret_cast<Apply>(0x00C41BA0)(actor, effect, false);
		reinterpret_cast<Apply>(0x00C41BA0)(actor, effect, true);
	}
}

extern "C" __declspec(dllexport) void __fastcall CostumeAuraRefresh(void* mode, void*, bool self_only) {
	reinterpret_cast<Refresh>(CostumeAuraConfig.refresh)(mode, self_only);
	void* world = reinterpret_cast<void*>(field(mode, 0xCC));
	if (!world)
		return;
	void* self = reinterpret_cast<void*>(field(world, 0x2C));
	refresh_actor(self);
	if (self_only)
		return;
	uint32 head = field(world, 0x10);
	if (!head)
		return;
	for (uint32 node = field(reinterpret_cast<void*>(head), 0); node != head;
		 node = field(reinterpret_cast<void*>(node), 0)) {
		void* actor = reinterpret_cast<void*>(field(reinterpret_cast<void*>(node), 8));
		if (actor != self) refresh_actor(actor);
	}
}
