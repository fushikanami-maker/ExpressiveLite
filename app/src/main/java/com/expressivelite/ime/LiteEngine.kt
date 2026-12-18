package com.expressivelite.ime

/**
 * Engine gõ tiếng Việt Telex + VNI, không phụ thuộc thư viện ngoài.
 * Port từ bản mirror Python đã kiểm thử (scripts/viet_engine_mirror.py).
 *
 * Quy ước:
 * - Telex: s/f/r/x/j = sắc/huyền/hỏi/ngã/nặng; aa=â, aw=ă, ee=ê, oo=ô,
 *   ow=ơ, uw=ư, dd=đ (w/7 cũng biến đôi "uo" thành "ươ" khi đặt dấu).
 * - VNI: 1..5 = dấu; a6=â, a8=ă, e6=ê, o6=ô, o7=ơ, u7=ư, d9=đ.
 * - Vị trí dấu theo chuẩn hiện đại (unikey/m17n mới: hoà, thuý).
 * - i sau "qu" được đổi thành y khi đặt dấu (quý).
 * - Dấu được đặt lại tự động khi gõ thêm phụ âm sau (luật -> luật).
 */
object VietEngine {

    // ---------- bảng ký tự ----------

    private val SHAPE_STR = mapOf(
        'a' to "aăâ", 'e' to "eê", 'o' to "oôơ", 'u' to "uư", 'd' to "dđ",
        'A' to "AĂÂ", 'E' to "EÊ", 'O' to "OÔƠ", 'U' to "UƯ", 'D' to "DĐ"
    )

    private val TONE_STR = mapOf(
        'a' to "aáàảãạ", 'e' to "eéèẻẽẹ", 'i' to "iíìỉĩị", 'o' to "oóòỏõọ",
        'u' to "uúùủũụ", 'y' to "yýỳỷỹỵ", 'ă' to "ăắằẳẵặ", 'â' to "âấầẩẫậ",
        'ê' to "êếềểễệ", 'ô' to "ôốồổỗộ", 'ơ' to "ơớờởỡợ", 'ư' to "ưứừửữự",
        'A' to "AÁÀẢÃẠ", 'E' to "EÉÈẺẼẸ", 'I' to "IÍÌỈĨỊ", 'O' to "OÓÒỎÕỌ",
        'U' to "UÚÙỦŨỤ", 'Y' to "YÝỲỶỸỴ", 'Ă' to "ĂẮẰẲẴẶ", 'Â' to "ÂẤẦẨẪẬ",
        'Ê' to "ÊẾỀỂỄỆ", 'Ô' to "ÔỐỒỔỖỘ", 'Ơ' to "ƠỚỜỞỠỢ", 'Ư' to "ƯỨỪỬỮỰ"
    )

    // COMPOSED[base][shape][tone] -> ký tự
    private val COMPOSED: Map<Char, List<String>> = run {
        val m = HashMap<Char, List<String>>()
        for (b in "aeiouyd" + "AEIOUYD") {
            val shapes = SHAPE_STR[b] ?: b.toString()
            m[b] = shapes.map { TONE_STR[it] ?: it.toString() }
        }
        m
    }

    // CHAR_INFO: ký tự -> (base, shape, tone)
    private val CHAR_INFO: Map<Char, Triple<Char, Int, Int>> = run {
        val m = HashMap<Char, Triple<Char, Int, Int>>()
        for ((b, arr) in COMPOSED) {
            for ((s, tones) in arr.withIndex()) {
                for ((t, ch) in tones.withIndex()) m[ch] = Triple(b, s, t)
            }
        }
        m
    }

    private const val VOWEL_BASES = "aeiouy"

    // ---------- hàm cơ bản ----------

    private fun normChar(ch: Char): Char = CHAR_INFO[ch]?.first ?: ch

    private fun norm(word: String): String {
        val sb = StringBuilder(word.length)
        for (c in word) sb.append(normChar(c))
        return sb.toString()
    }

    /** Dạng ascii không dấu, phục vụ từ điển gợi ý. */
    fun ascii(word: String): String = norm(word).lowercase()

