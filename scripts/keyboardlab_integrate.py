#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(".")
APP = ROOT / "app"
SERVICE = APP / "src/main/java/com/expressive/keyboard/KeyboardService.kt"
KEY_VIEW = APP / "src/main/java/com/expressive/keyboard/KeyView.kt"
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
    APP / "build.gradle.kts",
    "        minSdk = 26\n",
    '        minSdk = 26\n        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"\n',
    "configure Android IME smoke tests",
)
replace_once(
    APP / "build.gradle.kts",
    '    testImplementation("junit:junit:4.13.2")\n',
    '    testImplementation("junit:junit:4.13.2")\n' +
    '    androidTestImplementation("androidx.test:runner:1.6.2")\n' +
    '    androidTestImplementation("androidx.test.ext:junit:1.2.1")\n' +
    '    androidTestImplementation("androidx.test.uiautomator:uiautomator:2.3.0")\n',
    "add Android IME instrumentation dependencies",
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
legacy_telex_marker = "\n// ----------------------------------------------------------------------------- Telex\n"
legacy_telex_source = LANGUAGES.read_text(encoding="utf-8")
if legacy_telex_source.count(legacy_telex_marker) != 1:
    raise SystemExit("Legacy Telex marker is missing or duplicated")
LANGUAGES.write_text(legacy_telex_source[:legacy_telex_source.index(legacy_telex_marker)].rstrip() + "\n", encoding="utf-8")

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
    "package com.expressive.keyboard\n\nimport com.viettelex.telexcore.TelexEngine\n",
    "import Telex engine",
)
replace_once(
    SERVICE,
    '    private var rawComposing = ""',
    '    private var rawComposing = ""\n    private var telexEngine = newTelexEngine()',
    "create IME Telex state",
)
replace_once(
    KEY_VIEW,
    "import androidx.compose.ui.platform.*\n",
    "import androidx.compose.ui.platform.*\nimport androidx.compose.ui.semantics.contentDescription\nimport androidx.compose.ui.semantics.semantics\n",
    "import keyboard accessibility semantics",
)
replace_once(
    KEY_VIEW,
    "    modifier = modifier\n            .layout {",
    r'''    modifier = modifier
            .semantics(mergeDescendants = true) {
                contentDescription = when (key.type) {
                    KeyType.BACKSPACE -> "Backspace"
                    KeyType.SHIFT -> "Shift"
                    KeyType.GLOBE -> "Switch language"
                    KeyType.STICKERS -> "Emoji"
                    KeyType.SPACE -> "Space"
                    KeyType.ENTER -> "Enter"
                    else -> label
                }
            }
            .layout {''',
    "expose keyboard key accessibility labels",
)

telex_input_path = APP / "src/main/java/com/expressive/keyboard/TelexInput.kt"
telex_input_path.write_text(r'''package com.expressive.keyboard

import com.viettelex.telexcore.TelexAction
import com.viettelex.telexcore.TelexEngine

/** Passthrough can also mean an unchanged key was consumed; detect acceptance from engine state. */
internal data class TelexFeedUpdate(val accepted: Boolean, val action: TelexAction, val composed: String)

internal fun feedTelexInput(engine: TelexEngine, text: String): TelexFeedUpdate {
    val before = engine.rawKeystrokes.length
    var action: TelexAction = TelexAction.None
    text.forEach { action = engine.feed(it) }
    return TelexFeedUpdate(engine.rawKeystrokes.length > before, action, engine.composed)
}
''', encoding="utf-8")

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
    "        Composer.TELEX -> error(\"Vietnamese input must use TelexEngine\")",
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
                    // Passthrough may mean this key was accepted unchanged ("m"), or not consumed
                    // (a non-ASCII long-press key). Check core state; never append an accepted key twice.
                    val update = feedTelexInput(telexEngine, text)
                    if (!update.accepted) {
                        val prefix = telexEngine.commitText(autoRestore = false)
                        icCommit(ic, prefix + text)
                        rawComposing = ""
                        resetTelexEngine()
                        schedulePredictions()
                        return
                    }
                    rawComposing = telexEngine.rawKeystrokes
                    icSetComposing(ic, update.composed)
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

legacy_telex_test = APP / "src/test/java/com/expressive/keyboard/TelexTest.kt"
if legacy_telex_test.exists():
    legacy_telex_test.unlink()

test_path = APP / "src/test/java/com/expressive/keyboard/VietTelexIntegrationTest.kt"
test_path.parent.mkdir(parents=True, exist_ok=True)
test_path.write_text(r'''package com.expressive.keyboard

import com.viettelex.telexcore.TelexAction
import com.viettelex.telexcore.TelexEngine
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class VietTelexIntegrationTest {
    @Test
    fun unchangedAsciiKeyIsAcceptedOnce() {
        val engine = TelexEngine()
        val update = feedTelexInput(engine, "m")
        assertTrue(update.accepted)
        assertEquals(TelexAction.Passthrough, update.action)
        assertEquals("m", update.composed)
        assertEquals("m", engine.commitText(autoRestore = false))
    }

    @Test
    fun repeatedPlainLettersAreNotDuplicatedOrDropped() {
        val engine = TelexEngine()
        val displayed = "mmmm".map { feedTelexInput(engine, it.toString()).composed }
        assertEquals(listOf("m", "mm", "mmm", "mmmm"), displayed)
    }

    @Test
    fun unsupportedUnicodeKeyIsNotClaimedByTheCore() {
        val engine = TelexEngine()
        val update = feedTelexInput(engine, "ă")
        assertFalse(update.accepted)
        assertEquals("", update.composed)
        assertEquals("", engine.rawKeystrokes)
    }

    @Test
    fun telexComposesVietnameseThroughTheImeAdapter() {
        val engine = TelexEngine()
        "tieengs".forEach { feedTelexInput(engine, it.toString()) }
        assertEquals("tiếng", engine.composed)
        assertEquals("tiếng", engine.commitText(autoRestore = true))
    }

    @Test
    fun plainEnglishIsRestoredAtWordBoundary() {
        val engine = TelexEngine().apply { contextualEnglish = true }
        "hello".forEach { feedTelexInput(engine, it.toString()) }
        assertEquals("hello", engine.commitText(autoRestore = true, boundary = ' '))
    }

    @Test
    fun keyboardExposesOnlyEnglishAndVietnamese() {
        val settings = KeyboardSettings(languages = "ru,en,fr")
        assertEquals(listOf("en", "vi"), Languages.enabled(settings).map { it.id })
    }
}
''', encoding="utf-8")

