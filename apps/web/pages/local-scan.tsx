import Link from "next/link";
import { useState } from "react";
import { Layout } from "../components/Layout";
import { scanLocalFolder, type LocalFolderScanAccepted } from "../lib/api";

export default function LocalScanPage() {
  const [folderPath, setFolderPath] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("Enter a local project folder path from this PC.");
  const [result, setResult] = useState<LocalFolderScanAccepted | null>(null);

  async function startScan() {
    const trimmedPath = folderPath.trim();
    if (!trimmedPath || busy) {
      setMessage("Folder path is required.");
      return;
    }

    setBusy(true);
    setResult(null);
    setMessage("Validating folder and scanning locally...");
    try {
      const scanResult = await scanLocalFolder(trimmedPath);
      setResult(scanResult);
      setMessage(
        `Scan complete: ${scanResult.file_count} files, ${scanResult.total_issues} issues, score ${scanResult.security_score}.`
      );
    } catch (error) {
      setResult(null);
      setMessage(error instanceof Error ? error.message : "Local folder scan failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Layout>
      <h1>Local Folder Scan</h1>
      <section style={{ background: "var(--cg-surface)", border: "1px solid var(--cg-border)", borderRadius: 8, padding: 18 }}>
        <label style={{ display: "grid", gap: 8 }}>
          <span style={{ color: "var(--cg-muted)", fontSize: 13 }}>Folder Path</span>
          <input
            value={folderPath}
            onChange={(event) => setFolderPath(event.target.value)}
            disabled={busy}
            style={{
              border: "1px solid var(--cg-border)",
              borderRadius: 6,
              background: "var(--cg-surface-strong)",
              color: "var(--cg-text)",
              padding: "11px 12px",
              width: "100%"
            }}
          />
        </label>
        <button
          type="button"
          onClick={startScan}
          disabled={busy}
          style={{
            marginTop: 14,
            border: "1px solid var(--cg-accent)",
            borderRadius: 6,
            background: busy ? "var(--cg-surface-strong)" : "var(--cg-accent)",
            color: busy ? "var(--cg-muted)" : "var(--cg-bg)",
            cursor: busy ? "wait" : "pointer",
            padding: "10px 14px"
          }}
        >
          {busy ? "Scanning" : "Start Scan"}
        </button>
        <p style={{ color: message.toLowerCase().includes("failed") || message.toLowerCase().includes("blocked") ? "var(--cg-danger)" : "var(--cg-muted)" }}>
          {message}
        </p>
      </section>

      {result ? (
        <section style={{ marginTop: 18, background: "var(--cg-surface)", border: "1px solid var(--cg-border)", borderRadius: 8, padding: 16 }}>
          <strong>{result.project_name}</strong>
          <div style={{ color: "var(--cg-muted)", marginTop: 6, overflowWrap: "anywhere" }}>{result.folder_path}</div>
          <div style={{ color: "var(--cg-muted)", marginTop: 6 }}>
            {result.detected_language}, {result.file_count} files, {result.total_lines} lines.
          </div>
          <p style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
            <Link href={{ pathname: "/report", query: { id: result.scan_id } }} style={{ color: "var(--cg-accent)" }}>
              Open report
            </Link>
            <Link href="/analysis" style={{ color: "var(--cg-accent)" }}>
              Open analysis
            </Link>
          </p>
        </section>
      ) : null}
    </Layout>
  );
}
