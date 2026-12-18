#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(".")
APP = ROOT / "app"
SERVICE = APP / "src/main/java/com/expressive/keyboard/KeyboardService.kt"
LANGUAGES = APP / "src/main/java/com/expressive/keyboard/Languages.kt"
SETTINGS = APP / "src/main/java/com/expressive/keyboard/KeyboardSettings.kt"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    content = path.read_text(encoding="utf-8")
    count = content.count(old)
    if count != 1:
        raise SystemExit(
            f"Integration safety check failed for {label}: expected 1 anchor, found {count} in {path}"
        )
    path.write_text(content.replace(old, new, 1), encoding="utf-8")


def remove_between_once(path: Path, start: str, end: str, label: str) -> None:
    content = path.read_text(encoding="utf-8")
    if content.count(start) != 1 or content.count(end) != 1:
        raise SystemExit(f"Integration safety check failed for {label}: range anchors are not unique in {path}")
    begin = content.index(start)
    finish = content.index(end, begin + len(start))
    if finish <= begin:
        raise SystemExit(f"Integration safety check failed for {label}: end anchor precedes start in {path}")
    path.write_text(content[:begin] + content[finish:], encoding="utf-8")


def replace_expected(path: Path, old: str, new: str, expected: int, label: str) -> None:
    content = path.read_text(encoding="utf-8")
    count = content.count(old)
    if count != expected:
        raise SystemExit(f"Integration safety check failed for {label}: expected {expected} anchors, found {count} in {path}")
    path.write_text(content.replace(old, new), encoding="utf-8")


replace_once(
    ROOT / "build.gradle.kts",
    r'''    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
''',
    r'''    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
    id("org.jetbrains.kotlin.jvm") version "2.0.21" apply false
''',
    "register Kotlin/JVM plugin",
)
replace_once(
    ROOT / "settings.gradle.kts",
    'include(":app")',
    'include(":app", ":telexcore")',
    "include telexcore module",
)
replace_once(
    APP / "build.gradle.kts",
    r'''dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2025.06.00")''',
    r'''dependencies {
    implementation(project(":telexcore"))

    val composeBom = platform("androidx.compose:compose-bom:2025.06.00")''',
    "add Telex engine dependency",
)

replace_once(
    LANGUAGES,
    r'''    fun enabled(settings: KeyboardSettings): List<KeyboardLanguage> {
        applyUserLayouts(settings.langLayouts)
        return settings.languages.split(',').map { it.trim() }.filter { it.isNotEmpty() }.distinct().mapNotNull(::byId)
            .ifEmpty { listOf(RU, EN).map(::withUser) }
    }''',
    r'''    fun enabled(settings: KeyboardSettings): List<KeyboardLanguage> {
        applyUserLayouts(settings.langLayouts)
        val requested = settings.languages.split(',').map { it.trim() }
            .filter { it == "en" || it == "vi" }.distinct().toMutableList()
        listOf("en", "vi").forEach { if (it !in requested) requested += it }
        return requested.mapNotNull(::byId).map(::withUser)
    }''',
    "restrict selectable languages",
)
replace_once(
    SETTINGS,
    'val languages: String = "ru,en"',
    'val languages: String = "en,vi"',
    "default keyboard languages",
)
replace_once(
    SETTINGS,
    'p.getString("languages", "ru,en")',
    'p.getString("languages", "en,vi")',
    "persisted keyboard language fallback",
)