    private fun isVowelBase(c: Char): Boolean =
        normChar(c) in VOWEL_BASES

    private fun vowelIndices(word: String): List<Int> {
        val out = ArrayList<Int>()
        for ((i, c) in word.withIndex()) if (isVowelBase(c)) out.add(i)
        return out
    }

    private fun stripDiem(word: String, vs: List<Int>): List<Int> {
        val low = word.lowercase()
        if (low.startsWith("qu") && vs.size >= 2 && vs[0] == low.indexOf('u'))
            return vs.drop(1)
        if (low.startsWith("gi") && vs.size >= 2 && vs[0] == low.indexOf('i'))
            return vs.drop(1)
        return vs
    }

    /** Vị trí đặt dấu thanh chuẩn (theo thứ tự ưu tiên đã kiểm thử). */
    fun toneMarkPos(word: String): Int {
        val nm = norm(word)
        var vs = stripDiem(word, vowelIndices(word))
        if (vs.isEmpty()) return -1
        // cặp âm chính ie / ye / uo (kể cả có dấu: iê,yê,uô,ươ) -> chữ 2 của cặp
        for (pair in listOf("ie", "ye", "uo")) {
            val idx = nm.indexOf(pair)
            if (idx != -1) return idx + 1
        }
        // phụ âm cuối thật -> nguyên âm cuối
        val last = vs.last()
        if (last < word.length - 1 && !isVowelBase(word[last + 1])) return last
        // vần mở -> nguyên âm đầu, trừ oa/oe/uy -> chữ cuối (chuẩn mới: hoà, thuý)
        val l = vs.last()
        if (l >= 1 && nm.substring(l - 1, l + 1) in listOf("oa", "oe", "uy")) return l
        // nguyên âm cuối mang dấu phụ (luâ, muoo chờ dấu) -> dấu rơi vào nó
        if (vs.size >= 2 && (CHAR_INFO[word[l]]?.second ?: 0) > 0) return l
        return vs.first()
    }

    private fun applyTone(word: String, tone: Int, pos: Int): String {
        if (pos < 0 || pos >= word.length) return word
        val info = CHAR_INFO[word[pos]] ?: return word
        val (b, s, _) = info
        val arr = COMPOSED[b] ?: return word
        if (s >= arr.size || tone >= arr[s].length) return word
        return word.substring(0, pos) + arr[s][tone] + word.substring(pos + 1)
    }

    /** Đặt dấu kèm nâng cấp thông minh (xem doc của applyToneSmart). */
    fun applyToneSmart(base: String, tone: Int, pos: Int): String {
        if (pos >= base.length) return applyTone(base, tone, pos)
        var out = base
        var cb = normChar(out[pos])
        // 'i' sau "qu" -> y (quý)
        if (cb == 'i' && pos >= 2 && normChar(out[pos - 1]) == 'u' &&
            normChar(out[pos - 2]) == 'q'
        ) {
            out = out.substring(0, pos) +
                (if (out[pos].isUpperCase()) 'Y' else 'y') + out.substring(pos + 1)
            cb = 'y'
        }
        val after = if (pos + 1 < out.length) out[pos + 1] else ' '
        val closed = after != ' ' && pos + 1 < out.length && !isVowelBase(after)
        val prevN = if (pos > 0) normChar(out[pos - 1]) else ' '
        val vnInitial = prevN in "bcdghklmnpqrstvx"
        when {
            cb == 'e' && ((closed && (vnInitial || (pos > 0 && isVowelBase(prevN))))
                    || prevN in "iy") -> {
                out = out.substring(0, pos) +
                    (if (out[pos].isUpperCase()) 'Ê' else 'ê') + out.substring(pos + 1)
            }
            cb == 'o' && pos > 0 && out[pos - 1].lowercaseChar() in "uư" -> {
                var k = pos - 1
                while (k > 0 && out[k - 1].isLetter() && !isVowelBase(out[k - 1])) k--
                val keepUo = normChar(out[k]) in "bmpvq" &&
                    out[pos - 1].lowercaseChar() == 'u'
                if (out[pos - 1].lowercaseChar() == 'ư' || !closed || !keepUo) {
                    val prev = out[pos - 1]
                    val u2 = if (prev.isUpperCase()) 'Ư' else 'ư'
                    val o2 = if (out[pos].isUpperCase()) 'Ơ' else 'ơ'
                    out = out.substring(0, pos - 1) + u2.toString() + o2 +
                        out.substring(pos + 1)
                } else {
                    // vần uôn/uông giữ u+ô (quốc, muốn, buồn...)
                    out = out.substring(0, pos) +
                        (if (out[pos].isUpperCase()) 'Ô' else 'ô') + out.substring(pos + 1)
                }
            }
            cb == 'o' && closed -> {
                // 'o' có phụ âm cuối (không thuộc cặp uo) -> ô (mốt, chốt...)
                out = out.substring(0, pos) +
                    (if (out[pos].isUpperCase()) 'Ô' else 'ô') + out.substring(pos + 1)
            }
            cb == 'o' && !closed && tone == 2 && pos + 1 < out.length &&
                normChar(out[pos + 1]) == 'i' -> {
                // vần "ôi" + huyền -> có mũ (tôi, hồi, nồi...)
                out = out.substring(0, pos) +
                    (if (out[pos].isUpperCase()) 'Ô' else 'ô') + out.substring(pos + 1)
            }
        }
        return applyTone(out, tone, pos)
    }

