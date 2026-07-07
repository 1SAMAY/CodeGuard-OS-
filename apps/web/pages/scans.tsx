import Link from "next/link";
import { useEffect, useState } from "react";
import { Layout } from "../components/Layout";
import { deleteScan, listScans, type ScanSummary } from "../lib/api";

export default function ScansPage() {
  const [scans, setScans] = useState<ScanSummary[]>([]);
  const [deletingScanId, setDeletingScanId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    listScans()
      .then((result) => setScans(result.scans))
      .catch(() => setScans([]));
  }, []);

  async function handleDelete(scanId: string) {
    if (!window.confirm("Delete this scan and its local report files?")) {
      return;
    }

    setDeletingScanId(scanId);
    setErrorMessage(null);
    try {
      await deleteScan(scanId);
      setScans((current) => current.filter((scan) => scan.scan_id !== scanId));
    } catch {
      setErrorMessage("Could not delete the scan. Please try again.");
    } finally {
      setDeletingScanId(null);
    }
  }

  return (
    <Layout>
      <h1>Scans</h1>
      {errorMessage ? <p style={{ color: "var(--cg-danger)" }}>{errorMessage}</p> : null}
      {scans.length === 0 ? (
        <p style={{ color: "var(--cg-muted)" }}>Scan history will appear here after the first project is scanned.</p>
      ) : (
        <table style={{ width: "100%", borderCollapse: "collapse", background: "var(--cg-surface)" }}>
          <thead>
            <tr>
              <th align="left">Project</th>
              <th align="left">Status</th>
              <th align="left">Issues</th>
              <th align="left">Critical</th>
              <th align="left">Report</th>
              <th align="left">Graph</th>
              <th align="left">Action</th>
            </tr>
          </thead>
          <tbody>
            {scans.map((scan) => (
              <tr key={scan.scan_id}>
                <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>{scan.project_name}</td>
                <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>{scan.status}</td>
                <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>{scan.total_issues}</td>
                <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>{scan.critical_count}</td>
                <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>
                  <Link href={{ pathname: "/report", query: { id: scan.scan_id } }}>Open</Link>
                </td>
                <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>
                  <Link href={{ pathname: "/repository-3d", query: { projectId: scan.project_id } }}>Open 3D</Link>
                </td>
                <td style={{ borderTop: "1px solid var(--cg-border)", padding: 10 }}>
                  <button
                    type="button"
                    onClick={() => handleDelete(scan.scan_id)}
                    disabled={deletingScanId === scan.scan_id}
                    style={{
                      border: "1px solid var(--cg-border)",
                      borderRadius: 6,
                      background: "var(--cg-surface)",
                      color: "var(--cg-danger)",
                      cursor: deletingScanId === scan.scan_id ? "wait" : "pointer",
                      padding: "6px 10px"
                    }}
                  >
                    {deletingScanId === scan.scan_id ? "Deleting" : "Delete"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </Layout>
  );
}