debug_manifest = APP / "src/debug/AndroidManifest.xml"
debug_manifest.parent.mkdir(parents=True, exist_ok=True)
debug_manifest.write_text(r'''<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application>
        <activity
            android:name=".ImeSmokeActivity"
            android:exported="false"
            android:theme="@android:style/Theme.Material.Light.NoActionBar"
            android:windowSoftInputMode="stateAlwaysVisible|adjustResize" />
    </application>
</manifest>
''', encoding="utf-8")

debug_activity = APP / "src/debug/java/com/expressive/keyboard/ImeSmokeActivity.kt"
debug_activity.parent.mkdir(parents=True, exist_ok=True)
debug_activity.write_text(r'''package com.expressive.keyboard

import android.app.Activity
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.WindowManager
import android.view.inputmethod.InputMethodManager
import android.widget.EditText
import android.widget.FrameLayout

/** Debug-only text field used to exercise the real IME through UIAutomator. */
class ImeSmokeActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Start in Vietnamese so the UI smoke test exercises the Telex path from its first key.
        getSharedPreferences("expressive_keyboard_v8_data", MODE_PRIVATE)
            .edit().putString("last_language", "vi").apply()
        val input = EditText(this).apply {
            contentDescription = "ime-smoke-input"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE
            textSize = 20f
            setSingleLine(false)
            gravity = Gravity.TOP or Gravity.START
        }
        currentInput = input
        setContentView(FrameLayout(this).apply {
            setPadding(24, 24, 24, 24)
            addView(input, FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.WRAP_CONTENT
            ))
        })
        window.setSoftInputMode(
            WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE or
                WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
        )
        input.requestFocus()
        input.postDelayed({
            (getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager)
                .showSoftInput(input, InputMethodManager.SHOW_IMPLICIT)
        }, 250)
    }

    override fun onDestroy() {
        currentInput = null
        super.onDestroy()
    }

    companion object {
        @Volatile var currentInput: EditText? = null
    }
}
''', encoding="utf-8")

