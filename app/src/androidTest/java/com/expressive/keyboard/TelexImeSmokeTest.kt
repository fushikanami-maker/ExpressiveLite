package com.expressive.keyboard

import android.content.Intent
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
        assertTrue("The software keyboard did not expose the m key",
            device.wait(Until.hasObject(By.text("m")), 10_000))

        fun tapKey(label: String) {
            val key = device.findObjects(By.text(label))
                .filter { it.visibleBounds.top > input!!.visibleBounds.top }
                .maxByOrNull { it.visibleBounds.centerY() }
            assertNotNull("IME key not found: $label", key)
            key!!.click()
            device.waitForIdle()
        }

        tapKey("m")
        assertEquals("m", input!!.text)
        tapKey("m")
        assertEquals("mm", input.text)

        tapKey("⌫")
        tapKey("⌫")
        for (letter in "tieengs") tapKey(letter.toString())
        assertEquals("tiếng", input.text)
    }
}
