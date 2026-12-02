/**
 * Bilingual Voice Alerts (English & Tamil) using Browser SpeechSynthesis
 * with duplicate-alert cooldown and text-based fallback.
 */
const _spokenCache = new Map();
const COOLDOWN_MS = 60_000;

export function speakAlert({ locationCode, severity, lang = "en-US", enabled = true, volume = 0.9 }) {
  const text =
    lang === "ta-IN"
      ? `${locationCode} பகுதியில் ${severity === "Critical" ? "தீவிரமான" : "எச்சரிக்கை"} வடிகால் அடைப்பு கண்டறியப்பட்டுள்ளது.`
      : `${severity} drainage blockage detected at Drain ${locationCode}.`;

  const key = `${locationCode}:${severity}`;
  const now = Date.now();
  if (_spokenCache.has(key) && now - _spokenCache.get(key) < COOLDOWN_MS) {
    return { spoken: false, reason: "deduplicated", text };
  }
  _spokenCache.set(key, now);

  if (!enabled || typeof window === "undefined" || !("speechSynthesis" in window)) {
    return { spoken: false, reason: "fallback_text", text };
  }

  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang;
  utterance.rate = 0.95;
  utterance.volume = Math.max(0, Math.min(1, volume));
  window.speechSynthesis.speak(utterance);
  return { spoken: true, reason: "ok", text };
}