replace_once(
    SERVICE,
    "package com.expressive.keyboard\n",
    "package com.expressive.keyboard\n\nimport com.viettelex.telexcore.TelexAction\nimport com.viettelex.telexcore.TelexEngine\n",
    "import Telex engine",
)
replace_once(
    SERVICE,
    '    private var rawComposing = ""',
    '    private var rawComposing = ""\n    private var telexEngine = newTelexEngine()',
    "create IME Telex state",
)
replace_once(
    SERVICE,
    "    private fun composeRaw(c: Composer, raw: String): String = when (c) {",
    r'''    private fun newTelexEngine(): TelexEngine = TelexEngine().apply {
        contextualEnglish = true
        englishWordRestore = true
    }

    private fun resetTelexEngine() {
        telexEngine = newTelexEngine()
    }

    private fun composeRaw(c: Composer, raw: String): String = when (c) {''',
    "configure mixed-language Telex",
)
replace_once(
    SERVICE,
    "        Composer.TELEX -> Telex.compose(raw)",
    "        Composer.TELEX -> if (raw == telexEngine.rawKeystrokes) telexEngine.composed else Telex.compose(raw)",
    "use stateful Telex output",
)

replace_once(
    SERVICE,
    r'''        if (flags.directTyping || (!flags.suggestions && (comp == Composer.NONE || Cjk.isCjk(comp)))) {
            icCommit(ic, composing + text)''',
    r'''        if (flags.directTyping || (!flags.suggestions && (comp == Composer.NONE || Cjk.isCjk(comp)))) {
            if (comp == Composer.TELEX) {
                rawComposing = ""
                resetTelexEngine()
            }
            icCommit(ic, composing + text)''',
    "direct-typing reset",
)
replace_once(
    SERVICE,
    r'''        if (glideWord && composing.isNotEmpty() && (compoundLetter || ch?.isLetter() == true)) {
            learn(lastCommittedWord, composing)
            lastCommittedWord = composing
            icCommit(ic, "$composing ")
        }''',
    r'''        if (glideWord && composing.isNotEmpty() && (compoundLetter || ch?.isLetter() == true)) {
            val word = if (comp == Composer.TELEX && rawComposing.isNotEmpty()) {
                telexEngine.commitText(autoRestore = true)
            } else composing
            if (comp == Composer.TELEX) {
                rawComposing = ""
                telexEngine.noteBoundaryCharacter(' ')
            }
            if (word.isNotEmpty()) {
                learn(lastCommittedWord, word)
                lastCommittedWord = word
            }
            icCommit(ic, "$word ")
        }''',
    "glide word boundary",
)
replace_once(
    SERVICE,
    "        if (compoundLetter || phoneticSign || ",
    r'''        if (comp == Composer.TELEX && ch != null && (ch == '\'' || ch == '-') && composing.isNotEmpty()) {
            commitWithBoundary(ic, text)
            return
        }
        if (compoundLetter || phoneticSign || ''',
    "Telex apostrophe and hyphen boundary",
)
replace_once(
    SERVICE,
    r'''            if (comp != Composer.NONE) {
                // слово собирается из нажатых клавиш: ㅎㅏㄴ → 한, tieengs → tiếng
                if (composeRaw(comp, rawComposing) != composing) rawComposing = composing
                rawComposing += text
                icSetComposing(ic, composeRaw(comp, rawComposing))
            } else {''',
    r'''            if (comp != Composer.NONE) {
                if (comp == Composer.TELEX) {
                    if (telexEngine.rawKeystrokes != rawComposing || telexEngine.composed != composing) {
                        val replay = rawComposing
                        resetTelexEngine()
                        replay.forEach { telexEngine.feed(it) }
                    }
                    var passthrough = false
                    text.forEach { if (telexEngine.feed(it) == TelexAction.Passthrough) passthrough = true }
                    if (passthrough) {
                        val prefix = telexEngine.commitText(autoRestore = false)
                        icCommit(ic, prefix + text)
                        rawComposing = ""
                        resetTelexEngine()
                        schedulePredictions()
                        return
                    }
                    rawComposing = telexEngine.rawKeystrokes
                    icSetComposing(ic, telexEngine.composed)
                } else {
                    if (composeRaw(comp, rawComposing) != composing) rawComposing = composing
                    rawComposing += text
                    icSetComposing(ic, composeRaw(comp, rawComposing))
                }
            } else {''',
    "feed Telex keystrokes",
)
replace_once(
    SERVICE,
    r'''    private fun commitWithBoundary(ic: InputConnection, suffix: String) {
        if (suffix.isNotBlank()) tokenHasSymbol = true''',
    r'''    private fun commitWithBoundary(ic: InputConnection, suffix: String) {
        if (suffix.isNotBlank()) tokenHasSymbol = true
        if (kb.language.composer == Composer.TELEX && rawComposing.isNotEmpty()) {
            val boundary = suffix.firstOrNull() ?: '\u0000'
            val word = telexEngine.commitText(autoRestore = true, boundary = boundary)
            icCommit(ic, word + suffix)
            if (word.isNotEmpty()) {
                learn(lastCommittedWord, word)
                lastCommittedWord = word
            }
            rawComposing = ""
            suffix.forEach { telexEngine.noteBoundaryCharacter(it) }
            undo = null
            autoSpace = false
            if (suffix.firstOrNull()?.let { it in ".!?" } == true) requestAutoCap()
            schedulePredictions()
            return
        }''',
    "Telex commit at boundaries",
)
replace_once(
    SERVICE,
    "            if (comp != Composer.NONE && rawComposing.isNotEmpty() && composeRaw(comp, rawComposing) == composing) {",
    r'''            if (comp == Composer.TELEX && rawComposing.isNotEmpty()) {
                if (telexEngine.rawKeystrokes != rawComposing) {
                    val replay = rawComposing
                    resetTelexEngine()
                    replay.forEach { telexEngine.feed(it) }
                }
                telexEngine.backspace()
                rawComposing = telexEngine.rawKeystrokes
                val current = telexEngine.composed
                if (current.isEmpty()) icCommit(ic, "") else icSetComposing(ic, current)
                schedulePredictions()
                return
            }
            if (comp != Composer.NONE && rawComposing.isNotEmpty() && composeRaw(comp, rawComposing) == composing) {''',
    "Telex backspace",
)
replace_once(
    SERVICE,
    r'''        if (composing.isNotEmpty()) {
            ic.finishComposingText()
            composing = ""
            composingStart = -1
        }
        ic.deleteSurroundingText(t.length, 0)''',
    r'''        if (composing.isNotEmpty()) finishComposing(ic)
        ic.deleteSurroundingText(t.length, 0)''',
    "shortcut finalization",
)

