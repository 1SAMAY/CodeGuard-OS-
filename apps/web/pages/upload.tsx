import { useEffect, useRef, useState } from "react";
import { Layout } from "../components/Layout";
import { getUploadLimits, uploadProject, type UploadAccepted, type UploadLimits } from "../lib/api";

const DEFAULT_LIMITS: UploadLimits = {
  max_upload_mb: 250,
  max_file_mb: 5,
  max_extracted_mb: 750,
  max_zip_file_count: 10000,
  max_zip_compression_ratio: 100
};

function formatBytes(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  const units = ["KB", "MB", "GB"];
  let value = bytes / 1024;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  return `${value.toFixed(value >= 10 ? 1 : 2)} ${units[unitIndex]}`;
}

function maxUploadBytes(limits: UploadLimits): number {
  return limits.max_upload_mb * 1024 * 1024;
}

export default function UploadPage() {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [limits, setLimits] = useState<UploadLimits>(DEFAULT_LIMITS);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [message, setMessage] = useState("Drop a ZIP file or choose one from your PC.");
  const [busy, setBusy] = useState(false);
  const [dropActive, setDropActive] = useState(false);
  const [result, setResult] = useState<UploadAccepted | null>(null);

  useEffect(() => {
    getUploadLimits()
      .then(setLimits)
      .catch(() => setLimits(DEFAULT_LIMITS));
  }, []);

  function acceptFile(file: File) {
    setResult(null);
    if (!file.name.toLowerCase().endsWith(".zip")) {
      setSelectedFile(null);
      setMessage("Only ZIP files are supported.");
      return;
    }
    if (file.size > maxUploadBytes(limits)) {
      setSelectedFile(file);
      setMessage(`ZIP is too large. Max upload size is ${limits.max_upload_mb} MB.`);
      return;
    }
    setSelectedFile(file);
    setMessage("Ready to scan.");
  }

  function onInputChange(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (file) {
      acceptFile(file);
    }
  }

  function onDrop(event: React.DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDropActive(false);
    const file = event.dataTransfer.files?.[0];
    if (file) {
      acceptFile(file);
    }
  }

  async function scanSelectedFile() {
    if (!selectedFile || selectedFile.size > maxUploadBytes(limits) || busy) {
      return;
    }

    setBusy(true);
    setMessage("Uploading and scanning...");
    try {
      const scanResult = await uploadProject(selectedFile);
      setResult(scanResult);
      setMessage(
        `Scan complete: ${scanResult.detected_language}, ${scanResult.total_issues} issues, score ${scanResult.security_score}.`
      );
    } catch (error) {
      setResult(null);
      setMessage(error instanceof Error ? error.message : "Upload failed.");
    } finally {
      setBusy(false);
      if (inputRef.current) {
        inputRef.current.value = "";
      }
    }
  }

  const selectedTooLarge = selectedFile ? selectedFile.size > maxUploadBytes(limits) : false;

  return (
    <Layout>
      <h1>Upload Project</h1>
      <label
        onDragOver={(event) => {
          event.preventDefault();
          setDropActive(true);
        }}
        onDragLeave={() => setDropActive(false)}
        onDrop={onDrop}
        style={{
          display: "grid",
          placeItems: "center",
          minHeight: 240,
          border: `2px dashed ${dropActive ? "var(--cg-accent)" : "var(--cg-border)"}`,
          borderRadius: 8,
          background: dropActive ? "var(--cg-surface-strong)" : "var(--cg-surface)",
          cursor: busy ? "wait" : "pointer",
          padding: 24,
          textAlign: "center"
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".zip"
          onChange={onInputChange}
          disabled={busy}
          style={{ display: "none" }}
        />
        <span style={{ color: selectedTooLarge ? "var(--cg-danger)" : "var(--cg-text)", fontWeight: 700 }}>
          {busy ? "Scanning..." : message}
        </span>
      </label>

      <section
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, minmax(0, 1fr))",
          gap: 12,
          marginTop: 18
        }}
      >
        <div style={{ background: "var(--cg-surface)", border: "1px solid var(--cg-border)", borderRadius: 8, padding: 12 }}>
          <strong>Upload</strong>
          <div style={{ color: "var(--cg-muted)" }}>{limits.max_upload_mb} MB</div>
        </div>
        <div style={{ background: "var(--cg-surface)", border: "1px solid var(--cg-border)", borderRadius: 8, padding: 12 }}>
          <strong>Extracted</strong>
          <div style={{ color: "var(--cg-muted)" }}>{limits.max_extracted_mb} MB</div>
        </div>
        <div style={{ background: "var(--cg-surface)", border: "1px solid var(--cg-border)", borderRadius: 8, padding: 12 }}>
          <strong>Files</strong>
          <div style={{ color: "var(--cg-muted)" }}>{limits.max_zip_file_count.toLocaleString()}</div>
        </div>
        <div style={{ background: "var(--cg-surface)", border: "1px solid var(--cg-border)", borderRadius: 8, padding: 12 }}>
          <strong>Per file</strong>
          <div style={{ color: "var(--cg-muted)" }}>{limits.max_file_mb} MB</div>
        </div>
      </section>

      {selectedFile ? (
        <section style={{ marginTop: 18, background: "var(--cg-surface)", border: "1px solid var(--cg-border)", borderRadius: 8, padding: 16 }}>
          <strong>{selectedFile.name}</strong>
          <div style={{ color: selectedTooLarge ? "var(--cg-danger)" : "var(--cg-muted)", marginTop: 6 }}>
            {formatBytes(selectedFile.size)}
          </div>
          <button
            type="button"
            onClick={scanSelectedFile}
            disabled={busy || selectedTooLarge}
            style={{
              marginTop: 14,
              border: "1px solid var(--cg-accent)",
              borderRadius: 6,
              background: busy || selectedTooLarge ? "var(--cg-surface-strong)" : "var(--cg-accent)",
              color: busy || selectedTooLarge ? "var(--cg-muted)" : "var(--cg-bg)",
              cursor: busy || selectedTooLarge ? "not-allowed" : "pointer",
              padding: "10px 14px"
            }}
          >
            {busy ? "Scanning" : "Scan ZIP"}
          </button>
        </section>
      ) : null}

      {result ? (
        <section style={{ marginTop: 18, background: "var(--cg-surface)", border: "1px solid var(--cg-border)", borderRadius: 8, padding: 16 }}>
          <strong>Scan complete</strong>
          <div style={{ color: "var(--cg-muted)", marginTop: 6 }}>
            {result.file_count} files, {formatBytes(result.extracted_size_bytes)} extracted, safety checked.
          </div>
        </section>
      ) : null}
    </Layout>
  );
}
