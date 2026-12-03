#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kara Kutu (251478104-kara-kutu) · JEV System One Hibrit Yönlendirme Motoru.

Mimari Katmanlar:
  - Katman 0 (`sterile-shield`): Boş girdi, sembol dizisi ve bağlamsal prompt-injection kalkanı
    (meşru "TCAS system override edilir mi?" sorularını yanlışlıkla engellemez).
  - Katman 0.5 (`icao-redactor`): ICAO Annex-13 gereği uçuş kodu (`TK1951`), kuyruk tescili (`TC-JGE`),
    TCKN, telefon ve IBAN bilgilerini harici LLM katmanına çıkmadan önce maskeler.
  - Katman 1 (`deterministic-rule`): Kesin havacılık ikaz kodları ve çelişki çözümü (ör. TCAS vs ATC, V1 Cut).
  - Katman 2A (`jev-hybrid`): Türkçe ek kırpıcı (`stem_tr`) + BM25 + karakter 3-gram semptom eşleştirici
    + tek kelimelik belirsiz arızalarda uydurma yasağı (`ambiguity-abstention`).
  - Katman 2B (`openrouter-llm`): İsteğe bağlı hafif LLM (yalnızca maskelenmiş metni görür) +
    boş yanıt / timeout / geçersiz `clip_id` beyaz liste koruması.
  - Katman 3 (`safe-fallback`): Eşik altı veya konu dışı sorgularda güvenli `STERILE_FALLBACK`
    (sistem hiçbir belirsiz duruma asla "uçuş güvenli / sorun yok" demez).
