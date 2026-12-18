package com.expressive.keyboard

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
