declare global {
  interface Window {
    codeguard?: {
      apiBaseUrl?: string;
    };
  }
}

function getApiBaseUrl(): string {
  if (typeof window !== "undefined" && window.codeguard?.apiBaseUrl) {
    return window.codeguard.apiBaseUrl;
  }
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8765";
}

function apiUrl(path: string): string {
  return `${getApiBaseUrl()}${path}`;
}

export type ScanStatus = {
  scan_id: string;
  project_id: string;
  project_name: string;
  detected_language?: string | null;
  detected_frameworks: string[];
  status: string;
  progress: number;
  started_at: string;
  completed_at?: string | null;
  error_message?: string | null;
};

export type ScanSummary = {
  scan_id: string;
  project_id: string;
  project_name: string;
  status: string;
  started_at: string;
  total_issues: string;
  critical_count: string;
  detected_lang: string;
  detected_frameworks: string;
};

export type Issue = {
  id: string;
  file_path: string;
  line_number?: number | null;
  severity: "critical" | "high" | "medium" | "low" | "info";
  category: string;
  rule_id: string;
  title: string;
  message: string;
  fix_suggestion: string;
  confidence: string;
  created_at: string;
};

export type ScanDetail = {
  scan_id: string;
  project_id: string;
  project_name: string;
  source_path: string;
  status: string;
  detected_language: string;
  detected_frameworks: string[];
  file_count: number;
  total_lines: number;
  security_score?: number | null;
  secret_score?: number | null;
  backend_score?: number | null;
  api_score?: number | null;
  dependency_score?: number | null;
  total_issues: number;
  critical_count: number;
  issues: Issue[];
  report?: { html_path?: string | null; pdf_path?: string | null; generated_at?: string | null } | null;
};

export type Severity = "critical" | "high" | "medium" | "low" | "info";

export type AnalysisSummary = {
  project_id: string;
  scan_id: string;
  total_files: number;
  total_lines: number;
  code_lines: number;
  dead_code_count: number;
  duplicate_count: number;
  dependency_edge_count: number;
  circular_dependency_count: number;
  orphan_file_count: number;
  severity_counts: Record<Severity, number>;
};

export type FileMetric = {
  file_path: string;
  folder_path: string;
  extension: string;
  size_bytes: number;
  total_lines: number;
  blank_lines: number;
  comment_lines: number;
  code_lines: number;
};

export type FolderSize = {
  folder_path: string;
  size_bytes: number;
  file_count: number;
};

export type ProjectMetrics = {
  project_id: string;
  scan_id: string;
  project: {
    total_files: number;
    total_lines: number;
    blank_lines: number;
    comment_lines: number;
    code_lines: number;
    average_file_size: number;
    largest_file: { path: string; size_bytes: number };
    smallest_file: { path: string; size_bytes: number };
  };
  files: FileMetric[];
  folder_sizes: FolderSize[];
};

export type DeadCodeFinding = {
  id: string;
  file_path: string;
  line_number?: number | null;
  finding_type: string;
  symbol?: string | null;
  severity: Severity;
  message: string;
  suggestion: string;
  created_at: string;
};

export type DuplicateCodeFinding = {
  id: string;
  group_id: string;
  block_hash: string;
  file_path: string;
  start_line: number;
  end_line: number;
  line_count: number;
  severity: Severity;
  snippet: string;
  created_at: string;
};

export type DependencyNode = {
  file_path: string;
  incoming_count: number;
  outgoing_count: number;
  orphan: boolean;
};

export type DependencyEdge = {
  id: string;
  source_path: string;
  target_path?: string | null;
  import_name: string;
  line_number?: number | null;
  dependency_type: "local" | "external";
  is_circular: number | boolean;
  created_at: string;
};

export type DependencyGraph = {
  project_id: string;
  scan_id: string;
  nodes: DependencyNode[];
  edges: DependencyEdge[];
  cycles: { files: string[] }[];
  orphan_files: string[];
};

export type RepositoryGraphNode = {
  id: string;
  kind: "folder" | "file";
  label: string;
  path: string;
  folder_path: string;
  extension: string;
  language: string;
  size_bytes: number;
  total_lines: number;
  code_lines: number;
  file_count: number;
  incoming_count: number;
  outgoing_count: number;
  dependency_count: number;
  orphan: boolean;
  risk_score: number;
  issue_count: number;
  security_issue_count: number;
  dead_code_count: number;
  duplicate_count: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  info_count: number;
  x: number;
  y: number;
  z: number;
};

