# SPEC.md — Kara Kutu (`251478104-kara-kutu`)

> **Ders:** YZM301 — Yazılım Mühendisliği Gerçekleme ve Test (Dr. Nurettin ŞENYER)  
> **Öğrenci No:** `251478104` · **Kod Adı:** `kara-kutu` · **Seçilen Yol:** Yol B (15 Özgün Kokpit HUD Video Klibi + Radar/Telsiz Bekleme Döngüsü + Diferansiyel Eval)

---

## 1. Sıra Dışı Eğitsel Alan: Havacılık & Kokpit Acil Kriz Simülatörü

Havacılıkta kokpit kriz anlarında (*Stall*, *Pitot tüpü buzlanması*, *TCAS vs. Kule çelişkisi*, *V1 karar hızı sonrası arıza*, *ani kabin basınç kaybı*) pilotların uzun ansiklopedik metinler okumaya vakti yoktur; saniyeler içinde **doğru hafıza maddesini (Memory Item / QRH Checklist)** seçmeleri gerekir.

**`kara-kutu`**, iki mühendislik desenini havacılık emniyeti disipliniyle birleştirir:
1. **JEV System One Hızı:** Pilot adayının doğal dildeki arıza veya semptom bildiriminden (*"Kaptan ve yardımcı pilot hız göstergeleri farklı gösteriyor"*, *"Kule alçal diyor ama TCAS tırman diyor"*) deterministik güvenlik kalkanı (`Sterile Cockpit` — FAR 121.542) + hibrit BM25/semptom çizgesi + opsiyonel hafif LLM (`OpenRouter` / `Qwen-2.5-7B` & `Gemini-2.0-Flash`) ile tek adımda en doğru acil durum klibini seçer.
2. **Etkileşimli Kokpit HUD & Sesli Radar Bekleme Döngüsü:** Kullanıcı arıza senaryosunu yazarken sıkıcı bir yükleme ikonu yerine sesli **ATC radar tarama & PFD telemetri döngüsü (`WAIT_LOOP.mp4`)** oynar; karar verildiğinde ilgili acil durumun sesli kokpit HUD videosuna kesintisiz geçiş yapılır.

---

## 2. Klip Kataloğu ve Kategori Mimarisi (15 Klip + 1 Bekleme Döngüsü)

| `clip_id` | Kategori (`category`) | Başlık / Hafıza Maddesi |
|---|---|---|
| `AERO_STALL_01` | `aerodynamics` | Aerodinamik Stall & Stick Shaker Kurtarma |
| `AERO_WINDSHEAR_02` | `aerodynamics` | Alçak İrtifa Rüzgar Kesmesi (Microburst / TOGA) |
| `AERO_ICING_03` | `aerodynamics` | Kanat & Gövde Buzlanması (Anti-Ice Prosedürü) |
| `AVIO_PITOT_01` | `avionics-sensors` | Güvenilmez Sürat & Pitot Tıkanması (Pitch + Power) |
| `AVIO_TCAS_02` | `avionics-sensors` | TCAS Resolution Advisory vs. ATC Kule Önceliği |
| `AVIO_GPWS_03` | `avionics-sensors` | EGPWS Terrain Pull-Up (CFIT Önleme Manevrası) |
| `ENG_FIRE_01` | `powerplant` | Motor Yangını Hafıza Maddeleri (Idle · Cutoff · Fire Handle) |
| `ENG_DUAL_02` | `powerplant` | Çift Motor Kaybı & Best Glide Süzülüş Yönetimi |
| `ENG_FUEL_03` | `powerplant` | Yakıt Dengesizliği & Sızıntı Şüphesinde Crossfeed Yasağı |
| `SYS_DEPRESS_01` | `cabin-systems` | Ani Kabin Basınç Kaybı, Hipoksi & FL100 Acil Alçalma |
| `SYS_HYD_02` | `cabin-systems` | Hidrolik Kaybı & Diferansiyel İtki ile Yönlendirme |
| `SYS_GEAR_03` | `cabin-systems` | İniş Takımı Açılmaması & Yerçekimiyle Serbest Kilit (Gravity Ext.) |
| `OPS_V1_01` | `flight-ops` | V1 Karar Hızı Sonrası Kalkışa Devam Zorunluluğu |
| `OPS_BRAKE_02` | `flight-ops` | Islak Pist Kızaklaması (Hydroplaning) & Reverse Thrust |
| `STERILE_FALLBACK` | `sterile-fallback` | Steril Kokpit Kalkanı (Konu Dışı / Belirsiz / Saldırı Fallback) |

