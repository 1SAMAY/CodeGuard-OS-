import { useEffect, useMemo, useState } from "react";
import { Layout } from "../components/Layout";
import { SeverityBadge } from "../components/SeverityBadge";
import {
  getAnalysisSummary,
  getDeadCode,
  getDependencyGraph,
  getDuplicates,
  getProjectMetrics,
  getRiskHeatmap,
  listScans,
  type AnalysisSummary,
  type DeadCodeFinding,
  type DependencyGraph,
  type DuplicateCodeFinding,
  type ProjectMetrics,
  type RiskHeatmap,
  type RiskHeatmapEntry,
  type RiskHeatmapIssue,
  type ScanSummary
} from "../lib/api";

const severityOptions = ["all", "critical", "high", "medium", "low", "info"];

function formatBytes(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  const units = ["KB", "MB", "GB"];
  let value = bytes / 1024;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${value.toFixed(value >= 10 ? 1 : 2)} ${units[index]}`;
}

function prettyType(value: string): string {
  return value.replaceAll("_", " ");
}

function issueInFolder(issue: RiskHeatmapIssue, folderPath: string): boolean {
  if (folderPath === "/") {
    return true;
  }
  return issue.folder_path === folderPath || issue.folder_path.startsWith(`${folderPath}/`);
}

function sortRiskEntries(entries: RiskHeatmapEntry[], sortMode: string): RiskHeatmapEntry[] {
  return [...entries].sort((left, right) => {
    if (sortMode === "risk-asc") {
      return left.risk_score - right.risk_score || left.path.localeCompare(right.path);
    }
    return right.risk_score - left.risk_score || left.path.localeCompare(right.path);
  });
}

function card(label: string, value: string | number, detail?: string) {
  return (
    <div
      style={{
        border: "1px solid var(--cg-border)",
        borderRadius: 8,
        background: "var(--cg-surface)",
        minHeight: 92,
        padding: 16
      }}
    >
      <div style={{ color: "var(--cg-muted)", fontSize: 13 }}>{label}</div>
      <strong style={{ display: "block", fontSize: 26, lineHeight: 1.2, marginTop: 8, overflowWrap: "anywhere" }}>
        {value}
      </strong>
      {detail ? <span style={{ color: "var(--cg-muted)", fontSize: 12, overflowWrap: "anywhere" }}>{detail}</span> : null}
    </div>
  );
}

const tableStyle = {
  width: "100%",
  borderCollapse: "collapse",
  background: "var(--cg-surface)"
} as const;

const cellStyle = {
  borderTop: "1px solid var(--cg-border)",
  padding: 10,
  verticalAlign: "top"
} as const;

export default function AnalysisPage() {
  const [scans, setScans] = useState<ScanSummary[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [severity, setSeverity] = useState("all");
  const [fileType, setFileType] = useState("all");
  const [summary, setSummary] = useState<AnalysisSummary | null>(null);
  const [metrics, setMetrics] = useState<ProjectMetrics | null>(null);
  const [deadCode, setDeadCode] = useState<DeadCodeFinding[]>([]);
  const [duplicates, setDuplicates] = useState<DuplicateCodeFinding[]>([]);
  const [graph, setGraph] = useState<DependencyGraph | null>(null);
  const [heatmap, setHeatmap] = useState<RiskHeatmap | null>(null);
  const [riskSeverity, setRiskSeverity] = useState("all");
  const [riskSort, setRiskSort] = useState("risk-desc");
  const [selectedFolder, setSelectedFolder] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    listScans()
      .then((result) => {
        setScans(result.scans);
        if (result.scans.length > 0) {
          setSelectedProjectId(result.scans[0].project_id);
        }
      })
      .catch(() => {
        setScans([]);
        setErrorMessage("Could not load scan history.");
      });
  }, []);

  useEffect(() => {
    if (!selectedProjectId) {
      return;
    }

    setLoading(true);
    setErrorMessage(null);
    Promise.all([
      getAnalysisSummary(selectedProjectId),
      getProjectMetrics(selectedProjectId),
      getDeadCode(selectedProjectId, { severity, fileType }),
      getDuplicates(selectedProjectId, { severity, fileType }),
      getDependencyGraph(selectedProjectId),
      getRiskHeatmap(selectedProjectId, riskSeverity)
    ])
      .then(([summaryResult, metricsResult, deadCodeResult, duplicateResult, graphResult, heatmapResult]) => {
        setSummary(summaryResult);
        setMetrics(metricsResult);
        setDeadCode(deadCodeResult.findings);
        setDuplicates(duplicateResult.findings);
        setGraph(graphResult);
        setHeatmap(heatmapResult);
        setSelectedFolder((current) => {
          if (!current) {
            return heatmapResult.folder_entries[0]?.path ?? null;
          }
          return heatmapResult.folder_entries.some((entry) => entry.path === current) ? current : heatmapResult.folder_entries[0]?.path ?? null;
        });
      })
      .catch(() => {
        setSummary(null);
        setMetrics(null);
        setDeadCode([]);
        setDuplicates([]);
        setGraph(null);
        setHeatmap(null);
        setSelectedFolder(null);
        setErrorMessage("Analysis is not available for this project yet.");
      })
      .finally(() => setLoading(false));
  }, [selectedProjectId, severity, fileType, riskSeverity]);

  const selectedScan = scans.find((scan) => scan.project_id === selectedProjectId);
  const fileTypes = useMemo(() => {
    const types = new Set(metrics?.files.map((file) => file.extension).filter(Boolean) ?? []);
    return Array.from(types).sort();
  }, [metrics]);
  const folderRiskEntries = useMemo(() => sortRiskEntries(heatmap?.folder_entries ?? [], riskSort), [heatmap, riskSort]);
  const fileRiskEntries = useMemo(() => sortRiskEntries(heatmap?.file_entries ?? [], riskSort), [heatmap, riskSort]);
  const selectedFolderIssues = useMemo(
    () => heatmap?.issues.filter((issue) => selectedFolder !== null && issueInFolder(issue, selectedFolder)) ?? [],
    [heatmap, selectedFolder]
  );

  return (
    <Layout>
      <h1>Analysis</h1>
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "end", marginBottom: 20 }}>
        <label style={{ display: "grid", gap: 6, minWidth: 240 }}>
          <span style={{ color: "var(--cg-muted)", fontSize: 13 }}>Project</span>
          <select
            value={selectedProjectId}
            onChange={(event) => setSelectedProjectId(event.target.value)}
            style={{
              border: "1px solid var(--cg-border)",
              borderRadius: 6,
              background: "var(--cg-surface)",
              color: "var(--cg-text)",
              padding: "9px 10px"
            }}
          >
            {scans.map((scan) => (
              <option key={scan.scan_id} value={scan.project_id}>
                {scan.project_name}
              </option>
            ))}
          </select>
        </label>
        <label style={{ display: "grid", gap: 6, minWidth: 150 }}>
          <span style={{ color: "var(--cg-muted)", fontSize: 13 }}>Severity</span>
          <select
            value={severity}
            onChange={(event) => setSeverity(event.target.value)}
            style={{
              border: "1px solid var(--cg-border)",
              borderRadius: 6,
              background: "var(--cg-surface)",
              color: "var(--cg-text)",
              padding: "9px 10px"
            }}
          >
            {severityOptions.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
        <label style={{ display: "grid", gap: 6, minWidth: 150 }}>
          <span style={{ color: "var(--cg-muted)", fontSize: 13 }}>File Type</span>
          <select
            value={fileType}
            onChange={(event) => setFileType(event.target.value)}
            style={{
              border: "1px solid var(--cg-border)",
              borderRadius: 6,
              background: "var(--cg-surface)",
              color: "var(--cg-text)",
              padding: "9px 10px"
            }}
          >
            <option value="all">all</option>
            {fileTypes.map((extension) => (
              <option key={extension} value={extension}>
                {extension}
              </option>
            ))}
          </select>
        </label>
      </div>

      {selectedScan ? (
        <p style={{ color: "var(--cg-muted)" }}>
          {selectedScan.project_name} - {selectedScan.status} - {selectedScan.detected_lang}
        </p>
      ) : null}
      {errorMessage ? <p style={{ color: "var(--cg-danger)" }}>{errorMessage}</p> : null}
      {loading ? <p style={{ color: "var(--cg-muted)" }}>Loading analysis...</p> : null}
      {!loading && scans.length === 0 ? <p style={{ color: "var(--cg-muted)" }}>No scanned projects yet.</p> : null}

      {summary && metrics ? (
        <>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 14 }}>
            {card("Total Files", summary.total_files)}
            {card("Code Lines", summary.code_lines)}
            {card("Dead Code", summary.dead_code_count)}
            {card("Duplicate Blocks", summary.duplicate_count)}
            {card("Dependency Edges", summary.dependency_edge_count)}
            {card("Circular Imports", summary.circular_dependency_count)}
          </div>

          <section style={{ marginTop: 30 }}>
            <h2>Code Metrics</h2>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 14 }}>
              {card("Total Lines", metrics.project.total_lines)}
              {card("Blank Lines", metrics.project.blank_lines)}
              {card("Comment Lines", metrics.project.comment_lines)}
              {card("Average File Size", formatBytes(metrics.project.average_file_size))}
              {card("Largest File", formatBytes(metrics.project.largest_file.size_bytes), metrics.project.largest_file.path)}
              {card("Smallest File", formatBytes(metrics.project.smallest_file.size_bytes), metrics.project.smallest_file.path)}
            </div>
          </section>

          <section style={{ marginTop: 30 }}>
            <h2>Folder Sizes</h2>
            <table style={tableStyle}>
              <thead>
                <tr>
                  <th align="left">Folder</th>
                  <th align="left">Files</th>
                  <th align="left">Size</th>
                </tr>
              </thead>
              <tbody>
                {metrics.folder_sizes.map((folder) => (
                  <tr key={folder.folder_path}>
                    <td style={cellStyle}>{folder.folder_path}</td>
                    <td style={cellStyle}>{folder.file_count}</td>
                    <td style={cellStyle}>{formatBytes(folder.size_bytes)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section style={{ marginTop: 30 }}>
            <h2>Risk Heat Map</h2>
            <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "end", marginBottom: 14 }}>
              <label style={{ display: "grid", gap: 6, minWidth: 150 }}>
                <span style={{ color: "var(--cg-muted)", fontSize: 13 }}>Severity</span>
                <select
                  value={riskSeverity}
                  onChange={(event) => setRiskSeverity(event.target.value)}
                  style={{
                    border: "1px solid var(--cg-border)",
                    borderRadius: 6,
                    background: "var(--cg-surface)",
                    color: "var(--cg-text)",
                    padding: "9px 10px"
                  }}
                >
                  {severityOptions.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label style={{ display: "grid", gap: 6, minWidth: 170 }}>
                <span style={{ color: "var(--cg-muted)", fontSize: 13 }}>Sort</span>
                <select
                  value={riskSort}
                  onChange={(event) => setRiskSort(event.target.value)}
                  style={{
                    border: "1px solid var(--cg-border)",
                    borderRadius: 6,
                    background: "var(--cg-surface)",
                    color: "var(--cg-text)",
                    padding: "9px 10px"
                  }}
                >
                  <option value="risk-desc">risk score desc</option>
                  <option value="risk-asc">risk score asc</option>
                </select>
              </label>
            </div>
            {heatmap ? (
              <>
                <h3>Folder Risk</h3>
                <table style={tableStyle}>
                  <thead>
                    <tr>
                      <th align="left">Folder</th>
                      <th align="left">Risk</th>
                      <th align="left">Issues</th>
                      <th align="left">Critical</th>
                      <th align="left">High</th>
                      <th align="left">Medium</th>
                      <th align="left">Low</th>
                      <th align="left">Density</th>
                      <th align="left">Size</th>
                    </tr>
                  </thead>
                  <tbody>
                    {folderRiskEntries.map((entry) => (
                      <tr key={entry.path}>
                        <td style={{ ...cellStyle, overflowWrap: "anywhere" }}>
                          <button
                            type="button"
                            onClick={() => setSelectedFolder(entry.path)}
                            style={{
                              border: "none",
                              background: "transparent",
                              color: "var(--cg-accent)",
                              cursor: "pointer",
                              padding: 0,
                              textAlign: "left"
                            }}
                          >
                            {entry.path}
                          </button>
                        </td>
                        <td style={cellStyle}>{entry.risk_score}</td>
                        <td style={cellStyle}>{entry.issue_count}</td>
                        <td style={cellStyle}>{entry.critical_count}</td>
                        <td style={cellStyle}>{entry.high_count}</td>
                        <td style={cellStyle}>{entry.medium_count}</td>
                        <td style={cellStyle}>{entry.low_count}</td>
                        <td style={cellStyle}>{entry.security_issue_density}</td>
                        <td style={cellStyle}>{formatBytes(entry.size_bytes)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                <h3 style={{ marginTop: 22 }}>File Risk</h3>
                <table style={tableStyle}>
                  <thead>
                    <tr>
                      <th align="left">File</th>
                      <th align="left">Risk</th>
                      <th align="left">Issues</th>
                      <th align="left">Critical</th>
                      <th align="left">High</th>
                      <th align="left">Medium</th>
                      <th align="left">Low</th>
                      <th align="left">Density</th>
                      <th align="left">Lines</th>
                    </tr>
                  </thead>
                  <tbody>
                    {fileRiskEntries.map((entry) => (
                      <tr key={entry.path}>
                        <td style={{ ...cellStyle, overflowWrap: "anywhere" }}>{entry.path}</td>
                        <td style={cellStyle}>{entry.risk_score}</td>
                        <td style={cellStyle}>{entry.issue_count}</td>
                        <td style={cellStyle}>{entry.critical_count}</td>
                        <td style={cellStyle}>{entry.high_count}</td>
                        <td style={cellStyle}>{entry.medium_count}</td>
                        <td style={cellStyle}>{entry.low_count}</td>
                        <td style={cellStyle}>{entry.security_issue_density}</td>
                        <td style={cellStyle}>{entry.total_lines}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                {selectedFolder ? (
                  <div style={{ marginTop: 22 }}>
                    <h3>{selectedFolder}</h3>
                    {selectedFolderIssues.length === 0 ? (
                      <p style={{ color: "var(--cg-muted)" }}>No issues match this folder and severity filter.</p>
                    ) : (
                      <table style={tableStyle}>
                        <thead>
                          <tr>
                            <th align="left">Severity</th>
                            <th align="left">Source</th>
                            <th align="left">File</th>
                            <th align="left">Line</th>
                            <th align="left">Message</th>
                          </tr>
                        </thead>
                        <tbody>
                          {selectedFolderIssues.map((issue, index) => (
                            <tr key={`${issue.source}-${issue.file_path}-${issue.line_number ?? 0}-${index}`}>
                              <td style={cellStyle}>
                                <SeverityBadge severity={issue.severity} />
                              </td>
                              <td style={cellStyle}>{prettyType(issue.source)}</td>
                              <td style={{ ...cellStyle, overflowWrap: "anywhere" }}>{issue.file_path}</td>
                              <td style={cellStyle}>{issue.line_number ?? "-"}</td>
                              <td style={cellStyle}>{issue.message}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}
                  </div>
                ) : null}
              </>
            ) : null}
          </section>

          <section style={{ marginTop: 30 }}>
            <h2>Dead Code</h2>
            {deadCode.length === 0 ? (
              <p style={{ color: "var(--cg-muted)" }}>No dead-code findings match the current filters.</p>
            ) : (
              <table style={tableStyle}>
                <thead>
                  <tr>
                    <th align="left">Severity</th>
                    <th align="left">Type</th>
                    <th align="left">Symbol</th>
                    <th align="left">File</th>
                    <th align="left">Line</th>
                    <th align="left">Message</th>
                  </tr>
                </thead>
                <tbody>
                  {deadCode.map((item) => (
                    <tr key={item.id}>
                      <td style={cellStyle}>
                        <SeverityBadge severity={item.severity} />
                      </td>
                      <td style={cellStyle}>{prettyType(item.finding_type)}</td>
                      <td style={cellStyle}>{item.symbol || "-"}</td>
                      <td style={{ ...cellStyle, overflowWrap: "anywhere" }}>{item.file_path}</td>
                      <td style={cellStyle}>{item.line_number ?? "-"}</td>
                      <td style={cellStyle}>{item.message}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section style={{ marginTop: 30 }}>
            <h2>Duplicate Code</h2>
            {duplicates.length === 0 ? (
              <p style={{ color: "var(--cg-muted)" }}>No duplicate blocks match the current filters.</p>
            ) : (
              <table style={tableStyle}>
                <thead>
                  <tr>
                    <th align="left">Group</th>
                    <th align="left">Severity</th>
                    <th align="left">File</th>
                    <th align="left">Lines</th>
                    <th align="left">Snippet</th>
                  </tr>
                </thead>
                <tbody>
                  {duplicates.map((item) => (
                    <tr key={item.id}>
                      <td style={cellStyle}>{item.group_id}</td>
                      <td style={cellStyle}>
                        <SeverityBadge severity={item.severity} />
                      </td>
                      <td style={{ ...cellStyle, overflowWrap: "anywhere" }}>{item.file_path}</td>
                      <td style={cellStyle}>
                        {item.start_line}-{item.end_line}
                      </td>
                      <td style={cellStyle}>
                        <pre
                          style={{
                            margin: 0,
                            whiteSpace: "pre-wrap",
                            overflowWrap: "anywhere",
                            fontSize: 12,
                            color: "var(--cg-muted)"
                          }}
                        >
                          {item.snippet}
                        </pre>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section style={{ marginTop: 30 }}>
            <h2>Dependency Graph</h2>
            {graph ? (
              <>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 14 }}>
                  {card("Graph Nodes", graph.nodes.length)}
                  {card("Local Edges", graph.edges.filter((edge) => edge.dependency_type === "local").length)}
                  {card("External Imports", graph.edges.filter((edge) => edge.dependency_type === "external").length)}
                  {card("Orphan Files", graph.orphan_files.length)}
                </div>
                {graph.cycles.length > 0 ? (
                  <div style={{ marginTop: 18 }}>
                    <h3>Circular Imports</h3>
                    <ul>
                      {graph.cycles.map((cycle, index) => (
                        <li key={`${cycle.files.join(":")}-${index}`}>{cycle.files.join(" -> ")}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                {graph.orphan_files.length > 0 ? (
                  <div style={{ marginTop: 18 }}>
                    <h3>Orphan Files</h3>
                    <p style={{ color: "var(--cg-muted)", overflowWrap: "anywhere" }}>{graph.orphan_files.join(", ")}</p>
                  </div>
                ) : null}
                <table style={{ ...tableStyle, marginTop: 18 }}>
                  <thead>
                    <tr>
                      <th align="left">Source</th>
                      <th align="left">Import</th>
                      <th align="left">Target</th>
                      <th align="left">Type</th>
                      <th align="left">Cycle</th>
                    </tr>
                  </thead>
                  <tbody>
                    {graph.edges.map((edge) => (
                      <tr key={edge.id}>
                        <td style={{ ...cellStyle, overflowWrap: "anywhere" }}>{edge.source_path}</td>
                        <td style={cellStyle}>{edge.import_name}</td>
                        <td style={{ ...cellStyle, overflowWrap: "anywhere" }}>{edge.target_path || "-"}</td>
                        <td style={cellStyle}>{edge.dependency_type}</td>
                        <td style={cellStyle}>{edge.is_circular ? "yes" : "no"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            ) : null}
          </section>
        </>
      ) : null}
    </Layout>
  );
}