export type RepositoryGraphEdge = {
  id: string;
  source: string;
  target: string;
  kind: "contains" | "dependency";
  label: string;
  weight: number;
  is_circular: boolean;
  source_path?: string;
  target_path?: string;
  import_name?: string;
  line_number?: number | null;
  dependency_type?: "local" | "external";
};

export type RepositoryGraph = {
  project_id: string;
  scan_id: string;
  project_name: string;
  nodes: RepositoryGraphNode[];
  edges: RepositoryGraphEdge[];
  languages: string[];
  summary: {
    total_nodes: number;
    folder_count: number;
    file_count: number;
    containment_edges: number;
    dependency_edges: number;
    external_imports: number;
    circular_edges: number;
    orphan_files: number;
  };
};

export type HealthScoreBlock = {
  score: number;
  status: "Excellent" | "Good" | "Warning" | "Critical";
  summary: string;
};

export type ProjectHealthScore = {
  project_id: string;
  scan_id: string;
  security: HealthScoreBlock;
  code_quality: HealthScoreBlock;
  maintainability: HealthScoreBlock;
  overall: HealthScoreBlock;
  created_at?: string;
};

export type RiskHeatmapEntry = {
  entry_type: "folder" | "file";
  path: string;
  issue_count: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  info_count: number;
  dead_code_count: number;
  duplicate_count: number;
  size_bytes: number;
  total_lines: number;
  security_issue_density: number;
  risk_score: number;
};

export type RiskHeatmapIssue = {
  source: "security" | "dead_code" | "duplicate_code";
  folder_path: string;
  file_path: string;
  line_number?: number | null;
  severity: Severity;
  title: string;
  message: string;
};

export type RiskHeatmap = {
  project_id: string;
  scan_id: string;
  severity_filter: string;
  folder_entries: RiskHeatmapEntry[];
  file_entries: RiskHeatmapEntry[];
  issues: RiskHeatmapIssue[];
};

export type UploadAccepted = {
  status: "accepted";
  scan_status: "complete" | "failed";
  project_id: string;
  scan_id: string;
  filename: string;
  saved_path: string;
  extracted_path: string;
  file_count: number;
  total_lines: number;
  detected_language: string;
  detected_frameworks: string[];
  security_score: number;
  total_issues: number;
  critical_count: number;
  max_upload_mb: number;
  max_file_mb: number;
  max_extracted_mb: number;
  max_zip_file_count: number;
  extracted_size_bytes: number;
  zip_safety_checked: boolean;
  next_step: string;
};

export type LocalFolderScanAccepted = {
  status: "accepted";
  scan_status: "complete" | "failed";
  job_id: string;
  project_id: string;
  scan_id: string;
  folder_path: string;
  project_name: string;
  file_count: number;
  total_lines: number;
  detected_language: string;
  detected_frameworks: string[];
  security_score: number;
  total_issues: number;
  critical_count: number;
  next_step: string;
};

export type UploadLimits = {
  max_upload_mb: number;
  max_file_mb: number;
  max_extracted_mb: number;
  max_zip_file_count: number;
  max_zip_compression_ratio: number;
};

export async function getHealth(): Promise<{ status: string; version: string }> {
  const response = await fetch(apiUrl("/health"));
  if (!response.ok) {
    throw new Error("Health check failed");
  }
  return response.json();
}

