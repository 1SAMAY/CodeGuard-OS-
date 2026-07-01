import Link from "next/link";
import type { ReactNode } from "react";

type LayoutProps = {
  children: ReactNode;
};

const navItems = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/upload", label: "Upload" },
  { href: "/scans", label: "Scans" }
];

export function Layout({ children }: LayoutProps) {
  return (
    <main style={{ minHeight: "100vh", background: "#f7f7f4", color: "#1f2520" }}>
      <div style={{ display: "grid", gridTemplateColumns: "220px 1fr", minHeight: "100vh" }}>
        <aside style={{ borderRight: "1px solid #d8ddd5", padding: 24, background: "#ffffff" }}>
          <strong style={{ display: "block", marginBottom: 24 }}>CodeGuard OS</strong>
          <nav style={{ display: "grid", gap: 10 }}>
            {navItems.map((item) => (
              <Link key={item.href} href={item.href} style={{ color: "#285b3a", textDecoration: "none" }}>
                {item.label}
              </Link>
            ))}
          </nav>
        </aside>
        <section style={{ padding: 32 }}>{children}</section>
      </div>
    </main>
  );
}
