import Link from "next/link";
import { useEffect, useState } from "react";
import { Layout } from "../components/Layout";
import { ScoreCard } from "../components/ScoreCard";
import { getProjectHealthScore, listScans, type ProjectHealthScore, type ScanSummary } from "../lib/api";

function healthCard(label: string, item: { score: number; status: string; summary: string }) {
  const color =
    item.status === "Excellent"
      ? "var(--cg-success)"
      : item.status === "Good"
        ? "var(--cg-accent)"
        : item.status === "Warning"
          ? "var(--cg-warning)"
          : "var(--cg-danger)";

  return (
    <div style={{ background: "var(--cg-surface)", border: "1px solid var(--cg-border)", borderRadius: 8, padding: 16 }}>
      <span style={{ color: "var(--cg-muted)", fontSize: 13 }}>{label}</span>
      <strong style={{ display: "block", fontSize: 28, lineHeight: 1.2, marginTop: 8 }}>{item.score}/100</strong>
      <span style={{ color, fontWeight: 700 }}>{item.status}</span>
      <p style={{ color: "var(--cg-muted)", marginBottom: 0 }}>{item.summary}</p>
    </div>
  );
}

export default function DashboardPage() {
  const [scans, setScans] = useState<ScanSummary[]>([]);
  const [healthScore, setHealthScore] = useState<ProjectHealthScore | null>(null);

  useEffect(() => {
    listScans()
      .then((result) => {
        const recentScans = result.scans.slice(0, 5);
        setScans(recentScans);
        if (recentScans[0]?.project_id) {
          getProjectHealthScore(recentScans[0].project_id)
            .then(setHealthScore)
            .catch(() => setHealthScore(null));
        }
      })
      .catch(() => {
        setScans([]);
        setHealthScore(null);
      });
  }, []);

  const latest = scans[0];

  return (
    <Layout>
      <h1>Dashboard</h1>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 16 }}>
        <ScoreCard label="Scans" score={scans.length} />
        <ScoreCard label="Latest Issues" score={latest ? Number(latest.total_issues) : 0} />
        <ScoreCard label="Critical" score={latest ? Number(latest.critical_count) : 0} />
        <ScoreCard label="Complete" score={scans.filter((scan) => scan.status === "complete").length} />
      </div>
      <section style={{ marginTop: 28 }}>
        <h2>Project Health Score</h2>
        {latest ? (
          <p style={{ marginTop: 0 }}>
            <Link href={{ pathname: "/repository-3d", query: { projectId: latest.project_id } }} style={{ color: "var(--cg-accent)" }}>
              Open 3D Repository Graph
            </Link>
          </p>
        ) : null}
        {healthScore ? (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 16 }}>
            {healthCard("Security Score", healthScore.security)}
            {healthCard("Code Quality Score", healthScore.code_quality)}
            {healthCard("Maintainability Score", healthScore.maintainability)}
            {healthCard("Overall Score", healthScore.overall)}
          </div>
        ) : (
          <p style={{ color: "var(--cg-muted)" }}>Health score will appear after a project scan finishes.</p>
        )}
      </section>
      <section style={{ marginTop: 28 }}>
        <h2>Recent Scans</h2>
        {scans.length === 0 ? (
          <p style={{ color: "var(--cg-muted)" }}>No scans yet.</p>
        ) : (
          <table style={{ width: "100%", borderCollapse: "collapse", background: "var(--cg-surface)" }}>
            <thead>
              <tr>
                <th align="left">Project</th>
                <th align="left">Status</th>
                <th align="left">Issues</th>
                <th align="left">Language</th>
              </tr>
            </thead>
            <tbody>
              {scans.map((scan) => (
                <tr key={scan.scan_id}>
                  <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>{scan.project_name}</td>
                  <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>{scan.status}</td>
                  <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>{scan.total_issues}</td>
                  <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>{scan.detected_lang}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </Layout>
  );
}
