/**
 * ThemeContext — manages light/dark mode.
 *
 * - Reads localStorage("research_atlas_theme") on mount
 * - Falls back to OS preference via prefers-color-scheme
 * - Sets <html data-theme="light|dark">
 * - Persists to localStorage
 * - Adds a temporary .theme-transition class during the swap
 */

import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
} from "react";

const ThemeContext = createContext(null);

const STORAGE_KEY = "research_atlas_theme";
const VALID = new Set(["light", "dark"]);

function getInitialTheme() {
  if (typeof window === "undefined") return "light";

  const stored = localStorage.getItem(STORAGE_KEY);
  if (VALID.has(stored)) return stored;

  const prefersDark =
    window.matchMedia &&
    window.matchMedia("(prefers-color-scheme: dark)").matches;

  return prefersDark ? "dark" : "light";
}

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(getInitialTheme);

  // Apply on mount and whenever theme changes
  useEffect(() => {
    const html = document.documentElement;

    // Add transition class briefly so the switch is smooth
    html.classList.add("theme-transition");

    html.setAttribute("data-theme", theme);
    localStorage.setItem(STORAGE_KEY, theme);

    const t = setTimeout(() => {
      html.classList.remove("theme-transition");
    }, 250);

    return () => clearTimeout(t);
  }, [theme]);

  const setTheme = useCallback((next) => {
    if (VALID.has(next)) setThemeState(next);
  }, []);

  const toggleTheme = useCallback(() => {
    setThemeState((prev) => (prev === "dark" ? "light" : "dark"));
  }, []);

  return (
    <ThemeContext.Provider value={{ theme, setTheme, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error("useTheme must be used inside <ThemeProvider>");
  return ctx;
}