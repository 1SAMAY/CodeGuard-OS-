import type { CSSProperties } from "react";

export type ThemeMode = "light" | "dark";

export type ThemeColors = {
  background: string;
  surface: string;
  surfaceStrong: string;
  text: string;
  muted: string;
  border: string;
  accent: string;
  accentStrong: string;
  danger: string;
  warning: string;
  success: string;
};

export const themes: Record<ThemeMode, ThemeColors> = {
  light: {
    background: "#f7f7f4",
    surface: "#ffffff",
    surfaceStrong: "#f1f5ef",
    text: "#1f2520",
    muted: "#59635a",
    border: "#d8ddd5",
    accent: "#285b3a",
    accentStrong: "#173524",
    danger: "#b42318",
    warning: "#9a6b00",
    success: "#2f7d46"
  },
  dark: {
    background: "#111713",
    surface: "#18221c",
    surfaceStrong: "#223027",
    text: "#eef5ee",
    muted: "#a8b8aa",
    border: "#334238",
    accent: "#92d3a2",
    accentStrong: "#66b77d",
    danger: "#ff8a7a",
    warning: "#f0bf63",
    success: "#7bd88f"
  }
};

export function themeVars(theme: ThemeColors): CSSProperties {
  return {
    "--cg-bg": theme.background,
    "--cg-surface": theme.surface,
    "--cg-surface-strong": theme.surfaceStrong,
    "--cg-text": theme.text,
    "--cg-muted": theme.muted,
    "--cg-border": theme.border,
    "--cg-accent": theme.accent,
    "--cg-accent-strong": theme.accentStrong,
    "--cg-danger": theme.danger,
    "--cg-warning": theme.warning,
    "--cg-success": theme.success
  } as CSSProperties;
}
