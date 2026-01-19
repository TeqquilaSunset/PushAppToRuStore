import React, { createContext, useContext, useState, useCallback, useEffect, ReactNode, useRef } from 'react';
import type { UploadHistoryItem, Settings } from '../types/api';
import { apiClient } from '../services/api';

interface ConnectionStatus {
  connected: boolean;
  message: string;
  lastCheck: Date | null;
  isInitialCheck: boolean;
}

interface AppContextType {
  // History
  history: UploadHistoryItem[];
  isLoadingHistory: boolean;
  refreshHistory: () => Promise<void>;

  // Settings
  settings: Settings | null;
  isLoadingSettings: boolean;
  refreshSettings: () => Promise<void>;

  // Notifications
  showNotification: (message: string, severity?: 'success' | 'error' | 'info' | 'warning') => void;

  // Connection
  connectionStatus: ConnectionStatus;
  checkHealth: () => Promise<void>;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within AppProvider');
  }
  return context;
};

interface AppProviderProps {
  children: ReactNode;
}

export const AppProvider: React.FC<AppProviderProps> = ({ children }) => {
  const [history, setHistory] = useState<UploadHistoryItem[]>([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [settings, setSettings] = useState<Settings | null>(null);
  const [isLoadingSettings, setIsLoadingSettings] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>({
    connected: false,
    message: 'Initializing...',
    lastCheck: null,
    isInitialCheck: true,
  });

  const healthCheckInterval = useRef<ReturnType<typeof setInterval> | null>(null);
  const isChecking = useRef(false);
  const initialCheckDone = useRef(false);

  const refreshHistory = useCallback(async () => {
    setIsLoadingHistory(true);
    try {
      const response = await apiClient.getHistory();
      setHistory(response.items);
    } catch (error) {
      console.error('Failed to load history:', error);
    } finally {
      setIsLoadingHistory(false);
    }
  }, []);

  const refreshSettings = useCallback(async () => {
    setIsLoadingSettings(true);
    try {
      const settingsData = await apiClient.getSettings();
      setSettings(settingsData);
    } catch (error) {
      console.error('Failed to load settings:', error);
    } finally {
      setIsLoadingSettings(false);
    }
  }, []);

  const showNotification = useCallback((message: string, severity: 'success' | 'error' | 'info' | 'warning' = 'info') => {
    // This will be implemented with Snackbar in components
    console.log(`[${severity.toUpperCase()}] ${message}`);
  }, []);

  const checkHealth = useCallback(async (silent = false) => {
    if (isChecking.current && !silent) return;

    isChecking.current = true;
    const isInitial = !initialCheckDone.current;

    try {
      const health = await apiClient.healthCheck();
      const isHealthy = health.status === 'healthy';

      setConnectionStatus({
        connected: isHealthy,
        message: isHealthy ? 'Connected to server' : 'Server is not healthy',
        lastCheck: new Date(),
        isInitialCheck: false,
      });

      if (isInitial) {
        initialCheckDone.current = true;
      }
    } catch (error: any) {
      // During initial check, provide a more friendly message
      const errorMessage = error.response?.data?.error?.message || error.message || 'Connection failed';
      const displayMessage = isInitial
        ? 'Waiting for server connection...'
        : `Cannot connect to server: ${errorMessage}`;

      setConnectionStatus({
        connected: false,
        message: displayMessage,
        lastCheck: new Date(),
        isInitialCheck: isInitial,
      });

      if (isInitial) {
        initialCheckDone.current = true;
      }
    } finally {
      isChecking.current = false;
    }
  }, []);

  // Periodic health check
  useEffect(() => {
    // Initial check
    checkHealth(true);

    // Set up interval for periodic checks
    // Check more frequently when connected (10s), less when disconnected (30s)
    const setupInterval = () => {
      if (healthCheckInterval.current) {
        clearInterval(healthCheckInterval.current);
      }

      const intervalMs = connectionStatus.connected ? 10000 : 30000;

      healthCheckInterval.current = setInterval(() => {
        checkHealth(true);
      }, intervalMs);
    };

    setupInterval();

    return () => {
      if (healthCheckInterval.current) {
        clearInterval(healthCheckInterval.current);
      }
    };
  }, [checkHealth, connectionStatus.connected]);

  // Initial data load when connection is established
  useEffect(() => {
    if (connectionStatus.connected && !settings) {
      refreshSettings();
      refreshHistory();
    }
  }, [connectionStatus.connected, settings, refreshSettings, refreshHistory]);

  return (
    <AppContext.Provider
      value={{
        history,
        isLoadingHistory,
        refreshHistory,
        settings,
        isLoadingSettings,
        refreshSettings,
        showNotification,
        connectionStatus,
        checkHealth: () => checkHealth(false),
      }}
    >
      {children}
    </AppContext.Provider>
  );
};
