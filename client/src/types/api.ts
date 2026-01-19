// API Types based on API_SPEC.md

export type PackageType = 'apk' | 'aab';

export interface SignatureSchemes {
  v1: boolean;
  v2: boolean;
  v3: boolean;
}

export interface APKMetadata {
  versionName: string;
  versionCode: number;
  packageName: string;
  minSdkVersion: number;
  targetSdkVersion: number;
  signature: {
    valid: boolean;
    certificateFingerprint: string;
    signatureSchemes?: SignatureSchemes;
    error?: string;
  };
}

export interface AABMetadata {
  packageName: string;
  versionName: string;
  versionCode: number;
  minSdkVersion?: number;
  targetSdkVersion?: number;
}

export interface ValidateAPKResponse {
  valid: boolean;
  metadata?: APKMetadata;
  warnings: string[];
  errors: APIError[];
}

export interface ValidateAABResponse {
  valid: boolean;
  metadata?: AABMetadata;
  warnings: string[];
  errors: APIError[];
  requiresSignature: boolean;
}

export interface ValidatePackageResponse {
  valid: boolean;
  fileType: PackageType;
  metadata?: APKMetadata | AABMetadata;
  warnings: string[];
  errors: APIError[];
  requiresSignature: boolean;
}

export interface VersionCheckResponse {
  conflict: boolean;
  suggestedVersionCode: number | null;
  previousUploads: PreviousUpload[];
}

export interface PreviousUpload {
  id: string;
  versionName: string;
  versionCode: number;
  timestamp: string;
}

export interface UploadRequest {
  packagePath: string;
  fileType: PackageType;
  versionName: string;
  versionCode: number;
  track: 'alpha' | 'beta' | 'production';
  changelog?: string;
  notes?: string;
  signatureZipPath?: string;  // For AAB
  signaturePemPath?: string;  // For AAB
}

export interface UploadResponse {
  success: boolean;
  uploadId?: string;
  rustoreUrl?: string;
  status?: string;
  message?: string;
  error?: {
    code: string;
    message: string;
    details: string;
    suggestion: string;
  };
}

export interface UploadStatusResponse {
  uploadId: string;
  status: 'processing' | 'uploaded' | 'failed';
  progress: number;
  stage: string;
  startedAt: string;
  estimatedCompletion?: string;
}

export interface UploadHistoryItem {
  id: string;
  timestamp: string;
  apkFile: {
    name: string;
    sizeBytes: number;
  };
  version: {
    name: string;
    code: number;
  };
  track: string;
  changelog?: string;
  status: 'success' | 'error';
  rustoreUrl?: string;
}

export interface UploadHistoryResponse {
  total: number;
  items: UploadHistoryItem[];
}

export interface UploadDetails extends UploadHistoryItem {
  apkFile: {
    name: string;
    path: string;
    sizeBytes: number;
  };
  notes?: string;
  apiResponse?: {
    uploadId: string;
    status: string;
  };
  error?: {
    code: string;
    message: string;
  } | null;
  gitInfo?: {
    commit: string;
    branch: string;
    tag: string;
  };
}

export interface GenerateChangelogRequest {
  apkPath: string;
  versionName: string;
  previousVersion?: string;
}

export interface GenerateChangelogResponse {
  success: boolean;
  changelog?: string;
  gitDiff?: string;
  modelUsed?: string;
  tokensUsed?: number;
  error?: {
    code: string;
    message: string;
    details: string;
  };
}

export interface Settings {
  rustore: {
    privateKey: string;
    hasPrivateKey: boolean;
    keyId: string;
    appId: string;
    defaultTrack: string;
  };
  llm: {
    provider: string;
    baseUrl: string;
    apiKey: string;
    model: string;
  };
  app: {
    port: number;
    logLevel: string;
  };
}

export interface UpdateSettingsRequest {
  rustore: {
    privateKey: string;
    keyId: string;
    appId: string;
    defaultTrack: string;
  };
  llm: {
    provider: string;
    baseUrl: string;
    apiKey: string;
    model: string;
  };
  app: {
    port: number;
    logLevel: string;
  };
}

export interface UpdateSettingsResponse {
  success: boolean;
  message?: string;
  restartRequired: boolean;
  errors?: Array<{
    field: string;
    message: string;
  }>;
}

export interface TestConnectionRequest {
  service: 'rustore' | 'llm';
  config: Record<string, string>;
}

export interface TestConnectionResponse {
  success: boolean;
  service: string;
  message: string;
  details?: Record<string, string>;
}

export interface HealthCheckResponse {
  status: string;
  version: string;
  timestamp: string;
  services: {
    rustoreApi: string;
    llmApi: string;
    historyDb: string;
  };
}

export interface FileUploadResponse {
  success: boolean;
  filePath: string;
  filename: string;
  fileSize: number;
  fileType: string;
}

export interface FileCleanupResponse {
  success: boolean;
  message: string;
}

export interface AppInfoResponse {
  name: string;
  version: string;
  buildDate: string;
  license: string;
  repository: string;
}

export interface LogEntry {
  timestamp: string;
  level: 'DEBUG' | 'INFO' | 'WARNING' | 'ERROR';
  message: string;
  context?: Record<string, unknown>;
}

export interface LogsResponse {
  logs: LogEntry[];
}

export interface APIError {
  code: string;
  message: string;
  details?: string;
  suggestion?: string;
}

export interface ErrorResponse {
  error: APIError;
}

export type TrackType = 'alpha' | 'beta' | 'production';
export type UploadStatus = 'idle' | 'validating' | 'uploading' | 'success' | 'error';
