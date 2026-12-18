package com.expressive.keyboard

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