export async function uploadProject(file: File): Promise<UploadAccepted> {
  const form = new FormData();
  form.append("file", file);

  const response = await fetch(apiUrl("/upload"), {
    method: "POST",
    body: form
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Upload failed" }));
    throw new Error(error.detail ?? "Upload failed");
  }

  return response.json();
}

export async function getUploadLimits(): Promise<UploadLimits> {
  const response = await fetch(apiUrl("/upload/limits"));
  if (!response.ok) {
    throw new Error("Upload limits lookup failed");
  }
  return response.json();
}

export async function getScanStatus(scanId: string): Promise<ScanStatus> {
  const response = await fetch(apiUrl(`/scans/${scanId}/status`));
  if (!response.ok) {
    throw new Error("Scan status failed");
  }
  return response.json();
}

export async function listScans(): Promise<{ scans: ScanSummary[] }> {
  const response = await fetch(apiUrl("/scans"));
  if (!response.ok) {
    throw new Error("Scan list failed");
  }
  return response.json();
}

export async function getScan(scanId: string): Promise<ScanDetail> {
  const response = await fetch(apiUrl(`/scans/${scanId}`));
  if (!response.ok) {
    throw new Error("Scan lookup failed");
  }
  return response.json();
}

export async function deleteScan(scanId: string): Promise<{ deleted: boolean; scan_id: string }> {
  const response = await fetch(apiUrl(`/scans/${scanId}`), {
    method: "DELETE"
  });
  if (!response.ok) {
    throw new Error("Scan delete failed");
  }
  return response.json();
}

function analysisQuery(filters?: { severity?: string; fileType?: string }): string {
  const params = new URLSearchParams();
  if (filters?.severity && filters.severity !== "all") {
    params.set("severity", filters.severity);
  }
  if (filters?.fileType && filters.fileType !== "all") {
    params.set("file_type", filters.fileType);
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}

export async function getAnalysisSummary(projectId: string): Promise<AnalysisSummary> {
  const response = await fetch(apiUrl(`/api/analysis/${projectId}/summary`));
  if (!response.ok) {
    throw new Error("Analysis summary lookup failed");
  }
  return response.json();
}

export async function getProjectMetrics(projectId: string): Promise<ProjectMetrics> {
  const response = await fetch(apiUrl(`/api/analysis/${projectId}/metrics`));
  if (!response.ok) {
    throw new Error("Project metrics lookup failed");
  }
  return response.json();
}

export async function getDeadCode(
  projectId: string,
  filters?: { severity?: string; fileType?: string }
): Promise<{ project_id: string; scan_id: string; findings: DeadCodeFinding[] }> {
  const response = await fetch(apiUrl(`/api/analysis/${projectId}/dead-code${analysisQuery(filters)}`));
  if (!response.ok) {
    throw new Error("Dead code lookup failed");
  }
  return response.json();
}

export async function getDuplicates(
  projectId: string,
  filters?: { severity?: string; fileType?: string }
): Promise<{ project_id: string; scan_id: string; findings: DuplicateCodeFinding[] }> {
  const response = await fetch(apiUrl(`/api/analysis/${projectId}/duplicates${analysisQuery(filters)}`));
  if (!response.ok) {
    throw new Error("Duplicate code lookup failed");
  }
  return response.json();
}

export async function getDependencyGraph(projectId: string): Promise<DependencyGraph> {
  const response = await fetch(apiUrl(`/api/analysis/${projectId}/dependency-graph`));
  if (!response.ok) {
    throw new Error("Dependency graph lookup failed");
  }
  return response.json();
}

export async function getRepositoryGraph(projectId: string): Promise<RepositoryGraph> {
  const response = await fetch(apiUrl(`/api/repository/${projectId}/graph`));
  if (!response.ok) {
    throw new Error("Repository graph lookup failed");
  }
  return response.json();
}

export async function getProjectHealthScore(projectId: string): Promise<ProjectHealthScore> {
  const response = await fetch(apiUrl(`/api/projects/${projectId}/health-score`));
  if (!response.ok) {
    throw new Error("Project health score lookup failed");
  }
  return response.json();
}

export async function getRiskHeatmap(projectId: string, severity?: string): Promise<RiskHeatmap> {
  const params = new URLSearchParams();
  if (severity && severity !== "all") {
    params.set("severity", severity);
  }
  const query = params.toString();
  const response = await fetch(apiUrl(`/api/projects/${projectId}/risk-heatmap${query ? `?${query}` : ""}`));
  if (!response.ok) {
    throw new Error("Risk heat map lookup failed");
  }
  return response.json();
}

export async function scanLocalFolder(folderPath: string): Promise<LocalFolderScanAccepted> {
  const response = await fetch(apiUrl("/api/projects/scan-folder"), {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ folder_path: folderPath })
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Local folder scan failed" }));
    throw new Error(error.detail ?? "Local folder scan failed");
  }

  return response.json();
}

export function reportDownloadUrl(scanId: string): string {
  return apiUrl(`/reports/${scanId}/download`);
}

export function reportPdfDownloadUrl(scanId: string): string {
  return apiUrl(`/reports/${scanId}/download/pdf`);
}
