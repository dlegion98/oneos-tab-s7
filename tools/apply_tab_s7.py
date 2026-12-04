#!/usr/bin/env python3
"""Adds the Galaxy Tab S7 (One UI 9 port) to a fresh OneOS checkout.

Usage: apply_tab_s7.py <OneOS checkout> <owner/repo for app updates> [revision]

revision (REVISION in this repository): this build's own fixes on top of an upstream release. The app's
versionCode becomes upstream x 10 + revision and its versionName gets ".<revision>", so a fix reaches the
tablet as an update between OneOS releases and the next OneOS release is still newer.

Each edit finds its place by structure, not line numbers, so it keeps working as upstream adds
devices. If upstream changes something this relies on, it stops with a clear message instead of
guessing. The generated docs (devices.json, download-images.md) are refreshed by the build after.
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
REPO = sys.argv[2] if len(sys.argv) > 2 else ""
REV = int(sys.argv[3]) if len(sys.argv) > 3 else 0
if not 0 <= REV <= 9:
    sys.exit("apply_tab_s7: revision must be 0-9")
M = ROOT / "app-android/core/model/src/main/kotlin/com/fahadali/oneos/core/model"
T = ROOT / "app-android/core/model/src/test/kotlin/com/fahadali/oneos/core/model"
ROOTSH = ROOT / "app-android/app/src/full/assets/root/oneos_root.sh"

# What the tablet's port reports (getprop of 2026-12-03).
MODEL, CODENAME, SOC = "SM-X810", "gts9pwifi", "SM8250"
PID = "tab-s7-port"


def fail(msg):
    sys.exit(f"apply_tab_s7: {msg}")


def edit(path, fn):
    text = path.read_text()
    new = fn(text)
    if new == text:
        fail(f"no change made to {path.relative_to(ROOT)}")
    path.write_text(new)


def one(pattern, text, where, flags=re.M | re.S):
    found = list(re.finditer(pattern, text, flags))
    if len(found) != 1:
        fail(f"{where}: expected one match for {pattern!r}, found {len(found)} (upstream changed this code)")
    return found[0]


def insert_before(text, m, s):
    return text[: m.start()] + s + text[m.start():]


def list_append(text, decl, item, where):
    """Appends item to the listOf(...) that starts at decl."""
    m = one(decl + r"\s*listOf\(", text, where)
    depth, i = 1, m.end()
    while depth:
        c = text[i]
        depth += c == "("
        depth -= c == ")"
        i += 1
    close = i - 1
    body = text[m.end():close]
    if body.rstrip().endswith(","):
        indent = re.search(r"\n([ \t]*)\S[^\n]*,\s*$", body).group(1)
        end = len(body.rstrip())
        return text[: m.end()] + body[:end] + f"\n{indent}{item}," + body[end:] + text[close:]
    return text[:close] + f", {item}" + text[close:]


if (M / "Profiles.kt").read_text().find(f'"{PID}"') >= 0:
    fail("this checkout already has the Tab S7 changes")

# 1. The profile
def profiles(t):
    m = one(r'^([ \t]*)const val ID_TAB_S9 = "tab-s9"\n', t, "Profiles ID_TAB_S9")
    t = t[: m.end()] + f'{m.group(1)}// Personal build: a Galaxy Tab S7 / S7 LTE (SM8250) on a One UI 9 port that reports a Tab S9+.\n{m.group(1)}const val ID_TAB_S7_PORT = "{PID}"\n' + t[m.end():]
    one(r"private fun olderVendor\(", t, "Profiles olderVendor()")
    one(r"\n[ \t]*val TAB_S9 = PhoneProfile\(", t, "Profiles TAB_S9")
    m = one(r"^([ \t]*)val TABLETS: List<PhoneProfile> =", t, "Profiles TABLETS")
    ind = m.group(1)
    # Above TABLETS' own doc comment, if it has one.
    doc = re.search(r"\n([ \t]*/\*\*(?:(?!\*/).)*\*/[ \t]*\n)$", t[: m.start()], re.S)
    if doc:
        m = re.compile(r"[ \t]*/\*\*", re.S).match(t, doc.start(1))
    t = insert_before(t, m, f'''{ind}/**
{ind} * Personal build (not upstream): a Galaxy Tab S7 LTE (SM-T875, gts7l, Snapdragon 865 SM8250 "kona") on a One UI 9
{ind} * port (Android 17, kernel 4.19) that reports itself as a Galaxy Tab S9+ ({MODEL}, {CODENAME}). The Tab S9's
{ind} * systems. The bootloader and vendor stay the Tab S7's: [CustomRomRule.isAllowedPort] lets it switch, reports stay off.
{ind} */
{ind}val TAB_S7_PORT = PhoneProfile(
{ind}    id = ID_TAB_S7_PORT, label = "Galaxy Tab S7 (One UI 9 port)", modelPrefix = "{MODEL}", codename = "{CODENAME}", socModel = "{SOC}",
{ind}    form = FormFactor.BAR, choices = TAB_S9.choices.map {{ it.copy(tested = false) }},
{ind}    notes = TAB_S9.notes + olderVendor("29 (Android 10)", "4.19"),
{ind})

''')
    t = list_append(t, r"val TABLETS: List<PhoneProfile> =", "TAB_S7_PORT", "Profiles TABLETS")
    t = list_append(t, r"val STABLE: List<PhoneProfile> =", "TAB_S7_PORT", "Profiles STABLE")
    return t
edit(M / "Profiles.kt", profiles)

# 2. The APK series that carries the tablets' sets
def series(t):
    m = one(r"Profiles\.ID_TAB_S9,[^\n]*\n", t, "ApkSeries tablets")
    ind = re.match(r"[ \t]*", t[t.rfind("\n", 0, m.start()) + 1:]).group(0)
    return t[: m.end()] + f"{ind}Profiles.ID_TAB_S7_PORT, // personal build\n" + t[m.end():]
edit(M / "ApkSeries.kt", series)

# 3. Let this one port switch; it still counts as a port, so reports stay off
def custom_rom(t):
    m = one(r"^([ \t]*)private fun finding\(reason: String", t, "CustomRom finding()")
    ind = m.group(1)
    one(r"fun samsungBootloader\(", t, "CustomRom samsungBootloader()")
    one(r"fun family\(", t, "CustomRom family()")
    one(r"fun code\(", t, "CustomRom code()")
    return insert_before(t, m, f'''{ind}/**
{ind} * Personal build: the one port allowed to switch, a Galaxy Tab S7 / S7 LTE (SM-T870, T875, T876, by the bootloader
{ind} * or vendor partition) on One UI as a Galaxy Tab S9+ ({MODEL}). [check] still calls it a port, so reports stay off.
{ind} */
{ind}fun isAllowedPort(s: Signals): Boolean {{
{ind}    if (s.oneUiRaw.isBlank() || family(code(s.model)) != "{MODEL.removeprefix('SM-')}") return false
{ind}    val vendor = code(s.vendorModel)
{ind}    val bl = s.bootloader.trim().uppercase()
{ind}    return TAB_S7.any {{ vendor.startsWith(it) || (samsungBootloader(bl) && bl.startsWith(it)) }}
{ind}}}

{ind}private val TAB_S7 = listOf("T870", "T875", "T876")

''')
edit(M / "CustomRom.kt", custom_rom)

def device_facts(t):
    m = one(r"val customRom: Finding\? get\(\) = CustomRomRule\.check\((CustomRomRule\.Signals\([^)]*\))\)", t, "DeviceFacts customRom")
    return t[: m.start()] + f"val customRom: Finding? get() = {m.group(1)}.let {{ sig ->\n        if (CustomRomRule.isAllowedPort(sig)) null else CustomRomRule.check(sig) // personal build: the Tab S7 port\n    }}" + t[m.end():]
edit(M / "DeviceFacts.kt", device_facts)

# 4. App updates come from this build's own GitHub releases
if REPO:
    def updates(t):
        for const in ("URL", "APK_PREFIX"):
            m = one(r'const val ' + const + r' = "https://github\.com/[^/"]+/[^/"]+/releases/', t, f"AppUpdate {const}")
            t = t[: m.start()] + f'const val {const} = "https://github.com/{REPO}/releases/' + t[m.end():]
        return t
    edit(M / "AppUpdate.kt", updates)
    # Its tests expect release links on the updates repository too.
    edit(T / "AppUpdateTest.kt", lambda t: t.replace("https://github.com/fahadalijaved/OneOS/releases/", f"https://github.com/{REPO}/releases/"))

# 5. The root script's own profile tables (copied from the Tab S9's, so new systems follow)
def root_sh(t):
    m = one(r'^([ \t]*)tab-s9\) echo "[^"]*" ;;\n', t, "oneos_root.sh profile_info")
    t = t[: m.end()] + f'{m.group(1)}{PID}) echo "{MODEL} {CODENAME} {SOC} bar" ;;\n' + t[m.end():]
    pairs = list(re.finditer(r'^([ \t]*)"tab-s9 ([^"]+)"\) echo (\S+) ;;\n', t, re.M))
    if not pairs:
        fail("oneos_root.sh: no Tab S9 system pairs")
    for p in reversed(pairs):
        t = t[: p.end()] + f'{p.group(1)}"{PID} {p.group(2)}") echo {p.group(3)} ;;\n' + t[p.end():]
    m = one(r'^(A17_ON_A16_PROFILES="[^"]*)"', t, "oneos_root.sh A17_ON_A16_PROFILES")
    if " tab-s9 " in m.group(1) + " ":
        t = t[: m.end(1)] + f" {PID}" + t[m.end(1):]
    return t
edit(ROOTSH, root_sh)

# 5b. The GPU memory map Android 17's system_server needs (it aborted 31 s into ColorOS on the Tab S7, kernel 4.19)
SNIP = Path(__file__).resolve().parent / "snippets"

def bpf_helper(t):
    m = one(r"^int main\(int argc, char \*\*argv\) \{\n", t, "oneos_bpf_ringbuf.c main()")
    t = insert_before(t, m, (SNIP / "bpf_helper.c").read_text())
    m = one(r'^([ \t]*)if \(argc >= 4 && strcmp\(argv\[1\], "alias"\) == 0\)', t, "oneos_bpf_ringbuf.c dispatch")
    ind = m.group(1)
    return insert_before(t, m, f'{ind}if (argc >= 3 && strcmp(argv[1], "map-info") == 0) return map_info(argv[2]);\n'
                         f'{ind}if (argc >= 6 && strcmp(argv[1], "hash-create") == 0)\n'
                         f'{ind}    return hash_create(argv[2], strtoul(argv[3], NULL, 0), strtoul(argv[4], NULL, 0), strtoul(argv[5], NULL, 0));\n')
edit(ROOT / "switcher/native/oneos_bpf_ringbuf.c", bpf_helper)

def after_block(t, start_pattern, where, snippet):
    m = one(start_pattern, t, where)
    end = t.find("\nfi\n", m.end())
    if end < 0:
        fail(f"{where}: end of block not found")
    end += len("\nfi\n")
    return t[:end] + snippet + t[end:]

edit(ROOT / "switcher/assets/guest_prepare.sh", lambda t: after_block(
    t, r'^rm -f "\$STAGE/bpf_l4s\.created"\n', "guest_prepare.sh L4S block", (SNIP / "guest_prepare.sh").read_text()))
edit(ROOT / "switcher/assets/return_to_oneui.sh", lambda t: after_block(
    t, r'^if \[ -f "\$S/bpf_l4s\.created" \]; then\n', "return_to_oneui.sh L4S block", (SNIP / "return_to_oneui.sh").read_text()))

# 5d. Smoother ColorOS and a working brightness slider on the Tab S7 (session a392d42d)
def guest_props(t):
    m = one(r'^    if \[ "\$\{ONEOS_GUEST_BLUR:-1\}" = 1 \]; then\n', t, "guest_props.sh blur override")
    return insert_before(t, m, (SNIP / "guest_props_tab_s7.sh").read_text())
edit(ROOT / "switcher/assets/guest_props.sh", guest_props)

def guest_start(t):
    m = one(r"^# The Galaxy Tab S9 FE only \(pull request #371, its Himax TDDI panel\)", t, "guest_start.sh brightness bridge")
    one(r'^if \[ \$BRIDGE = 1 \]; then\n', t, "guest_start.sh bridge start")
    return insert_before(t, m, (SNIP / "guest_start_tab_s7.sh").read_text())
edit(ROOT / "switcher/assets/guest_start.sh", guest_start)

# 5c. This build's own version: upstream x 10 + revision, name + ".<revision>"
if REV:
    def version(t):
        m = one(r"^([ \t]*versionCode = )(\d+)$", t, "build.gradle.kts versionCode")
        t = t[: m.start(2)] + str(int(m.group(2)) * 10 + REV) + t[m.end(2):]
        m = one(r'^([ \t]*versionName = ")([0-9.]+)"$', t, "build.gradle.kts versionName")
        return t[: m.end(2)] + f".{REV}" + t[m.end(2):]
    edit(ROOT / "app-android/app/build.gradle.kts", version)

# 6. Tests: counts that include every device, the full profile list, and the port rule
def profiles_test(t):
    m = one(r"\n            \),\n            Profiles\.BUILT_IN,\n", t, "ProfilesTest BUILT_IN list")
    t = t[: m.start()] + "\n                Profiles.TAB_S7_PORT, // personal build" + t[m.start():]
    m = one(r"assertEquals\((\d+), Profiles\.BUILT_IN\.count \{ it\.choice\(Images\.ID_ONEUI95\) != null \}\)", t, "ProfilesTest One UI 9.5 count")
    return t[: m.start(1)] + str(int(m.group(1)) + 1) + t[m.end(1):]
edit(T / "ProfilesTest.kt", profiles_test)

def plain_test(t):
    m = one(r"OneOS works on (\d+) Galaxy phones and tablets", t, "PlainTest device count")
    return t[: m.start(1)] + str(int(m.group(1)) + 1) + t[m.end(1):]
edit(T / "PlainTest.kt", plain_test)

def custom_rom_test(t):
    t = t.rstrip()
    if not t.endswith("}"):
        fail("CustomRomTest: unexpected end")
    for imp in ("assertFalse", "assertNull", "assertTrue"):
        if f"import org.junit.Assert.{imp}\n" not in t:
            t = t.replace("import org.junit.Assert.assertEquals\n", f"import org.junit.Assert.assertEquals\nimport org.junit.Assert.{imp}\n", 1)
    return t[:-1] + f'''
    /** Personal build: the Tab S7 on a One UI 9 port as a Tab S9+ may switch; nothing else does, and reports stay off. */
    @Test
    fun tabS7PortIsAllowedToSwitchButStillCountsAsAPort() {{
        val sig = CustomRomRule.Signals("{MODEL}", "T875XXS8DXH1", "SM-T875", "90000")
        assertEquals(CustomRomRule.R_PORT, CustomRomRule.check(sig)?.reason)
        assertTrue(CustomRomRule.isAllowedPort(sig))
        assertTrue(CustomRomRule.isAllowedPort(sig.copy(vendorModel = "")))
        assertTrue(CustomRomRule.isAllowedPort(sig.copy(bootloader = "T870XXU5DWF1", vendorModel = "SM-T870")))
        assertFalse(CustomRomRule.isAllowedPort(sig.copy(bootloader = "G986BXXSFHWB2", vendorModel = "SM-G986B")))
        assertFalse(CustomRomRule.isAllowedPort(sig.copy(model = "SM-S926B")))
        assertFalse(CustomRomRule.isAllowedPort(sig.copy(oneUiRaw = "")))
        assertNull(Fixtures.facts(model = "{MODEL}", device = "{CODENAME}").copy(bootloader = "T875XXS8DXH1", vendorModel = "SM-T875").customRom)
    }}
}}
'''
edit(T / "CustomRomTest.kt", custom_rom_test)

print("Tab S7 changes applied.")
