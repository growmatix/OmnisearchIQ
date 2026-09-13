import React, { createContext, useContext, useEffect, useState } from "react";

const ThemeCtx = createContext(null);
const KEY = "osq_theme"; // dark | light | system

const apply = (mode) => {
  const root = document.getElementById("osq-root");
  if (!root) return;
  let effective = mode;
  if (mode === "system") {
    effective = window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }
  root.classList.remove("osq-light", "osq-dark");
  root.classList.add(effective === "light" ? "osq-light" : "osq-dark");
};

export const ThemeProvider = ({ children }) => {
  const [mode, setMode] = useState(() => localStorage.getItem(KEY) || "dark");

  useEffect(() => {
    apply(mode);
    localStorage.setItem(KEY, mode);
    if (mode === "system") {
      const mq = window.matchMedia("(prefers-color-scheme: light)");
      const handler = () => apply("system");
      mq.addEventListener("change", handler);
      return () => mq.removeEventListener("change", handler);
    }
  }, [mode]);

  return (
    <ThemeCtx.Provider value={{ mode, setMode }}>{children}</ThemeCtx.Provider>
  );
};

export const useTheme = () => useContext(ThemeCtx);
