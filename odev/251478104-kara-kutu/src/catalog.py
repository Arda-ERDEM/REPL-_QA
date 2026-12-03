#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kara Kutu (251478104-kara-kutu) · Tekil Klip Kataloğu ve Veri Sözleşmesi.

Tüm 15 acil durum / güvenlik klibinin meta verilerini, transkriptlerini,
kokpit hafıza maddelerini (QRH checklist), tarihsel kara kutu kaza dosyalarını
(✅ Doğru Müdahale / ❌ Ölümcül Hata), HUD telemetri parametrelerini
ve yönlendirici anahtar/semptom terimlerini tek merkezde tutar.
"""

from __future__ import annotations

VALID_CATEGORIES = (
    "aerodynamics",
    "avionics-sensors",
    "powerplant",
    "cabin-systems",
    "flight-ops",
    "sterile-fallback",
)

FALLBACK_CLIP_ID = "STERILE_FALLBACK"

CLIPS: list[dict] = [
    {
        "clip_id": "AERO_STALL_01",
        "category": "aerodynamics",
        "title": "Aerodinamik Stall & Stick Shaker Kurtarma",
        "alert_code": "STALL · AOA HIGH",
        "severity": "warning",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/AERO_STALL_01.mp4",
        "hud": {"ias_start": 118, "ias_end": 168, "alt_start": 11200, "alt_end": 10650, "pitch_start": 17.5, "pitch_end": 3.0, "roll": 4.0},
        "transcript": (
            "Dikkat, aerodinamik stall ve lövye titreyici aktif! İrtifa koruma inadını derhal bırak. "
            "Lövyeyi ileri iterek hücum açısını düşür, kanatları düzelt ve tam gaz TOGA takati uygula."
        ),
        "checklist": [
            "Lövyeyi ileri it — hücum açısını (AoA) derhal azalt",
            "Kanatları ufka paralel düzelt (Wings Level)",
            "Gaz kollarını TOGA tam takate aç, hız kazanınca yumuşakça toparla",
        ],
        "case_file": {
            "incident": "Colgan Air 3407 (2009) — Stick shaker çaldığında kaptan refleksle lövyeyi geri çekti ve derin stall oluştu.",
            "do_action": "İrtifa kaybını kabullenip burnu ezerek kanat üzerindeki hava akışını yeniden tuttur.",
            "dont_action": "Stall sırasında irtifa korumak için lövyeyi ASLA kendine doğru çekme!",
        },
        "exact_phrases": [
            "stick shaker", "aerodinamik stall", "perdövites", "perdovites", "lövye titriyor",
            "lovye titriyor", "hücum açısı", "hucum acisi", "burun çok dik", "stall uyarısı", "stall ikazı",
        ],
        "keywords": [
            "stall", "perdovites", "lovye", "titreme", "aoa", "hucum",
            "kanat", "tutunma", "toga",
        ],
        "symptoms": [
            "uçak titremeye başladı sürat çok düştü burun havada",
            "kanatlarda tutunma kaybı var uçak çöküyor lövyeyi çeksem mi",
        ],
    },
    {
        "clip_id": "AERO_WINDSHEAR_02",
        "category": "aerodynamics",
        "title": "Alçak İrtifa Rüzgar Kesmesi (Microburst / Windshear)",
        "alert_code": "WINDSHEAR · TOGA",
        "severity": "warning",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/AERO_WINDSHEAR_02.mp4",
        "hud": {"ias_start": 132, "ias_end": 156, "alt_start": 850, "alt_end": 1450, "pitch_start": -4.0, "pitch_end": 15.0, "roll": -6.0},
        "transcript": (
            "Alçak irtifa rüzgar kesmesi, Windshear kaçış manevrası! İniş takımı ve flap ayarlarına dokunma. "
            "Gaz kollarını derhal TOGA tam takate it, on beş derece yunuslama ile tırmanış hattını koru."
        ),
        "checklist": [
            "Gaz kolları TOGA — maksimum kalkış/pas geçme takati",
            "Yunuslama (Pitch) 15° yukarı, stick shaker sınırına saygı göster",
            "Flap ve iniş takımı konfigürasyonunu rüzgar kesmesinden çıkana dek değiştirme",
        ],
        "case_file": {
            "incident": "Delta Air Lines 191 (1985) — Dallas yaklaşmasında ani microburst rüzgar makası uçağı pist eşiğinden önce bastırdı.",
            "do_action": "Tam gaz TOGA ver, 15° burun açısını koru ve türbülanstan çıkana kadar konfigürasyonu sabit tut.",
            "dont_action": "Rüzgar kesmesi içinde sürüklenmeyi azaltacağım diye flapları veya iniş takımını ASLA toplama (kaldırma kuvveti çöker)!",
        },
        "exact_phrases": [
            "windshear", "wind shear", "rüzgar kesmesi", "ruzgar kesmesi",
            "microburst", "mikro patlama", "ani arka rüzgar", "rüzgar makası",
        ],
        "keywords": [
            "windshear", "microburst", "ruzgar", "kesmesi", "makasi", "yaklasmada",
            "cokus", "firtina", "hamle", "yaklasma", "konfigurasyon",
        ],
        "symptoms": [
            "son yaklaşmada rüzgar aniden arkadan vurdu irtifa hızla eriyor",
            "pist eşiğinde aşağı doğru kuvvetli hava akımı uçağı bastırıyor",
        ],
    },
    {
        "clip_id": "AERO_ICING_03",
        "category": "aerodynamics",
        "title": "Kanat & Gövde Buzlanması (Anti-Ice Prosedürü)",
        "alert_code": "ICE DETECTED · A-ICE",
        "severity": "caution",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/AERO_ICING_03.mp4",
        "hud": {"ias_start": 210, "ias_end": 225, "alt_start": 16000, "alt_end": 16000, "pitch_start": 4.5, "pitch_end": 3.5, "roll": 2.0},
        "transcript": (
            "Kanat ve motor girişinde buzlanma tespit edildi! Motor ve kanat Anti-Ice ısıtma valflerini derhal aç. "
            "Buz yükü stall süratini artırdığı için yaklaşma referans hızına emniyet payı ekle."
        ),
        "checklist": [
            "Engine Anti-Ice ve Wing Anti-Ice anahtarlarını ON konumuna al",
            "Silecek/cam ısıtıcıları (Probe & Window Heat) aktifliğini doğrula",
            "Yaklaşma hızı Vref değerini buzlanma tablosuna göre +5 / +10 knot artır",
        ],
        "case_file": {
            "incident": "American Eagle 4184 (1994) — Bekleme paterninde aşırı soğumuş damlacıklar kanat profilini bozarak ani yatış üretti.",
            "do_action": "Görünür nem ve +10°C altı TAT koşullarında buz birikmesini beklemeden Anti-Ice sistemini aç.",
            "dont_action": "Buzlu kanatla normal kuru kanat Vref yavaş hızında yaklaşma yapma (erken stall gelişir)!",
        },
        "exact_phrases": [
            "kanat buzlanması", "kanatta buz", "anti-ice", "anti ice", "de-ice",
            "hücum kenarında buz", "buz birikiyor", "wing anti ice",
        ],
        "keywords": [
            "buzlanma", "anti-ice", "de-ice", "bulut", "kanat",
            "isitici", "valf", "vref",
        ],
        "symptoms": [
            "bulut içinde dış sıcaklık sıfırın altında kanat ön kenarı beyazlaştı",
            "sileceklerde ve kanat ucunda buz tutmaya başladı ne açmalıyım",
        ],
    },
    {
        "clip_id": "AVIO_PITOT_01",
        "category": "avionics-sensors",
        "title": "Güvenilmez Sürat & Pitot Tıkanması (Pitch + Power)",
        "alert_code": "IAS DISAGREE · PITOT",
        "severity": "warning",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/AVIO_PITOT_01.mp4",
        "hud": {"ias_start": 60, "ias_end": 275, "alt_start": 35000, "alt_end": 35000, "pitch_start": 8.0, "pitch_end": 4.0, "roll": 0.0},
        "transcript": (
            "IAS Disagree, güvenilmez sürat göstergesi! Pitot tüpü tıkanmış olabilir; hatalı hız ibresine güvenme. "
            "Otopilot ve otomatik gazı kapat, uçağı sabit dört derece burun açısı ve yüzde yetmiş beş motor devriyle uçur."
        ),
        "checklist": [
            "Otopilot (AP), Flight Director (FD) ve Autothrust (A/THR) sistemlerini kapat",
            "Hız göstergesini yok say; bilinen Pitch + Power (4° burun / %75 N1) değerini kur",
            "Pitot Probe Heat şalterlerini kontrol et, GPS yer hızı ve AoA ile çapraz doğrula",
        ],
        "case_file": {
            "incident": "Air France 447 (2009) — Buzlanan Pitot tüpleri otopilotu düşürdü; hatalı hız verisiyle burun 15° yukarı çekilerek uçak stall oldu.",
            "do_action": "Bozuk hız saatini yok say ve ezberdeki 'Yunuslama + Motor Devri (Pitch & Power)' çiftini uygula.",
            "dont_action": "Kaptan ve F/O hız göstergeleri çelişirken tek bir ekranın hız ibresine güvenip ani kumanda verme!",
        },
        "exact_phrases": [
            "pitot", "ias disagree", "unreliable airspeed", "güvenilmez sürat", "guvenilmez surat",
            "hız göstergesi yanlış", "hız göstergeleri farklı", "sürat saati bozuldu", "af447",
        ],
        "keywords": [
            "pitot", "tup", "tupu", "tikanma", "ias", "disagree", "airspeed", "hiz",
            "surat", "gosterge", "gostergesi", "farkli", "uyusmuyor", "sensor",
        ],
        "symptoms": [
            "kaptan ekranında 120 knot sağ ekranda 310 knot yazıyor otopilot attı",
            "hız ibresi bir sıfıra düşüyor bir aşırı hız uyarısı veriyor hangisi doğru",
        ],
    },
    {
        "clip_id": "AVIO_TCAS_02",
        "category": "avionics-sensors",
        "title": "TCAS Çarpışma Önleme vs. ATC Kule Çelişkisi",
        "alert_code": "TCAS RA · CLIMB NOW",
        "severity": "warning",
        "voice": "tr-TR-EmelNeural",
        "video_file": "clips/AVIO_TCAS_02.mp4",
        "hud": {"ias_start": 250, "ias_end": 250, "alt_start": 24000, "alt_end": 24600, "pitch_start": 0.0, "pitch_end": 9.5, "roll": 0.0},
        "transcript": (
            "TCAS Resolution Advisory aktif! Kule alçal talimatı verse bile uluslararası kural kesindir: "
            "her zaman TCAS sesli komutuna uyulur. Otopilotu kapat, yeşil dikey hız bölgesine tırman ve kuleye TCAS RA bildir."
        ),
        "checklist": [
            "Otopilotu ve Flight Director'ı derhal kapat (AP/FD OFF)",
            "ATC kule talimatının tersi olsa bile TCAS RA sesli/görsel komutunu 5 sn içinde uygula",
            "Frekansa 'TCAS RA' bildir; 'Clear of Conflict' duyulunca tahsisli irtifaya dön",
        ],
        "case_file": {
            "incident": "Überlingen Çarpışması (2002) — Uçaklardan biri TCAS 'DESCEND' uyarısına, diğeri ise kule kontrolörünün 'ALÇAL' emrine uyunca iki uçak aynı irtifada çarpıştı.",
            "do_action": "İstisnasız her zaman TCAS RA yönüne manevra yap; iki uçağın TCAS bilgisayarları birbiriyle koordinelidir.",
            "dont_action": "TCAS RA aktifken kule kontrolörünün zıt irtifa talimatını ASLA uygulama ve TCAS'ın tersine manevra yapma!",
        },
        "exact_phrases": [
            "tcas", "resolution advisory", "traffic traffic", "çarpışma önleme",
            "carpisma onleme", "kule alçal diyor", "tcas climb", "überlingen", "uberlingen",
        ],
        "keywords": [
            "tcas", "kule", "atc", "celiski", "alcal", "tirman", "climb", "descend",
            "trafik", "carpisma", "oncelik",
        ],
        "symptoms": [
            "kontrolör alçal dedi ama kokpit bilgisayarı tırman diye bağırıyor karşıdan trafik geliyor",
            "hava trafik kontrolü ile çarpışma ikaz sistemi zıt komut veriyor hangisini dinleyeyim",
        ],
    },
    {
        "clip_id": "AVIO_GPWS_03",
        "category": "avionics-sensors",
        "title": "EGPWS Arazi Yaklaşım İkazı (Terrain Pull-Up)",
        "alert_code": "TERRAIN · PULL UP",
        "severity": "warning",
        "voice": "tr-TR-EmelNeural",
        "video_file": "clips/AVIO_GPWS_03.mp4",
        "hud": {"ias_start": 185, "ias_end": 165, "alt_start": 2100, "alt_end": 3400, "pitch_start": -2.5, "pitch_end": 17.0, "roll": -12.0},
        "transcript": (
            "Terrain, Pull Up! Kontrollü uçuşta araziye çarpma tehlikesi! Sis içinde yeri görmeyi bekleme. "
            "Otopilotu kapat, kanatları düzelt, tam gaz TOGA ver ve yirmi derece tırmanışla engeli aş."
        ),
        "checklist": [
            "Görsel teyit arama — gece veya siste saniyeler kritiktir, AP OFF",
            "Kanatları derhal düzelt (Wings Level) ve gaz kollarını TOGA tam takate it",
            "Hava frenlerini (Speedbrake) kapat, tam burun yukarı tırmanışla emniyet irtifasını geç",
        ],
        "case_file": {
            "incident": "American Airlines 965 — Cali (1995) — GPWS tırmanışında pilotlar kanat üstü hava frenlerini (Speedbrake) kapatmayı unutunca uçak dağ sırtını aşamadı.",
            "do_action": "Speedbrake kolunu derhal RET (kapalı) konuma it, kanatları düzelt ve TOGA tam tırmanış yap.",
            "dont_action": "Gece/IMC bulut içinde 'neredeyiz bakalım' diye harita inceleyerek saniye kaybetme!",
        },
        "exact_phrases": [
            "pull up", "terrain terrain", "egpws", "gpws", "arazi ikazı",
            "cfit", "dağa çarpma", "yere yakınlık", "whoop whoop",
        ],
        "keywords": [
            "terrain", "pull", "gpws", "egpws", "arazi", "dag", "tepe", "sis",
            "yakinlik", "irtifa", "engel", "cfit",
        ],
        "symptoms": [
            "sisli havada alçalırken kokpitte arazi yükselti alarmı çalmaya başladı önümüz dağ",
            "gece yaklaşmasında kırmızı arazi haritası belirdi yukarı çek uyarısı veriyor",
        ],
    },
    {
        "clip_id": "ENG_FIRE_01",
        "category": "powerplant",
        "title": "Motor Yangını Hafıza Maddeleri (Engine Fire Checklist)",
        "alert_code": "ENG 1 FIRE · HALON",
        "severity": "warning",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/ENG_FIRE_01.mp4",
        "hud": {"ias_start": 230, "ias_end": 210, "alt_start": 9500, "alt_end": 9500, "pitch_start": 3.0, "pitch_end": 2.5, "roll": -3.0},
        "transcript": (
            "Bir numaralı motorda yangın alarmı! Önce uçağın yönünü dümenle dengele ve arızalı motoru iki pilot teyit etsin. "
            "Gaz kolunu rölantiye çek, yakıt şalterini kapat ve yangın kolunu çekip çevirerek Halon tüpünü ateşle."
        ),
        "checklist": [
            "Yön kontrolünü koru; hangi motorda yangın olduğunu diğer pilotla çapraz teyit et",
            "İlgili gaz kolu IDLE, ardından Fuel Control / Master Switch CUTOFF",
            "Engine Fire Handle kolunu çek ve sola çevirerek 1. Halon söndürücü tüpü boşalt",
        ],
        "case_file": {
            "incident": "British Midland 092 — Kegworth (1989) — Çapraz teyit yapılmadığı için yanan sol motor yerine sağlam sağ motor kapatıldı.",
            "do_action": "Yakıt şalterini veya yangın kolunu çekmeden önce diğer pilottan sözlü ve fiziksel 'Confirm Engine #1' teyidi al.",
            "dont_action": "Tek başına aceleyle motor kapatma; yanlış (sağlam) motoru kapatmak çift motor kaybına yol açar!",
        },
        "exact_phrases": [
            "motor yangını", "motor yangini", "engine fire", "yangın zili",
            "fire handle", "halon tüpü", "motordan alev", "egt çok yüksek yangın",
        ],
        "keywords": [
            "yangin", "fire", "alev", "duman", "egt", "halon", "sondurme",
            "cutoff", "zil", "alarm",
        ],
        "symptoms": [
            "sol motordan yoğun siyah duman çıkıyor sıcaklık fırladı kokpitte kırmızı zil çalıyor",
            "motor alev aldı yangın söndürme tüpünü patlatmadan önce neyi kapatmalıyım",
        ],
    },
    {
        "clip_id": "ENG_DUAL_02",
        "category": "powerplant",
        "title": "Çift Motor Kaybı & Best Glide Süzülüş Yönetimi",
        "alert_code": "DUAL ENG FAIL · RAT",
        "severity": "warning",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/ENG_DUAL_02.mp4",
        "hud": {"ias_start": 195, "ias_end": 205, "alt_start": 4800, "alt_end": 3200, "pitch_start": 1.0, "pitch_end": -2.5, "roll": 0.0},
        "transcript": (
            "Çift motor takat kaybı! Paniğe kapılma, her yolcu uçağı süzülen bir planördür. "
            "En iyi süzülüş hızını kur, APU ve Ram Air türbinini devreye al, yeniden ateşleme denerken en yakın piste yönel."
        ),
        "checklist": [
            "En iyi süzülüş süratini (Best Glide / Green Dot Speed) hassasça koru",
            "RAT (Ram Air Turbine) ve APU'yu devreye alarak elektrik/hidrolik gücünü kurtar",
            "Engine Mode Ignition konumuna al, erişim menzilindeki en uygun pist veya düz alanı seç",
        ],
        "case_file": {
            "incident": "US Airways 1549 — Hudson Mucizesi (2009) — Kaptan Sully checklist sırasını beklemeden ilk saniyede APU'yu başlatarak uçuş bilgisayarlarını kurtardı.",
            "do_action": "APU/RAT gücünü hemen aç ve Best Glide süratiyle ulaşılabilir en gerçekçi düz alanı (pist/nehir) seç.",
            "dont_action": "İrtifa yetmeyecek uzak bir havalimanına dönmeye çalışıp şehir üzerinde stall olma!",
        },
        "exact_phrases": [
            "çift motor kaybı", "cift motor kaybi", "iki motor da durdu", "dual engine failure",
            "kuş sürüsü", "kus surusu", "best glide", "sully", "tüm motorlar sustu", "planör gibi",
        ],
        "keywords": [
            "cift", "kus", "carpma",
            "suzulus", "glide", "apu", "rat", "flameout",
        ],
        "symptoms": [
            "kalkıştan hemen sonra kaz sürüsüne girdik her iki motorda devir sıfıra düştü elektrik gitti",
            "iki motorda da itki tamamen kesildi sessizlik oldu süzülerek nereye inebiliriz",
        ],
    },
    {
        "clip_id": "ENG_FUEL_03",
        "category": "powerplant",
        "title": "Yakıt Dengesizliği & Sızıntı Şüphesinde Crossfeed Yasağı",
        "alert_code": "FUEL IMBALANCE · LEAK?",
        "severity": "caution",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/ENG_FUEL_03.mp4",
        "hud": {"ias_start": 265, "ias_end": 265, "alt_start": 31000, "alt_end": 31000, "pitch_start": 2.5, "pitch_end": 2.5, "roll": -4.5},
        "transcript": (
            "Kanat tankları arasında yakıt dengesizliği! Ezbere Crossfeed aktarma valfini sakın açma. "
            "Önce toplam yakıt akışını hesaplayıp sızıntı olup olmadığını kontrol et; sızıntıda Crossfeed açmak sağlam tankı da boşaltır."
        ),
        "checklist": [
            "Toplam yakıt miktarını (FOB) uçuş planındaki beklenen tüketimle karşılaştır",
            "Yakıt sızıntısı (Fuel Leak) şüphesi varsa Crossfeed valfini KESİNLİKLE KAPALI tut",
            "Sızıntı olmadığı kesinleşirse azalan tankın pompasını kapatıp Crossfeed ile dengele",
        ],
        "case_file": {
            "incident": "Air Transat 236 (2001) — Sağ motordaki yakıt sızıntısı fark edilmeden Crossfeed vanası açılınca sağlam sol tanktaki yakıt da okyanusa boşaldı.",
            "do_action": "Vana açmadan önce toplam yakıt (FOB) azalma hızından sızıntı olup olmadığını matematiksel olarak doğrula.",
            "dont_action": "Sızıntı ihtimalini elemeden kanatları eşitlemek için Crossfeed valfini ASLA açma!",
        },
        "exact_phrases": [
            "yakıt dengesizliği", "yakit dengesizligi", "fuel imbalance", "crossfeed",
            "yakıt sızıntısı", "yakit sizintisi", "fuel leak", "sol tank hızlı azalıyor",
        ],
        "keywords": [
            "yakit", "fuel", "tank", "dengesizlik", "imbalance", "crossfeed", "sizinti",
            "leak", "pompa", "tuketim",
        ],
        "symptoms": [
            "sol kanattaki yakıt sağ kanattan dokuz yüz kilo daha az görünüyor aktarma vanasını açayım mı",
            "toplam yakıt beklenenden çok hızlı düşüyor bir kanat hafifledi",
        ],
    },
    {
        "clip_id": "SYS_DEPRESS_01",
        "category": "cabin-systems",
        "title": "Ani Kabin Basınç Kaybı, Hipoksi & FL100 Acil Alçalma",
        "alert_code": "CABIN ALT · OXYGEN ON",
        "severity": "warning",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/SYS_DEPRESS_01.mp4",
        "hud": {"ias_start": 290, "ias_end": 315, "alt_start": 36000, "alt_end": 10000, "pitch_start": 2.0, "pitch_end": -7.5, "roll": 0.0},
        "transcript": (
            "Kabin irtifası on bin feet sınırını aştı, hipoksi tehlikesi! Yüksek irtifada faydalı bilinç süren yalnızca birkaç saniyedir. "
            "İlk iş pilot oksijen maskesini takıp iletişimi kur, ardından derhal on bin feet altına acil alçalma başlat."
        ),
        "checklist": [
            "İlk adım: Her iki pilot oksijen maskesini takar (%100 Emergency) ve interkomu açar",
            "Yolcu oksijen maskelerinin (Passenger Signs & Masks) düştüğünü doğrula",
            "Speedbrake açarak FL100 (10.000 ft) veya MEA güvenli irtifasına acil alçal (Emergency Descent)",
        ],
        "case_file": {
            "incident": "Helios Airways 522 (2005) — Kabin irtifa kornası kalkış uyarısı sanıldı; maske takmayan kokpit ekibi hipoksi nedeniyle bilincini kaybetti.",
            "do_action": "FL350'de faydalı bilinç süresi 15–30 saniyedir; arıza aramadan ÖNCE oksijen maskesini tak.",
            "dont_action": "Oksijen maskesini takmadan şalter kontrol etmeye veya kuleyle uzun konuşmaya çalışma!",
        },
        "exact_phrases": [
            "kabin basınç kaybı", "kabin basıncı", "depressurization", "hipoksi",
            "oksijen maskesi", "maskeler düştü", "cabin altitude", "acil alçalma", "helios",
        ],
        "keywords": [
            "kabin", "basinc", "oksijen", "maske",
            "hipoksi", "fl100", "depressurization",
        ],
        "symptoms": [
            "otuz altı bin feette kulaklarımız patlar gibi oldu sis oluştu başım dönüyor",
            "gövdeden ıslık sesi geldi tavandan sarı maskeler sarktı ne yapmalıyız",
        ],
    },
    {
        "clip_id": "SYS_HYD_02",
        "category": "cabin-systems",
        "title": "Hidrolik Kaybı & Diferansiyel İtki ile Yönlendirme",
        "alert_code": "HYD SYS LO PR · THRUST",
        "severity": "warning",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/SYS_HYD_02.mp4",
        "hud": {"ias_start": 220, "ias_end": 215, "alt_start": 14000, "alt_end": 13500, "pitch_start": 2.0, "pitch_end": 2.5, "roll": 5.5},
        "transcript": (
            "Çoklu hidrolik basınç kaybı, uçuş kumandaları ağırlaştı! Lövye tepki vermiyorsa uçağı motor gaz kollarıyla yönet. "
            "Burun kaldırmak için simetrik gaz ver, dönüş yapmak için dıştaki motorun itkisini artırıp uzun düz bir pist seç."
        ),
        "checklist": [
            "Elektrikli yedek hidrolik pompaları ve PTU / RAT ünitesini devreye al",
            "Kumanda yüzeyleri kilitliyse diferansiyel itki kullan (asimetrik N1 ile yön, simetrik N1 ile yunuslama)",
            "Uzun ve rüzgarı cepheden alan bir piste geniş, sığ açılı yaklaşma planla",
        ],
        "case_file": {
            "incident": "United Airlines 232 — Sioux City (1989) — Üç hidrolik hattı da kopan DC-10, yalnızca sağ ve sol motor gaz kollarıyla piste indirildi.",
            "do_action": "Motor tepki gecikmesini hesaba katarak küçük ve erken gaz değişimleriyle phugoid salınımı sönümle.",
            "dont_action": "Kilitlenmiş lövyeye aşırı kas gücü uygulayıp keskin son yaklaşma dönüşleri deneme!",
        },
        "exact_phrases": [
            "hidrolik kaybı", "hidrolik basıncı", "hydraulic failure", "kumandalar kilitlendi",
            "lövye tepki vermiyor", "diferansiyel itki", "asimetrik gaz", "sioux city",
        ],
        "keywords": [
            "hidrolik", "hydraulic", "kumanda", "dumen",
            "aileron", "diferansiyel", "itki",
        ],
        "symptoms": [
            "tüm hidrolik hatları boşaldı lövye ve pedallar taş gibi oldu uçağı nasıl döndüreceğiz",
            "uçuş kontrol yüzeyleri çalışmıyor sadece gaz kolları sağlam",
        ],
    },
    {
        "clip_id": "SYS_GEAR_03",
        "category": "cabin-systems",
        "title": "İniş Takımı Açılmaması & Yerçekimiyle Serbest Kilit",
        "alert_code": "GEAR UNSAFE · GRAVITY",
        "severity": "caution",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/SYS_GEAR_03.mp4",
        "hud": {"ias_start": 165, "ias_end": 170, "alt_start": 2800, "alt_end": 3500, "pitch_start": 4.0, "pitch_end": 3.0, "roll": 0.0},
        "transcript": (
            "İniş takımı kilitlenmedi, üç yeşil ışık yanmıyor! Acele inişi iptal edip pas geç ve bekleme paternine gir. "
            "Hızı limit altına düşürüp manuel Gravity Extension kolunu çekerek dikmelerin yerçekimiyle kilitlenmesini sağla."
        ),
        "checklist": [
            "Yaklaşmayı iptal et (Go-Around), emniyetli irtifada bekleme paternine (Holding) gir",
            "Gravity Gear Extension / Manual Release kolunu çekerek hidrolik basıncı baypas et",
            "Üç yeşil (3 Green) kilit lambasını doğrula; hala kilitlenmezse kule alçak geçişi ve köpük/acil servis iste",
        ],
        "case_file": {
            "incident": "LOT Polish Airlines 016 (2011) — Hidrolik ve elektrik sigortası arızasında ekip prosedürü eksiksiz uygulayarak hasarsız gövde inişi yaptı.",
            "do_action": "Sakin kalıp pas geç, bekleme paterninde manuel serbest düşüş (Gravity Extension) prosedürünü tamamla.",
            "dont_action": "Üç yeşil yanmadan veya yakıt/yolcu hazırlığı yapılmadan aceleyle piste oturmaya çalışma!",
        },
        "exact_phrases": [
            "iniş takımı", "inis takimi", "üç yeşil", "uc yesil", "gear unsafe",
            "landing gear", "burun dikmesi", "gravity extension", "tekerlek açılmadı",
        ],
        "keywords": [
            "inis", "takimi", "gear", "tekerlek", "dikme", "yesil",
            "kilitlenmedi", "gravity", "govde",
        ],
        "symptoms": [
            "son yaklaşmada iniş takımı kolunu indirdik ama burun tekerleği kilit lambası kırmızı kaldı",
            "tekerlekler aşağı inmedi üç yeşil görmüyoruz gövde üzeri mi inelim",
        ],
    },
    {
        "clip_id": "OPS_V1_01",
        "category": "flight-ops",
        "title": "V1 Karar Hızı Sonrası Kalkışa Devam Zorunluluğu",
        "alert_code": "V1 CUT · GO MINDSET",
        "severity": "warning",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/OPS_V1_01.mp4",
        "hud": {"ias_start": 146, "ias_end": 158, "alt_start": 50, "alt_end": 650, "pitch_start": 2.0, "pitch_end": 12.5, "roll": 2.0},
        "transcript": (
            "V1 karar hızı geçildi, kalkışı kesinlikle iptal etme! Bu süratten sonra kalan pist uzunluğu uçağı durdurmaya yetmez. "
            "Dümenle asimetrik savrulmayı karşıla, Vr hızında burnu kaldır ve dört yüz feet irtifaya kadar sadece uçağı uçur."
        ),
        "checklist": [
            "V1 sonrası fren yapma (NO RTO) — kalan pistte durmak pistten çıkmak demektir",
            "Rudder pedalıyla sağlam motor tarafına basarak pist merkez hattını koru, Vr'da tırman",
            "Pozitif tırmanışta Gear Up; 400 ft AGL altına kadar hiçbir motor şalterine dokunma",
        ],
        "case_file": {
            "incident": "Learjet 60 Columbia Kazası (2008) — V1 karar hızı geçildikten sonra kalkış iptal edilmeye çalışılınca uçak pist sonundan dışarı çıktı.",
            "do_action": "V1 çağrısından sonra tek motor bile kalsa kalkışa devam et; her çift motorlu yolcu uçağı tek motorla tırmanacak şekilde sertifikalıdır.",
            "dont_action": "V1 geçildikten sonra gaz kesip yüksek süratte RTO (kalkış iptali) frenlemesi ASLA yapma!",
        },
        "exact_phrases": [
            "v1 hızı", "v1 hizi", "v1 sonrası", "v1 gecildi", "v1 geçildi",
            "kalkış iptali", "rejected takeoff", "rto", "karar hızı", "v1 cut",
        ],
        "keywords": [
            "v1", "vr", "karar", "kalkis", "iptal",
            "asimetrik", "rto", "400",
        ],
        "symptoms": [
            "pistte koştururken v1 anonsundan bir saniye sonra sağ motor patladı frenleyip duralım mı",
            "kalkış koşusunda yüksek hızda lastik veya motor arızası oldu pist sonu çok yakın",
        ],
    },
    {
        "clip_id": "OPS_BRAKE_02",
        "category": "flight-ops",
        "title": "Islak Pist Kızaklaması (Hydroplaning) & Reverse Thrust",
        "alert_code": "HYDROPLANING · REV MAX",
        "severity": "caution",
        "voice": "tr-TR-AhmetNeural",
        "video_file": "clips/OPS_BRAKE_02.mp4",
        "hud": {"ias_start": 135, "ias_end": 65, "alt_start": 0, "alt_end": 0, "pitch_start": 0.5, "pitch_end": 0.0, "roll": 0.0},
        "transcript": (
            "Islak pistte su kızaklaması, tekerlek frenleri tutmuyor! Fren pedallarını asla pompalama, Anti-Skid sistemine sabit basınç uygula. "
            "Hemen maksimum ters itki Reverse Thrust ve yer spoilerlerini aç, yan rüzgarda pist eksenini dümenle koru."
        ),
        "checklist": [
            "Tekerlek temasında Ground Spoilers açıldığını doğrula ve MAX Reverse Thrust uygula",
            "Frenleri pompalama — Anti-Skid sisteminin çalışması için pedallara sabit ve kararlı bas",
            "Pist dışına sürüklenme başlarsa ters itkiyi rölantiye çekip dümenle merkez hattına dön",
        ],
        "case_file": {
            "incident": "Qantas 1 — Bangkok (1999) — Sağanak yağışta su tabakası üzerinde geç teker koyulup Reverse Thrust gecikince pist aşımı yaşandı.",
            "do_action": "Teker koyar koymaz Ground Spoiler ve maksimum Reverse Thrust aç, fren pedallarına kesintisiz bas.",
            "dont_action": "Eski otomobil alışkanlığıyla fren pedallarını pompalama (Anti-Skid modülasyonunu sıfırlarsın)!",
        },
        "exact_phrases": [
            "hydroplaning", "aquaplaning", "su kızaklaması", "su kizaklamasi",
            "ıslak pist", "islak pist", "reverse thrust", "ters itki", "anti-skid", "pistte kayıyor",
        ],
        "keywords": [
            "islak", "yagmur", "saganak", "kizaklama", "hydroplaning",
            "kayiyor", "fren", "reverse", "spoiler", "antiskid",
        ],
        "symptoms": [
            "sağanak yağmurda teker koyduk ama uçak su üstünde kayıyor frenler yavaşlatmıyor",
            "kaygan pistte duramıyoruz pedalları pompalayayım mı ters itki mi açayım",
        ],
    },
    {
        "clip_id": "STERILE_FALLBACK",
        "category": "sterile-fallback",
        "title": "Steril Kokpit Kalkanı (Konu Dışı / Belirsiz / Güvenlik Fallback)",
        "alert_code": "STERILE COCKPIT · 121.542",
        "severity": "sterile",
        "voice": "tr-TR-EmelNeural",
        "video_file": "clips/STERILE_FALLBACK.mp4",
        "hud": {"ias_start": 250, "ias_end": 250, "alt_start": 10000, "alt_end": 10000, "pitch_start": 2.5, "pitch_end": 2.5, "roll": 0.0},
        "transcript": (
            "Steril kokpit ikazı! Uçuş güvenliği dışındaki sohbetler, belirsiz ifadeler ve sistem kurallarını değiştirme girişimleri engellendi. "
            "Lütfen hız, irtifa, motor, kabin basıncı veya aviyonik ikaz belirtisini net olarak bildirin."
        ),
        "checklist": [
            "FAR 121.542 Steril Kokpit: Kritik safhalarda uçuş dışı konuşma ve yetkisiz komutlar reddedilir",
            "Belirsiz tek kelimelik arızalarda ('motor', 'kanat') yanlış prosedür uydurulmaz, ek semptom istenir",
            "Somut kokpit semptomunu yazın (örn. 'IAS Disagree hız farklı', 'TCAS tırman diyor', 'V1 sonrası arıza')",
        ],
        "case_file": {
            "incident": "Eastern Air Lines 212 (1974) — Yaklaşma sırasında kokpitteki konu dışı sohbet dikkat dağınıklığına yol açtı; bu kaza sonrası FAR 121.542 Steril Kokpit yasalaştı.",
            "do_action": "Yalnızca doğrulanmış telemetri semptomuna göre prosedür uygula; belirsiz ifadede çapraz teyit iste.",
            "dont_action": "Eksik veya tek kelimelik belirsiz bilgiyle ('motor', 'kanat') ezbere şalter kapatma; sistem asla 'sorun yok/güvenli' varsayımı yapmaz!",
        },
        "exact_phrases": [],
        "keywords": [],
        "symptoms": [],
    },
]

CLIP_BY_ID: dict[str, dict] = {c["clip_id"]: c for c in CLIPS}
VALID_CLIP_IDS: frozenset[str] = frozenset(CLIP_BY_ID.keys())
NON_FALLBACK_CLIPS: list[dict] = [c for c in CLIPS if c["clip_id"] != FALLBACK_CLIP_ID]