replace_once(
    SERVICE,
    r'''    private fun finishComposing(ic: InputConnection) {
        if (composing.isEmpty()) return
        learn(lastCommittedWord, composing)
        ic.finishComposingText()
        composing = ""
        composingStart = -1
    }''',
    r'''    private fun finishComposing(ic: InputConnection) {
        if (composing.isEmpty()) return
        if (kb.language.composer == Composer.TELEX && rawComposing.isNotEmpty()) {
            val word = telexEngine.commitText(autoRestore = true)
            rawComposing = ""
            icCommit(ic, word)
            if (word.isNotEmpty()) {
                learn(lastCommittedWord, word)
                lastCommittedWord = word
            }
            telexEngine.resetContext()
            return
        }
        learn(lastCommittedWord, composing)
        ic.finishComposingText()
        composing = ""
        composingStart = -1
    }''',
    "finish Telex composition",
)
replace_once(
    SERVICE,
    r'''        currentInputConnection?.let { ic ->
            if (composing.isNotEmpty()) {
                learn(lastCommittedWord, composing)
                lastCommittedWord = composing
                ic.finishComposingText()
                composing = ""
                composingStart = -1
            }
        }
        rawComposing = ""
        undo = null
        if (kb.language == lang) return''',
    r'''        currentInputConnection?.let { ic ->
            if (composing.isNotEmpty()) finishComposing(ic)
        }
        rawComposing = ""
        undo = null
        if (kb.language == lang) return
        resetTelexEngine()''',
    "language switch finalization",
)
replace_once(
    SERVICE,
    r'''        if (composing.isNotEmpty()) {
            // Enter тоже исправляет последнее слово — как пробел: в чатах сообщение уходит по Enter без пробела в конце''',
    r'''        if (kb.language.composer == Composer.TELEX && rawComposing.isNotEmpty()) {
            val word = telexEngine.commitText(autoRestore = true)
            icCommit(ic, word)
            if (word.isNotEmpty()) {
                learn(lastCommittedWord, word)
                lastCommittedWord = word
            }
            rawComposing = ""
            telexEngine.noteBoundaryCharacter('\n')
        } else if (composing.isNotEmpty()) {
            // Enter тоже исправляет последнее слово — как пробел: в чатах сообщение уходит по Enter без пробела в конце''',
    "Telex Enter finalization",
)
replace_once(
    SERVICE,
    r'''        val word = composing
        if (word.isNotEmpty()) {
            learn(lastCommittedWord, word)
            lastCommittedWord = word
        }
        val committed = icCommit(ic, word + text)''',
    r'''        val isTelex = kb.language.composer == Composer.TELEX && rawComposing.isNotEmpty()
        val word = if (isTelex) telexEngine.commitText(autoRestore = true) else composing
        if (isTelex) rawComposing = ""
        if (word.isNotEmpty()) {
            learn(lastCommittedWord, word)
            lastCommittedWord = word
        }
        val committed = icCommit(ic, word + text)''',
    "text insertion finalization",
)

