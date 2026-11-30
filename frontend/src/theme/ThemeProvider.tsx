"use client";

import React, { createContext, useContext, useEffect } from "react";
import { ThemeName } from "@/models/models";
import { SPR_THEMES } from "@/theme/themes";

interface ThemeContextValue {
  theme: ThemeName;
}

const ThemeContext = createContext<ThemeContextValue>({ theme: "spr-website" });

interface ThemeProviderProps {
  theme: ThemeName;
  children: React.ReactNode;
}

export function ThemeProvider({ theme, children }: ThemeProviderProps) {
  useEffect(() => {
    const root = document.documentElement;
    const tokens = SPR_THEMES[theme];
    Object.entries(tokens).forEach(([key, value]) => {
      root.style.setProperty(key, value);
    });
    root.dataset.sprTheme = theme;
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useSprTheme(): ThemeContextValue {
  return useContext(ThemeContext);
}
