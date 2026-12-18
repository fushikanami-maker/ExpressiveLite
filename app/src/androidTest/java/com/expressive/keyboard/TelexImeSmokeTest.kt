package com.expressive.keyboard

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