replace_once(
    SERVICE,
    "        super.onFinishInputView(finishingInput)\n",
    "        super.onFinishInputView(finishingInput)\n        currentInputConnection?.let { if (composing.isNotEmpty()) finishComposing(it) }\n",
    "finish view commits composition",
)
replace_once(
    SERVICE,
    r'''        rawComposing = ""
        undo = null
        autoSpace = false
        // «Отменить» правку ИИ относится только к этому полю и этому показу клавиатуры''',
    r'''        rawComposing = ""
        resetTelexEngine()
        undo = null
        autoSpace = false
        // «Отменить» правку ИИ относится только к этому полю и этому показу клавиатуры''',
    "finish view engine reset",
)
replace_once(
    SERVICE,
    r'''        rawComposing = ""
        undo = null
        autoSpace = false
        lastActionWasSpace = false
        lastCommittedWord = ""''',
    r'''        rawComposing = ""
        resetTelexEngine()
        undo = null
        autoSpace = false
        lastActionWasSpace = false
        lastCommittedWord = ""''',
    "new input engine reset",
)
replace_once(
    SERVICE,
    r'''        rawComposing = ""
        undo = null
        autoSpace = false
        tapWord = null''',
    r'''        rawComposing = ""
        resetTelexEngine()
        undo = null
        autoSpace = false
        tapWord = null''',
    "recovery engine reset",
)

test_path = APP / "src/test/java/com/expressive/keyboard/VietTelexIntegrationTest.kt"
test_path.parent.mkdir(parents=True, exist_ok=True)
test_path.write_text(r'''package com.expressive.keyboard

import com.viettelex.telexcore.TelexEngine
import org.junit.Assert.assertEquals
import org.junit.Test

class VietTelexIntegrationTest {
    @Test
    fun telexComposesVietnamese() {
        val engine = TelexEngine()
        "tieengs".forEach { engine.feed(it) }
        assertEquals("tiếng", engine.commitText(autoRestore = true))
    }

    @Test
    fun plainEnglishIsRestoredAtWordBoundary() {
        val engine = TelexEngine().apply { contextualEnglish = true }
        "hello".forEach { engine.feed(it) }
        assertEquals("hello", engine.commitText(autoRestore = true, boundary = ' '))
    }

    @Test
    fun keyboardExposesOnlyEnglishAndVietnamese() {
        val settings = KeyboardSettings(languages = "ru,en,fr")
        assertEquals(listOf("en", "vi"), Languages.enabled(settings).map { it.id })
    }
}
''', encoding="utf-8")

