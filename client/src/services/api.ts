import axios, { AxiosInstance, AxiosError } from 'axios';
import type {
  ValidateAPKResponse,
  ValidatePackageResponse,
  VersionCheckResponse,
  UploadRequest,
  UploadResponse,
  UploadStatusResponse,
  UploadHistoryResponse,
  UploadDetails,
  GenerateChangelogRequest,
  GenerateChangelogResponse,
  Settings,
  UpdateSettingsRequest,
  UpdateSettingsResponse,
  TestConnectionRequest,
  TestConnectionResponse,
  HealthCheckResponse,
  AppInfoResponse,
  LogsResponse,
  ErrorResponse,
  FileUploadResponse,
  FileCleanupResponse,
} from '../types/api';

class APIClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: '/api',
      timeout: 300000, // 5 minutes for APK upload and RuStore API calls
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response) => {
        return response;
      },
      (error: AxiosError<ErrorResponse>) => {
        if (error.response?.data) {
          console.error('[API Error]', error.response.data.error);
        }
        return Promise.reject(error);
      }
    );
  }

  // APK Management
  async validateAPK(file: File): Promise<ValidateAPKResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await this.client.post<ValidateAPKResponse>(
      '/apk/validate',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  }

  async validatePackage(file: File): Promise<ValidatePackageResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await this.client.post<ValidatePackageResponse>(
      '/package/validate',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  }

  async checkVersion(versionCode: number, packageName: string): Promise<VersionCheckResponse> {
    const response = await this.client.get<VersionCheckResponse>('/apk/check-version', {
      params: { versionCode, packageName },
    });
    return response.data;
  }

  // Upload Flow
  async upload(request: UploadRequest): Promise<UploadResponse> {
    const response = await this.client.post<UploadResponse>('/upload', request);
    return response.data;
  }

  // File upload
  async uploadPackageFile(file: File): Promise<FileUploadResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await this.client.post<FileUploadResponse>(
      '/file/upload',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  }

  // Cleanup temp file
  async cleanupTempFile(filePath: string): Promise<FileCleanupResponse> {
    const response = await this.client.delete<FileCleanupResponse>(
      `/file/cleanup?filePath=${encodeURIComponent(filePath)}`
    );
    return response.data;
  }

  async getUploadStatus(uploadId: string): Promise<UploadStatusResponse> {
    const response = await this.client.get<UploadStatusResponse>(`/upload/status/${uploadId}`);
    return response.data;
  }

  // History Management
  async getHistory(params?: {
    status?: string;
    track?: string;
    search?: string;
    from?: string;
    to?: string;
    limit?: number;
    offset?: number;
  }): Promise<UploadHistoryResponse> {
    const response = await this.client.get<UploadHistoryResponse>('/history', { params });
    return response.data;
  }

  async getUploadDetails(uploadId: string): Promise<UploadDetails> {
    const response = await this.client.get<UploadDetails>(`/history/${uploadId}`);
    return response.data;
  }

  // LLM Integration
  async generateChangelog(request: GenerateChangelogRequest): Promise<GenerateChangelogResponse> {
    const response = await this.client.post<GenerateChangelogResponse>('/llm/generate-changelog', request);
    return response.data;
  }

  // Settings Management
  async getSettings(): Promise<Settings> {
    const response = await this.client.get<Settings>('/settings');
    return response.data;
  }

  async updateSettings(request: UpdateSettingsRequest): Promise<UpdateSettingsResponse> {
    const response = await this.client.put<UpdateSettingsResponse>('/settings', request);
    return response.data;
  }

  async testConnection(request: TestConnectionRequest): Promise<TestConnectionResponse> {
    const response = await this.client.post<TestConnectionResponse>('/settings/test-connection', request);
    return response.data;
  }

  // System
  async healthCheck(): Promise<HealthCheckResponse> {
    const response = await this.client.get<HealthCheckResponse>('/health');
    return response.data;
  }

  async getAppInfo(): Promise<AppInfoResponse> {
    const response = await this.client.get<AppInfoResponse>('/info');
    return response.data;
  }

  async getLogs(params?: { level?: string; limit?: number }): Promise<LogsResponse> {
    const response = await this.client.get<LogsResponse>('/logs', { params });
    return response.data;
  }

  // Draft Management
  async deleteDraft(versionId: number): Promise<{ success: boolean; message?: string }> {
    const response = await this.client.delete<{ success: boolean; message?: string }>(`/upload/draft/${versionId}`);
    return response.data;
  }

  // Upload Status
  async getUploadStatus(): Promise<{
    active: boolean;
    stage: string;
    progress: number;
    message: string;
    started_at: string | null;
  }> {
    const response = await this.client.get<{
      active: boolean;
      stage: string;
      progress: number;
      message: string;
      started_at: string | null;
    }>('/upload/status');
    return response.data;
  }
}

// Export singleton instance
export const apiClient = new APIClient();
