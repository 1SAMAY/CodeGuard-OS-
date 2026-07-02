import { useEffect, useState } from "react";
import { Layout } from "../components/Layout";
import { ScoreCard } from "../components/ScoreCard";
import { listScans, type ScanSummary } from "../lib/api";

export default function DashboardPage() {
  const [scans, setScans] = useState<ScanSummary[]>([]);

  useEffect(() => {
    listScans()
      .then((result) => setScans(result.scans.slice(0, 5)))
      .catch(() => setScans([]));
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
