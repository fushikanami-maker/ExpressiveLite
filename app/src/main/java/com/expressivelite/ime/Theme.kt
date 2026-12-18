package com.expressivelite.ime

/** Màu của một theme. */
data class Theme(
    val name: String,
    val bg: Int,
    val keyBg: Int,
    val keyBgAlt: Int,   // phím chức năng
    val keyText: Int,
    val keyTextAlt: Int,
    val keyPressed: Int,
    val accent: Int
)

object ThemeManager {
    val themes = listOf(
        // Tối mặc định
        Theme("Tối", 0xFF1B1B1F.toInt(), 0xFF2A2A31.toInt(), 0xFF232329.toInt(),
            0xFFF2F2F5.toInt(), 0xFF9E9EA8.toInt(), 0xFF3D3D47.toInt(),
            0xFF4C8DFF.toInt()),
        // AMOLED đen tuyền
        Theme("AMOLED", 0xFF000000.toInt(), 0xFF121212.toInt(), 0xFF0C0C0C.toInt(),
            0xFFEDEDED.toInt(), 0xFF8A8A8A.toInt(), 0xFF2A2A2A.toInt(),
            0xFF4C8DFF.toInt()),
        // Sáng
        Theme("Sáng", 0xFFE8EAED.toInt(), 0xFFFDFDFE.toInt(), 0xFFF1F2F4.toInt(),
            0xFF1C1C1E.toInt(), 0xFF5A5A62.toInt(), 0xFFD5D9E0.toInt(),
            0xFF1A73E8.toInt()),
        // Xanh navy
        Theme("Navy", 0xFF101828.toInt(), 0xFF1C2941.toInt(), 0xFF16213A.toInt(),
            0xFFE8EEFF.toInt(), 0xFF8895B5.toInt(), 0xFF2A3C5F.toInt(),
            0xFF5B8DEF.toInt()),
        // Hồng pastel
        Theme("Pastel", 0xFFF6E8EE.toInt(), 0xFFFFF5F8.toInt(), 0xFFF9E3EC.toInt(),
            0xFF4A2837.toInt(), 0xFF96687D.toInt(), 0xFFF3D3DF.toInt(),
            0xFFD4577E.toInt()),
        // Rừng
        Theme("Rừng", 0xFF12211A.toInt(), 0xFF1C3A2C.toInt(), 0xFF173125.toInt(),
            0xFFE2F5EA.toInt(), 0xFF87A995.toInt(), 0xFF2B5540.toInt(),
            0xFF39C482.toInt())
    )

    fun get(index: Int): Theme = themes[index.coerceIn(0, themes.size - 1)]
}
