package com.expressive.keyboard

import android.app.Activity
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.WindowManager
import android.view.inputmethod.InputMethodManager
import android.widget.EditText
import android.widget.FrameLayout

/** Debug-only text field used to exercise the real IME through UIAutomator. */
class ImeSmokeActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Start in Vietnamese so the UI smoke test exercises the Telex path from its first key.
        getSharedPreferences("expressive_keyboard_v8_data", MODE_PRIVATE)
            .edit().putString("last_language", "vi").apply()
        val input = EditText(this).apply {
            contentDescription = "ime-smoke-input"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE
            textSize = 20f
            setSingleLine(false)
            gravity = Gravity.TOP or Gravity.START
        }
        currentInput = input
        setContentView(FrameLayout(this).apply {
            setPadding(24, 24, 24, 24)
            addView(input, FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.WRAP_CONTENT
            ))
        })
        window.setSoftInputMode(
            WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE or
                WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
        )
        input.requestFocus()
        input.postDelayed({
            (getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager)
                .showSoftInput(input, InputMethodManager.SHOW_IMPLICIT)
        }, 250)
    }

    override fun onDestroy() {
        currentInput = null
        super.onDestroy()
    }

    companion object {
        @Volatile var currentInput: EditText? = null
    }
}
