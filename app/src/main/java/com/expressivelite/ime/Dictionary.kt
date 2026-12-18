package com.expressivelite.ime

/**
 * Từ điển gợi ý gọn nhúng (không file ngoài, không mạng).
 * - VI: dạng KHÔNG DẤU (ascii); lúc gợi ý sẽ khớp theo ascii và render lại dấu.
 * - EN: từ phổ biến, dùng khi tắt gõ tiếng Việt (phím EN).
 * Danh sách tần suất cao, nhẹ (~15KB bộ nhớ), khớp prefix bằng duyệt tuyến tính.
 */
object Dictionary {

    // tiếng Việt không dấu, thứ tự ~ theo tần suất dùng
    val VI = listOf(
        "khong", "co", "va", "la", "nguoi", "nhung", "cua", "cho", "trong", "voi",
        "mot", "hai", "ba", "nam", "toi", "chung", "chungtoi", "chungta", "cac", "ban",
        "anh", "chi", "em", "ong", "ba", "me", "cha", "con", "hoc", "sinh",
        "lam", "viec", "tu", "theo", "tren", "duoi", "khi", "neu", "de", "can",
        "phai", "nen", "se", "da", "dang", "roi", "van", "cung", "nhu", "do",
        "noi", "nay", "kia", "ma", "thi", "hay", "gan", "xa", "lon", "nho",
        "tot", "dep", "xau", "moi", "cu", "cao", "thap", "nhanh", "cham", "nhieu",
        "it", "tatca", "moi", "gi", "ai", "o", "dau", "sao", "vi", "boi",
        "nhung", "tuy", "dau", "chuanbi", "batdau", "ketthuc", "tieptuc", "dung", "sai", "that",
        "nha", "truong", "congty", "congviec", "tien", "gia", "sanpham", "dichvu", "khachhang", "thitruong",
        "xinchao", "chao", "camon", "on", "loi", "chao", "tam", "danhxa", "nhin", "nghe",
        "noi", "doc", "viet", "anh", "hinh", "am", "nhac", "phim", "thegioi", "datnuoc",
        "thaudo", "hanoi", "saigon", "vietnam", "hnay", "hqua", "homa", "nay", "mai", "moi",
        "dangyeu", "yeu", "thuong", "hanhphuc", "vui", "buon", "tuc", "ngacnhien", "hailong", "thatvong",
        "di", "ve", "den", "roi", "khoi", "nghi", "nguoi", "lacduong", "duhoc", "thamquan",
        "an", "uong", "ngu", "thucday", "dihoctot", "giay", "gio", "phut", "giay", "tuan",
        "thang", "nam", "mua", "he", "thu", "dong", "xuan", "ngay", "dem", "sang",
        "trua", "chieu", "toi", "buoi", "khigian", "cohoi", "codong", "khanang", "kinnghiem", "hoctap",
        "trinhdohocvan", "baitap", "baikiemtra", "kythi", "chungchi", "bangkhoahoc", "congnghe", "thongtin", "dienthoai", "maytinh",
        "internet", "email", "tinnhan", "goiten", "sosanh", "capnhat", "caidat", "hethong", "phanmem", "phanung"
    )

    // tiếng Anh tần suất cao
    val EN = listOf(
        "the", "and", "that", "have", "for", "not", "with", "you", "this", "but",
        "his", "from", "they", "say", "her", "she", "will", "one", "all", "would",
        "there", "their", "what", "out", "about", "who", "get", "which", "when", "make",
        "can", "like", "time", "just", "him", "know", "take", "people", "into", "year",
        "your", "good", "some", "could", "them", "see", "other", "than", "then", "now",
        "look", "only", "come", "its", "over", "also", "back", "after", "use", "two",
        "how", "our", "work", "first", "well", "way", "even", "new", "want", "any",
        "these", "give", "day", "most", "us", "hello", "thanks", "please", "sorry", "welcome",
        "morning", "night", "today", "tomorrow", "yesterday", "week", "month", "year", "hour", "minute",
        "love", "happy", "sad", "great", "nice", "bad", "best", "better", "need", "help",
        "think", "feel", "know", "understand", "remember", "forget", "start", "stop", "continue", "finish",
        "home", "school", "work", "office", "money", "price", "product", "service", "customer", "market",
        "phone", "computer", "internet", "email", "message", "system", "software", "update", "download", "install",
        "keyboard", "typing", "word", "letter", "language", "vietnamese", "english", "screen", "touch", "quick"
    )

    private val viSet = HashSet(VI)
    private val enSet = HashSet(EN)

    /** Từ có trong từ điển sẵn? */
    fun isKnownVi(w: String): Boolean = w.lowercase() in viSet
    fun isKnownEn(w: String): Boolean = w.lowercase() in enSet

    /**
     * Gợi ý từ cho buffer người dùng đang gõ.
     * @param typed dạng ascii (đã strip dấu) của từ đang gõ
     * @param learned các từ người dùng đã dùng trước đó (ưu tiên cao)
     * @param en true nếu đang ở chế độ EN
     * @return tối đa 3 từ dạng ascii (IME sẽ render lại dấu từ buffer hoặc để nguyên)
     */
    fun suggest(typed: String, learned: Set<String>, en: Boolean, limit: Int = 3): List<String> {
        if (typed.length < 1) return emptyList()
        val low = typed.lowercase()
        val out = ArrayList<String>(limit)
        val seen = HashSet<String>()

        // 1. từ người dùng đã học khớp prefix
        for (w in learned) {
            if (w.startsWith(low) && w.length > low.length) {
                if (out.size < limit && seen.add(w)) out.add(w)
            }
        }
        // 2. từ điển chính
        val dict = if (en) EN else VI
        for (w in dict) {
            if (w.startsWith(low) && w.length > low.length) {
                if (out.size < limit && seen.add(w)) out.add(w)
            }
        }
        // 3. khớp chính xác -> tự động thêm từ đó (mới học được)
        if (low.length >= 2 && out.isEmpty() && low !in dict && seen.add(low)) {
            // không gợi ý gì thêm nếu không có từ khớp
            return emptyList()
        }
        return out
    }
}