    private fun applyShape(word: String, pos: Int, step: Int): String {
        if (pos < 0 || pos >= word.length) return word
        val c = word[pos]
        val info = CHAR_INFO[c] ?: return word
        val key = if (c.isUpperCase()) info.first.uppercaseChar() else info.first
        val shapes = SHAPE_STR[key] ?: return word
        if (step >= shapes.length) return word
        return word.substring(0, pos) + shapes[step] + word.substring(pos + 1)
    }

    // ---------- Telex ----------

    private val TELEX_SHAPE = mapOf(
        "aw" to Pair('a', 1), "aa" to Pair('a', 2), "ee" to Pair('e', 1),
        "oo" to Pair('o', 1), "ow" to Pair('o', 2), "uw" to Pair('u', 1),
        "dd" to Pair('d', 1)
    )
    private val TELEX_TONE = mapOf('s' to 1, 'f' to 2, 'r' to 3, 'x' to 4, 'j' to 5)

    /**
     * Xử lý 1 phím Telex.
     * @return Triple(buf mới, đã biến đổi, giá trị dấu thanh nếu vừa đặt)
     */
    fun telexKey(buf: String, ch: Char): Triple<String, Boolean, Int?> {
        if (buf.isEmpty()) return Triple(ch.toString(), false, null)
        val cand = buf + ch
        val nmlow = norm(cand).lowercase()
        for ((k, v) in TELEX_SHAPE) {
            if (nmlow.endsWith(k)) {
                val (bk, step) = v
                var pos = cand.length - k.length
                if (normChar(cand[pos]).lowercaseChar() != bk.lowercaseChar()) {
                    val j = nmlow.lastIndexOf(bk.lowercaseChar())
                    if (j == -1) continue
                    pos = j
                }
                val res = applyShape(cand, pos, step)
                if (res != cand) return Triple(res.substring(0, pos + 1), true, null)
            }
        }
        val t = TELEX_TONE[ch.lowercaseChar()]
        if (t != null) {
            val base = cand.dropLast(1)
            val p = toneMarkPos(base)
            if (p >= 0) {
                val res = applyToneSmart(base, t, p)
                if (res != base) return Triple(res, true, t)
            }
        }
        return Triple(cand, false, null)
    }

    // ---------- VNI ----------

