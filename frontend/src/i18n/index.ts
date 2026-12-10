/**
 * Adaptive Language Intelligence, frontend side (docs/75).
 *
 * - The language registry (registry.json, a byte-identical copy of the backend's) lists languages (BCP 47) and
 *   scripts (ISO 15924).
 * - UI texts come from catalog/<code>-<Script>.json, loaded on demand. A language without a catalogue (or a key
 *   missing from one) shows English, never an empty label.
 * - The UI locale follows the language and script the agent used for the latest reply (the `language` of each
 *   done event), else the student's saved preference, else English.
 * - Labels only: every structured value sent to the backend (chip text, card ids, state codes) stays the same.
 */
import { useSyncExternalStore } from "react";
import english from "./catalog/en-Latn.json";
import registryData from "./registry.json";

export type ScriptCode = string;
export interface LanguageInfo {
  code: string;
  name: string;
  native: string;
  group: "base" | "scheduled" | "regional";
  popular: number;
  scripts: string[];
  aliases?: string[];
  status?: "supported" | "beta" | "limited";
}
export interface Locale {
  language: string;
  script: ScriptCode;
}

export const ROMAN = "Latn";
export const LANGUAGES: LanguageInfo[] = (registryData.languages as LanguageInfo[]).slice().sort(
  (a, b) => a.popular - b.popular || a.name.localeCompare(b.name),
);
export const SCRIPTS: Record<string, { name: string; native: string }> = registryData.scripts;

export function languageByCode(code?: string | null): LanguageInfo | undefined {
  if (!code) return undefined;
  return LANGUAGES.find((l) => l.code === code);
}

type Catalog = Record<string, string>;
const loaders = import.meta.glob<{ default: Catalog }>(["./catalog/*.json", "!./catalog/en-Latn.json"]);
const loaded: Record<string, Catalog> = { "en-Latn": english as Catalog };
const pending: Record<string, Promise<void> | undefined> = {};

let current: Locale = { language: "en", script: ROMAN };
let version = 0;
const listeners = new Set<() => void>();

function emit() {
  version += 1;
  listeners.forEach((fn) => fn());
}

function keyOf(locale: Locale): string {
  return `${locale.language}-${locale.script}`;
}

/** Load a catalogue (resolves when loaded, or at once when there is none for this language and script). */
export function loadCatalog(locale: Locale): Promise<void> {
  const key = keyOf(locale);
  if (loaded[key]) return Promise.resolve();
  const loader = loaders[`./catalog/${key}.json`];
  if (!loader) return Promise.resolve();
  if (!pending[key]) {
    pending[key] = loader()
      .then((mod) => {
        loaded[key] = mod.default;
        emit();
      })
      .catch(() => {
        /* offline: English stays */
      });
  }
  return pending[key] as Promise<void>;
}

export function hasCatalog(locale: Locale): boolean {
  return Boolean(loaded[keyOf(locale)] || loaders[`./catalog/${keyOf(locale)}.json`]);
}

export function setUiLocale(locale: Locale | null | undefined) {
  const next = locale && locale.language ? locale : { language: "en", script: ROMAN };
  if (next.language === current.language && next.script === current.script) return;
  current = next;
  void loadCatalog(next);
  emit();
}

export function getUiLocale(): Locale {
  return current;
}

function format(text: string, vars?: Record<string, string>) {
  return vars ? text.replace(/\{(\w+)\}/g, (_m, k: string) => vars[k] ?? `{${k}}`) : text;
}

/** A UI text in a given locale (English when that locale has no such text). */
export function translate(key: string, locale: Locale = current, vars?: Record<string, string>): string {
  const cat = loaded[keyOf(locale)];
  const text = (cat && typeof cat[key] === "string" && cat[key]) || (english as Catalog)[key] || key;
  return format(text, vars);
}

export function t(key: string, vars?: Record<string, string>): string {
  return translate(key, current, vars);
}

function subscribe(fn: () => void) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

/** Re-render when the UI language changes; returns the translator for the current locale. */
export function useI18n() {
  useSyncExternalStore(subscribe, () => version);
  return { t, locale: current };
}

/** "How are you?" in a language and script, for the script choice (spec section 5). Never another language's. */
export function exampleFor(language: string, script: string): string | null {
  const key = `${language}-${script}`;
  const cat = loaded[key];
  if (cat && cat["example.greeting"]) return cat["example.greeting"];
  if (!loaders[`./catalog/${key}.json`]) return null;
  void loadCatalog({ language, script });
  return null;
}

/** Matches a typed search against English names, native names and common spellings. */
export function matchesLanguage(lang: LanguageInfo, query: string): boolean {
  const q = query.trim().toLowerCase();
  if (!q) return true;
  return (
    lang.name.toLowerCase().includes(q) ||
    lang.native.toLowerCase().includes(q) ||
    lang.code === q ||
    (lang.aliases || []).some((a) => a.toLowerCase().includes(q))
  );
}

export const LANG_PREF_STORAGE = "sru_language_prefs_v1";

export interface LanguagePrefs {
  preferred_language: string | null;
  preferred_script: string;
  auto_language_switch: boolean;
  onboarding?: "completed" | "skipped" | null;
  preferred_language_other?: string | null;
}

/** Short label for the header button: "తెలుగు", "Auto" ... */
export function shortLanguageLabel(code: string | null | undefined, script?: string | null): string {
  if (!code) return "Auto";
  const lang = languageByCode(code);
  if (!lang) return code.toUpperCase();
  if (lang.code === "en") return "EN";
  return script && script !== ROMAN ? lang.native : `${lang.code.toUpperCase()}`;
}