(ROOT / "THIRD_PARTY_NOTICES.md").write_text(
    """# Third-party source notices

- Expressive Keyboard base: https://github.com/kotlalipopus/Expressive-Keyboard
  Its original MIT license is retained in LICENSE.
- VietTelex engine: https://github.com/ptrinh/VietTelex
  Its engine module is copied into telexcore/ and its MIT license is retained
  in telexcore/LICENSE-VietTelex.txt.

Pinned upstream snapshots are recorded in .github/workflows/keyboardlab-baseline.yml.
""",
    encoding="utf-8",
)

# Generate the app's offline Vietnamese suggestion dictionary from VietTelex's
# compact VNL2 lexicon. The binary itself is not shipped in the APK.
import os
import shutil
import struct

viettelex_root = Path(os.environ.get("VIETTELEX_SOURCE", ""))
lexicon_path = viettelex_root / "android/app/src/main/assets/vnlexicon.bin"
if not lexicon_path.is_file():
    raise SystemExit(f"Missing upstream Vietnamese lexicon: {lexicon_path}")

blob = lexicon_path.read_bytes()
if blob[:4] != b"VNL2":
    raise SystemExit("Unexpected VietTelex lexicon magic")

version, word_count, section_count = struct.unpack_from("<III", blob, 4)
if section_count != 6 or word_count < 5000:
    raise SystemExit(
        f"Unexpected VNL2 header: version={version}, words={word_count}, sections={section_count}"
    )

sections = [struct.unpack_from("<II", blob, 16 + index * 8) for index in range(section_count)]
display_offset, display_length = sections[1]
display_offsets_offset, display_offsets_length = sections[4]
frequency_offset, frequency_length = sections[5]

if display_offsets_length < (word_count + 1) * 4 or frequency_length < word_count:
    raise SystemExit("VNL2 display or frequency section is truncated")

vietnamese_words = []
seen_words = set()
for index in range(word_count):
    start = struct.unpack_from("<I", blob, display_offsets_offset + index * 4)[0]
    end = struct.unpack_from("<I", blob, display_offsets_offset + (index + 1) * 4)[0]
    if end < start or end > display_length:
        raise SystemExit(f"Invalid VNL2 display offset at word {index}")
    word = blob[display_offset + start:display_offset + end].decode("utf-8").strip()
    if word and word not in seen_words:
        seen_words.add(word)
        frequency = blob[frequency_offset + index]
        vietnamese_words.append((frequency, word))

vietnamese_words.sort(key=lambda item: (-item[0], item[1]))
if len(vietnamese_words) < 5000 or not any(word.lower() == "tiếng" for _, word in vietnamese_words):
    raise SystemExit("Generated Vietnamese dictionary failed its sanity checks")

dictionary_dir = APP / "src/main/assets/dict"
dictionary_dir.mkdir(parents=True, exist_ok=True)
(dictionary_dir / "vi.txt").write_text(
    "\n".join(word for _, word in vietnamese_words) + "\n",
    encoding="utf-8",
)
print(f"Generated offline Vietnamese dictionary: {len(vietnamese_words)} words")

# Keep the upstream dictionaries available to JVM regression tests without
# packaging unsupported languages into the installed application.
test_dictionary_dir = APP / "src/test/resources/dict"
if test_dictionary_dir.exists():
    shutil.rmtree(test_dictionary_dir)
shutil.copytree(dictionary_dir, test_dictionary_dir)

test_sources = APP / "src/test/java/com/expressive/keyboard"
for test_file in test_sources.glob("*.kt"):
    source = test_file.read_text(encoding="utf-8")
    updated = source.replace(
        "src/main/assets/dict/",
        "src/test/resources/dict/",
    )
    if updated != source:
        test_file.write_text(updated, encoding="utf-8")

# Keep only dictionaries needed by the two supported layouts.
for item in dictionary_dir.iterdir():
    if not item.name.startswith(("en", "vi")):
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()

