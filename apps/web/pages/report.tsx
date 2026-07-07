import Link from "next/link";
import { useRouter } from "next/router";
import { useEffect, useState } from "react";
import { FileTree } from "../components/FileTree";
import { IssueList } from "../components/IssueList";
import { Layout } from "../components/Layout";
import { ScoreCard } from "../components/ScoreCard";
import { getScan, reportDownloadUrl, reportPdfDownloadUrl, type ScanDetail } from "../lib/api";

export default function ReportPage() {
  const router = useRouter();
  const scanId = String(router.query.id ?? "");
  const [scan, setScan] = useState<ScanDetail | null>(null);

  useEffect(() => {
    if (!scanId || scanId === "undefined") {
      return;
    }
    getScan(scanId)
      .then(setScan)
      .catch(() => setScan(null));
  }, [scanId]);

  const issues =
    scan?.issues.map((issue) => ({
      id: issue.id,
      severity: issue.severity,
      title: issue.title,
      filePath: issue.file_path,
      lineNumber: issue.line_number ?? undefined
    })) ?? [];
  const files = Array.from(new Set(scan?.issues.map((issue) => issue.file_path) ?? []));

  return (
    <Layout>
      <h1>Report</h1>
      <p style={{ color: "var(--cg-muted)" }}>
        {scan
          ? `${scan.project_name} - ${scan.detected_language} - ${scan.total_issues} issues`
          : `Scan ID: ${scanId || "loading"}`}
      </p>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 16 }}>
        <ScoreCard label="Security" score={scan?.security_score ?? 0} />
        <ScoreCard label="Secrets" score={scan?.secret_score ?? 0} />
        <ScoreCard label="Backend" score={scan?.backend_score ?? 0} />
        <ScoreCard label="API" score={scan?.api_score ?? 0} />
      </div>
      {scan ? (
        <p style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
          <a href={reportDownloadUrl(scan.scan_id)} style={{ color: "var(--cg-accent)" }}>
            Download HTML report
          </a>
          {scan.report?.pdf_path ? (
            <a href={reportPdfDownloadUrl(scan.scan_id)} style={{ color: "var(--cg-accent)" }}>
              Download PDF report
            </a>
          ) : null}
          <Link href={{ pathname: "/repository-3d", query: { projectId: scan.project_id } }} style={{ color: "var(--cg-accent)" }}>
            Open 3D Repository Graph
          </Link>
        </p>
      ) : null}
      <section style={{ marginTop: 28 }}>
        <h2>Issues</h2>
        <IssueList issues={issues} />
      </section>
      <section style={{ marginTop: 28 }}>
        <h2>Files</h2>
        <FileTree files={files} />
      </section>
    </Layout>
  );
}
