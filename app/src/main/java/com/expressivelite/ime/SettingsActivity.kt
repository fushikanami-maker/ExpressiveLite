package com.expressivelite.ime

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.CompoundButton
import android.widget.LinearLayout
import android.widget.SeekBar
import android.widget.Switch
import android.widget.TextView
import android.widget.Toast

/** Màn hình cài đặt dựng thuần bằng code (không XML layout, không AndroidX). */
class SettingsActivity : Activity() {

    private lateinit var prefs: Prefs

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        prefs = Prefs(this)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            val d = GradientDrawable()
            d.setColor(0xFF14141A.toInt())
            background = d
            setPadding(dp(20), dp(24), dp(20), dp(24))
        }

        fun title(text: String) = TextView(this).apply {
            this.text = text
            setTextColor(0xFF9E9EA8.toInt())
            textSize = 13f
            typeface = Typeface.DEFAULT_BOLD
            setPadding(0, dp(16), 0, dp(6))
        }

        fun card(): LinearLayout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            val d = GradientDrawable()
            d.setColor(0xFF1F1F27.toInt())
            d.cornerRadius = dp(14).toFloat()
            background = d
            setPadding(dp(16), dp(4), dp(16), dp(4))
        }

        fun switchRow(label: String, value: Boolean, onChange: (Boolean) -> Unit): View {
            val row = LinearLayout(this@SettingsActivity).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
                setPadding(0, dp(10), 0, dp(10))
            }
            val tv = TextView(this@SettingsActivity).apply {
                text = label
                setTextColor(0xFFF2F2F5.toInt())
                textSize = 16f
                layoutParams = LinearLayout.LayoutParams(0,
                    ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            }
            val sw = Switch(this@SettingsActivity).apply {
                isChecked = value
                setOnCheckedChangeListener(
                    CompoundButton.OnCheckedChangeListener { _, v ->
                        onChange(v)
                    }
                )
            }
            row.addView(tv)
            row.addView(sw)
            return row
        }

        val header = TextView(this).apply {
            text = "ExpressiveLite — bàn phím nhẹ"
            setTextColor(0xFFFFFFFF.toInt())
            textSize = 20f
            typeface = Typeface.DEFAULT_BOLD
        }
        root.addView(header)
        val sub = TextView(this).apply {
            text = "Không Internet • không thu thập dữ liệu • APK ~2MB"
            setTextColor(0xFF8A8A94.toInt())
            textSize = 12f
        }
        root.addView(sub)

        root.addView(title("BỘ GÕ"))
        val c1 = card()
        c1.addView(switchRow("Gõ tiếng Việt (Telex/VNI)", prefs.enabled) {
            prefs.enabled = it
        })
        root.addView(c1)

        root.addView(title("KIỂU GÕ"))
        val c2 = card()
        c2.addView(makeChoiceRow("Telex", "VNI", prefs.method) {
            prefs.method = it
        })
        root.addView(c2)

        root.addView(title("GỢI Ý & TRẢI NGHIỆM"))
        val c3 = card()
        c3.addView(switchRow("Thanh gợi ý từ (VI/EN)", prefs.suggestionsOn) {
            prefs.suggestionsOn = it
        })
        c3.addView(switchRow("Giữ phím hiện dải dấu (a, e, o...)", prefs.longPressAccents) {
            prefs.longPressAccents = it
        })
        c3.addView(switchRow("Tự viết hoa đầu câu", prefs.autoCapitalize) {
            prefs.autoCapitalize = it
        })
        c3.addView(switchRow("Space 2 lần -> dấu chấm", prefs.doubleSpacePeriod) {
            prefs.doubleSpacePeriod = it
        })
        val btnClear = Button(this).apply {
            text = "Xoá ${prefs.learnedWords().size} từ đã học"
            setAllCaps(false)
            setOnClickListener {
                val sp = getSharedPreferences("expressivelite", MODE_PRIVATE)
                sp.edit().remove("learned").apply()
                Toast.makeText(this@SettingsActivity, "Đã xoá từ đã học",
                    Toast.LENGTH_SHORT).show()
                recreate()
            }
        }
        c3.addView(btnClear)
        root.addView(c3)

        root.addView(title("GIAO DIỆN"))
        val c4 = card()
        c4.addView(themePicker())
        root.addView(c4)

        root.addView(title("CAO PHÍM — ${prefs.keyHeightDp}dp"))
        val seek = SeekBar(this).apply {
            max = 30
            progress = prefs.keyHeightDp - 34
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(sb: SeekBar?, v: Int, fromUser: Boolean) {
                    if (fromUser) prefs.keyHeightDp = v + 34
                }
                override fun onStartTrackingTouch(sb: SeekBar?) {}
                override fun onStopTrackingTouch(sb: SeekBar?) {}
            })
        }
        root.addView(seek)

        root.addView(title("PHẢN HỒI"))
        val c5 = card()
        c5.addView(switchRow("Rung khi nhấn", prefs.haptic) { prefs.haptic = it })
        c5.addView(switchRow("Âm thanh nhấn phím", prefs.sound) { prefs.sound = it })
        c5.addView(switchRow("Luôn hiện hàng số", prefs.numberRow) {
            prefs.numberRow = it
            Toast.makeText(this, "Áp dụng lần tới khi mở bàn phím", Toast.LENGTH_SHORT).show()
        })
        root.addView(c5)

        root.addView(title("HƯỚNG DẪN"))
        val c6 = card()
        val guide = TextView(this).apply {
            text = "1. Mở Cài đặt hệ thống → Quản lý ngôn ngữ & nhập\n" +
                "2. Bật “ExpressiveLite” trong danh sách bàn phím\n" +
                "3. Trong ô nhập liệu, chọn bàn phím ExpressiveLite\n" +
                "4. Phím T/V đổi Telex ↔ VNI; phím VI/EN bật tắt gõ tiếng Việt\n" +
                "5. Giữ phím a/e/o/u/d/i/y để chọn dấu trực tiếp"
            setTextColor(0xFFC9C9D2.toInt())
            textSize = 13f
            setPadding(0, dp(12), 0, dp(14))
        }
        c6.addView(guide)
        val btnEnable = Button(this).apply {
            text = "Mở cài đặt bàn phím hệ thống"
            setOnClickListener {
                try {
                    startActivity(Intent("android.settings.INPUT_METHOD_SETTINGS"))
                } catch (e: Exception) {
                    Toast.makeText(this@SettingsActivity,
                        "Không mở được cài đặt hệ thống", Toast.LENGTH_SHORT).show()
                }
            }
        }
        c6.addView(btnEnable)
        root.addView(c6)

        val scroll = android.widget.ScrollView(this).apply { addView(root) }
        setContentView(scroll)
    }

    private fun makeChoiceRow(
        a: String, b: String, current: String, onChange: (String) -> Unit
    ): View {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(10), 0, dp(10))
        }
        for ((label, value) in listOf(a to a.lowercase(), b to b.lowercase())) {
            val btn = Button(this).apply {
                text = label
                setAllCaps(false)
                setTextColor(if (current == value) Color.WHITE else 0xFF9E9EA8.toInt())
                val d = GradientDrawable().apply {
                    cornerRadius = dp(10).toFloat()
                    setColor(if (current == value) 0xFF4C8DFF.toInt() else 0xFF2A2A33.toInt())
                }
                background = d
                layoutParams = LinearLayout.LayoutParams(0,
                    ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    setMargins(dp(4), 0, dp(4), 0)
                }
                setOnClickListener {
                    onChange(value)
                    Toast.makeText(this@SettingsActivity,
                        "Đã chọn $label", Toast.LENGTH_SHORT).show()
                    recreate()
                }
            }
            row.addView(btn)
        }
        return row
    }

    private fun themePicker(): View {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(10), 0, dp(10))
        }
        ThemeManager.themes.forEachIndexed { i, t ->
            val v = View(this).apply {
                val d = GradientDrawable().apply {
                    cornerRadius = dp(10).toFloat()
                    setColor(t.keyBg)
                    setStroke(dp(2), if (i == prefs.themeIndex) t.accent else 0x00000000)
                }
                background = d
                layoutParams = LinearLayout.LayoutParams(0, dp(40), 1f).apply {
                    setMargins(dp(4), 0, dp(4), 0)
                }
                setOnClickListener {
                    prefs.themeIndex = i
                    Toast.makeText(this@SettingsActivity,
                        "Theme “${t.name}”", Toast.LENGTH_SHORT).show()
                    recreate()
                }
            }
            row.addView(v)
        }
        return row
    }

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()
}