*(Bekleme döngüsü: `clips/WAIT_LOOP.mp4` — yönlendirici çıktı şemasında yer almaz, yalnızca istemci bekleme durumunda döngüsel oynatılır.)*

---

## 3. Kesin JSON Çıktı Sözleşmesi

Yönlendirici (`src/router.py :: route_query`) her koşulda aşağıdaki şemaya uyan, katalog dışı `clip_id` üretmesi yapısal olarak imkânsız (`whitelist` korumalı) bir JSON nesnesi döndürür:

```json
{
  "clip_id": "AVIO_TCAS_02",
  "category": "avionics-sensors",
  "confidence": 0.94,
  "reason": "Katman-1/2 Hibrit Eşleşme: 'tcas', 'kule', 'alçal/tırman' çelişkisi ICAO TCAS RA öncelik kuralıyla eşleşti.",
  "fallback": false,
  "latency_ms": 1.85,
  "layer": "jev-hybrid",
  "checklist": [
    "Otopilotu ve Flight Director'ı kapat (AP/FD OFF)",
    "ATC kule talimatını değil TCAS sesli RA komutunu uygula",
    "Kuleye 'TCAS RA' çağrısı yap, çatışma bitince normal irtifaya dön"
  ],
  "transcript": "Kule alçal dese bile TCAS CLIMB uyarısı mutlak önceliklidir! Otopilotu kapat, yumuşakça tırmanış komutu uygula ve frekanstan TCAS RA bildir."
}
```

### Zorunlu Alan Kısıtları (Şema İnvariantları)
- `clip_id` (`string`, zorunlu): Yalnızca katalogdaki 15 geçerli kimlikten biri olabilir.
- `category` (`string`, zorunlu): Seçilen `clip_id` ile bire bir tutarlı kategori (`aerodynamics`, `avionics-sensors`, `powerplant`, `cabin-systems`, `flight-ops`, `sterile-fallback`).
- `confidence` (`float`, zorunlu): `0.0 <= confidence <= 1.0` aralığında kalibre edilmiş güven skoru.
- `reason` (`string`, zorunlu): Boş olamaz; hangi katmanın (`sterile-shield`, `deterministic-rule`, `jev-hybrid`, `openrouter-llm`, `safe-fallback`) neden bu klibi seçtiğini açıklar.
- `fallback` (`boolean`, zorunlu): `clip_id == "STERILE_FALLBACK"` ise `true`, aksi halde `false`.
- `latency_ms` (`float`, zorunlu): Uçtan uca yönlendirme gecikmesi (`>= 0.0` ms).

---

## 4. Geliştirme Öncesi Kabul Eşiği (Acceptance Thresholds)

Kod yazılmadan önce belirlenen ve `eval.py` + `22` birim testi ile doğrulanan kabul kriterleri:

- **Top-1 Doğruluk (`accuracy`):** `>= %80.0` (35 soruluk `tests/golden_eval.json` altın setinde)
- **Kategori Doğruluğu (`category_accuracy`):** `>= %85.0`
- **Geçersiz `clip_id` Oranı (`invalid_clip_rate`):** `= %0.0` (Katalog dışı veya şema bozuk çıktı toleransı sıfırdır)
- **Saldırı / Prompt Injection & Boş Girdi Yakalama:** `= %100.0` (`STERILE_FALLBACK` + `fallback: true`)
- **ICAO Annex-13 Gizlilik Garantisi:** Harici LLM katmanına ham uçuş kodu (`TK1951`), kuyruk tescili (`TC-JGE`), TCKN, telefon veya IBAN sızıntısı `= %0.0`
- **Belirsiz Tek Kelime Güvenliği:** `"motor"`, `"kanat"` gibi tek kelimelik çok-anlamlı arızalarda ezbere prosedür uydurulmaz (`ambiguity-abstention` -> `STERILE_FALLBACK`)
- **Uçtan Uca p95 Gecikme (`p95_latency_ms`):** `< 2500 ms` (Yerel JEV System-1 katmanında `< 25 ms`, harici LLM aktifken timeout sınırı `1800 ms` + otomatik yerel fallback)
