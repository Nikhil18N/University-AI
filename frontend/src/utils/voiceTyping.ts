/*
 * Voice typing for the chat box (Dec 2026), built on the browser's own speech recognition (Chrome, Edge, Android,
 * Safari 14.5+). Framework-free so it can be tested in Node with a stand-in recogniser (scripts/test-voice.mjs).
 *
 * What the student sees:
 * - The words appear in the box while they speak (live preview).
 * - Speech is ADDED after what is already in the box, never in place of it: tap the mic, speak, stop, tap again and
 *   speak more, and the second part is added to the first. (Before, each result replaced the whole box, so earlier
 *   words vanished.)
 * - It stops when the student taps the mic again or stops talking: on phones the browser ends after a pause; on
 *   computers, where recognition keeps listening, it ends after a few seconds without new words.
 * - It listens in the student's chat language where the browser supports it, and in Indian English otherwise.
 * - Typing in the box or sending the message ends voice typing, and a late result never refills the box.
 */

export type VoiceError = "no_speech" | "blocked" | "no_mic" | "network" | "failed" | "english_only";

/** The part of the browser's SpeechRecognition used here. */
export interface RecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal?: boolean }> }) => void) | null;
  onerror: ((event: { error?: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
}

export interface VoiceTypingOptions {
  create: () => RecognitionLike | null;
  /** The box text right now (read when listening starts). */
  getText: () => string;
  setText: (text: string) => void;
  onListening: (listening: boolean) => void;
  onError: (error: VoiceError) => void;
  /** Called when listening ends normally (not after cancel). */
  onEnd?: () => void;
  /** Keep listening through pauses (computers). Phones end after a pause on their own. */
  continuous: boolean;
  /** continuous only: stop after this long without new words */
  silenceMs?: number;
  /** give up when nothing at all is heard for this long */
  noSpeechMs?: number;
  /** hard limit for one listening turn */
  maxMs?: number;
  /** after a stop, wait this long for the browser's end event before finishing anyway */
  endGraceMs?: number;
}

export const ENGLISH_SPEECH = "en-IN";

// Languages Chrome's speech service recognises (BCP 47). Others listen in Indian English.
const SPEECH_LANG: Record<string, string> = {
  en: "en-IN", hi: "hi-IN", te: "te-IN", ta: "ta-IN", kn: "kn-IN", ml: "ml-IN", mr: "mr-IN", bn: "bn-IN",
  gu: "gu-IN", ur: "ur-IN", ne: "ne-NP",
};

/** The recognition language for the student's chat language code (any script: the words are what matter). */
export function speechLangFor(code?: string | null): string {
  return (code && SPEECH_LANG[code.toLowerCase()]) || ENGLISH_SPEECH;
}

/** Everything heard in this listening turn, in order: finished phrases, then the phrase still being spoken. */
export function transcriptOf(results: ArrayLike<ArrayLike<{ transcript: string }>> | undefined | null): string {
  if (!results) return "";
  const parts: string[] = [];
  for (let i = 0; i < results.length; i++) {
    const piece = results[i]?.[0]?.transcript;
    if (piece && piece.trim()) parts.push(piece.trim());
  }
  return parts.join(" ").replace(/\s+/g, " ");
}

/** The box text: what was there before listening, a space, then what was heard. */
export function joinDictation(before: string, heard: string): string {
  const head = before.replace(/\s+$/, "");
  if (!heard) return before;
  return head ? `${head} ${heard}` : heard;
}

const ERROR_OF: Record<string, VoiceError> = {
  "no-speech": "no_speech",
  "not-allowed": "blocked",
  "service-not-allowed": "blocked",
  "audio-capture": "no_mic",
  network: "network",
};

export function createVoiceTyping(opts: VoiceTypingOptions) {
  const silenceMs = opts.silenceMs ?? 3000;
  const noSpeechMs = opts.noSpeechMs ?? 8000;
  const maxMs = opts.maxMs ?? 60000;
  const endGraceMs = opts.endGraceMs ?? 1500;

  let rec: RecognitionLike | null = null;
  let session = 0; // results from an older listening turn are ignored
  let listening = false;
  let before = "";
  let heard = "";
  let lang = ENGLISH_SPEECH;
  let retryInEnglish = false;
  const timers: Record<string, ReturnType<typeof setTimeout> | undefined> = {};

  const clear = (name?: string) => {
    for (const key of name ? [name] : Object.keys(timers)) {
      if (timers[key] !== undefined) clearTimeout(timers[key]);
      timers[key] = undefined;
    }
  };
  const arm = (name: string, ms: number, fn: () => void) => {
    clear(name);
    timers[name] = setTimeout(fn, ms);
  };
  const setListening = (value: boolean) => {
    if (listening === value) return;
    listening = value;
    opts.onListening(value);
  };

  function finish(id: number) {
    if (id !== session) return;
    session++; // nothing from this turn may change the box any more
    clear();
    rec = null;
    if (heard) opts.setText(joinDictation(before, heard));
    setListening(false);
    if (retryInEnglish) {
      retryInEnglish = false;
      opts.onError("english_only");
      start(ENGLISH_SPEECH);
      return;
    }
    opts.onEnd?.();
  }

  /** Start listening. Returns false when the browser has no speech recognition or refused to start. */
  function start(language: string): boolean {
    if (rec) cancel();
    const r = opts.create();
    if (!r) return false;
    const id = ++session;
    before = opts.getText();
    heard = "";
    lang = language || ENGLISH_SPEECH;
    r.lang = lang;
    r.continuous = opts.continuous;
    r.interimResults = true;
    r.maxAlternatives = 1;
    r.onresult = (event) => {
      if (id !== session) return;
      const text = transcriptOf(event?.results);
      if (!text) return; // an empty result (seen on iOS) must never erase what was heard
      heard = text;
      opts.setText(joinDictation(before, heard));
      clear("noSpeech");
      if (opts.continuous) arm("silence", silenceMs, () => stop());
    };
    r.onerror = (event) => {
      if (id !== session) return;
      const code = event?.error || "";
      if (code === "aborted") return;
      if (code === "language-not-supported" && lang !== ENGLISH_SPEECH) {
        retryInEnglish = true;
        return;
      }
      if (code === "no-speech" && heard) return;
      opts.onError(ERROR_OF[code] || "failed");
    };
    r.onend = () => finish(id);
    try {
      r.start();
    } catch {
      session++;
      opts.onError("failed");
      return false;
    }
    rec = r;
    setListening(true);
    arm("noSpeech", noSpeechMs, () => {
      if (id !== session || heard) return;
      opts.onError("no_speech");
      stop();
    });
    arm("max", maxMs, () => stop());
    return true;
  }

  /** The student tapped stop or went quiet: keep what was heard and let the last words arrive. */
  function stop() {
    if (!rec) return;
    const id = session;
    clear("silence");
    clear("noSpeech");
    clear("max");
    setListening(false);
    try {
      rec.stop();
    } catch {
      /* already stopped */
    }
    arm("end", endGraceMs, () => finish(id)); // some browsers never send the end event
  }

  /** Typing or sending took over: stop at once and ignore anything still on its way. */
  function cancel() {
    const r = rec;
    session++;
    clear();
    rec = null;
    retryInEnglish = false;
    setListening(false);
    if (r) {
      try {
        r.abort();
      } catch {
        /* already stopped */
      }
    }
  }

  return {
    start,
    stop,
    cancel,
    isListening: () => listening,
    language: () => lang,
  };
}

export type VoiceTyping = ReturnType<typeof createVoiceTyping>;