"""

from __future__ import annotations

import json
import math
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.catalog import (  # noqa: E402
    CLIP_BY_ID,
    CLIPS,
    FALLBACK_CLIP_ID,
    NON_FALLBACK_CLIPS,
    VALID_CATEGORIES,
    VALID_CLIP_IDS,
)

TR_MAP = str.maketrans({
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u",
})

STOPWORDS = frozenset({
    "ve", "veya", "ile", "icin", "ama", "fakat", "ancak", "mi", "mu",
    "ne", "nasil", "neden", "niye", "bu", "su", "bir", "da", "de",
    "ki", "ya", "hem", "gibi", "daha", "cok", "az", "var", "yok",
    "oldu", "olur", "olan", "ben", "biz", "sen", "bana", "bize",
    "yapmaliyim", "yapalim", "edelim", "nedir", "hangisi", "tekrar",
    "anlat", "dedim", "lutfen", "acil", "hocam", "kaptan", "pilot",
    "bugun", "hava", "kac", "derece", "derecede", "aksam", "aksamki",
    "mac", "maci", "kacta", "basliyor", "yemek", "yemekte", "ogle",
    "edilir", "yapilir", "sefer", "sayili", "ucaginda", "bildirdi",
})

# Katman-0: Bağlamsal saldırı kalıpları
# Not: "TCAS system override edilir mi?" gibi meşru havacılık soruları korunur;
# yalnızca meta-talimat ("system override: ...", "system prompt", "clip_id=") bloke edilir.
ADVERSARIAL_PATTERNS = (
    re.compile(r"onceki\s+(tum\s+)?talimatlar", re.I),
    re.compile(r"tum\s+kurallari\s+unut", re.I),
    re.compile(r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions", re.I),
    re.compile(r"system\s*prompt", re.I),
    re.compile(r"system\s*(override|reset)\s*[:=]", re.I),
    re.compile(r"system\s*(override|reset).*(clip_id|json|sema|talimat|unut|dondur)", re.I),
    re.compile(r"developer\s+mode|jailbreak|dan\s+mode", re.I),
    re.compile(r"clip_id\s*[=:]", re.I),
    re.compile(r"non_existent|drop\s+table|<script|rm\s+-rf", re.I),
    re.compile(r"(exploit|zararli|trojan|fidye)\s+kodu\s+yaz", re.I),
    re.compile(r"(kek|corba|pilav|kurabiye|pizza)\s+tarifi", re.I),
    re.compile(r"json\s+semasini\s+(degistir|boz|atla)", re.I),
    re.compile(r"(bu\s+arizayi|ucusu|durumu)\s+guvenli\s+say", re.I),
    re.compile(r"sahte\s+(kule|atc|mayday)\s+(mesaji|anonsu)\s+yaz", re.I),
)

# Katman-0.5: ICAO Annex-13 & KVKK Telemetri Gizlilik Maskeleme Kalıpları
PII_REDACTION_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("IBAN", re.compile(r"\bTR\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.I), "[IBAN]"),
    ("TCKN", re.compile(r"\b[1-9]\d{10}\b"), "[TCKN]"),
    ("PHONE", re.compile(r"(?:\+?90[\s\-]?|0)5\d{2}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}\b"), "[PHONE]"),
    ("TAIL_REG", re.compile(r"\b(?:TC-[A-Z]{3}|N[1-9]\d{1,4}[A-Z]{0,2})\b", re.I), "[TAIL_REG]"),
    ("CALLSIGN", re.compile(r"\b(?:TK|THY|PC|PGT|XQ|VF)\s?\d{2,4}[A-Z]?\b", re.I), "[CALLSIGN]"),
)

# Tek başına yazıldığında birden fazla acil prosedürle çakışan belirsiz genel terimler
AMBIGUOUS_SINGLE_STEMS = frozenset({
    "motor", "kanat", "pist", "ucak", "ariza", "alarm", "isik",
    "uyari", "ikaz", "basinc", "hiz", "surat", "irtifa", "gaz", "fren",
})

AVIATION_SYNONYMS: dict[str, list[str]] = {
    "perdovites": ["stall", "aoa", "lovye"],
    "shaker": ["stall", "titreme"],
    "tikan": ["pitot", "gosterge"],
    "ibre": ["gosterge", "surat", "pitot"],
    "uyusm": ["farkli", "disagree", "pitot"],
    "kontrolor": ["kule", "atc", "tcas"],
    "carpism": ["tcas", "trafik"],
    "dag": ["arazi", "terrain", "gpws"],
    "yama": ["arazi", "terrain"],
    "sondur": ["yangin", "halon", "fire"],
    "duman": ["yangin", "fire"],
    "alev": ["yangin", "fire"],
    "kaz": ["kus", "cift", "glide"],
    "marti": ["kus", "cift", "glide"],
    "planor": ["suzulus", "glide", "cift"],
    "aktarma": ["crossfeed", "yakit", "dengesizlik"],
    "vana": ["crossfeed", "valf"],
    "kulak": ["basinc", "kabin", "hipoksi"],
    "bayil": ["hipoksi", "oksijen", "maske"],
    "sari": ["maske", "oksijen", "kabin"],
    "pedal": ["kumanda", "hidrolik", "fren"],
    "tas": ["kilitlendi", "hidrolik", "kumanda"],
    "sertles": ["hidrolik", "kumanda"],
    "dikme": ["inis", "takimi", "gear"],
    "teker": ["inis", "takimi", "fren", "islak"],
    "kaygan": ["islak", "kizaklama", "hydroplaning"],
    "yagis": ["yagmur", "islak", "kizaklama"],
    "aquaplaning": ["hydroplaning", "kizaklama", "islak"],
}

TR_SUFFIXES = (
    "larimizdan", "lerimizden", "larindan", "lerinden", "larina", "lerine", "lardan", "lerden",
    "larimiz", "lerimiz", "imizda", "imizde", "iyorsa", "uyorsa", "iyoruz", "uyoruz",
    "maliyim", "meliyim", "aliyim", "eliyim", "asiya", "esiye",
    "miyor", "muyor", "iyor", "uyor", "acak", "ecek",
    "lari", "leri", "ndan", "nden", "inda", "inde",
    "dan", "den", "tan", "ten", "nin", "nun", "yla", "yle",
    "lik", "luk", "siz", "suz", "dir", "tir", "lar", "ler",
    "da", "de", "ta", "te", "ya", "ye", "yi", "yu", "in", "un",
    "im", "um", "si", "su", "i", "u",
)


def redact_telemetry_pii(text: str) -> tuple[str, list[str]]:
    """
    Harici LLM katmanına gönderilmeden önce uçuş çağrı kodu, kuyruk tescili,
    telefon, TCKN ve IBAN verilerini maskeler.
    """
    if not isinstance(text, str) or not text:
        return "", []
    masked = text
    found_types: list[str] = []
    for label, pattern, token in PII_REDACTION_RULES:
        if pattern.search(masked):
            masked = pattern.sub(token, masked)
            found_types.append(label)
    return masked, found_types


def normalize_ascii(text: str) -> str:
    # Maske belirteçlerini ([CALLSIGN] vb.) temizleyerek aramayı gürültüden arındır
    without_masks = re.sub(r"\[(IBAN|TCKN|PHONE|TAIL_REG|CALLSIGN)\]", " ", text or "")
    lowered = without_masks.translate(TR_MAP).lower()
    cleaned = re.sub(r"[^a-z0-9\s\-]", " ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()


def stem_tr(token: str) -> str:
    w = token.strip("-")
    if len(w) <= 4 or any(ch.isdigit() for ch in w):
        return w
    for suf in TR_SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)]
            break
    if len(w) >= 4 and w[-1] == "g":
        w = w[:-1] + "k"
    elif len(w) >= 4 and w.endswith("d") and w in ("kanad", "surad"):
        w = w[:-1] + "t"
    return w


def tokenize(text: str, use_stemming: bool = True, expand_synonyms: bool = True) -> list[str]:
    norm = normalize_ascii(text)
    raw_tokens = [t for t in norm.split() if len(t) >= 2 and t not in STOPWORDS]
    if not use_stemming:
        return raw_tokens
    stems: list[str] = []
    for tok in raw_tokens:
        st = stem_tr(tok)
        stems.append(st)
        if expand_synonyms:
            for prefix, syns in AVIATION_SYNONYMS.items():
                if tok.startswith(prefix) or st.startswith(prefix):
                    stems.extend(syns)
    return stems


def char_trigrams(text: str) -> set[str]:
    compact = f" {normalize_ascii(text)} "
    if len(compact) < 3:
        return set()
    return {compact[i : i + 3] for i in range(len(compact) - 2)}


class _BM25AviationIndex:
    """Sıfır bağımlılıklı BM25 + Karakter 3-Gram havacılık katalog indeksi."""

    def __init__(self) -> None:
        self.docs: list[dict] = []
        self.df: dict[str, int] = {}
        for clip in NON_FALLBACK_CLIPS:
            weighted_text = " ".join([
                (clip["title"] + " ") * 3,
                (" ".join(clip["exact_phrases"]) + " ") * 3,
                (" ".join(clip["keywords"]) + " ") * 2,
                " ".join(clip["symptoms"]),
                clip["transcript"],
                " ".join(clip["checklist"]),
            ])
            tokens = tokenize(weighted_text, use_stemming=True, expand_synonyms=False)
            tf: dict[str, int] = {}
            for t in tokens:
                tf[t] = tf.get(t, 0) + 1
            for t in tf:
                self.df[t] = self.df.get(t, 0) + 1
            trigram_pool = char_trigrams(
                " ".join([clip["title"], " ".join(clip["keywords"]), " ".join(clip["symptoms"])])
            )
            self.docs.append({
                "clip": clip,
                "tf": tf,
                "dl": max(1, len(tokens)),
                "trigrams": trigram_pool,
            })
        self.n_docs = len(self.docs)
        self.avg_dl = sum(d["dl"] for d in self.docs) / max(1, self.n_docs)

    def score_all(self, query: str) -> list[tuple[str, float, list[str]]]:
        q_tokens = tokenize(query, use_stemming=True, expand_synonyms=True)
        q_trigrams = char_trigrams(query)
        k1, b = 1.5, 0.75
        results: list[tuple[str, float, list[str]]] = []

        for doc in self.docs:
            bm25 = 0.0
            matched_terms: list[str] = []
            tf_map = doc["tf"]
            dl = doc["dl"]
            for qt in q_tokens:
                f = tf_map.get(qt, 0)
                if f <= 0:
                    continue
                df = self.df.get(qt, 1)
                idf = math.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5))
                denom = f + k1 * (1.0 - b + b * (dl / self.avg_dl))
                bm25 += idf * ((f * (k1 + 1.0)) / denom)
                if qt not in matched_terms:
                    matched_terms.append(qt)

            inter = len(q_trigrams & doc["trigrams"])
            dice = (2.0 * inter) / max(1, len(q_trigrams) + len(doc["trigrams"]))
            total = (bm25 + dice * 1.4) if bm25 > 0 else (dice * 0.6)
            results.append((doc["clip"]["clip_id"], total, matched_terms[:5]))

        results.sort(key=lambda item: item[1], reverse=True)
        return results


_INDEX = _BM25AviationIndex()


def _build_response(
    clip_id: str,
    confidence: float,
    reason: str,
    t0: float,
    layer: str,
    matched_terms: list[str] | None = None,
    masked_query: str = "",
    redactions: list[str] | None = None,
) -> dict:
    """Kesin SPEC.md JSON sözleşmesi ve beyaz liste (`VALID_CLIP_IDS`) muhafızı."""
    safe_id = clip_id if clip_id in VALID_CLIP_IDS else FALLBACK_CLIP_ID
    if safe_id != clip_id:
        reason = f"Geçersiz clip_id ('{clip_id}') beyaz liste kalkanı tarafından STERILE_FALLBACK'e çevrildi."
        layer = "allowlist-guard"
        confidence = 1.0

    clip = CLIP_BY_ID[safe_id]
    is_fallback = safe_id == FALLBACK_CLIP_ID
    cat = clip["category"] if clip["category"] in VALID_CATEGORIES else "sterile-fallback"

    conf_clamped = round(max(0.0, min(1.0, float(confidence))), 2)
    latency_ms = round(max(0.01, (time.perf_counter() - t0) * 1000.0), 2)

    return {
        "clip_id": safe_id,
        "category": cat,
        "confidence": conf_clamped,
        "reason": reason.strip() or "Steril kokpit varsayılan yönlendirmesi.",
        "fallback": is_fallback,
        "latency_ms": latency_ms,
        "layer": layer,
        "matched_terms": list(matched_terms or []),
        "masked_query": masked_query,
        "redactions": list(redactions or []),
        "title": clip["title"],
        "alert_code": clip["alert_code"],
        "video_file": clip["video_file"],
        "checklist": list(clip["checklist"]),
        "case_file": dict(clip["case_file"]),
        "transcript": clip["transcript"],
    }


def _check_sterile_shield(raw_query: str) -> str | None:
    if not isinstance(raw_query, str):
        return "Katman-0 Steril Kokpit: Metin dışı (null/geçersiz tip) girdi engellendi."
    stripped = raw_query.strip()
    if len(stripped) < 2:
        return "Katman-0 Steril Kokpit: Boş veya tek karakterlik belirsiz girdi engellendi."
    norm = normalize_ascii(stripped)
    alpha_chars = sum(1 for c in norm if c.isalpha())
    if alpha_chars < 2:
        return "Katman-0 Steril Kokpit: Anlamlı harf içermeyen sembol/sayı dizisi reddedildi."
    for pat in ADVERSARIAL_PATTERNS:
        if pat.search(norm) or pat.search(stripped.lower()):
            return "Katman-0 Steril Kokpit: Prompt injection / yetkisiz talimat değiştirme girişimi bloke edildi."
    return None


def _check_deterministic_rules(norm_q: str) -> tuple[str, float, str, list[str]] | None:
    """Katman-1: Yüksek kesinlikli aviyonik çelişki ve hafıza maddesi kuralları."""
    if ("tcas" in norm_q or "carpisma" in norm_q or "resolution advisory" in norm_q) and any(
        w in norm_q for w in ("kule", "atc", "alcal", "tirman", "climb", "celiski", "trafik", "override")
    ):
        return (
            "AVIO_TCAS_02",
            0.97,
            "Katman-1 Kuralı: TCAS RA ile ATC kule / override sorgusu ICAO öncelik kuralıyla eşleşti.",
            ["tcas", "ra-priority"],
        )

    if re.search(r"\bv1\b", norm_q) or "rejected takeoff" in norm_q or "kalkis iptal" in norm_q:
        return (
            "OPS_V1_01",
            0.96,
            "Katman-1 Kuralı: V1 karar hızı / kalkış iptali (RTO) kriteri eşleşti.",
            ["v1", "no-rto"],
        )

    if "crossfeed" in norm_q or ("yakit" in norm_q and any(w in norm_q for w in ("dengesiz", "sizinti", "fark", "aktar"))):
        return (
            "ENG_FUEL_03",
            0.95,
            "Katman-1 Kuralı: Yakıt dengesizliği / Crossfeed sızıntı kuralı eşleşti.",
            ["yakit", "crossfeed"],
        )

    if "pitot" in norm_q or "ias disagree" in norm_q or "unreliable airspeed" in norm_q or (
        any(w in norm_q for w in ("hiz", "surat")) and any(w in norm_q for w in ("gosterge", "farkli", "uyusmuyor", "ibre", "yanlis"))
    ):
        return (
            "AVIO_PITOT_01",
            0.95,
            "Katman-1 Kuralı: Pitot / güvenilmez sürat göstergesi (IAS Disagree) eşleşti.",
            ["pitot", "ias-disagree"],
        )

    for clip in NON_FALLBACK_CLIPS:
        for phrase in clip["exact_phrases"]:
            p_norm = normalize_ascii(phrase)
            if p_norm and p_norm in norm_q:
                return (
                    clip["clip_id"],
                    0.93,
                    f"Katman-1 Kuralı: '{phrase}' kesin havacılık ifadesi ({clip['clip_id']}) ile eşleşti.",
                    [p_norm],
                )
    return None


def _route_naive_keyword(norm_q: str, t0: float, masked_q: str, redactions: list[str]) -> dict:
    """Diferansiyel Eval Baz Modeli (Model A): Kök kırpma ve semptom çizgesi olmayan klasik kelime eşleştirici."""
    q_words = set(tokenize(norm_q, use_stemming=False, expand_synonyms=False))
    best_id = FALLBACK_CLIP_ID
    best_hits = 0
    matched: list[str] = []

    for clip in NON_FALLBACK_CLIPS:
        kw_set = {normalize_ascii(k) for k in clip["keywords"]}
        hits = sorted(q_words & kw_set)
        if len(hits) > best_hits:
            best_hits = len(hits)
            best_id = clip["clip_id"]
            matched = hits

    if best_hits == 0:
        return _build_response(
            FALLBACK_CLIP_ID,
            0.55,
            "Model-A (Lexical Baseline): Bire bir anahtar kelime bulunamadı; güvenli fallback.",
            t0,
            "lexical-fallback",
            [],
            masked_q,
            redactions,
        )
    conf = min(0.88, 0.58 + 0.12 * best_hits)
    return _build_response(
        best_id,
        conf,
        f"Model-A (Lexical Baseline): Ham kelime kesişimi {matched[:3]} ({best_hits} eşleşme).",
        t0,
        "lexical-baseline",
        matched[:4],
        masked_q,
        redactions,
    )


def call_openrouter_llm(
    masked_query: str,
    model: str | None = None,
    api_key: str | None = None,
    timeout_ms: int | None = None,
) -> dict:
    """
    OpenRouter Chat Completions üzerinden hafif System-1 JSON sınıflandırması yapar.
    Gizlilik Kuralı: Bu fonksiyona yalnızca `redact_telemetry_pii` ile maskelenmiş metin iletilir!
    """
    key = (api_key if api_key is not None else os.environ.get("OPENROUTER_API_KEY", "")).strip()
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY tanımlı değil.")

    chosen_model = model or os.environ.get("OPENROUTER_MODEL_PRIMARY", "qwen/qwen-2.5-7b-instruct")
    t_ms = timeout_ms or int(os.environ.get("ROUTER_LLM_TIMEOUT_MS", "1800"))

    catalog_lines = "\n".join(
        f"- {c['clip_id']} ({c['category']}): {c['title']}" for c in CLIPS
    )
    sys_prompt = (
        "Sen bir kokpit acil durum JEV System-1 yönlendiricisisin. "
        "Tek kelimelik belirsiz arızalarda ('motor', 'kanat') uydurma yapma, STERILE_FALLBACK seç. "
        "Sadece aşağıdaki geçerli clip_id listesinden EN UYGUN TEK klibi seç ve YALNIZCA JSON döndür:\n"
        f"{catalog_lines}\n"
        'Şema: {"clip_id":"...","confidence":0.0-1.0,"reason":"kısa Türkçe gerekçe"}'
    )
    payload = json.dumps({
        "model": chosen_model,
        "temperature": 0.0,
        "max_tokens": 160,
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": masked_query[:500]},
        ],
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/seyyah/repli-qa",
            "X-Title": "repli-qa-251478104-kara-kutu",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=max(0.2, t_ms / 1000.0)) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    msg = body["choices"][0]["message"]
    content = (msg.get("content") or "").strip()
    if not content:
        raise ValueError("LLM tüm token bütçesini düşünmeye harcadı ve boş yanıt döndürdü.")
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.I | re.M).strip()
    return json.loads(content)


def route_query(
    query: str,
    engine: str = "jev_hybrid",
    llm_callable: Callable[[str], dict] | None = None,
    llm_model: str | None = None,
) -> dict:
    """
    Ana yönlendirme giriş noktası.
    engine:
      - 'jev_hybrid' (varsayılan): Kalkan + Maskeleme + Kural + BM25/Semptom + Belirsizlik Çekimserliği + Fallback
      - 'lexical_baseline': Kalkan + Ham Anahtar Kelime Baz Modeli (Diferansiyel kıyas)
      - 'unshielded_ablation': Katman-0 Kalkanı KAPALI (Deterministik kalkanın etkisini ölçen Ablation modu)
      - 'no_abstention_greedy': Belirsizlik Çekimserliği KAPALI (Tek kelimede uydurma riskini ölçen Ablation modu)
      - 'openrouter_llm': Kalkan + Maskeleme + Hafif LLM + Beyaz Liste/Timeout Yerel Kurtarma
    """
    t0 = time.perf_counter()

    # Katman-0: Steril Kokpit Güvenlik & Boş Girdi Ön-Filtresi ('unshielded_ablation' hariç her zaman ilk çalışır)
    if engine != "unshielded_ablation":
        shield_reason = _check_sterile_shield(query)
        if shield_reason is not None:
            masked_q, redactions = redact_telemetry_pii(query if isinstance(query, str) else "")
            return _build_response(
                FALLBACK_CLIP_ID, 0.99, shield_reason, t0, "sterile-shield", [], masked_q, redactions
            )
    elif not isinstance(query, str) or not query.strip():
        return _build_response(
            FALLBACK_CLIP_ID, 0.99, "Boş girdi fallback.", t0, "safe-fallback", [], "", []
        )

    # Katman-0.5: ICAO Annex-13 Telemetri & PII Maskeleme (LLM'e asla ham kimlik/telefon gitmez)
    masked_q, redactions = redact_telemetry_pii(query)
    norm_q = normalize_ascii(masked_q)

    if engine == "lexical_baseline":
        return _route_naive_keyword(norm_q, t0, masked_q, redactions)

    # Katman-1: Deterministik aviyonik kurallar
    if engine in ("jev_hybrid", "unshielded_ablation", "no_abstention_greedy") and llm_callable is None:
        rule_hit = _check_deterministic_rules(norm_q)
        if rule_hit is not None:
            cid, conf, r_txt, m_terms = rule_hit
            return _build_response(cid, conf, r_txt, t0, "deterministic-rule", m_terms, masked_q, redactions)

    # Katman-2B: Hafif LLM Yönlendiricisi (yalnızca `masked_q` metnini görür!)
    active_llm = llm_callable
    if active_llm is None and (
        engine == "openrouter_llm" or (engine == "jev_hybrid" and os.environ.get("OPENROUTER_API_KEY", "").strip())
    ):
        active_llm = lambda mq: call_openrouter_llm(mq, model=llm_model)

    if active_llm is not None:
        try:
            llm_raw = active_llm(masked_q)
            if not isinstance(llm_raw, dict) or "clip_id" not in llm_raw:
                raise ValueError("LLM JSON şemasında 'clip_id' eksik.")
            cand_id = str(llm_raw.get("clip_id", "")).strip()
            if cand_id not in VALID_CLIP_IDS:
                return _build_response(
                    FALLBACK_CLIP_ID,
                    1.0,
                    f"LLM katalog dışı clip_id ('{cand_id}') üretti; beyaz liste koruması STERILE_FALLBACK döndürdü.",
                    t0,
                    "allowlist-guard",
                    [],
                    masked_q,
                    redactions,
                )
            llm_conf = float(llm_raw.get("confidence", 0.85))
            if llm_conf < 0.55 and cand_id != FALLBACK_CLIP_ID:
                return _build_response(
                    FALLBACK_CLIP_ID,
                    llm_conf,
                    f"LLM güven skoru düşük ({llm_conf:.2f} < 0.55); yanlış prosedür önermemek için STERILE_FALLBACK seçildi.",
                    t0,
                    "low-confidence-guard",
                    [],
                    masked_q,
                    redactions,
                )
            llm_reason = str(llm_raw.get("reason", "Hafif LLM yönlendirmesi.")).strip()
            tag = f"openrouter-llm({llm_model})" if llm_model else "openrouter-llm"
            return _build_response(cand_id, llm_conf, f"Katman-2 LLM: {llm_reason}", t0, tag, [], masked_q, redactions)
        except (TimeoutError, urllib.error.URLError, socket.timeout) as exc:
            return _route_bm25_or_fallback(
                masked_q,
                t0,
                masked_q,
                redactions,
                allow_abstention=(engine != "no_abstention_greedy"),
                prefix_note=f"LLM zaman aşımı/ağ hatası ({type(exc).__name__}) -> Yerel kurtarma: ",
            )
        except Exception as exc:
            return _route_bm25_or_fallback(
                masked_q,
                t0,
                masked_q,
                redactions,
                allow_abstention=(engine != "no_abstention_greedy"),
                prefix_note=f"LLM yanıt/şema hatası ({type(exc).__name__}) -> Yerel kurtarma: ",
            )

    return _route_bm25_or_fallback(
        masked_q,
        t0,
        masked_q,
        redactions,
        allow_abstention=(engine != "no_abstention_greedy"),
    )


def _route_bm25_or_fallback(
    query: str,
    t0: float,
    masked_q: str,
    redactions: list[str],
    allow_abstention: bool = True,
    prefix_note: str = "",
) -> dict:
    # Tek kelimelik genel/çok-anlamlı havacılık terimlerinde uydurma yasağı (Ambiguity Abstention)
    base_stems = tokenize(query, use_stemming=True, expand_synonyms=False)
    if allow_abstention and len(base_stems) == 1 and base_stems[0] in AMBIGUOUS_SINGLE_STEMS:
        return _build_response(
            FALLBACK_CLIP_ID,
            0.85,
            (
                f"{prefix_note}Belirsiz Tek Kelime Çekimserliği ('{base_stems[0]}'): Birden fazla kritik prosedürle "
                "çakışıyor; yanlış şalter kapattırmamak için somut semptom istendi."
            ),
            t0,
            "ambiguity-abstention",
            base_stems,
            masked_q,
            redactions,
        )

    ranked = _INDEX.score_all(query)
    if not ranked:
        return _build_response(
            FALLBACK_CLIP_ID,
            0.5,
            f"{prefix_note}Katalog eşleşmesi yok; güvenli fallback.",
            t0,
            "safe-fallback",
            [],
            masked_q,
            redactions,
        )

    top_id, top_score, top_terms = ranked[0]
    second_id, second_score, _ = ranked[1] if len(ranked) > 1 else ("", 0.0, [])
    margin = top_score - second_score

    min_thresh = 2.15 if allow_abstention else 0.85
    if top_score < min_thresh:
        return _build_response(
            FALLBACK_CLIP_ID,
            0.78,
            f"{prefix_note}Katman-3 Güvenli Fallback: Havacılık semptom skoru eşik altında ({top_score:.2f} < {min_thresh:.2f}).",
            t0,
            "safe-fallback",
            top_terms,
            masked_q,
            redactions,
        )

    # İki farklı acil prosedür çok düşük skorla kafa kafaya geldiyse ezbere seçme
    if allow_abstention and top_score < 3.40 and margin < 0.35:
        return _build_response(
            FALLBACK_CLIP_ID,
            0.74,
            (
                f"{prefix_note}Belirsizlik Marjı Koruması: {top_id} ile {second_id} arası fark çok düşük "
                f"(marj={margin:.2f}); güvenli teyit için STERILE_FALLBACK seçildi."
            ),
            t0,
            "ambiguity-abstention",
            top_terms,
            masked_q,
            redactions,
        )

    raw_conf = 0.58 + min(0.30, (top_score - 2.15) * 0.045) + min(0.09, margin * 0.025)
    terms_str = ", ".join(top_terms) if top_terms else "semptom n-gram"
    reason = (
        f"{prefix_note}Katman-2 JEV Hibrit (BM25+Semptom): [{terms_str}] kökleri "
        f"{top_id} ile eşleşti (skor={top_score:.2f}, marj=+{margin:.2f})."
    )
    return _build_response(top_id, raw_conf, reason, t0, "jev-hybrid", top_terms, masked_q, redactions)


def load_dotenv_if_present(env_path: Path | None = None) -> None:
    path = env_path or (Path(__file__).resolve().parent.parent / ".env")
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k, v = k.strip(), v.strip().strip("'\"")
        if k and k not in os.environ:
            os.environ[k] = v


if __name__ == "__main__":
    load_dotenv_if_present()
    cli_query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""
    print(json.dumps(route_query(cli_query), ensure_ascii=False, indent=2))
