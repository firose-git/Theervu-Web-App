"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { Globe2 } from "lucide-react";

type LangCode = "en" | "ta";

declare global {
  interface Window {
    google?: {
      translate?: {
        TranslateElement?: new (
          options: {
            pageLanguage: string;
            includedLanguages: string;
            autoDisplay: boolean;
          },
          elementId: string
        ) => unknown;
      };
    };
    googleTranslateElementInit?: () => void;
  }
}

function readLangCookie(): LangCode {
  if (typeof document === "undefined") return "en";
  const match = document.cookie.match(/(?:^|;\s*)googtrans=\/en\/(ta|en)/);
  return match?.[1] === "ta" ? "ta" : "en";
}

function writeLangCookie(lang: LangCode) {
  const value = `/en/${lang}`;
  document.cookie = `googtrans=${value}; path=/; max-age=${60 * 60 * 24 * 365}; SameSite=Lax`;
  const host = window.location.hostname;
  if (host && host !== "localhost" && host !== "127.0.0.1") {
    document.cookie = `googtrans=${value}; domain=.${host}; path=/; max-age=${60 * 60 * 24 * 365}; SameSite=Lax`;
  }
}

function applyGoogleTranslate(lang: LangCode): boolean {
  const select = document.querySelector<HTMLSelectElement>(".goog-te-combo");
  if (!select) return false;
  if (select.value !== lang) {
    select.value = lang;
    select.dispatchEvent(new Event("change", { bubbles: true }));
  }
  return true;
}

export function GoogleTranslateBridge() {
  useEffect(() => {
    const initial = readLangCookie();
    document.documentElement.lang = initial;

    window.googleTranslateElementInit = () => {
      if (!window.google?.translate?.TranslateElement) return;
      const container = document.getElementById("google_translate_element");
      if (!container || container.childElementCount > 0) return;
      new window.google.translate.TranslateElement(
        {
          pageLanguage: "en",
          includedLanguages: "en,ta",
          autoDisplay: false,
        },
        "google_translate_element"
      );

      if (readLangCookie() === "ta") {
        window.setTimeout(() => applyGoogleTranslate("ta"), 400);
      }
    };

    if (!document.getElementById("theervu-google-translate-script")) {
      const script = document.createElement("script");
      script.id = "theervu-google-translate-script";
      script.src =
        "https://translate.google.com/translate_a/element.js?cb=googleTranslateElementInit";
      script.async = true;
      document.body.appendChild(script);
    } else if (window.google?.translate?.TranslateElement) {
      window.googleTranslateElementInit();
    }
  }, []);

  return <div id="google_translate_element" className="gt-hidden" aria-hidden="true" />;
}

const noopSubscribe = () => () => {};

export function LanguageSwitcher({ variant = "light" }: { variant?: "light" | "compact" }) {
  const cookieLang = useSyncExternalStore(
    noopSubscribe,
    readLangCookie,
    (): LangCode => "en"
  );
  const [overrideLang, setOverrideLang] = useState<LangCode | null>(null);
  const lang = overrideLang ?? cookieLang;

  function switchLanguage(next: LangCode) {
    setOverrideLang(next);
    document.documentElement.lang = next;
    writeLangCookie(next);

    if (next === "en") {
      // Clear googtrans cookie and reset combo cleanly.
      document.cookie = "googtrans=/en/en; path=/; max-age=0";
      const applied = applyGoogleTranslate("en");
      if (!applied) {
        window.location.reload();
      } else {
        window.setTimeout(() => window.location.reload(), 150);
      }
      return;
    }

    const applied = applyGoogleTranslate("ta");
    if (!applied) {
      // Script still loading — reload once cookie is set so Google Translate applies Tamil.
      let tries = 0;
      const timer = window.setInterval(() => {
        tries += 1;
        if (applyGoogleTranslate("ta") || tries >= 8) {
          window.clearInterval(timer);
        }
      }, 300);
    }
  }

  return (
    <div
      className={`lang-switcher ${variant === "compact" ? "compact" : ""} notranslate`}
      translate="no"
      role="group"
      aria-label="Language switcher"
    >
      <Globe2 size={14} className="lang-icon" aria-hidden="true" />
      <button
        type="button"
        className={lang === "en" ? "active" : undefined}
        onClick={() => switchLanguage("en")}
        aria-pressed={lang === "en"}
      >
        EN
      </button>
      <button
        type="button"
        className={lang === "ta" ? "active" : undefined}
        onClick={() => switchLanguage("ta")}
        aria-pressed={lang === "ta"}
      >
        தமிழ்
      </button>
    </div>
  );
}
