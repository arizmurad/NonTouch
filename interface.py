"""Display translations. Keyboard event identifiers stay language independent."""
EN = {
    "Əl görünmür": "No hand", "Kənara yaxın": "Near edge",
    "İki əl görünür": "Both hands", "Sağ əl görünür": "Right hand", "Sol əl görünür": "Left hand",
    "Sağ ovucunu aç": "Open right palm", "Maus dayanıb": "Mouse paused",
    "Sağ əli axtarıram": "Finding right hand", "İzləyir": "Tracking",
    "İkiqat klik": "Double click", "Sol klik": "Left click", "Sağ klik": "Right click",
    "Sürüklə": "Drag", "V · sürüşdür": "V · scroll", "Baş · sağ": "Thumb · right click",
    "Burax": "Released", "Sürüşdür": "Scroll", "Üç barmaq · sol klik": "Curl three · left click",
    "Sağ ovuc · maus": "Right palm · mouse", "İki ovuc · klaviatura": "Two palms · keyboard",
    "F12 · çıxış": "F12 · exit", "Maus": "Mouse", "Sınaq": "Demo", "Dodaq": "Lip reading",
    "Çıxış üçün saxla": "Hold to exit", "SOL ƏL": "LEFT HAND", "SAĞ ƏL": "RIGHT HAND",
    "Əli aç": "Open hand", "Basıldı": "Pressed", "Basılır…": "Pressing…", "Hazır": "Ready",
    "Sil": "Bksp", "Boşluq": "Space", "Yaz": "Type", "Çıxış": "Exit",
    "Sol": "Left", "Sağ": "Right", "İki yumruq · bağla": "Two fists · close",
    "İki əl · yaz    Tək sağ əl · işarət və baş barmaqla seç": "Type with both hands or pinch with your right hand",
    "Açıq əl · yönəlt    Son üç barmağı yum · bas": "Open hand to aim    Curl the last three fingers to press",
    "Hər iki əli göstər": "Show both hands", "İki əlin barmaqlarını rahat aç": "Relax and open both hands",
    "Biləkləri əy, barmaqları kameraya tərəf uzat": "Bend your wrists and point toward the camera",
    "Sıra üçün bir əli qaldır və ya endir    G və H üçün işarət barmağını ortaya uzat": "Move up or down for rows    Reach inward for G and H",
    "Əlləri yazı pozasında sabit saxla": "Hold your hands in typing position",
    "Baş barmaq · təsdiq": "Thumb · confirm", "Yumruq · ləğv": "Fist · cancel",
    "EN · üç barmaq": "EN · three fingers", "İki əllə üç · məşq": "Both hands · train",
    "Üz aydın görünmür": "Face unclear", "Hərəkət görünmədi": "No motion",
    "Üz itdi, yenidən sına": "Face lost, retry", "Məşq tamamlandı": "Training complete",
    "setup_lips.py işə sal": "Run setup_lips.py", "Ləğv edildi": "Cancelled",
    "Saxlama xətası": "Save failed", "Yazıldı": "Typed", "Model xətası": "Model error",
    "Aydın olmadı, yenidən sına": "Unclear, retry", "Oxunur…": "Reading…",
    "Təkrar": "Retry", "Hazırlaş": "Get ready", "De": "Speak", "Saxla?": "Save?",
    "Düz": "Correct", "Alındı": "Received", "Heç nə basma": "Do not press",
    "Düzgün": "Correct", "Boş sınaqda səhv": "False presses",
}


def translator(lang):
    if lang == "az":
        return lambda text: text
    return lambda text: EN.get(text, text)