android_test = APP / "src/androidTest/java/com/expressive/keyboard/TelexImeSmokeTest.kt"
android_test.parent.mkdir(parents=True, exist_ok=True)
android_test.write_text(r'''package com.expressive.keyboard

import android.content.Intent
import android.view.inputmethod.InputMethodManager
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.UiDevice
import androidx.test.uiautomator.Until
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class TelexImeSmokeTest {
    @Test
    fun actualKeyboardTypesMOnceAndComposesVietnamese() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val context = instrumentation.targetContext
        val device = UiDevice.getInstance(instrumentation)
        context.startActivity(Intent(context, ImeSmokeActivity::class.java).addFlags(
            Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
        ))

        val input = device.wait(Until.findObject(By.desc("ime-smoke-input")), 10_000)
        assertNotNull("Smoke-test EditText did not appear", input)
        val editText = ImeSmokeActivity.currentInput
        assertNotNull("Smoke-test EditText instance was lost", editText)
        instrumentation.runOnMainSync {
            editText!!.requestFocus()
            val manager = editText.context.getSystemService(
                android.content.Context.INPUT_METHOD_SERVICE
            ) as InputMethodManager
            manager.showSoftInput(editText, InputMethodManager.SHOW_FORCED)
        }
        device.waitForIdle()

        fun tapKey(label: String) {
            val key = device.wait(Until.findObject(By.desc(label)), 10_000)
            if (key == null) {
                val hierarchy = runCatching {
                    device.executeShellCommand(
                        "uiautomator dump /sdcard/ime-window.xml >/dev/null 2>&1; cat /sdcard/ime-window.xml"
                    )
                }.getOrDefault("<could not dump UI hierarchy>")
                val imeState = runCatching {
                    device.executeShellCommand(
                        "dumpsys input_method | grep -E 'mCurMethodId|mInputShown|mShowRequested|mWindowVisible|mCurFocusedWindow' || true"
                    )
                }.getOrDefault("<could not dump input method state>")
                throw AssertionError(
                    "IME key '$label' is not accessible. UI hierarchy: $hierarchy. Input method state: $imeState"
                )
            }
            key.click()
            device.waitForIdle()
        }

        tapKey("m")
        assertEquals("The first m key must insert exactly one character", 1, input!!.text.length)
        assertEquals("m", input.text.lowercase())
        tapKey("m")
        assertEquals("The second m key must make mm, not mmmm", "mm", input.text.lowercase())

        tapKey("Backspace")
        tapKey("Backspace")
        assertEquals("Backspace must clear the two composing keys", "", input.text)
        for (letter in "tieengs") tapKey(letter.toString())
        assertEquals("Telex tieengs must compose to tiếng", "tiếng", input.text.lowercase())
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


# ---------------------------------------------------------------------------
# Lean bilingual build: remove AI/GIF functionality while retaining offline
# swipe decoding, local voice cleanup, voice input, clipboard, emoji and photos.
# ---------------------------------------------------------------------------
def cut_range(path: Path, start: str, end: str, label: str) -> None:
    content = path.read_text(encoding="utf-8")
    if content.count(start) != 1 or content.count(end) != 1:
        raise SystemExit(f"Safety check failed for {label}: non-unique range in {path}")
    a = content.index(start)
    b = content.index(end, a + len(start))
    if b <= a:
        raise SystemExit(f"Safety check failed for {label}: invalid range in {path}")
    path.write_text(content[:a] + content[b:], encoding="utf-8")


def replace_range(path: Path, start: str, end: str, replacement: str, label: str) -> None:
    content = path.read_text(encoding="utf-8")
    if content.count(start) != 1 or content.count(end) != 1:
        raise SystemExit(f"Safety check failed for {label}: non-unique range in {path}")
    a = content.index(start)
    b = content.index(end, a + len(start))
    if b <= a:
        raise SystemExit(f"Safety check failed for {label}: invalid range in {path}")
    path.write_text(content[:a] + replacement + content[b:], encoding="utf-8")


def remove_to_eof(path: Path, start: str, label: str) -> None:
    content = path.read_text(encoding="utf-8")
    if content.count(start) != 1:
        raise SystemExit(f"Safety check failed for {label}: expected one start marker in {path}")
    path.write_text(content[:content.index(start)], encoding="utf-8")


DATA = KEYBOARD_DIR / "KeyboardData.kt"
STATE = KEYBOARD_DIR / "KeyboardState.kt"
HEADER = KEYBOARD_DIR / "KeyboardHeader.kt"
UI = KEYBOARD_DIR / "KeyboardUi.kt"
SERVICE_PATH = KEYBOARD_DIR / "KeyboardService.kt"
PANELS = KEYBOARD_DIR / "Panels.kt"
SETTINGS_TYPING = KEYBOARD_DIR / "SettingsTyping.kt"
MAIN_ACTIVITY = KEYBOARD_DIR / "MainActivity.kt"
BACKUP = KEYBOARD_DIR / "SettingsBackup.kt"
COMMON = KEYBOARD_DIR / "Common.kt"
BUILD = APP / "build.gradle.kts"

# Remove contextual ruBERT/ONNX only. Swipe uses its own retained
# swipe-model.bin + native decoder, with lexicon/bigram fallback.
cut_range(
    SERVICE_PATH,
    "    /** Последние ~96 символов контекста перед набираемым словом — для нейросети NeuralLM. */",
    "    private fun learn(previous: String, word: String, boost: Int = 1) {",
    "remove NeuralLM context extraction",
)
replace_once(SERVICE_PATH, "        NeuralLM.ensureLoaded(this)\n", "", "stop loading NeuralLM")
replace_once(
    SERVICE_PATH,
    "        val ctxBefore = if (panelInput == null && !flags.isPassword) contextBeforeWord(if (tapLetter != null) tapLetter else \"\") else \"\"\n",
    "",
    "remove NeuralLM swipe context lookup",
)
replace_once(
    SERVICE_PATH,
    "                val neuralCtx = if (ctxBefore.isNotBlank()) NeuralLM.contextScorer(ctxBefore, lang) else null\n                val combinedCtx: (String) -> Float = if (neuralCtx != null) {\n                    { w -> baseCtx(w) + neuralCtx(w) * 0.85f }\n                } else baseCtx\n",
    "                val combinedCtx: (String) -> Float = baseCtx\n",
    "retain lexical and bigram swipe ranking",
)
for p in (
    KEYBOARD_DIR / "NeuralLM.kt",
    APP / "src/main/assets/ml/rubert_tiny2_mlm_int8.onnx",
    APP / "src/main/assets/ml/rubert_tiny2_vocab.txt",
):
    if p.exists():
        p.unlink()
for p in (APP / "src/main/assets/ja", APP / "src/main/assets/zh"):
    if p.exists():
        shutil.rmtree(p)

# State machine and public IME action interface: remove AI/GIF panels only.
replace_once(
    DATA,
    "// 7. РАСКЛАДКИ, ВАРИАНТЫ ПРИ УДЕРЖАНИИ, ЭМОДЗИ, GIF, ПЕРЕВОДЧИК",
    "// 7. РАСКЛАДКИ, ВАРИАНТЫ ПРИ УДЕРЖАНИИ, ЭМОДЗИ И ПЕРЕВОДЧИК",
    "rename keyboard data section",
)
replace_once(
    DATA,
    "/** EMOJI_SEARCH / GIF_SEARCH — поиск: клавиатура печатает в строку поиска. */\n/** AI_WRITE — панель «ИИ» над клавиатурой, AI_PROMPT — клавиатура печатает своё указание для ИИ. */\n",
    "/** EMOJI_SEARCH — поиск эмодзи: клавиатура печатает в строку поиска. */\n",
    "remove AI/GIF panel comments",
)
replace_once(
    DATA,
    "enum class ActivePanel { KEYBOARD, EMOJI, EMOJI_SEARCH, TRANSLATE, GIF, GIF_SEARCH, CLIPBOARD, VOICE, PLUGINS, AI_WRITE, AI_PROMPT, SCRIPT_INPUT }",
    "enum class ActivePanel { KEYBOARD, EMOJI, EMOJI_SEARCH, TRANSLATE, CLIPBOARD, VOICE, PLUGINS, SCRIPT_INPUT }",
    "remove AI/GIF panel states",
)
cut_range(DATA, "@Immutable\ndata class TenorGifResult(", "object Translator {", "remove GIF models/catalog/loader")
cut_range(
    STATE,
    "    /** Идёт исправление текста — кнопка на панели крутится, по клавиатуре бежит сияние. */",
    "    /** Поле пустое: вместо подсказок — панель функций. */",
    "remove AI-only state",
)
replace_once(
    STATE,
    "    /** Запрос поиска GIF: набирается в строке над клавиатурой, по Enter — результаты в панели GIF. */\n    var gifQuery by mutableStateOf(\"\")\n",
    "",
    "remove GIF search text state",
)
replace_once(STATE, "    fun commitGif(gif: TenorGifResult)\n", "", "remove GIF input connection API")
replace_once(
    STATE,
    "    /** Исправить выделенный текст (или весь текст поля): Claude по ключу или бесплатная проверка. */\n    fun aiFix() {}\n    /** Кнопка панели ИИ: id задачи (AiTask), \"prompt\" — набрать своё указание, \"send\" — выполнить его, \"undo\". */\n    fun aiTool(id: String) {}\n",
    "",
    "remove AI action API",
)
replace_once(STATE, "    override fun commitGif(gif: TenorGifResult) = guard { a.commitGif(gif) }\n", "", "remove GIF adapter API")
replace_once(STATE, "    override fun aiFix() = guard { a.aiFix() }\n    override fun aiTool(id: String) = guard { a.aiTool(id) }\n", "", "remove AI adapter API")
replace_once(
    STATE,
    "/** Сколько минимум показывается анимация улучшения текста. */\ninternal const val MIN_AI_ANIM_MS = 700L\n",
    "",
    "remove AI animation constant",
)
replace_once(
    STATE,
    "Rambler: говорите свободно, ИИ уберёт лишнее",
    "Rambler: говорите свободно, повторы обработаются локально",
    "local voice status copy",
)

# Translator must never send text to generative AI; retain the ordinary
# translation fallback, including regional English variants.
replace_once(
    PANELS,
    "        // региональный английский переводит ИИ по ключу пользователя: запросов меньше — ждём, пока допечатают\n        val region = EnglishVariants.regionName(target)\n        val keys = AiKeys.of(settings)\n        val viaAi = region != null && AiFix.hasLlm(keys)\n        delay(if (viaAi) 900L else 350L)\n",
    "    delay(350L)\n",
    "remove AI translation routing",
)
replace_once(
    PANELS,
    "        var r: Result<String> = Result.failure(IllegalStateException())\n        if (viaAi) {\n            val ai = AiFix.run(\n                context, input, keys, \"en\", AiTask.CUSTOM,\n                \"Translate the text into $region: use that region's spelling, vocabulary and idioms. \" +\n                    \"Keep the meaning, tone and formatting. Output only the translation, nothing else.\"\n            )\n            r = ai.map { it.first.trim() }.let { if (it.getOrNull().isNullOrBlank()) Result.failure(IllegalStateException()) else it }\n        }\n        if (r.isFailure) r = Translator.translate(input, \"auto\", target, hints)\n",
    "        var r: Result<String> = Translator.translate(input, \"auto\", target, hints)\n",
    "use non-AI translator only",
)
cut_range(
    PANELS,
    "/** Строка поиска GIF над клавиатурой: печатаете запрос, Enter или 🔍 — результаты в панели GIF. */",
    "/** Нажатие — вставить, ✕ — удалить запись, 📌 (или долгое нажатие) — закрепить: закреплённые не стираются «Очистить». */",
    "remove GIF panel/search UI",
)
remove_to_eof(PANELS, "/**\n * Панель ИИ над клавиатурой", "remove AI writing panel and chips")

# Toolbar: no AI/GIF buttons. Legacy microphone=GIF preference now opens emoji.
replace_once(HEADER, '        add(ToolDef("ai_fix", tr("Исправить текст"), "ai_fix", Icons.Rounded.AutoFixHigh, null))\n', "", "remove AI toolbar tool")
replace_once(HEADER, '        add(ToolDef("gif", "GIF", "gif", Icons.Rounded.GifBox, null))\n', "", "remove GIF toolbar tool")
replace_once(
    HEADER,
    '            id == "ai_fix" -> actions.togglePanel(ActivePanel.AI_WRITE)\n            id == "gif" -> actions.togglePanel(ActivePanel.GIF)\n',
    "",
    "remove AI/GIF toolbar click routes",
)
replace_once(
    HEADER,
    '                    "ai_fix" -> state.aiBusy || state.panel == ActivePanel.AI_WRITE || state.panel == ActivePanel.AI_PROMPT\n                    "gif" -> state.panel == ActivePanel.GIF || state.panel == ActivePanel.GIF_SEARCH\n',
    "",
    "remove AI/GIF toolbar selected state",
)
replace_once(HEADER, '"GIF" -> { { actions.togglePanel(ActivePanel.GIF) } }', '"GIF" -> { { actions.togglePanel(ActivePanel.EMOJI) } }', "legacy GIF action fallback")
replace_once(HEADER, '"GIF" -> Icons.Rounded.Gif', '"GIF" -> Icons.Rounded.EmojiEmotions', "legacy GIF icon fallback")
replace_once(HEADER, '"GIF" -> "gif"', '"GIF" -> "emoji"', "legacy GIF slot fallback")

# Panel host no longer knows about AI/GIF. Static image backgrounds remain.
replace_once(
    UI,
    "// Вспомогательные панели (Переводчик, ИИ, поиск эмодзи/GIF) никогда не анимируют высоту окна",
    "// Вспомогательные панели не анимируют высоту окна IME.",
    "update auxiliary panel comment",
)
replace_once(
    UI,
    "                ActivePanel.GIF_SEARCH,\n                ActivePanel.AI_WRITE,\n                ActivePanel.AI_PROMPT,\n",
    "",
    "remove AI/GIF auxiliary panel states",
)
replace_once(
    UI,
    "                val auxKey = if (activeAuxBar == ActivePanel.AI_PROMPT) ActivePanel.AI_WRITE else activeAuxBar\n                val auxProgress = remember(auxKey) { Animatable(if (barAnim) 0f else 1f) }\n                LaunchedEffect(auxKey, barAnim, barSpeed) {",
    "                val auxProgress = remember(activeAuxBar) { Animatable(if (barAnim) 0f else 1f) }\n                LaunchedEffect(activeAuxBar, barAnim, barSpeed) {",
    "remove AI-specific panel animation key",
)
replace_once(UI, "                        ActivePanel.GIF_SEARCH -> GifSearchBar(state, actions, palette, font)\n                        ActivePanel.AI_WRITE, ActivePanel.AI_PROMPT -> AiWriteBar(state, actions, palette, font)\n", "", "remove AI/GIF search bars")
replace_once(UI, "                        ActivePanel.EMOJI, ActivePanel.GIF, ActivePanel.CLIPBOARD, ActivePanel.VOICE, ActivePanel.PLUGINS -> panel", "                        ActivePanel.EMOJI, ActivePanel.CLIPBOARD, ActivePanel.VOICE, ActivePanel.PLUGINS -> panel", "remove GIF panel state")
replace_once(UI, "                    if (!embedded) AiGlowOverlay(state.aiBusy, state.aiDone, palette, font)\n", "", "remove AI glow overlay")
replace_once(UI, "        target.panel == ActivePanel.GIF ||\n", "", "remove GIF panel predicate")
replace_once(UI, "                ActivePanel.GIF -> GifPanel(state, actions, settings, palette, font)\n", "", "remove GIF panel renderer")

# Service no longer has AI/GIF text buffers or command routes.
replace_once(
    SERVICE_PATH,
    '            "AI_FIX" -> aiFix()\n',
    '            "AI_FIX" -> togglePanel(ActivePanel.VOICE)\n',
    "map legacy AI long-press action to voice input",
)

for old_line, label in (
    ("            ActivePanel.GIF_SEARCH -> kb.gifQuery\n", "GIF text getter"),
    ("            ActivePanel.AI_PROMPT -> kb.aiPrompt\n", "AI prompt getter"),
    ("                ActivePanel.GIF_SEARCH -> kb.gifQuery = v.orEmpty()\n", "GIF text setter"),
    ("                ActivePanel.AI_PROMPT -> kb.aiPrompt = v.orEmpty()\n", "AI prompt setter"),
    ("                kb.panel == ActivePanel.GIF_SEARCH -> kb.panel = ActivePanel.GIF\n", "GIF Enter route"),
    ("                kb.panel == ActivePanel.AI_PROMPT -> aiTool(\"send\")\n", "AI Enter route"),
    ("        if (next == ActivePanel.GIF_SEARCH) {\n            kb.gifQuery = \"\"\n            kb.symbolsPage = 0\n        }\n", "GIF query reset"),
    ("        if (next == ActivePanel.AI_PROMPT) {\n            kb.aiPrompt = \"\"\n            kb.symbolsPage = 0\n        }\n", "AI prompt reset"),
    ('            "gif" -> ActivePanel.GIF\n', "script GIF panel route"),
):
    replace_once(SERVICE_PATH, old_line, "", f"remove {label}")
replace_expected(SERVICE_PATH, "        clearAiUndo()\n", "", 3, "remove AI undo clearing calls")
cut_range(
    SERVICE_PATH,
    "    /** Что ИИ вставил последним и что было до этого: (вставленный текст перед курсором, прежний текст). */",
    "    override fun editKey(id: String) {",
    "remove AI execution and undo handlers",
)
replace_once(
    SERVICE_PATH,
    "        if (aiBackup != null) {\n            aiTool(\"undo\")\n            return\n        }\n",
    "",
    "remove AI undo branch",
)
cut_range(
    SERVICE_PATH,
    "    override fun commitGif(gif: TenorGifResult) {",
    "\n}\n\n/**\n * Невидимая поверхность",
    "remove GIF attachment insertion",
)

replace_once(
    SERVICE_PATH,
    "        val s = settings\n        val keys = AiKeys.of(s)\n        if (voice.listening || kb.panel == ActivePanel.VOICE) voice.stop()\n",
    "        if (voice.listening || kb.panel == ActivePanel.VOICE) voice.stop()\n",
    "remove the last AI key reference from Rambler",
)

replace_once(
    STATE,
    "/** Удержание микрофона: Rambler — диктовка без спешки, ИИ убирает «э-э», повторы и оговорки. */",
    "/** Удержание микрофона: Rambler — непрерывная диктовка с локальной очисткой речи. */",
    "update local dictation help text",
)

# Dictation remains available. Optional cleanup runs only on device and never
# invokes an AI SDK or transmits recognized text to a provider.
replace_range(
    SERVICE_PATH,
    "    private fun cleanVoice(committed: String) {",
    "    override fun openVoiceFallback() {",
    """    private fun cleanVoice(committed: String) {
        val s = settings
        val rambler = kb.rambler
        if ((!s.voiceCleanup && !rambler) || flags.isPassword ||
            committed.trim().split(' ').size < (if (rambler) 2 else 3)
        ) return
        val langId = kb.language.id.substringBefore('-')
        serviceScope.launch {
            val clean = LocalSpeechClean.clean(committed, langId).takeIf { it.isNotEmpty() } ?: return@launch
            val ic = currentInputConnection ?: return@launch
            val lead = committed.takeWhile { it == ' ' }
            val out = lead + clean + " "
            if (out == committed) return@launch
            val before = runCatching { ic.getTextBeforeCursor(committed.length, 0)?.toString() }.getOrNull()
            if (before != committed || composing.isNotEmpty()) return@launch
            ic.beginBatchEdit()
            ic.deleteSurroundingText(committed.length, 0)
            ic.commitText(out, 1)
            ic.endBatchEdit()
            expectUnknown()
        }
    }

""",
    "replace AI dictation cleanup with local filter",
)
# Clear any remaining legacy feature state by compiling against new setting.
replace_once(
    SETTINGS,
    '    /** Голосовой ввод чистится ИИ (без «э-э», повторов и оговорок), если задан ключ ИИ. */\n    val aiVoiceCleanup: Boolean = true,',
    '    /** Диктовка локально очищается от повторов и слов-паразитов, без сети и ИИ. */\n    val voiceCleanup: Boolean = true,',
    "local voice cleanup preference field",
)
replace_once(
    SETTINGS,
    '            aiVoiceCleanup = p.getBoolean("ai_voice_cleanup", true),',
    '            voiceCleanup = p.getBoolean("voice_cleanup", p.getBoolean("ai_voice_cleanup", true)),',
    "migrate local cleanup preference",
)
replace_once(
    SETTINGS,
    '"dynamic_zones", "ai_voice_cleanup", "tools_button"',
    '"dynamic_zones", "voice_cleanup", "tools_button"',
    "register local cleanup preference",
)

# Remove AI/GIF preferences and settings UI while retaining clipboard history,
# screenshot import and ordinary text translation settings.
replace_once(
    SETTINGS_TYPING,
    "    var giphyDialog by remember { mutableStateOf(false) }\n    var klipyDialog by remember { mutableStateOf(false) }\n    var keyDialog by remember { mutableStateOf<String?>(null) }\n    var modelDialog by remember { mutableStateOf<String?>(null) }\n    var testing by remember { mutableStateOf(false) }\n    val aiScope = rememberCoroutineScope()\n    // поддерживает ли телефон исправление на устройстве (Gemini Nano) — для подписи\n    var nanoStatus by remember { mutableStateOf<Int?>(-1) }\n    LaunchedEffect(part) {\n        if (part == SettingsPage.TYPING) nanoStatus = AiFix.nanoStatus(context, \"en\")\n    }\n",
    "",
    "remove AI/GIF dialog state and nano probe",
)
cut_range(
    SETTINGS_TYPING,
    '    if (part == SettingsPage.TYPING) SettingsSection("Исправление текста ИИ") {',
    '    if (part == SettingsPage.TYPING) SettingsSection("Исправления") {',
    "remove AI settings and provider screens",
)
replace_once(
    SETTINGS_TYPING,
    '    if (part == SettingsPage.TYPING) SettingsSection("Исправления") {',
    '    if (part == SettingsPage.TYPING) SettingsSection("Голосовой ввод") {\n        ToggleItem(\n            Icons.Rounded.Mic, "Локальная очистка диктовки",\n            "Удаляет часть повторов и слов-паразитов на устройстве. Само распознавание зависит от системного сервиса.",\n            settings.voiceCleanup\n        ) { KeyboardPrefs.edit(context) { putBoolean("voice_cleanup", it) } }\n    }\n    if (part == SettingsPage.TYPING) SettingsSection("Исправления") {',
    "add local-only dictation preference",
)
replace_once(
    SETTINGS_TYPING,
    '            "PICKER" to "Выбор клавиатуры", "LANGUAGE" to "Смена языка", "AI_FIX" to "Улучшить текст", "VOICE" to "Голосовой ввод", "EMOJI" to "Эмодзи",',
    '            "PICKER" to "Выбор клавиатуры", "LANGUAGE" to "Смена языка", "VOICE" to "Голосовой ввод", "EMOJI" to "Эмодзи",',
    "remove AI space hold option",
)
cut_range(
    SETTINGS_TYPING,
    '    if (part == SettingsPage.CLIPBOARD) SettingsSection("GIF") {',
    '\n}\n\n/** «Скриншоты в буфер»',
    "remove GIF API key settings and dialogs",
)

cut_range(
    SETTINGS,
    '    val giphyKey: String = "",',
    "    // --- скорость и жесты ---",
    "remove AI/GIF settings model fields",
)
replace_once(
    SETTINGS,
    '    /** Что делает правая кнопка верхней панели: VOICE (микрофон), EMOJI, CLIPBOARD, TRANSLATE, GIF, UNDO, HIDE. */',
    '    /** Что делает правая кнопка верхней панели: VOICE, EMOJI, CLIPBOARD, TRANSLATE, UNDO, HIDE. */',
    "update microphone action comment",
)
replace_once(
    SETTINGS,
    '    /** Удержание пробела: PICKER | AI_FIX | VOICE | EMOJI | CLIPBOARD | TOOLBAR | SETTINGS | OFF */',
    '    /** Удержание пробела: PICKER | LANGUAGE | VOICE | EMOJI | CLIPBOARD | TOOLBAR | SETTINGS | OFF */',
    "update long press action comment",
)
cut_range(
    SETTINGS,
    '            giphyKey = SecretBox.decrypt(p.getString("giphy_key", "") ?: ""),',
    '            instantInput = p.getBoolean("instant_input", true),',
    "remove AI/GIF preference load fields",
)
replace_range(
    SETTINGS,
    "    /** Ключи API не попадают ни в логи, ни в отчёты об ошибках. */",
    "    fun accentSpec(): WavySpec {",
    '    override fun toString(): String = "KeyboardSettings(theme=$themeMode, skin=$skinPlugin, languages=$languages)"\n\n',
    "remove AI/GIF secret debug string",
)
replace_once(
    SETTINGS,
    '"eco_when", "globe_long_press", "tools_long_press", "window_blur", "hold_mode", "ai_provider", "space_long_action", "languages", "auto_correct_strength", "translate_target", "gemini_model", "anthropic_model", "openai_model", "groq_model", "openrouter_model", "toolbar_order",',
    '"eco_when", "globe_long_press", "tools_long_press", "window_blur", "hold_mode", "space_long_action", "languages", "auto_correct_strength", "translate_target", "toolbar_order",',
    "remove AI preference names from settings registry",
)

# Remove AI/GIF build dependencies, feature flags, assets and locale baggage.
build_lines = BUILD.read_text(encoding="utf-8").splitlines()
build_lines = [
    line for line in build_lines
    if "KLIPY_API_KEY" not in line and "GIPHY_API_KEY" not in line
    and "ключи GIF-сервисов" not in line
]
BUILD.write_text("\n".join(build_lines) + "\n", encoding="utf-8")
replace_once(BUILD, 'resourceConfigurations += listOf("ru", "en")', 'resourceConfigurations += listOf("en", "vi")', "package en/vi resources")
replace_once(
    BUILD,
    '    androidResources {\n        noCompress += listOf("onnx", "bin")\n    }',
    '    androidResources {\n        noCompress += "bin"\n    }',
    "remove onnx noCompress",
)
replace_once(
    BUILD,
    '    // исправление текста Gemini Nano прямо на телефоне (через AICore, без ключа и интернета)\n    implementation("com.google.mlkit:genai-proofreading:1.0.0-beta1")\n    // исправление текста с помощью Claude (ключ API пользователя)\n    implementation("com.anthropic:anthropic-java:2.34.0")\n\n',
    "",
    "remove AI SDK dependencies",
)
replace_once(BUILD, '    implementation("io.coil-kt:coil-gif:2.6.0")\n', "", "remove GIF decoder dependency")
replace_once(
    BUILD,
    '    // Локальный нейросетевой движок ONNX Runtime для T9 (ruBERT-tiny2 INT8: русский + английский)\n    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.20.0")\n',
    "",
    "remove ONNX runtime",
)

# Remove GIF decoder-only imports without disturbing Coil static image support.
for kotlin_file in KEYBOARD_DIR.glob("*.kt"):
    source = kotlin_file.read_text(encoding="utf-8")
    updated = source.replace("import coil.decode.GifDecoder\n", "")
    updated = updated.replace("import coil.decode.ImageDecoderDecoder\n", "")
    if updated != source:
        kotlin_file.write_text(updated, encoding="utf-8")

# Keep only English/Vietnamese locale assets and dictionaries.
for unused in (APP / "src/main/assets/ja", APP / "src/main/assets/zh"):
    if unused.exists():
        shutil.rmtree(unused)

# Visible settings labels now describe the features that remain.
replace_once(
    MAIN_ACTIVITY,
    'CLIPBOARD("Буфер обмена и GIF", "История, сколько хранить, скриншоты в буфере, GIF", Icons.Rounded.ContentPaste, ExpressiveShapePreset.FLOWER_6),',
    'CLIPBOARD("Буфер обмена", "История, срок хранения, закрепление и скриншоты", Icons.Rounded.ContentPaste, ExpressiveShapePreset.FLOWER_6),',
    "rename clipboard settings page",
)
replace_once(
    MAIN_ACTIVITY,
    'TYPING("Подсказки и исправления", "Автоисправление, тире, заглавные буквы, ИИ-исправление, инкогнито",',
    'TYPING("Подсказки и исправления", "Автоисправление, тире, заглавные буквы и инкогнито",',
    "remove AI settings page description",
)
replace_once(
    MAIN_ACTIVITY,
    'LANGUAGES("Языки", "Раскладки, китайский и японский ввод, словари подсказок",',
    'LANGUAGES("Языки", "Английская и вьетнамская раскладки, Telex и словари",',
    "describe bilingual language settings",
)
replace_once(
    MAIN_ACTIVITY,
    'Icons.Rounded.Translate to "Переводчик, GIF, буфер обмена, голосовой ввод"',
    'Icons.Rounded.Translate to "Переводчик, буфер обмена, голосовой ввод"',
    "remove GIF from feature summary",
)
replace_once(
    BACKUP,
    "Клавиатура забудет ваши слова, историю буфера обмена, недавние эмодзи и ключи ИИ-сервисов и GIF. Настройки и темы останутся.",
    "Клавиатура забудет ваши слова, историю буфера обмена и недавние эмодзи. Настройки и темы останутся.",
    "update reset copy",
)
replace_once(COMMON, "// ключи GIF-сервисов задаются при сборке (local.properties) — см. GifCatalog\n", "", "remove GIF build comment")

# Remove implementation and tests whose only job is to provide generative AI.
for obsolete in (KEYBOARD_DIR / "AiFix.kt", KEYBOARD_DIR / "AiCustomUi.kt"):
    if obsolete.exists():
        obsolete.unlink()
test_root = APP / "src/test/java"
if test_root.exists():
    for test_file in test_root.rglob("*.kt"):
        test_text = test_file.read_text(encoding="utf-8")
        if "AiFix" in test_text or "AiProvider" in test_text or "AiTask" in test_text:
            test_file.unlink()


# Remove residual preview-only GIF actions and the final NeuralLM scoring hooks.
THEME_STUDIO = KEYBOARD_DIR / "ThemeStudioCanvas.kt"
WORD_PREDICTOR = KEYBOARD_DIR / "WordPredictor.kt"

replace_once(
    THEME_STUDIO,
    "                    ActivePanel.GIF_SEARCH -> studioState.gifQuery = (studioState.gifQuery + text).take(60)\n",
    "",
    "remove GIF search typing from theme preview",
)
replace_once(
    THEME_STUDIO,
    "                    ActivePanel.GIF_SEARCH -> studioState.gifQuery = dropLastCodePoint(studioState.gifQuery)\n",
    "",
    "remove GIF search backspace from theme preview",
)
replace_once(
    THEME_STUDIO,
    "                        if (studioState.panel == ActivePanel.EMOJI_SEARCH) {\n                            studioState.panel = ActivePanel.EMOJI\n                        } else if (studioState.panel == ActivePanel.GIF_SEARCH) {\n                            studioState.panel = ActivePanel.GIF\n                        } else {\n                            appendText(\"\\n\")\n                        }\n",
    "                        if (studioState.panel == ActivePanel.EMOJI_SEARCH) {\n                            studioState.panel = ActivePanel.EMOJI\n                        } else {\n                            appendText(\"\\n\")\n                        }\n",
    "remove GIF Enter handling from theme preview",
)
replace_once(
    THEME_STUDIO,
    "            override fun commitGif(gif: TenorGifResult) = Unit\n",
    "",
    "remove GIF commit adapter from theme preview",
)

replace_once(
    WORD_PREDICTOR,
    "    private val neuralContextLocal = ThreadLocal<String>()\n    private val neuralScorerLocal = ThreadLocal<((String) -> Float)?>()\n    private val useNeuralInContextLocal = ThreadLocal<Boolean>()\n",
    "",
    "remove neural context thread-local state",
)
replace_once(
    WORD_PREDICTOR,
    "        // Не применяем NeuralLM при проверке уже известных слов (rareWordFix / realWordFix),\n        // чтобы слова из BERT-словаря не вытесняли валидные склонения/спряжения, разбитые на ##-токены.\n        if (useNeuralInContextLocal.get() == true) {\n            neuralScorerLocal.get()?.let { scorer ->\n                bonus += (scorer(w) * 0.55f).coerceAtMost(3.2f)\n            }\n        }\n",
    "",
    "remove neural correction scoring",
)
replace_once(
    WORD_PREDICTOR,
    "        val fix = typoFix(lang, lower)\n            ?: if (isKnown(lower, lang)) {\n                useNeuralInContextLocal.set(false)\n                try {\n                    rareWordFix(lower, lang, strength, prev, t) ?: realWordFix(lower, lang, strength, prev, t)\n                } finally {\n                    useNeuralInContextLocal.set(true)\n                }\n            } else {\n                useNeuralInContextLocal.set(true)\n                correctionLower(lower, lang, strength, prev, t)\n            }\n",
    "        val fix = typoFix(lang, lower)\n            ?: if (isKnown(lower, lang)) {\n                rareWordFix(lower, lang, strength, prev, t) ?: realWordFix(lower, lang, strength, prev, t)\n            } else {\n                correctionLower(lower, lang, strength, prev, t)\n            }\n",
    "remove neural flags from auto-correction",
)
replace_once(
    WORD_PREDICTOR,
    "        val neuralCtx = contextBefore.ifBlank { listOf(previous2, previous).filter { it.isNotBlank() }.joinToString(\" \") }\n        neuralContextLocal.set(neuralCtx)\n        neuralScorerLocal.set(if (neuralCtx.isNotBlank()) NeuralLM.contextScorer(neuralCtx, lang) else null)\n        useNeuralInContextLocal.set(true)\n",
    "",
    "remove ruBERT setup from prediction",
)
replace_once(
    WORD_PREDICTOR,
    "            neuralContextLocal.set(null)\n            neuralScorerLocal.set(null)\n            useNeuralInContextLocal.set(false)\n",
    "",
    "remove ruBERT cleanup from prediction",
)
replace_once(
    WORD_PREDICTOR,
    "            // нейросеть ruBERT-tiny2 (русский + английский): понимает контекст всего предложения и падежи.\n            // У новых пользователей (пока нет своих биграмм) даём ей больший вес, чтобы подсказки сразу были умными.\n            val neuralCtx = neuralContextLocal.get().orEmpty().ifBlank { listOf(p2, prev).filter { it.isNotBlank() }.joinToString(\" \") }\n            if (neuralCtx.isNotBlank() && NeuralLM.isReady() && NeuralLM.supports(lang)) {\n                val neuralScale = if (userBigrams.size < 30) 1.55f else 1.20f\n                NeuralLM.predictNext(neuralCtx, lang, limit = 6).forEachIndexed { idx, (w, pts) ->\n                    addScore(w, pts * neuralScale + (1.4f - idx * 0.16f).coerceAtLeast(0f))\n                }\n            }\n",
    "",
    "remove ruBERT next-word suggestions while retaining lexical and bigram predictions",
)


# Remove final AI-only references outside the keyboard toolbar: Gemini Nano
# availability constants, plugin-provided generative AI API and context capture.
replace_once(
    SERVICE_PATH,
    "            val ctxBefore = if (flags.isPassword) \"\" else contextBeforeWord(word)\n",
    "",
    "remove obsolete neural context extraction call",
)
replace_once(
    SERVICE_PATH,
    "                WordPredictorEngine.predict(word, prev, u, lang, capNext, s.autoCorrectStrength, correct, touches, sys, previous2 = prev2, contextBefore = ctxBefore, cancelled = { me?.isActive == false })\n",
    "                WordPredictorEngine.predict(word, prev, u, lang, capNext, s.autoCorrectStrength, correct, touches, sys, previous2 = prev2, cancelled = { me?.isActive == false })\n",
    "remove obsolete contextBefore predictor argument",
)
for feature_line in (
    "internal const val FEATURE_AVAILABLE = com.google.mlkit.genai.common.FeatureStatus.AVAILABLE\n",
    "internal const val FEATURE_DOWNLOADABLE = com.google.mlkit.genai.common.FeatureStatus.DOWNLOADABLE\n",
    "internal const val FEATURE_DOWNLOADING = com.google.mlkit.genai.common.FeatureStatus.DOWNLOADING\n",
):
    replace_once(MAIN_ACTIVITY, feature_line, "", "remove Gemini Nano availability constant")

SCRIPT_ENGINE = KEYBOARD_DIR / "ScriptEngine.kt"
replace_once(
    SCRIPT_ENGINE,
    "    /** Время последних запросов kb.ai — не больше 10 в минуту. */\n    val aiTimes = ArrayDeque<Long>()\n",
    "",
    "remove plugin AI rate limiter state",
)
cut_range(
    SCRIPT_ENGINE,
    "        // --- ИИ по ключу пользователя (Gemini, Claude, OpenAI, Groq — что настроено)\n",
    "        // --- словарь и подсказки клавиатуры\n",
    "remove generative AI JavaScript plugin API",
)

print("Removed remaining GIF and NeuralLM references; retained offline swipe decoder and lexical/bigram prediction.")

if "Telex.compose(" in SERVICE.read_text(encoding="utf-8") or "object Telex" in LANGUAGES.read_text(encoding="utf-8"):
    raise SystemExit("Legacy Telex implementation/reference must not be present; use telexcore only")

print("Removed AI and GIF; retained swipe, local voice cleanup, voice, clipboard, emoji and photo themes.")
