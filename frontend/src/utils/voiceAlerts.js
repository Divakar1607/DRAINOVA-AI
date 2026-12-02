/**
 * Bilingual Voice Alerts (English & Tamil) using Browser SpeechSynthesis.
 */
export function speakAlert({ locationCode, severity, lang = "en-US", enabled = true }) {
  if (!enabled || typeof window === "undefined" || !("speechSynthesis" in window)) {
    return false;
  }
  const text =
    lang === "ta-IN"
      ? `${locationCode} பகுதியில் ${severity === "Critical" ? "தீவிரமான" : "எச்சரிக்கை"} வடிகால் அடைப்பு கண்டறியப்பட்டுள்ளது.`
      : `${severity} drainage blockage detected at Drain ${locationCode}.`;

  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang;
  utterance.rate = 0.95;
  window.speechSynthesis.speak(utterance);
  return true;
}
