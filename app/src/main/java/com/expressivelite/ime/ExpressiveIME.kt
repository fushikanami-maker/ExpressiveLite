package com.expressivelite.ime

import android.content.Intent
import android.inputmethodservice.InputMethodService
import android.view.KeyEvent
import android.view.View
import android.view.inputmethod.EditorInfo

/**
 * InputMethodService chính — ExpressiveLite.
 * Không Internet, không AndroidX, không thư viện ngoài. Kế thừa lõi VietKey
 * đã kiểm thử, thêm: gợi ý song ngữ VI/EN, giữ phím ra dấu, tự viết hoa,
 * double-space -> dấu chấm, học từ người dùng.
 */
class ExpressiveIME : InputMethodService() {

    private lateinit var prefs: Prefs
    private lateinit var keyboard: KeyboardView

    // trạng thái từ đang gõ
    private var buf = ""
    private var sentLen = 0
    private var lastTone: Int? = null
    private var startUpper = false   // từ hiện tại được gõ hoa chữ đầu

    override fun onCreate() {
        super.onCreate()
        prefs = Prefs(this)
    }

    override fun onCreateInputView(): View {
        keyboard = KeyboardView(this, prefs, ::handleKey, ::pickSuggestion,
            ::openSettings)
        keyboard.theme = ThemeManager.get(prefs.themeIndex)
        return keyboard
    }

    override fun onStartInput(info: EditorInfo?, restarting: Boolean) {
        super.onStartInput(info, restarting)
        resetWord()
        updateSuggestions()
    }

    override fun onFinishInput() {
        super.onFinishInput()
        resetWord()
    }

    private fun resetWord() {
        buf = ""
        sentLen = 0
        lastTone = null
        startUpper = false
        updateSuggestions()
    }

    private fun openSettings() {
        val i = Intent(this, SettingsActivity::class.java)
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        startActivity(i)
    }

    // ---------- gợi ý ----------

    private fun updateSuggestions() {
        keyboard.suggestions = if (!prefs.suggestionsOn || buf.length < 1) {
            emptyList()
        } else {
            val ascii = VietEngine.ascii(buf)
            // chỉ gợi ý khi từ đang gõ thuần chữ cái latin
            if (ascii.isEmpty() || !ascii.all { it in 'a'..'z' }) emptyList()
            else Dictionary.suggest(ascii, prefs.learnedWords(), !keyboard.vietOn)
        }
    }

    private fun pickSuggestion(word: String) {
        val ic = currentInputConnection ?: return
        // xoá cả từ đang gõ, ghi từ gợi ý + khoảng trắng
        if (sentLen > 0) ic.deleteSurroundingText(sentLen, 0)
        ic.commitText(word, 1)
        ic.commitText(" ", 1)
        learnWord(word)
        resetWord()
    }

    private fun learnWord(word: String) {
        val low = word.lowercase()
        if (low.length >= 2 && !Dictionary.isKnownVi(low) && !Dictionary.isKnownEn(low))
            prefs.addLearned(low)
    }

    // ---------- xử lý phím ----------

    private fun handleKey(text: String, code: Int) {
        when (code) {
            Codes.BACKSPACE -> handleBackspace()
            Codes.SPACE -> commitSpace()
            Codes.ENTER -> {
                resetWord()
                currentInputConnection?.commitText(text, 1)
            }
            else -> commitChar(text)
        }
    }

    private fun commitSpace() {
        val ic = currentInputConnection ?: return
        // học từ vừa chốt nếu có dấu tiếng Việt (không có sẵn trong từ điển ascii)
        val ascii = VietEngine.ascii(buf)
        if (ascii.length >= 2 && ascii.all { it in 'a'..'z' }) learnWord(buf)
        // double-space -> dấu chấm
        if (prefs.doubleSpacePeriod && buf.isEmpty()) {
            val before = ic.getTextBeforeCursor(2, 0) ?: ""
            if (before.isNotEmpty() && before.last() == ' ') {
                val prev = if (before.length == 2) before[0] else ' '
                if (prev.isLetter()) {
                    ic.deleteSurroundingText(1, 0)
                    ic.commitText(". ", 1)
                    return
                }
            }
        }
        ic.commitText(" ", 1)
        resetWord()
    }

