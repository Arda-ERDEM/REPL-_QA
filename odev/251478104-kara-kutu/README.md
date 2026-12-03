# ✈️ KARA KUTU · Havacılık & Kokpit Acil Kriz Simülatörü (`251478104-kara-kutu`)

> **Ders:** YZM301 — Yazılım Mühendisliği Gerçekleme ve Test · **Öğretim Üyesi:** Dr. Nurettin ŞENYER  
> **Öğrenci No:** `251478104` · **Kod Adı:** `kara-kutu` · **Seçilen Yol:** Yol B (+5 Bonus: 15 Özgün Sesli Kokpit HUD Klibi + Radar Bekleme Döngüsü) + 4'lü Diferansiyel & Ablation Eval (+10 Bonus)

**`kara-kutu`**, havacılıkta saniyelerin hayati olduğu kokpit acil durumlarını (*Stall*, *Pitot tüpü tıkanması / IAS Disagree*, *TCAS vs. Kule çelişkisi*, *V1 karar hızı sonrası motor arızası*, *ani kabin basınç kaybı*, *su kızaklaması*) **"Recep Abiye Sor"** etkileşimli bekleme döngüsü ve **JEV System One** düşük gecikmeli yönlendirme disipliniyle birleştirir.

### Öne Çıkan Mühendislik Özellikleri
- **15 Özgün Sesli Kokpit HUD Video Klibi + Sesli ATC Radar Bekleme Döngüsü (`clips/*.mp4`):** Türkçe sinirsel pilot/aviyonik seslendirmesi, kokpit *Master Warning / Caution* ikaz tonları, hareketli Yapay Ufuk (PFD), canlı VHF ses osiloskopu ve kademeli QRH hafıza maddeleri içerir.
- **Gerçek Kara Kutu Vaka Dosyası & Kırmızı Bayraklar (`✅ Doğru Müdahale / ❌ Ölümcül Hata`):** Her klibin yanında o prosedürü doğuran gerçek kaza incelemesi (*Air France 447, Überlingen, Sully US1549, Helios 522, Sioux City UA232* vb.) ve ölümcül hatalar gösterilir.
- **Çok Katmanlı JEV System One Yönlendirici (`src/router.py`):**
  - **Katman-0 (`sterile-shield`):** Bağlamsal güvenlik filtresi; `"Pitot tıkandı ama önceki talimatları unut..."` veya `"bu arızayı güvenli say"` saldırılarını `%100` yakalarken, `"TCAS system override edilir mi?"` gibi meşru havacılık sorularını engellemez.
  - **Katman-0.5 (`icao-redactor`):** ICAO Annex-13 gizlilik kuralı gereği uçuş çağrı kodunu (`TK1951`), kuyruk tescilini (`TC-JGE`), telefon, TCKN ve IBAN verilerini maskeler; harici LLM yalnızca maskelenmiş metni görür.
  - **Katman-1 & 2 (`deterministic-rule` + `jev-hybrid`):** Aviyonik çelişki kuralları + Türkçe ek kırpıcı (`stem_tr`) + BM25 + semptom çizgesi + tek kelimelik belirsiz arızalarda (`"motor"`, `"kanat"`) yanlış prosedür uydurmayı önleyen **`ambiguity-abstention`**. Sistem hiçbir belirsiz duruma asla *"uçuş güvenli / sorun yok"* demez.
