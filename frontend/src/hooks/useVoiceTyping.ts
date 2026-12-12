import { useCallback, useEffect, useRef, useState } from "react";
import { createVoiceTyping, speechLangFor, type RecognitionLike, type VoiceError, type VoiceTyping } from "../utils/voiceTyping";

/* React wrapper for voice typing in the chat box (src/utils/voiceTyping.ts has the behaviour). */

function recognitionCtor(): (new () => RecognitionLike) | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { SpeechRecognition?: new () => RecognitionLike; webkitSpeechRecognition?: new () => RecognitionLike };
  return w.SpeechRecognition || w.webkitSpeechRecognition || null;
}

/** Phones and tablets end recognition after a pause on their own; continuous mode there repeats words on Android. */
function isTouchDevice(): boolean {
  if (typeof navigator === "undefined") return false;
  return /Android|iPhone|iPad|iPod/i.test(navigator.userAgent)
    || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
}

interface Options {
  /** the box text right now */
  getText: () => string;
  setText: (text: string) => void;
  /** the student's chat language code ("te", "hi", "en"...) */
  languageCode?: string | null;
  /** after listening ends normally, e.g. put the cursor back in the box */
  onEnd?: () => void;
}

export function useVoiceTyping({ getText, setText, languageCode, onEnd }: Options) {
  const [supported] = useState(() => recognitionCtor() !== null);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState<VoiceError | null>(null);
  const latest = useRef({ getText, setText, onEnd });
  useEffect(() => {
    latest.current = { getText, setText, onEnd };
  });
  const errorTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  const showError = useCallback((value: VoiceError | null) => {
    clearTimeout(errorTimer.current);
    setError(value);
    if (value) errorTimer.current = setTimeout(() => setError(null), 7000);
  }, []);

  // created after the first render (refs are only touched in effects and handlers)
  const voiceRef = useRef<VoiceTyping | null>(null);
  useEffect(() => {
    if (!supported) return;
    const voice = createVoiceTyping({
      create: () => {
        const Ctor = recognitionCtor();
        return Ctor ? new Ctor() : null;
      },
      getText: () => latest.current.getText(),
      setText: (text) => latest.current.setText(text),
      onListening: setListening,
      onError: showError,
      onEnd: () => latest.current.onEnd?.(),
      continuous: !isTouchDevice(),
    });
    voiceRef.current = voice;
    return () => {
      voice.cancel();
      voiceRef.current = null;
      clearTimeout(errorTimer.current);
    };
  }, [supported, showError]);

  const toggle = useCallback(() => {
    const voice = voiceRef.current;
    if (!voice) return;
    if (voice.isListening()) {
      voice.stop();
      return;
    }
    showError(null);
    voice.start(speechLangFor(languageCode));
  }, [languageCode, showError]);

  /** Typing or sending took over: stop listening at once (also drops a final result still on its way after stop). */
  const cancel = useCallback(() => {
    voiceRef.current?.cancel();
  }, []);

  const clearError = useCallback(() => showError(null), [showError]);

  return { supported, listening, error, toggle, cancel, clearError };
}
