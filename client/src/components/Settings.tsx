import React, { useState, useEffect } from 'react';
import {
  Stack,
  Typography,
  TextField,
  InputAdornment,
  IconButton,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  Paper,
  Divider,
  CircularProgress,
} from '@mui/material';
import {
  Visibility as VisibilityIcon,
  VisibilityOff as VisibilityOffIcon,
  CheckCircle as SuccessIcon,
  Error as ErrorIcon,
} from '@mui/icons-material';
import { apiClient } from '../services/api';
import { useApp } from '../contexts/AppContext';
import type { Settings, UpdateSettingsRequest } from '../types/api';

interface SettingsProps {
  onClose: () => void;
}

const Settings: React.FC<SettingsProps> = ({ onClose }) => {
  const { settings, refreshSettings } = useApp();

  const [localSettings, setLocalSettings] = useState<UpdateSettingsRequest>({
    rustore: {
      privateKey: '',
      keyId: '',
      appId: '',
      defaultTrack: 'production',
    },
    llm: {
      provider: 'openai',
      baseUrl: 'https://api.openai.com/v1',
      apiKey: '',
      model: 'gpt-4',
    },
    app: {
      port: 8000,
      logLevel: 'INFO',
    },
  });

  const [showRuStoreKey, setShowRuStoreKey] = useState(false);
  const [showLLMKey, setShowLLMKey] = useState(false);
  const [saving, setSaving] = useState(false);
  const [testingConnection, setTestingConnection] = useState<'rustore' | 'llm' | null>(null);
  const [saveMessage, setSaveMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [testResult, setTestResult] = useState<{ service: string; type: 'success' | 'error'; text: string } | null>(null);

  // Load settings when they're available
  useEffect(() => {
    if (settings) {
      setLocalSettings(prev => ({
        rustore: {
          ...settings.rustore,
          // Preserve existing privateKey if server sends empty (key already configured)
          privateKey: settings.rustore.privateKey || prev.rustore.privateKey,
        },
        llm: { ...settings.llm },
        app: { ...settings.app },
      }));
    }
  }, [settings]);

  const handleChange = (section: 'rustore' | 'llm' | 'app', field: string, value: string | number) => {
    setLocalSettings(prev => ({
      ...prev,
      [section]: {
        ...prev[section],
        [field]: value,
      },
    }));
    setSaveMessage(null);
    setTestResult(null);
  };

  const handleSave = async () => {
    setSaving(true);
    setSaveMessage(null);

    try {
      const response = await apiClient.updateSettings(localSettings);

      if (response.success) {
        setSaveMessage({ type: 'success', text: response.message || 'Settings saved successfully' });
        await refreshSettings();

        if (response.restartRequired) {
          setSaveMessage({
            type: 'success',
            text: 'Settings saved. Please restart the application for changes to take effect.',
          });
        }
      } else {
        setSaveMessage({ type: 'error', text: 'Failed to save settings' });
      }
    } catch (error: any) {
      setSaveMessage({
        type: 'error',
        text: error.response?.data?.message || 'Failed to save settings',
      });
    } finally {
      setSaving(false);
    }
  };

  const handleTestConnection = async (service: 'rustore' | 'llm') => {
    setTestingConnection(service);
    setTestResult(null);

    try {
      const config: Record<string, string> = service === 'rustore'
        ? {
            privateKey: localSettings.rustore.privateKey,
            keyId: localSettings.rustore.keyId,
            appId: localSettings.rustore.appId,
          }
        : {
            provider: localSettings.llm.provider,
            baseUrl: localSettings.llm.baseUrl,
            apiKey: localSettings.llm.apiKey,
            model: localSettings.llm.model,
          };

      const response = await apiClient.testConnection({ service, config });

      if (response.success) {
        setTestResult({
          service,
          type: 'success',
          text: response.message || 'Connection successful',
        });
      } else {
        setTestResult({
          service,
          type: 'error',
          text: response.message || 'Connection failed',
        });
      }
    } catch (error: any) {
      setTestResult({
        service,
        type: 'error',
        text: error.response?.data?.message || 'Connection failed',
      });
    } finally {
      setTestingConnection(null);
    }
  };

  return (
    <Stack spacing={3}>
      {/* Save Message */}
      {saveMessage && (
        <Alert severity={saveMessage.type} onClose={() => setSaveMessage(null)}>
          {saveMessage.text}
        </Alert>
      )}

      {/* RuStore Configuration */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Typography variant="h6" gutterBottom>
          RuStore Configuration
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Configure your RuStore API credentials. Get these from RuStore Console → API RuStore.
        </Typography>
        <Stack spacing={2}>
          <TextField
            label="Private Key"
            type={showRuStoreKey ? 'text' : 'password'}
            value={localSettings.rustore.privateKey}
            onChange={(e) => handleChange('rustore', 'privateKey', e.target.value)}
            placeholder={settings?.rustore.hasPrivateKey ? "Leave empty to keep existing key" : "-----BEGIN RSA PRIVATE KEY-----"}
            fullWidth
            multiline
            rows={4}
            InputProps={{
              endAdornment: (
                <InputAdornment position="end">
                  <IconButton
                    onClick={() => setShowRuStoreKey(!showRuStoreKey)}
                    edge="end"
                  >
                    {showRuStoreKey ? <VisibilityOffIcon /> : <VisibilityIcon />}
                  </IconButton>
                </InputAdornment>
              ),
            }}
            helperText={
              settings?.rustore.hasPrivateKey && !localSettings.rustore.privateKey
                ? "A private key is already configured. Leave empty to keep it, or enter a new key to replace."
                : "Your RuStore RSA private key (from API keys table)"
            }
          />

          <TextField
            label="Key ID"
            value={localSettings.rustore.keyId}
            onChange={(e) => handleChange('rustore', 'keyId', e.target.value)}
            placeholder="key_1234567890"
            fullWidth
            helperText="Your RuStore API Key ID (from API keys table)"
          />

          <TextField
            label="App Package Name"
            value={localSettings.rustore.appId}
            onChange={(e) => handleChange('rustore', 'appId', e.target.value)}
            placeholder="com.example.appname"
            fullWidth
            helperText="Package name of your application (e.g., com.example.appname)"
          />

          <FormControl fullWidth>
            <InputLabel>Default Track</InputLabel>
            <Select
              value={localSettings.rustore.defaultTrack}
              onChange={(e) => handleChange('rustore', 'defaultTrack', e.target.value)}
              label="Default Track"
            >
              <MenuItem value="alpha">Alpha</MenuItem>
              <MenuItem value="beta">Beta</MenuItem>
              <MenuItem value="production">Production</MenuItem>
            </Select>
          </FormControl>

          <Button
            variant="outlined"
            onClick={() => handleTestConnection('rustore')}
            disabled={testingConnection === 'rustore' || !localSettings.rustore.privateKey || !localSettings.rustore.keyId}
            startIcon={
              testingConnection === 'rustore' ? (
                <CircularProgress size={20} />
              ) : testResult?.service === 'rustore' ? (
                testResult.type === 'success' ? (
                  <SuccessIcon color="success" />
                ) : (
                  <ErrorIcon color="error" />
                )
              ) : null
            }
          >
            {testingConnection === 'rustore' ? 'Testing...' : 'Test Connection'}
          </Button>

          {testResult?.service === 'rustore' && (
            <Alert severity={testResult.type}>
              {testResult.text}
            </Alert>
          )}
        </Stack>
      </Paper>

      <Divider />

      {/* LLM Configuration */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Typography variant="h6" gutterBottom>
          LLM Configuration (Changelog Generation)
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Configure an OpenAI-compatible API for automatic changelog generation from git diff.
        </Typography>

        <Stack spacing={2}>
          <TextField
            label="Provider"
            value={localSettings.llm.provider}
            onChange={(e) => handleChange('llm', 'provider', e.target.value)}
            placeholder="openai"
            fullWidth
            helperText="LLM provider (e.g., openai, azure)"
          />

          <TextField
            label="Base URL"
            value={localSettings.llm.baseUrl}
            onChange={(e) => handleChange('llm', 'baseUrl', e.target.value)}
            placeholder="https://api.openai.com/v1"
            fullWidth
            helperText="API base URL"
          />

          <TextField
            label="API Key"
            type={showLLMKey ? 'text' : 'password'}
            value={localSettings.llm.apiKey}
            onChange={(e) => handleChange('llm', 'apiKey', e.target.value)}
            placeholder="sk-..."
            fullWidth
            InputProps={{
              endAdornment: (
                <InputAdornment position="end">
                  <IconButton
                    onClick={() => setShowLLMKey(!showLLMKey)}
                    edge="end"
                  >
                    {showLLMKey ? <VisibilityOffIcon /> : <VisibilityIcon />}
                  </IconButton>
                </InputAdornment>
              ),
            }}
            helperText="Your LLM API key"
          />

          <TextField
            label="Model"
            value={localSettings.llm.model}
            onChange={(e) => handleChange('llm', 'model', e.target.value)}
            placeholder="gpt-4"
            fullWidth
            helperText="Model to use for changelog generation"
          />

          <Button
            variant="outlined"
            onClick={() => handleTestConnection('llm')}
            disabled={testingConnection === 'llm' || !localSettings.llm.apiKey}
            startIcon={
              testingConnection === 'llm' ? (
                <CircularProgress size={20} />
              ) : testResult?.service === 'llm' ? (
                testResult.type === 'success' ? (
                  <SuccessIcon color="success" />
                ) : (
                  <ErrorIcon color="error" />
                )
              ) : null
            }
          >
            {testingConnection === 'llm' ? 'Testing...' : 'Test Connection'}
          </Button>

          {testResult?.service === 'llm' && (
            <Alert severity={testResult.type}>
              {testResult.text}
            </Alert>
          )}
        </Stack>
      </Paper>

      <Divider />

      {/* Application Settings */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Typography variant="h6" gutterBottom>
          Application Settings
        </Typography>
        <Stack spacing={2}>
          <TextField
            label="Server Port"
            type="number"
            value={localSettings.app.port}
            onChange={(e) => handleChange('app', 'port', parseInt(e.target.value) || 8000)}
            fullWidth
            helperText="Port for the web server (requires restart)"
          />

          <FormControl fullWidth>
            <InputLabel>Log Level</InputLabel>
            <Select
              value={localSettings.app.logLevel}
              onChange={(e) => handleChange('app', 'logLevel', e.target.value)}
              label="Log Level"
            >
              <MenuItem value="DEBUG">DEBUG</MenuItem>
              <MenuItem value="INFO">INFO</MenuItem>
              <MenuItem value="WARNING">WARNING</MenuItem>
              <MenuItem value="ERROR">ERROR</MenuItem>
            </Select>
          </FormControl>
        </Stack>
      </Paper>

      {/* Actions */}
      <Stack direction="row" spacing={2} justifyContent="flex-end">
        <Button onClick={onClose} disabled={saving}>
          Cancel
        </Button>
        <Button
          variant="contained"
          onClick={handleSave}
          disabled={saving}
          startIcon={saving ? <CircularProgress size={20} /> : null}
        >
          {saving ? 'Saving...' : 'Save Settings'}
        </Button>
      </Stack>
    </Stack>
  );
};

export default Settings;
