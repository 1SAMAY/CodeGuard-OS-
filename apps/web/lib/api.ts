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
  project_name: string;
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

export function reportDownloadUrl(scanId: string): string {
  return apiUrl(`/reports/${scanId}/download`);
}

export function reportPdfDownloadUrl(scanId: string): string {
  return apiUrl(`/reports/${scanId}/download/pdf`);
}