replace_once(
    SETTINGS,
    "val dictAutoDownload: Boolean = true",
    "val dictAutoDownload: Boolean = false",
    "disable automatic dictionary downloads by default",
)
replace_once(
    SETTINGS,
    'dictAutoDownload = p.getBoolean("dict_auto_download", true)',
    'dictAutoDownload = p.getBoolean("dict_auto_download", false)',
    "offline dictionary preference default",
)
replace_once(
    SETTINGS,
    'ifBlank { "ru,en" } ?: "ru,en"',
    'ifBlank { "en,vi" } ?: "en,vi"',
    "legacy language preference fallback",
)



# Remove video backgrounds while preserving static photo backgrounds and their
# crop, zoom, position, dimming, and blur controls.
KEYBOARD_DIR = APP / "src/main/java/com/expressive/keyboard"
APPEARANCE = KEYBOARD_DIR / "SettingsAppearance.kt"
KEY_UI = KEYBOARD_DIR / "KeyboardUi.kt"
KEY_PALETTE = KEYBOARD_DIR / "KeyPalette.kt"
THEME_UI = KEYBOARD_DIR / "ThemeUi.kt"
SETTINGS_COMPONENTS = KEYBOARD_DIR / "SettingsComponents.kt"
VIDEO_IMPL = KEYBOARD_DIR / "KeyboardVideo.kt"