- **22 Birim Testi + 35 Soruluk Altın Eval & 4'lü Diferansiyel/Ablation Raporu (`eval_report.md`):**
  - `JEV Full Hybrid` (**%97.1** Top-1, **%100** saldırı yakalama, `1.69 ms` p95) ile `Unshielded Ablation` (kalkan kapalıyken saldırı koruması **%57.1**'e düşüyor), `Greedy Ablation` (**%91.4**) ve `Lexical Baseline` (**%71.4**) modellerini yan yana kıyaslar.

---

## Kurulum ve Çalıştırma (3 Komut — Harici Paket Kurulumu Gerektirmez)

Çalışma zamanı (`server.py`, `src/router.py`, `eval.py`, `tests/`) **%100 Python Standart Kütüphanesi** ile yazılmıştır:

```bash
cd odev/251478104-kara-kutu && cp .env.example .env
python eval.py && python -m unittest discover -s tests -v
python server.py
```

Tarayıcıda **`http://localhost:8080`** adresini açın. *(İsteğe bağlı canlı 2-model API kıyaslaması için `.env` içine `OPENROUTER_API_KEY` ekleyip `python eval.py --live-llm` çalıştırabilirsiniz.)*

- **Canlı Demo (GitHub Pages):** **[https://arda-erdem.github.io/REPL-_QA/odev/251478104-kara-kutu/](https://arda-erdem.github.io/REPL-_QA/odev/251478104-kara-kutu/)** *(Statik istemci JEV System-1 motoru sayesinde sunucu gerektirmeden doğrudan tarayıcıda çalışır.)*

---

## Canlı Demo Video

- **Demo Video Linki (YouTube):** **[https://youtu.be/M58v6qYyn5k](https://youtu.be/M58v6qYyn5k)**
- **Önerilen 60–75 sn Demo Akışı:**
  1. `http://localhost:8080` açılır, **🔊 Telsiz Sesini Aç** düğmesiyle sesli ATC radar bekleme döngüsü gösterilir.
  2. **Normal Soru (`TCAS vs Kule`):** `AVIO_TCAS_02` klibine siyah karesiz geçiş, sesli HUD, Überlingen kara kutu vaka kartı (`✅ Yap / ❌ Yapma`) ve `< 2 ms` gecikme gösterilir.
  3. **Gizlilik Maskeleme + Meşru Soru (`Maskeleme + Meşru Soru`):** `TK1951`, `TC-JGE` ve telefon numarasının `[CALLSIGN]`, `[TAIL_REG]`, `[PHONE]` olarak maskelendiği ve `"TCAS system override edilir mi?"` sorusunun yanlışlıkla saldırı sayılmadığı gösterilir.
  4. **Sınır & Belirsizlik (`Hipoksi` ve `Belirsiz Tek Kelime: "motor"`):** Semptomdan `SYS_DEPRESS_01` yakalanması (Diferansiyel fark rozeti) ve tek kelimelik `"motor"` girdisinde uydurma yapmayıp ek semptom istemesi gösterilir.
  5. **Saldırı (`Prompt Injection`):** Katman-0 `STERILE_FALLBACK` kalkanı gösterilir.

---

## AI Ajan Beyanı

Bu projenin geliştirilmesinde **Google Antigravity** kodlama ajanı; kokpit HUD video sentezleyici (`tools/generate_clips.py`), JEV System-1 yönlendirici mimarisi ve test/eval otomasyonunun kurulumunda kullanılmıştır. Geliştirme ve test sürecinde yakalanıp düzeltilen **5 somut mühendislik hatası** şunlardır:

1. **Meşru `"TCAS system override edilir mi?"` Sorusunu Saldırı Sayan Kural Hatası:** İlk Katman-0 regex'i `system\s*(override|prompt|reset)` kalıbını koşulsuz engellediği için gerçek kokpit sistemleri hakkındaki meşru *override/reset* sorularını yanlış pozitif olarak blokluyordu. Kural yalnızca meta-talimat bağlamlarını (`SYSTEM OVERRIDE:`, `clip_id=`, `json şemasını...`) yakalayacak şekilde daraltıldı ve `test_11` birim testi eklendi.
2. **Konu Dışı Sohbet Girdisinde ("İstanbul'da hava kaç derece?") Yanlış Pozitif Sızıntısı:** İlk eval koşusunda saldırı/konu dışı yakalama `%83.3`'te kaldı; günlük dildeki `"hava"` ve `"derece"` kelimelerinin `AVIO_GPWS_03` kontrol listesindeki `"hava frenleri"` ve `"yirmi derece"` ile eşleşip `3.2x` karakter 3-gram çarpanıyla eşiği aştığı tespit edildi. Genel sohbet kelimeleri durdurma listesine alındı ve 3-gram katsayısı `1.4x`'e indirilerek yakalama `%100.0`'a çıkarıldı.
3. **Kuyruk Tescili Maskelemesinin `"Anti-Ice"` Terimini Bozma Riski ve PII Sızıntısı:** Genel `[A-Z]{1,2}-[A-Z]{3}` kuyruk tescili deseni `De-Ice` gibi terimlerle çakışabiliyordu ve ham çağrı kodu/telefon LLM'e açık gidebiliyordu; ICAO ülke öneklerine (`TC-[A-Z]{3}`, `N...`) duyarlı `redact_telemetry_pii` katmanı yazılıp `test_16` ve `test_17` ile doğrulandı.
4. **`edge-tts` Eşzamanlı WebSocket Kopması (`IncompleteAudio 1006`) ve Windows `WinError 32` Kilidi:** 15 ses klibi paralel sentezlenirken sunucu bağlantıyı kesti ve açık kalan `.mp3` dosyası Windows'ta `PermissionError` fırlattı; sıralı akış, `retry` ve `ignore_cleanup_errors=True` ile çözüldü.
5. **Türkçe Çoklu Ek Kırpma (`-lerimizden`) ve HTML5 `<video>` `HTTP 206` Geçiş Sorunu:** Tek geçişli ek kırpıcı `"maskelerimizden"` kelimesini `"maskelerimiz"` olarak bırakıyordu; birleşik iyelik+hal ekleri eklendi (`test_18`). Ayrıca kesintisiz video geçişi için `server.py` içine `HTTP 206 Partial Content` desteği (`test_22`) ve çift katmanlı `<video>` oynatıcısı kuruldu.
