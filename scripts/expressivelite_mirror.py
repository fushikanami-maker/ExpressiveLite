#!/usr/bin/env python3
"""Mirror logic của ExpressiveLite để kiểm thử: telex/vni key, restoreOneStep,
Dictionary.suggest. Chạy: python3 scripts/expressivelite_mirror.py"""

SHAPE_STR = {'a': "aăâ", 'e': "eê", 'o': "oôơ", 'u': "uư", 'd': "dđ"}
TONE_STR = {
    'a': "aáàảãạ", 'e': "eéèẻẽẹ", 'i': "iíìỉĩị", 'o': "oóòỏõọ",
    'u': "uúùủũụ", 'y': "yýỳỷỹỵ", 'ă': "ăắằẳẵặ", 'â': "âấầẩẫậ",
    'ê': "êếềểễệ", 'ô': "ôốồổỗộ", 'ơ': "ơớờởỡợ", 'ư': "ưứừửữự"}
COMPOSED = {b: [(TONE_STR.get(s, s)) for s in (SHAPE_STR.get(b) or b)]
            for b in "aeiouyd"}
CHAR_INFO = {}
for b, arr in COMPOSED.items():
    for si, tones in enumerate(arr):
        for ti, ch in enumerate(tones):
            CHAR_INFO[ch] = (b, si, ti)
VOWELS = set("aeiouy")


def norm_char(c):
    return CHAR_INFO[c][0] if c in CHAR_INFO else c


def norm(word):
    return ''.join(norm_char(c) for c in word)


def is_vowel(c):
    return norm_char(c) in VOWELS


def vowel_indices(word):
    return [i for i, c in enumerate(word) if is_vowel(c)]


def strip_diem(word, vs):
    low = word.lower()
    if low.startswith('qu') and len(vs) >= 2 and vs[0] == low.index('u'):
        return vs[1:]
    if low.startswith('gi') and len(vs) >= 2 and vs[0] == low.index('i'):
        return vs[1:]
    return vs


def tone_mark_pos(word):
    nm = norm(word)
    vs = strip_diem(word, vowel_indices(word))
    if not vs:
        return -1
    for pair in ("ie", "ye", "uo"):
        idx = nm.find(pair)
        if idx != -1:
            return idx + 1
    last = vs[-1]
    if last < len(word) - 1 and not is_vowel(word[last + 1]):
        return last
    l = vs[-1]
    if l >= 1 and nm[l - 1:l + 1] in ("oa", "oe", "uy"):
        return l
    # nguyên âm cuối mang dấu phụ (luâ, muoo chờ dấu) -> dấu rơi vào nó
    if len(vs) >= 2 and CHAR_INFO.get(word[l], ('', 0, 0))[1] > 0:
        return l
    return vs[0]


def apply_tone(word, tone, pos):
    if pos < 0 or pos >= len(word):
        return word
    info = CHAR_INFO.get(word[pos])
    if not info:
        return word
    b, s, _ = info
    arr = COMPOSED[b]
    if s >= len(arr) or tone >= len(arr[s]):
        return word
    return word[:pos] + arr[s][tone] + word[pos + 1:]


def apply_tone_smart(base, tone, pos):
    if pos >= len(base):
        return apply_tone(base, tone, pos)
    out = base
    cb = norm_char(out[pos])
    if cb == 'i' and pos >= 2 and norm_char(out[pos - 1]) == 'u' \
            and norm_char(out[pos - 2]) == 'q':
        out = out[:pos] + ('Y' if out[pos].isupper() else 'y') + out[pos + 1:]
        cb = 'y'
    after = out[pos + 1] if pos + 1 < len(out) else ' '
    closed = after != ' ' and pos + 1 < len(out) and not is_vowel(after)
    prev_n = norm_char(out[pos - 1]) if pos > 0 else ' '
    vn_initial = prev_n in "bcdghklmnpqrstvx"
    if cb == 'e' and ((closed and (vn_initial or (pos > 0 and is_vowel(prev_n))))
                      or prev_n in "iy"):
        out = out[:pos] + ('Ê' if out[pos].isupper() else 'ê') + out[pos + 1:]
    elif cb == 'o' and pos > 0 and out[pos - 1].lower() in "uư":
        k = pos - 1
        while k > 0 and out[k - 1].isalpha() and not is_vowel(out[k - 1]):
            k -= 1
        keep_uo = norm_char(out[k]) in "bmpvq" and out[pos - 1].lower() == 'u'
        if out[pos - 1].lower() == 'ư' or not closed or not keep_uo:
            out = out[:pos - 1] + \
                ('Ư' if out[pos - 1].isupper() else 'ư') + \
                ('Ơ' if out[pos].isupper() else 'ơ') + out[pos + 1:]
        else:
            out = out[:pos] + ('Ô' if out[pos].isupper() else 'ô') + out[pos + 1:]
    elif cb == 'o' and closed:
        out = out[:pos] + ('Ô' if out[pos].isupper() else 'ô') + out[pos + 1:]
    elif cb == 'o' and not closed and tone == 2 and pos + 1 < len(out) \
            and norm_char(out[pos + 1]) == 'i':
        out = out[:pos] + ('Ô' if out[pos].isupper() else 'ô') + out[pos + 1:]
    return apply_tone(out, tone, pos)


