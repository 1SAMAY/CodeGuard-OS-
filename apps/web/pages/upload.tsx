import { useState } from "react";
import { Layout } from "../components/Layout";
import { uploadProject } from "../lib/api";

export default function UploadPage() {
  const [message, setMessage] = useState("Select a ZIP file to start.");
  const [busy, setBusy] = useState(false);

  async function onFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    if (!file.name.toLowerCase().endsWith(".zip")) {
      setMessage("Only ZIP files are supported.");
      return;
    }

    setBusy(true);
    try {
      const result = await uploadProject(file);
      setMessage(
        `Scan complete: ${result.scan_id} (${result.detected_language}, ${result.total_issues} issues, score ${result.security_score})`
      );
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Layout>
      <h1>Upload Project</h1>
      <label
        style={{
          display: "grid",
          placeItems: "center",
          minHeight: 220,
          border: "1px dashed #8aa38e",
          borderRadius: 8,
          background: "#ffffff",
          cursor: "pointer"
        }}
      >
        <input type="file" accept=".zip" onChange={onFileChange} disabled={busy} style={{ display: "none" }} />
        <span>{busy ? "Uploading..." : message}</span>
      </label>
    </Layout>
  );
}