    /** @return Triple(buf mới, đã biến đổi, giá trị dấu thanh nếu vừa đặt) */
    fun vniKey(buf: String, ch: Char): Triple<String, Boolean, Int?> {
        if (buf.isEmpty()) return Triple(ch.toString(), false, null)
        val cand = buf + ch
        val nmlow = norm(cand).lowercase()
        val pos = cand.length - 2
        fun nc(i: Int): Char = if (i in nmlow.indices) nmlow[i] else ' '
        if (ch == '6') {
            if (pos >= 0 && nc(pos) in "aeo") {
                val step = if (nc(pos) == 'a') 2 else 1
                val res = applyShape(cand, pos, step)
                if (res != cand) return Triple(res.substring(0, pos + 1), true, null)
            }
        } else if (ch == '8') {
            if (pos >= 0 && nc(pos) == 'a') {
                val res = applyShape(cand, pos, 1)
                if (res != cand) return Triple(res.substring(0, pos + 1), true, null)
            }
        } else if (ch == '7') {
            if (pos >= 0 && nc(pos) in "ou") {
                val res = applyShape(cand, pos, if (nc(pos) == 'o') 2 else 1)
                if (res != cand) return Triple(res.substring(0, pos + 1), true, null)
            }
        } else if (ch == '9') {
            if (pos >= 0 && nc(pos) == 'd') {
                val res = applyShape(cand, pos, 1)
                if (res != cand) return Triple(res.substring(0, pos + 1), true, null)
            }
        } else {
            val t = mapOf('1' to 1, '2' to 2, '3' to 3, '4' to 4, '5' to 5)[ch]
            if (t != null) {
                val base = cand.dropLast(1)
                val p = toneMarkPos(base)
                if (p >= 0) {
                    val res = applyToneSmart(base, t, p)
                    if (res != base) return Triple(res, true, t)
                }
            }
        }
        return Triple(cand, false, null)
    }

    /** Vị trí ký tự đầu tiên đang mang dấu thanh, hoặc -1. */
    fun toneIndexIn(word: String): Int =
        word.indexOfFirst { (CHAR_INFO[it]?.third ?: 0) > 0 }

    /**
     * Đặt lại dấu thanh sau khi gõ thêm ký tự: gỡ dấu cũ khỏi vị trí hiện tại,
     * đặt vào vị trí chuẩn mới ("luâ" + "t" -> "luật").
     */
    fun replaceTone(word: String, tone: Int): String {
        val pos = toneIndexIn(word)
        if (pos == -1) return word
        val stripped = word.substring(0, pos) + untoneChar(word[pos]) +
            word.substring(pos + 1)
        val p = toneMarkPos(stripped)
        return if (p >= 0) applyToneSmart(stripped, tone, p) else stripped
    }

    /** Gỡ dấu thanh khỏi 1 ký tự (giữ dấu phụ). */
    fun untoneChar(ch: Char): Char {
        val info = CHAR_INFO[ch] ?: return ch
        val (b, s, t) = info
        if (t == 0) return ch
        val key = if (ch.isUpperCase()) b.uppercaseChar() else b
        val shapes = SHAPE_STR[key] ?: return ch
        return if (s < shapes.length) shapes[s] else ch
    }

    /** Gỡ dấu phụ khỏi 1 ký tự (â -> a, đ -> d, giữ dấu thanh nếu có). */
    fun unshapeChar(ch: Char): Char {
        val info = CHAR_INFO[ch] ?: return ch
        val (b, s, _) = info
        if (s == 0) return ch
        val key = if (ch.isUpperCase()) b.uppercaseChar() else b
        val shapes = SHAPE_STR[key] ?: return ch
        return shapes[0]
    }

    /**
     * Phục hồi 1 bước khi backspace (kiểu Laban Key):
     * "chào" -> "chao" (gỡ dấu thanh) -> "cha" (gỡ dấu phụ).
     */
    fun restoreOneStep(word: String): String {
        val noTone = buildString {
            for (c in word) append(if ((CHAR_INFO[c]?.third ?: 0) > 0) untoneChar(c) else c)
        }
        if (noTone != word) return noTone
        return buildString {
            for (c in word) append(if ((CHAR_INFO[c]?.second ?: 0) > 0) unshapeChar(c) else c)
        }
    }
}