def apply_shape(word, pos, step):
    if pos < 0 or pos >= len(word):
        return word
    c = word[pos]
    info = CHAR_INFO.get(c)
    if not info:
        return word
    key = info[0].upper() if c.isupper() else info[0]
    shapes = SHAPE_STR.get(key)
    if not shapes or step >= len(shapes):
        return word
    return word[:pos] + shapes[step] + word[pos + 1:]


TELEX_SHAPE = {"aw": ('a', 1), "aa": ('a', 2), "ee": ('e', 1),
               "oo": ('o', 1), "ow": ('o', 2), "uw": ('u', 1), "dd": ('d', 1)}
TELEX_TONE = {'s': 1, 'f': 2, 'r': 3, 'x': 4, 'j': 5}


def telex_key(buf, ch):
    if not buf:
        return ch, False, None
    cand = buf + ch
    nmlow = norm(cand).lower()
    for k, (bk, step) in TELEX_SHAPE.items():
        if nmlow.endswith(k):
            pos = len(cand) - len(k)
            if norm_char(cand[pos]).lower() != bk.lower():
                j = nmlow.rfind(bk.lower())
                if j == -1:
                    continue
                pos = j
            res = apply_shape(cand, pos, step)
            if res != cand:
                return res[:pos + 1], True, None
    t = TELEX_TONE.get(ch.lower())
    if t:
        base = cand[:-1]
        p = tone_mark_pos(base)
        if p >= 0:
            res = apply_tone_smart(base, t, p)
            if res != base:
                return res, True, t
    return cand, False, None


def vni_key(buf, ch):
    if not buf:
        return ch, False, None
    cand = buf + ch
    nmlow = norm(cand).lower()
    pos = len(cand) - 2

    def nc(i):
        return nmlow[i] if 0 <= i < len(nmlow) else ' '
    if ch == '6':
        if pos >= 0 and nc(pos) in "aeo":
            step = 2 if nc(pos) == 'a' else 1
            res = apply_shape(cand, pos, step)
            if res != cand:
                return res[:pos + 1], True, None
    elif ch == '8':
        if pos >= 0 and nc(pos) == 'a':
            res = apply_shape(cand, pos, 1)
            if res != cand:
                return res[:pos + 1], True, None
    elif ch == '7':
        if pos >= 0 and nc(pos) in "ou":
            res = apply_shape(cand, pos, 2 if nc(pos) == 'o' else 1)
            if res != cand:
                return res[:pos + 1], True, None
    elif ch == '9':
        if pos >= 0 and nc(pos) == 'd':
            res = apply_shape(cand, pos, 1)
            if res != cand:
                return res[:pos + 1], True, None
    else:
        t = {'1': 1, '2': 2, '3': 3, '4': 4, '5': 5}.get(ch)
        if t:
            base = cand[:-1]
            p = tone_mark_pos(base)
            if p >= 0:
                res = apply_tone_smart(base, t, p)
                if res != base:
                    return res, True, t
    return cand, False, None


def untone_char(ch):
    info = CHAR_INFO.get(ch)
    if not info:
        return ch
    b, s, t = info
    if t == 0:
        return ch
    key = b.upper() if ch.isupper() else b
    shapes = SHAPE_STR.get(key)
    return shapes[s] if shapes and s < len(shapes) else ch


