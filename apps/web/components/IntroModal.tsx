"use client";

import { useEffect, useState } from "react";

const STORAGE_KEY = "lexflow-intro-dismissed";

type Lang = "en" | "uk";

const TEXT: Record<Lang, {
    title: string;
    intro: string;
    localTitle: string;
    steps: string[];
    anthropic: string;
    ollama: string;
    dontShow: string;
    ok: string;
}> = {
    en: {
        title: "Before you start",
        intro:
            "This page is the online demo of LexFlow AI. Here only the admin panel is online. The review engine (API and PostgreSQL) is not connected, so reviews run only on a local computer.",
        localTitle: "To run the full demo locally:",
        steps: [
            "Install Docker Desktop and start it.",
            "Clone the repository and open the project folder.",
            "Create a file .env.local in the project root with GEMINI_API_KEY=your_key and CLOUD_LLM_ENABLED=true.",
            "Run: docker compose -f infrastructure/docker/docker-compose.yml up -d, then npm run dev. Open http://localhost:3000.",
        ],
        anthropic:
            "The Anthropic (Claude) key is not configured in this online demo, so the optional second check with Claude Haiku is off. It can be added for a demonstration.",
        ollama:
            "The project is designed to work with a local model through Ollama, so data of local-only clients never leaves the computer. This is planned and not implemented yet.",
        dontShow: "Don't show this again",
        ok: "Got it",
    },
    uk: {
        title: "Перш ніж почати",
        intro:
            "Ця сторінка — онлайн-демо LexFlow AI. Тут працює лише адмін-панель. Рушій перевірок (API і PostgreSQL) не підключений, тому перевірки запускаються лише на локальному комп'ютері.",
        localTitle: "Щоб запустити повне демо локально:",
        steps: [
            "Встановіть Docker Desktop і запустіть його.",
            "Клонуйте репозиторій і відкрийте папку проєкту.",
            "Створіть у корені проєкту файл .env.local з рядками GEMINI_API_KEY=ваш_ключ і CLOUD_LLM_ENABLED=true.",
            "Виконайте: docker compose -f infrastructure/docker/docker-compose.yml up -d, потім npm run dev. Відкрийте http://localhost:3000.",
        ],
        anthropic:
            "Ключ Anthropic (Claude) в онлайн-демо не налаштований, тому необов'язкова друга перевірка Claude Haiku вимкнена. Для демонстрації її можна додати.",
        ollama:
            "Проєкт розрахований на роботу з локальною моделлю через Ollama, тож дані клієнтів у режимі local-only не виходять за межі комп'ютера. Це в планах, ще не реалізовано.",
        dontShow: "Не показувати знову",
        ok: "Зрозуміло",
    },
};

export default function IntroModal() {
    const [open, setOpen] = useState(false);
    const [lang, setLang] = useState<Lang>("en");
    const [dontShow, setDontShow] = useState(false);

    useEffect(() => {
        try {
            if (localStorage.getItem(STORAGE_KEY) !== "1") setOpen(true);
        } catch {
            setOpen(true);
        }
    }, []);

    function close() {
        if (dontShow) {
            try {
                localStorage.setItem(STORAGE_KEY, "1");
            } catch {
                // storage can be unavailable; the card will simply show again
            }
        }
        setOpen(false);
    }

    if (!open) return null;
    const t = TEXT[lang];

    return (
        <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="intro-title"
            onKeyDown={(e) => e.key === "Escape" && close()}
            style={{
                position: "fixed", inset: 0, background: "rgba(0,0,0,0.5)",
                display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000, padding: 16,
            }}
        >
            <div
                style={{
                    background: "#fff", color: "#111", maxWidth: 560, width: "100%", maxHeight: "90vh",
                    overflowY: "auto", borderRadius: 12, padding: 24, boxShadow: "0 10px 40px rgba(0,0,0,0.3)",
                }}
            >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
                    <h2 id="intro-title" style={{ margin: 0, fontSize: 22 }}>{t.title}</h2>
                    <div>
                        <button onClick={() => setLang("en")} aria-pressed={lang === "en"}>EN</button>{" "}
                        <button onClick={() => setLang("uk")} aria-pressed={lang === "uk"}>UK</button>
                    </div>
                </div>

                <p>{t.intro}</p>
                <p><strong>{t.localTitle}</strong></p>
                <ol>
                    {t.steps.map((step) => (
                        <li key={step} style={{ marginBottom: 6 }}>{step}</li>
                    ))}
                </ol>
                <p>{t.anthropic}</p>
                <p>{t.ollama}</p>

                <label
                    style={{ display: "flex", alignItems: "center", gap: 8, margin: "16px 0", cursor: "pointer" }}
                >
                    <input
                        type="checkbox"
                        checked={dontShow}
                        onChange={(e) => setDontShow(e.target.checked)}
                        style={{ margin: 0, width: 16, height: 16, flexShrink: 0 }}
                    />
                    <span>{t.dontShow}</span>
                </label>
                <button onClick={close} style={{ padding: "8px 16px", cursor: "pointer" }}>{t.ok}</button>
            </div>
        </div>
    );
}