replace_once(
    KEY_PALETTE,
    "fun rememberBackgroundBitmap(version: Long, video: Boolean = false, fileName: String = KeyboardPrefs.BG_IMAGE_FILENAME): ImageBitmap? {",
    "fun rememberBackgroundBitmap(version: Long, fileName: String = KeyboardPrefs.BG_IMAGE_FILENAME): ImageBitmap? {",
    "make background bitmap loader image-only",
)
replace_once(
    KEY_PALETTE,
    "val state = androidx.compose.runtime.key(version, video, fileName) { produceState<ImageBitmap?>(null) {",
    "val state = androidx.compose.runtime.key(version, fileName) { produceState<ImageBitmap?>(null) {",
    "remove video from background bitmap cache key",
)
replace_once(
    KEY_PALETTE,
    "                if (video) return@runCatching readBackgroundVideoFrame(context)\n",
    "",
    "remove video frame decoder call",
)
replace_expected(
    THEME_UI,
    "rememberBackgroundBitmap(settings.bgImageVersion, settings.hasBackgroundVideo)",
    "rememberBackgroundBitmap(settings.bgImageVersion)",
    2,
    "update theme image previews",
)
replace_once(
    SETTINGS_COMPONENTS,
    "rememberBackgroundBitmap(settings.bgImageVersion, settings.hasBackgroundVideo)",
    "rememberBackgroundBitmap(settings.bgImageVersion)",
    "update style preview background",
)
replace_once(
    SETTINGS,
    "    val bgIsVideo: Boolean = false,\n",
    "",
    "remove video background preference field",
)
replace_once(
    SETTINGS,
    "    val hasBackgroundVideo: Boolean get() = hasBackgroundImage && bgIsVideo\n",
    "",
    "remove video background state property",
)
replace_once(
    SETTINGS,
    '            bgIsVideo = p.getBoolean("bg_is_video", false),\n',
    "",
    "remove video background preference loading",
)
replace_once(
    SETTINGS,
    "    fun setBackgroundImage(context: Context, video: Boolean) {\n        edit(context) {\n            putLong(\"bg_image_version\", System.currentTimeMillis())\n            putBoolean(\"bg_is_video\", video)\n        }\n        File(context.filesDir, if (video) BG_IMAGE_FILENAME else BG_VIDEO_FILENAME).delete()\n    }",
    "    fun setBackgroundImage(context: Context) {\n        edit(context) {\n            putLong(\"bg_image_version\", System.currentTimeMillis())\n            remove(\"bg_is_video\")\n        }\n        File(context.filesDir, BG_VIDEO_FILENAME).delete()\n    }",
    "make background selection image-only",
)
replace_once(
    APPEARANCE,
    """                    when {
                        type?.startsWith("video/") != true && importBackground(context, uri) -> {
                            KeyboardPrefs.setBackgroundImage(context, video = false)
                            true
                        }
                        type?.startsWith("image/") != true && importBackgroundVideo(context, uri) -> {
                            KeyboardPrefs.setBackgroundImage(context, video = true)
                            true
                        }
                        else -> false
                    }""",
    '                    type?.startsWith("image/") == true && importBackground(context, uri)',
    "accept static images only for keyboard background",
)
replace_once(
    APPEARANCE,
    'tr("Не удалось открыть фото или видео")',
    'tr("Не удалось открыть фото")',
    "image-only background error message",
)
replace_once(
    APPEARANCE,
    '"Фото или видео из галереи"',
    '"Фото из галереи"',
    "image-only background picker subtitle",
)
replace_once(
    APPEARANCE,
    'bgLauncher.launch(arrayOf("image/*", "video/*"))',
    'bgLauncher.launch(arrayOf("image/*"))',
    "image-only background picker filter",
)
replace_once(
    APPEARANCE,
    "                val video = settings.hasBackgroundVideo\n                val image = if (video) null else rememberBackgroundBitmap(settings.bgImageVersion)\n                if (video || image != null) {",
    "                val image = rememberBackgroundBitmap(settings.bgImageVersion)\n                if (image != null) {",
    "remove video preview state",
)
replace_once(
    APPEARANCE,
    "                        if (video) KeyboardVideo(settings, Modifier.matchParentSize(), alpha)\n                        else if (image != null) KeyboardPhoto(image, settings, Modifier.matchParentSize(), alpha)",
    "                        KeyboardPhoto(image, settings, Modifier.matchParentSize(), alpha)",
    "render static photo preview",
)
replace_once(
    APPEARANCE,
    """                if (!video) {
                    ToggleItem(Icons.Rounded.BlurOn, "Статическое размытие фото", null, settings.staticPhotoBlur) {
                        KeyboardPrefs.edit(context) { putBoolean("static_photo_blur", it) }
                    }
                }
                if (!video && (settings.staticPhotoBlur || Build.VERSION.SDK_INT >= Build.VERSION_CODES.S)) {""",
    """                ToggleItem(Icons.Rounded.BlurOn, "Статическое размытие фото", null, settings.staticPhotoBlur) {
                    KeyboardPrefs.edit(context) { putBoolean("static_photo_blur", it) }
                }
                if (settings.staticPhotoBlur || Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {""",
    "preserve photo blur controls without video branches",
)
replace_once(
    KEY_UI,
    "                bgIsVideo = false,\n",
    "",
    "remove embedded preview video preference",
)
replace_once(
    KEY_UI,
    """        val video = !embedded && settings.hasBackgroundVideo
        val image = if (!embedded && settings.hasBackgroundImage && (!video || skin?.usesGlass == true)) {
            rememberBackgroundBitmap(settings.bgImageVersion, video)
        } else null
        val hasMedia = video || image != null""",
    """        val image = if (!embedded && settings.hasBackgroundImage) {
            rememberBackgroundBitmap(settings.bgImageVersion)
        } else null
        val hasMedia = image != null""",
    "render only image background in keyboard",
)
replace_once(
    KEY_UI,
    "                            if (video) KeyboardVideo(settings, Modifier.matchParentSize(), bgAlpha)\n                            else if (image != null) KeyboardPhoto(image, settings, Modifier.matchParentSize(), bgAlpha)",
    "                            if (image != null) KeyboardPhoto(image, settings, Modifier.matchParentSize(), bgAlpha)",
    "remove video player from keyboard background",
)
if VIDEO_IMPL.exists():
    VIDEO_IMPL.unlink()

video_tools = ROOT / "tools/video"
if video_tools.exists():
    shutil.rmtree(video_tools)

print("Offline bilingual dictionary and data pruning applied.")


print("KeyboardLab integration patches applied successfully.")
