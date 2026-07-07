import Link from "next/link";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { themeVars, themes, type ThemeMode } from "../lib/theme";

type LayoutProps = {
  children: ReactNode;
};

const navItems = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/upload", label: "Upload" },
  { href: "/local-scan", label: "Local Scan" },
  { href: "/scans", label: "Scans" },
  { href: "/analysis", label: "Analysis" }
];

export function Layout({ children }: LayoutProps) {
  const [themeMode, setThemeMode] = useState<ThemeMode>("light");
  const theme = themes[themeMode];

  useEffect(() => {
    const savedTheme = window.localStorage.getItem("codeguard-theme");
    if (savedTheme === "dark" || savedTheme === "light") {
      setThemeMode(savedTheme);
    }
  }, []);

  function toggleTheme() {
    setThemeMode((current) => {
      const next = current === "dark" ? "light" : "dark";
      window.localStorage.setItem("codeguard-theme", next);
      return next;
    });
  }

  return (
    <main
      style={{
        ...themeVars(theme),
        minHeight: "100vh",
        background: "var(--cg-bg)",
        color: "var(--cg-text)",
        transition: "background 160ms ease, color 160ms ease"
      }}
    >
      <div style={{ display: "grid", gridTemplateColumns: "220px 1fr", minHeight: "100vh" }}>
        <aside style={{ borderRight: "1px solid var(--cg-border)", padding: 24, background: "var(--cg-surface)" }}>
          <strong style={{ display: "block", marginBottom: 24 }}>CodeGuard OS</strong>
          <nav style={{ display: "grid", gap: 10 }}>
            {navItems.map((item) => (
              <Link key={item.href} href={item.href} style={{ color: "var(--cg-accent)", textDecoration: "none" }}>
                {item.label}
              </Link>
            ))}
          </nav>
          <button
            type="button"
            onClick={toggleTheme}
            title="Toggle dark mode"
            style={{
              marginTop: 28,
              border: "1px solid var(--cg-border)",
              borderRadius: 6,
              background: "var(--cg-surface-strong)",
              color: "var(--cg-text)",
              cursor: "pointer",
              padding: "8px 10px",
              width: "100%"
            }}
          >
            {themeMode === "dark" ? "Light mode" : "Dark mode"}
          </button>
        </aside>
        <section style={{ padding: 32 }}>{children}</section>
      </div>
    </main>
  );
}