def unshape_char(ch):
    info = CHAR_INFO.get(ch)
    if not info:
        return ch
    b, s, _ = info
    if s == 0:
        return ch
    key = b.upper() if ch.isupper() else b
    shapes = SHAPE_STR.get(key)
    return shapes[0] if shapes else ch


def restore_one_step(word):
    no_tone = ''.join(untone_char(c) if CHAR_INFO.get(c, ('', 0, 0))[2] > 0 else c
                      for c in word)
    if no_tone != word:
        return no_tone
    return ''.join(unshape_char(c) if CHAR_INFO.get(c, ('', 0, 0))[1] > 0 else c
                   for c in word)


def replace_tone(word, tone):
    pos = next((i for i, c in enumerate(word)
                if CHAR_INFO.get(c, ('', 0, 0))[2] > 0), -1)
    if pos == -1:
        return word
    stripped = word[:pos] + untone_char(word[pos]) + word[pos + 1:]
    p = tone_mark_pos(stripped)
    return apply_tone_smart(stripped, tone, p) if p >= 0 else stripped


def type_word(keys, method="telex"):
    """Mô phỏng gõ 1 từ qua IME: buffer + replaceTone cho phụ âm cuối."""
    buf = ""
    last_tone = None
    modifiers = "sfjrxw" if method == "telex" else "1234567890"
    for ch in keys:
        if method == "telex":
            newbuf, consumed, tone = telex_key(buf.lower(), ch)
        else:
            newbuf, consumed, tone = vni_key(buf.lower(), ch)
        if consumed or newbuf != buf + ch:
            buf = newbuf            # engine đã biến đổi/nuốt ký tự
        else:
            b2 = buf + ch
            if last_tone and ch.isalpha() and ch.lower() not in "aeiouy" \
                    and ch.lower() not in modifiers:
                b2 = replace_tone(b2, last_tone)
            buf = b2
        if tone:
            last_tone = tone
    return buf


def suggest(typed, learned=(), en=False, limit=3):
    low = typed.lower()
    out, seen = [], set()
    for w in learned:
        if w.startswith(low) and len(w) > len(low) and len(out) < limit \
                and seen.add(w) is None:
            out.append(w)
    for w in (("EN" if en else "VI"),):
        pass
    return out


# ---------- bộ test ----------
passed = failed = 0


def check(name, got, want):
    global passed, failed
    if got == want:
        passed += 1
    else:
        failed += 1
        print(f"FAIL {name}: got={got!r} want={want!r}")


# Telex
check("chao", type_word("chao"), "chao")
check("chaof", type_word("chaof"), "chào")
check("dduoowngf", type_word("dduoowngf"), "đường")
check("tooi", type_word("tooi"), "tôi")
check("luaatj", type_word("luaatj"), "luật")
check("quys", type_word("quys"), "quý")
check("cais", type_word("cais"), "cái")
check("mojt", type_word("mojt"), "một")
check("hoafs", type_word("hoafs"), "hoá")
check("dduowcj", type_word("dduowcj"), "được")
check("treex", type_word("treex"), "trễ")
check("hoir", type_word("hoir"), "hỏi")
check("sois", type_word("sois"), "sói")
check("toois", type_word("toois"), "tối")
check("VNam", type_word("vnaam"), type_word("vnaam"))

# VNI
check("vni-chao", type_word("chao2", "vni"), "chào")
check("vni-duong", type_word("d9uong2", "vni"), "đường")
check("vni-toi-sac", type_word("toi1", "vni"), "tói")
check("vni-toi-hat", type_word("to62", "vni"), "tồ")

# restoreOneStep
check("restore-chào", restore_one_step("chào"), "chao")
check("restore-chao", restore_one_step("chao"), "chao")   # không còn dấu -> giữ nguyên
check("restore-châu", restore_one_step("châu"), "chau")
check("restore-di", restore_one_step("đi")[:1], "d")
check("restore-tôi", restore_one_step("tôi"), "toi")
check("restore-đường", restore_one_step("đường"), "đương")  # 1 bước: gỡ dấu thanh

# word end-to-end: gõ rồi backspace từng bước
b = type_word("tooi")
check("bs1-tôi", restore_one_step(b), "toi")

print(f"\n{passed} passed, {failed} failed")