    /** Tự viết hoa chữ đầu câu: đầu ô nhập, sau . ! ? hoặc xuống dòng. */
    private fun shouldAutoCapitalize(): Boolean {
        if (!prefs.autoCapitalize) return false
        val ic = currentInputConnection ?: return false
        val before = ic.getTextBeforeCursor(2, 0) ?: ""
        if (before.isEmpty()) return true
        val last = before.last()
        if (last == '\n') return true
        if (last == ' ' && before.length == 2 &&
            before[0] in ".!?") return true
        if (last == ' ' && before.length == 1) {
            val b2 = ic.getTextBeforeCursor(3, 0) ?: ""
            if (b2.length >= 2 && b2[b2.length - 2] in ".!?") return true
        }
        return false
    }

    private fun commitChar(ch: String) {
        val ic = currentInputConnection ?: return
        if (!prefs.enabled || ch.length != 1) {
            if (ch.isNotEmpty()) {
                ic.commitText(ch, 1)
                sentLen += ch.length
                buf += ch
            }
            return
        }
        val c = ch[0]
        if (!isVietKey(c)) {
            ic.commitText(ch, 1)
            sentLen += 1
            buf += c
            resetWord()
            return
        }
        val upper = c.isUpperCase() || (buf.isEmpty() && shouldAutoCapitalize())
        if (buf.isEmpty()) startUpper = upper
        val result = if (prefs.method == "telex")
            VietEngine.telexKey(buf.lowercase(), c.lowercaseChar())
        else
            VietEngine.vniKey(buf.lowercase(), c.lowercaseChar())

        val (rawBuf, consumed, tone) = result
        val newBuf = if (startUpper && rawBuf.isNotEmpty())
            rawBuf.replaceFirstChar { it.uppercaseChar() } else rawBuf
        if (consumed) {
            if (sentLen > 0) ic.deleteSurroundingText(sentLen, 0)
            ic.commitText(newBuf, 1)
            buf = newBuf
            sentLen = buf.length
            if (tone != null) lastTone = tone
        } else {
            if (newBuf != buf + c) {
                if (sentLen > 0) ic.deleteSurroundingText(sentLen, 0)
                ic.commitText(newBuf, 1)
                buf = newBuf
                sentLen = buf.length
            } else {
                var b2 = buf + c
                var replaced = false
                if (lastTone != null && isConsonantInput(c)) {
                    val b3 = VietEngine.replaceTone(b2, lastTone!!)
                    if (b3 != b2) { b2 = b3; replaced = true }
                }
                if (replaced) {
                    if (sentLen > 0) ic.deleteSurroundingText(sentLen, 0)
                    ic.commitText(b2, 1)
                    sentLen = b2.length
                } else {
                    ic.commitText(ch, 1)
                    sentLen += 1
                }
                buf = b2
            }
        }
        updateSuggestions()
    }

    /** Phím chữ cái không phải nguyên âm/phím biến đổi của bộ gõ hiện tại. */
    private fun isConsonantInput(c: Char): Boolean {
        val low = c.lowercaseChar()
        val vowels = "aeiouy"
        val modifiers = if (prefs.method == "telex") "sfjrxw" else "1234567890"
        return c.isLetter() && low !in vowels && low !in modifiers
    }

    /**
     * Backspace kiểu Laban/GBoard: xoá 1 ký tự hiển thị, đồng thời hoàn tác
     * 1 bước biến đổi trên buffer ("chào" -> "chao" -> "cha") để gõ tiếp không lỗi.
     */
    private fun handleBackspace() {
        val ic = currentInputConnection ?: return
        if (buf.isNotEmpty() && sentLen > 0) {
            ic.deleteSurroundingText(sentLen, 0)
            val restored = VietEngine.restoreOneStep(buf.dropLast(1))
            buf = restored
            lastTone = null
            if (restored.isNotEmpty()) {
                ic.commitText(restored, 1)
                sentLen = buf.length
            } else {
                sentLen = 0
            }
        } else {
            buf = ""
            sentLen = 0
            lastTone = null
            ic.deleteSurroundingText(1, 0)
        }
        updateSuggestions()
    }

    /** Chữ cái luôn chạy qua engine; VNI phím 1–9 cũng là phím biến đổi. */
    private fun isVietKey(c: Char): Boolean =
        c.isLetter() || (prefs.method == "vni" && c in '1'..'9')

    // ---------- phím cứng ----------

    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        if (keyCode == KeyEvent.KEYCODE_BACK && keyboard.numberMode) {
            keyboard.numberMode = false
            return true
        }
        return super.onKeyDown(keyCode, event)
    }

    override fun onEvaluateFullscreenMode(): Boolean = false
}
