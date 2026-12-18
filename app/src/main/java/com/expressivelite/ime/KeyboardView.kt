package com.expressivelite.ime

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Typeface
import android.os.VibrationEffect
import android.os.Vibrator
import android.view.HapticFeedbackConstants
import android.view.MotionEvent
import android.view.View

/** Mã phím đặc biệt. */
object Codes {
    const val SHIFT = -1
    const val BACKSPACE = -2
    const val MODE_SWITCH = -3   // gõ tiếng Việt bật/tắt
    const val METHOD_SWITCH = -4 // telex <-> vni
    const val SPACE = -5
    const val ENTER = -6
    const val NUMBERS = -7
    const val LETTERS = -8
    const val SETTINGS = -9
    const val SUGGEST = -10      // chọn từ gợi ý (lưu index vào key.code? dùng variant)
}

/** Phím trong hàng. */
class Key(
    val main: String,
    val code: Int,
    val label: String,
    val weight: Float = 1f,
    val alt: Boolean = false,
    val variants: String? = null // dải dấu khi giữ phím (Laban style)
)

/** View bàn phím vẽ thuần Canvas — không XML, không thư viện ngoài. */
class KeyboardView(
    context: Context,
    private val prefs: Prefs,
    private val onKey: (String, Int) -> Unit,     // (text, code)
    private val onSuggest: (String) -> Unit,      // chọn từ gợi ý
    private val onOpenSettings: () -> Unit
) : View(context) {

    var theme: Theme = ThemeManager.get(prefs.themeIndex)
        set(value) { field = value; invalidate() }

    var shiftOn = false
        set(value) { field = value; invalidate() }

    var vietOn = true
        set(value) { field = value; invalidate() }

    var numberMode = false
        set(value) { field = value; invalidate() }

    var suggestions: List<String> = emptyList()
        set(value) { field = value; invalidate() }

    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val rect = RectF()

    private fun keyH(): Float = dp(prefs.keyHeightDp.toFloat())
    private val barH = dp(36f)      // thanh gợi ý
    private val gap = dp(3f)
    private val pad = dp(4f)
    private val corner = dp(7f)

    private var touchKey: Key? = null
    private var touchY0 = 0f

    // giữ phím hiện dải dấu
    private var popupVariants: String? = null
    private var popupX = 0f
    private var popupY = 0f
    private var popupW = 0f
    private var holdRunnable: Runnable? = null

    private var vibrator: Vibrator? = try {
        @Suppress("DEPRECATION")
        context.getSystemService(Context.VIBRATOR_SERVICE) as Vibrator
    } catch (e: Exception) { null }

    private fun dp(v: Float): Float = v * resources.displayMetrics.density

    // ---------- dữ liệu bàn phím ----------

    private val accents = mapOf(
        'a' to "aăâáàảãạấầẩẫậ", 'e' to "eêéèẻẽẹếềểễệ",
        'o' to "oôơóòỏõọốồổỗộớờởỡợ", 'u' to "uưúùủũụứừửữự",
        'd' to "dđ", 'i' to "iíìỉĩị", 'y' to "yýỳỷỹỵ"
    )

    private fun numberRows(): List<List<Key>> = listOf(
        ("1234567890".map { Key(it.toString(), it.code, it.toString()) }),
        listOf(
            Key("", Codes.LETTERS, "abc", 2f, true),
            Key("", Codes.SPACE, "space", 7f, false),
            Key("", Codes.BACKSPACE, "⌫", 2f, true)
        )
    )

    private fun letterRows(): List<List<Key>> {
        fun mk(c: Char) = Key(c.toString(), c.code, c.toString(),
            variants = accents[c])
        val r1 = "qwertyuiop".map { mk(it) }
        val r2 = buildList {
            add(Key("", Codes.METHOD_SWITCH, if (prefs.method == "telex") "T" else "V",
                1.2f, true))
            "asdfghjkl".forEach { add(mk(it)) }
            add(Key("", Codes.BACKSPACE, "⌫", 1.6f, true))
        }
        val r3 = buildList {
            add(Key("", Codes.SHIFT, "⇧", 1.5f, true))
            "zxcvbnm".forEach { add(mk(it)) }
            add(Key("", Codes.ENTER, "⏎", 1.7f, true))
        }
        val r4 = listOf(
            Key("", Codes.NUMBERS, "123", 1.3f, true),
            Key("", Codes.MODE_SWITCH, if (vietOn) "VI" else "EN", 1.3f, true),
            Key("", Codes.SPACE, "space", 5f, false),
            Key(".", '.'.code, ".", 1.2f, false),
            Key("", Codes.SETTINGS, "⚙", 1.3f, true)
        )
        val rows = mutableListOf(r1, r2, r3, r4)
        if (prefs.numberRow)
            rows.add(0, "1234567890".map { Key(it.toString(), it.code, it.toString(), 1f) })
        return rows
    }

    // ---------- vẽ ----------

    private fun showBar(): Boolean = prefs.suggestionsOn && suggestions.isNotEmpty()

    override fun onMeasure(widthMeasureSpec: Int, heightMeasureSpec: Int) {
        val rows = if (numberMode) numberRows() else letterRows()
        val w = MeasureSpec.getSize(widthMeasureSpec)
        var h = pad * 2
        if (showBar()) h += barH + gap
        for (r in rows) h += keyH() + gap
        setMeasuredDimension(w, h.toInt())
    }

    override fun onDraw(canvas: Canvas) {
        canvas.drawColor(theme.bg)
        val rows = if (numberMode) numberRows() else letterRows()
        var y = pad
        val w = width

        // ---- thanh gợi ý ----
        if (showBar()) {
            val cw = w.toFloat() / suggestions.size
            for ((i, s) in suggestions.withIndex()) {
                rect.set(i * cw + 2f, y, (i + 1) * cw - 2f, y + barH)
                paint.color = theme.keyBgAlt
                canvas.drawRoundRect(rect, corner, corner, paint)
                paint.color = theme.accent
                paint.textSize = dp(15f)
                paint.typeface = Typeface.DEFAULT_BOLD
                paint.textAlign = Paint.Align.CENTER
                canvas.drawText(s, rect.centerX(),
                    y + barH / 2f - (paint.descent() + paint.ascent()) / 2f, paint)
            }
            y += barH + gap
        }

        // ---- các hàng phím ----
        for (row in rows) {
            val totalWeight = row.sumOf { it.weight.toDouble() }.toFloat()
            val kw = (w - pad * 2 - gap * (row.size - 1)) / totalWeight
            var x = pad
            for (key in row) {
                val wpx = kw * key.weight
                rect.set(x, y, x + wpx, y + keyH())
                val pressed = key === touchKey
                paint.color = when {
                    pressed -> theme.keyPressed
                    key.alt -> theme.keyBgAlt
                    else -> theme.keyBg
                }
                canvas.drawRoundRect(rect, corner, corner, paint)
                paint.color = if (key.alt) theme.keyTextAlt else theme.keyText
                paint.textSize = if (key.alt) dp(15f) else dp(20f)
                paint.typeface = if (key.alt) Typeface.DEFAULT else Typeface.DEFAULT_BOLD
                paint.textAlign = Paint.Align.CENTER
                val label = if (key.code == Codes.SHIFT && shiftOn) "⇪"
                    else if (key.code >= 'a'.code && shiftOn) key.label.uppercase()
                    else key.label
                canvas.drawText(label, rect.centerX(),
                    y + keyH() / 2f - (paint.descent() + paint.ascent()) / 2f, paint)
                x += wpx + gap
            }
            y += keyH() + gap
        }

        // ---- popup dải dấu khi giữ phím ----
        popupVariants?.let { vs ->
            val n = vs.length
            val size = dp(46f)
            popupW = n * size + gap * (n - 1)
            var px = (popupX - popupW / 2f).coerceIn(pad, w - pad - popupW)
            val py = (popupY - size * 2f).coerceAtLeast(pad)
            for (ch in vs) {
                rect.set(px, py, px + size, py + size)
                paint.color = theme.keyPressed
                canvas.drawRoundRect(rect, corner, corner, paint)
                paint.color = theme.keyText
                paint.textSize = dp(22f)
                paint.typeface = Typeface.DEFAULT_BOLD
                paint.textAlign = Paint.Align.CENTER
                canvas.drawText(ch.toString(), rect.centerX(),
                    rect.centerY() - (paint.descent() + paint.ascent()) / 2f, paint)
                px += size + gap
            }
        }
    }

    private fun keyAt(x: Float, y: Float): Key? {
        val rows = if (numberMode) numberRows() else letterRows()
        var ry = pad
        if (showBar()) ry += barH + gap
        val w = width
        for (row in rows) {
            if (y < ry || y > ry + keyH()) { ry += keyH() + gap; continue }
            val totalWeight = row.sumOf { it.weight.toDouble() }.toFloat()
            val kw = (w - pad * 2 - gap * (row.size - 1)) / totalWeight
            var rx = pad
            for (key in row) {
                val wpx = kw * key.weight
                if (x >= rx && x <= rx + wpx) return key
                rx += wpx + gap
            }
            ry += keyH() + gap
        }
        return null
    }

    // ---------- cảm ứng ----------

    private var backspaceRepeat: Runnable? = null

    private fun feedback() {
        if (prefs.haptic) {
            vibrator?.let {
                if (android.os.Build.VERSION.SDK_INT >= 26)
                    it.vibrate(VibrationEffect.createOneShot(prefs.hapticMs.toLong(),
                        VibrationEffect.DEFAULT_AMPLITUDE))
                else @Suppress("DEPRECATION") it.vibrate(prefs.hapticMs.toLong())
            }
            performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
        }
        if (prefs.sound) {
            try {
                val am = context.getSystemService(Context.AUDIO_SERVICE)
                    as android.media.AudioManager
                am.playSoundEffect(android.media.AudioManager.FX_KEY_CLICK, 1f)
            } catch (e: Exception) { /* im lặng */ }
        }
    }

    private fun inBar(x: Float, y: Float): Int? {
        if (!showBar() || y < pad || y > pad + barH) return null
        val cw = width / suggestions.size
        return (x / cw).toInt().coerceIn(0, suggestions.size - 1)
    }

    override fun onTouchEvent(ev: MotionEvent): Boolean {
        when (ev.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                dismissPopup(); cancelHold()
                val sIdx = inBar(ev.x, ev.y)
                if (sIdx != null) {
                    onSuggest(suggestions[sIdx])
                    return true
                }
                touchKey = keyAt(ev.x, ev.y)
                touchY0 = ev.y
                if (touchKey != null) feedback()
                maybeShowHoldPopup(ev)
                invalidate()
            }
            MotionEvent.ACTION_MOVE -> {
                if (popupVariants != null) {
                    // trượt ngang chọn ký tự trong dải dấu
                    val idx = popupIndexAt(ev.x)
                    val k = touchKey
                    if (k != null && idx != null && idx < popupVariants!!.length) {
                        val ch = if (shiftOn) popupVariants!![idx].uppercaseChar()
                            else popupVariants!![idx]
                        dismissPopup(); cancelHold()
                        touchKey = null
                        invalidate()
                        if (shiftOn) shiftOn = false
                        onKey(ch.toString(), ch.code)
                    }
                    return true
                }
                val k = keyAt(ev.x, ev.y)
                if (k !== touchKey) {
                    cancelHold()
                    touchKey = k
                    invalidate()
                }
                if (touchKey?.code == Codes.BACKSPACE && backspaceRepeat == null) {
                    scheduleBackspaceRepeat()
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                cancelHold()
                backspaceRepeat?.let { removeCallbacks(it) }
                backspaceRepeat = null
                val wasPopup = popupVariants != null
                val k = touchKey
                touchKey = null
                dismissPopup()
                invalidate()
                if (!wasPopup && ev.actionMasked == MotionEvent.ACTION_UP && k != null)
                    handleKey(k)
            }
        }
        return true
    }

    // giữ phím 350ms -> hiện dải dấu (nếu phím có variants và chế độ bật)
    private fun maybeShowHoldPopup(ev: MotionEvent) {
        if (!prefs.longPressAccents || prefs.longPressAccents.not()) return
        val k = touchKey ?: return
        if (k.variants == null || k.main.length != 1) return
        val r = Runnable {
            popupVariants = k.variants
            popupX = ev.x
            popupY = touchY0
            feedback()
            invalidate()
        }
        holdRunnable = r
        postDelayed(r, 350)
    }

    private fun cancelHold() {
        holdRunnable?.let { removeCallbacks(it) }
        holdRunnable = null
    }

    private fun dismissPopup() {
        popupVariants = null
    }

    private fun popupIndexAt(x: Float): Int? {
        val vs = popupVariants ?: return null
        val size = dp(46f)
        var px = (popupX - (vs.length * size + gap * (vs.length - 1)) / 2f)
            .coerceIn(pad, width - pad - (vs.length * size + gap * (vs.length - 1)))
        for (i in vs.indices) {
            if (x >= px && x <= px + size) return i
            px += size + gap
        }
        return null
    }

    private fun scheduleBackspaceRepeat() {
        val r = object : Runnable {
            override fun run() {
                onKey("", Codes.BACKSPACE)
                postDelayed(this, 50)
            }
        }
        backspaceRepeat = r
        postDelayed(r, 400)
    }

    private fun handleKey(k: Key) {
        when (k.code) {
            Codes.SHIFT -> { shiftOn = !shiftOn }
            Codes.MODE_SWITCH -> { vietOn = !vietOn }
            Codes.METHOD_SWITCH -> {
                prefs.method = if (prefs.method == "telex") "vni" else "telex"
                invalidate()
            }
            Codes.NUMBERS -> { numberMode = true }
            Codes.LETTERS -> { numberMode = false }
            Codes.SETTINGS -> onOpenSettings()
            Codes.SPACE -> onKey(" ", Codes.SPACE)
            Codes.ENTER -> onKey("\n", Codes.ENTER)
            Codes.BACKSPACE -> onKey("", Codes.BACKSPACE)
            else -> {
                if (k.main.isNotEmpty()) {
                    val text = if (shiftOn && k.main.length == 1) k.main.uppercase()
                        else k.main
                    if (shiftOn && k.main.length == 1) shiftOn = false
                    onKey(text, k.code)
                }
            }
        }
    }
}
