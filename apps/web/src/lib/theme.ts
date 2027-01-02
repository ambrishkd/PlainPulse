import { useEffect, useState } from "react";

export type PulseTheme = "light" | "dark";

const STORAGE_KEY = "plainpulse-theme";

function readInitialTheme(): PulseTheme {
    if (typeof document === "undefined") return "light";
    return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
}

export function usePulseTheme(): { theme: PulseTheme; toggleTheme: () => void } {
    const [theme, setTheme] = useState<PulseTheme>(readInitialTheme);

    useEffect(() => {
        if (theme === "dark") {
            document.documentElement.setAttribute("data-theme", "dark");
        } else {
            document.documentElement.removeAttribute("data-theme");
        }
        localStorage.setItem(STORAGE_KEY, theme);
    }, [theme]);

    const toggleTheme = () => setTheme((prev) => (prev === "dark" ? "light" : "dark"));
    return { theme, toggleTheme };
}
