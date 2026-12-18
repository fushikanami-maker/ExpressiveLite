package com.expressivelite.ime

import android.content.Context
import android.content.SharedPreferences

/**
 * Cấu hình lưu bằng SharedPreferences thuần, không quyền nào, không mạng.
 * Từ người dùng học thêm lưu trong cùng file (cap 200 từ).
 */
class Prefs(context: Context) {

    private val sp: SharedPreferences =
        context.getSharedPreferences("expressivelite", Context.MODE_PRIVATE)

    var enabled: Boolean
        get() = sp.getBoolean("enabled", true)
        set(v) = sp.edit().putBoolean("enabled", v).apply()

    /** "telex" hoặc "vni" */
    var method: String
        get() = sp.getString("method", "telex") ?: "telex"
        set(v) = sp.edit().putString("method", v).apply()

    /** cao phím tính bằng dp */
    var keyHeightDp: Int
        get() = sp.getInt("keyHeight", 46)
        set(v) = sp.edit().putInt("keyHeight", v).apply()

    /** index theme trong ThemeManager.themes */
    var themeIndex: Int
        get() = sp.getInt("theme", 0)
        set(v) = sp.edit().putInt("theme", v).apply()

    var haptic: Boolean
        get() = sp.getBoolean("haptic", true)
        set(v) = sp.edit().putBoolean("haptic", v).apply()

    var sound: Boolean
        get() = sp.getBoolean("sound", false)
        set(v) = sp.edit().putBoolean("sound", v).apply()

    var numberRow: Boolean
        get() = sp.getBoolean("numberRow", false)
        set(v) = sp.edit().putBoolean("numberRow", v).apply()

    var suggestionsOn: Boolean
        get() = sp.getBoolean("suggestions", true)
        set(v) = sp.edit().putBoolean("suggestions", v).apply()

    /** giữ phím chữ cái nền (a, e, o, u, d, i, y) hiện dải dấu */
    var longPressAccents: Boolean
        get() = sp.getBoolean("longPressAccents", true)
        set(v) = sp.edit().putBoolean("longPressAccents", v).apply()

    /** tự viết hoa chữ đầu câu */
    var autoCapitalize: Boolean
        get() = sp.getBoolean("autoCap", true)
        set(v) = sp.edit().putBoolean("autoCap", v).apply()

    /** nhấn space 2 lần liên tiếp -> dấu chấm */
    var doubleSpacePeriod: Boolean
        get() = sp.getBoolean("doubleSpace", true)
        set(v) = sp.edit().putBoolean("doubleSpace", v).apply()

    /** độ rung khi nhấn phím (ms) */
    var hapticMs: Int
        get() = sp.getInt("hapticMs", 20)
        set(v) = sp.edit().putInt("hapticMs", v).apply()

    // ---------- từ người dùng học ----------

    fun learnedWords(): MutableSet<String> =
        sp.getStringSet("learned", LinkedHashSet())?.toMutableSet() ?: LinkedHashSet()

    fun addLearned(word: String) {
        val set = learnedWords()
        set.add(word.lowercase())
        // giữ 200 từ gần nhất (giữ nguyên thứ tự chèn, bỏ đầu danh sách)
        while (set.size > 200) set.remove(set.first())
        sp.edit().putStringSet("learned", set).apply()
    }
}
