package com.expressive.keyboard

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
