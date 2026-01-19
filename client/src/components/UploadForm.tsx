import React, { useState, useCallback } from 'react';
import {
  Box,
  Paper,
  Typography,
  TextField,
  Button,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  FormHelperText,
  Alert,
  CircularProgress,
  Chip,
  Stack,
  Divider,
  RadioGroup,
  FormControlLabel,
  Radio,
} from '@mui/material';
import {
  CloudUpload as UploadIcon,
  AutoFixHigh as AutoIcon,
  CheckCircle,
  Description as FileIcon,
} from '@mui/icons-material';
import { useDropzone } from 'react-dropzone';
import { apiClient } from '../services/api';
import { useApp } from '../contexts/AppContext';
import type { APKMetadata, AABMetadata, PackageType, TrackType, ValidatePackageResponse } from '../types/api';
import SummaryDialog from './dialogs/SummaryDialog';
import ProgressDialog from './dialogs/ProgressDialog';
import SuccessDialog from './dialogs/SuccessDialog';
import ErrorDialog from './dialogs/ErrorDialog';

const logger = {
  info: (msg: string, data?: any) => console.log(`[UploadForm] INFO: ${msg}`, data || ''),
  error: (msg: string, data?: any) => console.error(`[UploadForm] ERROR: ${msg}`, data || ''),
  warn: (msg: string, data?: any) => console.warn(`[UploadForm] WARN: ${msg}`, data || ''),
  debug: (msg: string, data?: any) => console.log(`[UploadForm] DEBUG: ${msg}`, data || ''),
};

interface ValidationError {
  field: string;
  message: string;
}

const UploadForm: React.FC = () => {
  const { refreshHistory, settings } = useApp();

  // File type selection
  const [packageType, setPackageType] = useState<PackageType>('apk');

  // File state
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [apkMetadata, setApkMetadata] = useState<APKMetadata | null>(null);
  const [aabMetadata, setAabMetadata] = useState<AABMetadata | null>(null);
  const [isValidating, setIsValidating] = useState(false);
  const [validationErrors, setValidationErrors] = useState<string[]>([]);
  const [validationWarnings, setValidationWarnings] = useState<string[]>([]);

  // AAB signature files
  const [signatureZip, setSignatureZip] = useState<File | null>(null);
  const [signaturePem, setSignaturePem] = useState<File | null>(null);

  // Form state
  const [versionName, setVersionName] = useState('');
  const [versionCode, setVersionCode] = useState('');
  const [track, setTrack] = useState<TrackType>('production');
  const [changelog, setChangelog] = useState('');

  // Validation state
  const [formErrors, setFormErrors] = useState<ValidationError[]>([]);

  // Dialog states
  const [summaryOpen, setSummaryOpen] = useState(false);
  const [progressOpen, setProgressOpen] = useState(false);
  const [successOpen, setSuccessOpen] = useState(false);
  const [errorOpen, setErrorOpen] = useState(false);
  const [progressStages, setProgressStages] = useState<{ stage: string; status: 'pending' | 'in_progress' | 'completed' | 'error'; message?: string }[]>([]);
  const [successData, setSuccessData] = useState<{ rustoreUrl: string; version: string; track: string } | null>(null);
  const [errorData, setErrorData] = useState<{ message: string; details: string; suggestion: string } | null>(null);

  // Changelog generation
  const [isGeneratingChangelog, setIsGeneratingChangelog] = useState(false);

  // Get metadata based on package type
  const metadata = packageType === 'apk' ? apkMetadata : aabMetadata;

  // Handle file drop with auto-detection
  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) return;

    // Auto-detect file type from extension
    const ext = file.name.split('.').pop()?.toLowerCase();
    const detectedType: PackageType = ext === 'aab' ? 'aab' : 'apk';

    setPackageType(detectedType);
    setSelectedFile(file);
    setIsValidating(true);
    setValidationErrors([]);
    setValidationWarnings([]);
    setApkMetadata(null);
    setAabMetadata(null);

    try {
      const response: ValidatePackageResponse = await apiClient.validatePackage(file);

      if (response.valid && response.metadata) {
        if (response.fileType === 'apk') {
          setApkMetadata(response.metadata as APKMetadata);
        } else {
          setAabMetadata(response.metadata as AABMetadata);
        }
        setVersionName(response.metadata.versionName);
        setVersionCode(response.metadata.versionCode.toString());
        setValidationWarnings(response.warnings);

        // Check for v1 signature error on APK
        if (response.fileType === 'apk' && (response.metadata as APKMetadata).signature?.error) {
          setValidationErrors([(response.metadata as APKMetadata).signature.error!]);
        }
      } else {
        setValidationErrors(response.errors.map(e => e.message));
      }
    } catch (error) {
      setValidationErrors(['Failed to validate package file']);
      console.error('Validation error:', error);
    } finally {
      setIsValidating(false);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/vnd.android.package-archive': ['.apk'],
      'application/zip': ['.aab'],
    },
    maxFiles: 1,
  });

  // Handle signature file drops for AAB
  const onSignatureZipDrop = useCallback(async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (file) setSignatureZip(file);
  }, []);

  const onSignaturePemDrop = useCallback(async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (file) setSignaturePem(file);
  }, []);

  const { getRootProps: getSigZipProps, getInputProps: getSigZipInput } = useDropzone({
    onDrop: onSignatureZipDrop,
    accept: { 'application/zip': ['.zip'] },
    maxFiles: 1,
  });

  const { getRootProps: getSigPemProps, getInputProps: getSigPemInput } = useDropzone({
    onDrop: onSignaturePemDrop,
    accept: { 'application/x-pem-file': ['.pem'] },
    maxFiles: 1,
  });

  // Generate changelog
  const handleGenerateChangelog = async () => {
    if (!selectedFile || !metadata) return;

    setIsGeneratingChangelog(true);
    try {
      const response = await apiClient.generateChangelog({
        apkPath: selectedFile.name,
        versionName: versionName,
      });

      if (response.success && response.changelog) {
        setChangelog(response.changelog);
      } else {
        console.error('Failed to generate changelog:', response.error);
      }
    } catch (error) {
      console.error('Changelog generation error:', error);
    } finally {
      setIsGeneratingChangelog(false);
    }
  };

  // Validate form
  const validateForm = (): boolean => {
    const errors: ValidationError[] = [];

    if (!selectedFile) {
      errors.push({ field: 'file', message: 'Please select a package file' });
    }

    if (!versionName.trim()) {
      errors.push({ field: 'versionName', message: 'Version name is required' });
    }

    if (!versionCode.trim()) {
      errors.push({ field: 'versionCode', message: 'Version code is required' });
    } else {
      const code = parseInt(versionCode);
      if (isNaN(code) || code < 1) {
        errors.push({ field: 'versionCode', message: 'Version code must be a positive integer' });
      }
    }

    // AAB-specific validation
    if (packageType === 'aab') {
      if (!signatureZip) {
        errors.push({ field: 'signatureZip', message: 'Signature ZIP file is required for AAB' });
      }
      if (!signaturePem) {
        errors.push({ field: 'signaturePem', message: 'Certificate PEM file is required for AAB' });
      }
    }

    setFormErrors(errors);
    return errors.length === 0;
  };

  // Handle review and upload
  const handleReviewAndUpload = () => {
    if (!validateForm()) return;
    setSummaryOpen(true);
  };

  // Confirm upload
  const handleConfirmUpload = async () => {
    setSummaryOpen(false);
    setProgressOpen(true);

    const stages = [
      { stage: 'Uploading file to server', status: 'in_progress' as const },
      { stage: 'Validating package', status: 'pending' as const },
      { stage: 'Uploading to RuStore', status: 'pending' as const },
      { stage: 'Processing response', status: 'pending' as const },
    ];
    setProgressStages(stages);

    let uploadedFilePath: string | null = null;

    try {
      // Step 1: Upload file to server
      logger.info("Uploading file to server...");
      const uploadResponse = await apiClient.uploadPackageFile(selectedFile!);

      logger.info("Server upload response:", uploadResponse);

      if (!uploadResponse.success) {
        throw new Error(uploadResponse.filePath || "Failed to upload file to server");
      }

      uploadedFilePath = uploadResponse.filePath;
      stages[0] = { ...stages[0], status: 'completed' as const };
      setProgressStages([...stages]);

      logger.info(`File uploaded to server: ${uploadedFilePath}`);
      logger.info(`Server file path: ${uploadedFilePath}`);

      // Step 2: Validate (already done during file drop, so skip to upload)
      stages[1] = { ...stages[1], status: 'completed' as const };
      setProgressStages([...stages]);

      // Step 3: Upload to RuStore
      stages[2] = { ...stages[2], status: 'in_progress' as const };
      setProgressStages([...stages]);

      const response = await apiClient.upload({
        packagePath: uploadedFilePath,  // Use server file path!
        fileType: packageType,
        versionName,
        versionCode: parseInt(versionCode),
        track,
        changelog: changelog.trim() || undefined,
        signatureZipPath: signatureZip?.name,
        signaturePemPath: signaturePem?.name,
      });

      stages[2] = { ...stages[2], status: 'completed' as const };
      stages[3] = { ...stages[3], status: 'in_progress' as const };
      setProgressStages([...stages]);

      // Step 4: Cleanup temp file
      if (uploadedFilePath) {
        try {
          await apiClient.cleanupTempFile(uploadedFilePath);
          logger.info(`Cleaned up temp file: ${uploadedFilePath}`);
        } catch (e) {
          console.error('Failed to cleanup temp file:', e);
        }
      }

      if (response.success) {
        stages[3] = { ...stages[3], status: 'completed' as const };
        setProgressStages([...stages]);

        setTimeout(() => {
          setProgressOpen(false);
          setSuccessData({
            rustoreUrl: response.rustoreUrl || '',
            version: versionName,
            track: track.charAt(0).toUpperCase() + track.slice(1),
          });
          setSuccessOpen(true);
          refreshHistory();
        }, 500);
      } else {
        setProgressStages(stages.map((stage, idx) =>
          idx === 3 ? { ...stage, status: 'error' as const, message: response.error?.message } : stage
        ));

        setTimeout(() => {
          setProgressOpen(false);
          setErrorData({
            message: response.error?.message || 'Upload failed',
            details: response.error?.details || '',
            suggestion: response.error?.suggestion || '',
          });
          setErrorOpen(true);
        }, 500);
      }
    } catch (error: any) {
      // Cleanup on error
      if (uploadedFilePath) {
        try {
          await apiClient.cleanupTempFile(uploadedFilePath);
        } catch (e) {
          console.error('Failed to cleanup temp file:', e);
        }
      }

      setProgressStages(stages.map((stage, idx) =>
        idx === 0 ? { ...stage, status: 'error' as const, message: 'Failed to upload file to server' } :
        idx === 2 ? { ...stage, status: 'error' as const, message: 'Upload to RuStore failed' } :
        stage
      ));

      setTimeout(() => {
        setProgressOpen(false);
        setErrorData({
          message: error.message || 'Upload failed',
          details: error.toString(),
          suggestion: 'Please check your connection and try again',
        });
        setErrorOpen(true);
      }, 500);
    }
  };

  // Clear form
  const handleClearForm = () => {
    setSelectedFile(null);
    setApkMetadata(null);
    setAabMetadata(null);
    setVersionName('');
    setVersionCode('');
    setTrack('production');
    setChangelog('');
    setSignatureZip(null);
    setSignaturePem(null);
    setValidationErrors([]);
    setValidationWarnings([]);
    setFormErrors([]);
  };

  // Handle success close
  const handleSuccessClose = () => {
    setSuccessOpen(false);
    handleClearForm();
  };

  // Check if form has errors
  const hasFieldError = (field: string): boolean => {
    return formErrors.some(e => e.field === field);
  };

  const getFieldError = (field: string): string | undefined => {
    return formErrors.find(e => e.field === field)?.message;
  };

  return (
    <Box sx={{ maxWidth: 800, mx: 'auto' }}>
      <Paper sx={{ p: 3 }}>
        <Typography variant="h5" gutterBottom>
          Upload to RuStore
        </Typography>

        {/* File Type Selection */}
        <Box sx={{ mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            Package Type
          </Typography>
          <FormControl component="fieldset">
            <RadioGroup
              row
              value={packageType}
              onChange={(e) => setPackageType(e.target.value as PackageType)}
            >
              <FormControlLabel value="apk" control={<Radio />} label="APK" />
              <FormControlLabel value="aab" control={<Radio />} label="AAB" />
            </RadioGroup>
          </FormControl>
        </Box>

        {/* File Selection */}
        <Box sx={{ mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            1. Select {packageType.toUpperCase()} File
          </Typography>
          <Box
            {...getRootProps()}
            sx={{
              border: '2px dashed',
              borderColor: isDragActive ? 'primary.main' : 'grey.400',
              borderRadius: 2,
              p: 3,
              textAlign: 'center',
              cursor: 'pointer',
              bgcolor: isDragActive ? 'action.hover' : 'background.paper',
              transition: 'all 0.2s',
              '&:hover': {
                borderColor: 'primary.main',
                bgcolor: 'action.hover',
              },
            }}
          >
            <input {...getInputProps()} />
            {isValidating ? (
              <CircularProgress />
            ) : selectedFile ? (
              <Stack spacing={1}>
                <CheckCircle color="success" sx={{ fontSize: 48, mx: 'auto' }} />
                <Typography variant="h6">{selectedFile.name}</Typography>
                <Typography variant="body2" color="text.secondary">
                  {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
                </Typography>
                {metadata && 'packageName' in metadata && (
                  <Stack direction="row" spacing={1} justifyContent="center" mt={1}>
                    <Chip label={`Package: ${metadata.packageName}`} size="small" />
                    <Chip label={`SDK ${metadata.minSdkVersion} - ${metadata.targetSdkVersion}`} size="small" />
                  </Stack>
                )}
                {packageType === 'apk' && apkMetadata?.signature.signatureSchemes && (
                  <Stack direction="row" spacing={1} justifyContent="center" mt={1}>
                    <Chip
                      label="v1"
                      size="small"
                      color={apkMetadata.signature.signatureSchemes.v1 ? 'success' : 'error'}
                      sx={{ fontWeight: 'bold' }}
                    />
                    <Chip
                      label="v2"
                      size="small"
                      color={apkMetadata.signature.signatureSchemes.v2 ? 'success' : 'default'}
                    />
                    <Chip
                      label="v3"
                      size="small"
                      color={apkMetadata.signature.signatureSchemes.v3 ? 'success' : 'default'}
                    />
                  </Stack>
                )}
              </Stack>
            ) : (
              <Stack spacing={1}>
                <UploadIcon sx={{ fontSize: 48, mx: 'auto', color: 'text.secondary' }} />
                <Typography variant="h6">
                  Drop {packageType.toUpperCase()} file here or click to browse
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Supports .{packageType} files (auto-detects on drop)
                </Typography>
              </Stack>
            )}
          </Box>

          {/* Validation Errors */}
          {validationErrors.length > 0 && (
            <Alert severity="error" sx={{ mt: 2 }}>
              <Typography variant="subtitle2">Validation Errors:</Typography>
              {validationErrors.map((error, i) => (
                <Typography key={i} variant="body2">
                  • {error}
                </Typography>
              ))}
            </Alert>
          )}

          {/* Validation Warnings */}
          {validationWarnings.length > 0 && (
            <Alert severity="warning" sx={{ mt: 2 }}>
              <Typography variant="subtitle2">Warnings:</Typography>
              {validationWarnings.map((warning, i) => (
                <Typography key={i} variant="body2">
                  • {warning}
                </Typography>
              ))}
            </Alert>
          )}
        </Box>

        {/* AAB Signature Files */}
        {packageType === 'aab' && (
          <>
            <Divider sx={{ my: 3 }} />
            <Typography variant="subtitle1" gutterBottom>
              AAB Signature Files (Required)
            </Typography>
            <Stack spacing={2} sx={{ mb: 3 }}>
              {/* Signature ZIP */}
              <Box>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  Signature ZIP (from PEPK tool)
                </Typography>
                <Box
                  {...getSigZipProps()}
                  sx={{
                    border: '2px dashed',
                    borderColor: signatureZip ? 'success.main' : 'grey.400',
                    borderRadius: 2,
                    p: 2,
                    textAlign: 'center',
                    cursor: 'pointer',
                    bgcolor: 'background.paper',
                  }}
                >
                  <input {...getSigZipInput()} />
                  {signatureZip ? (
                    <Stack direction="row" spacing={1} alignItems="center" justifyContent="center">
                      <CheckCircle color="success" />
                      <Typography>{signatureZip.name}</Typography>
                    </Stack>
                  ) : (
                    <Typography variant="body2">Drop signature ZIP here</Typography>
                  )}
                </Box>
                {hasFieldError('signatureZip') && (
                  <FormHelperText error>{getFieldError('signatureZip')}</FormHelperText>
                )}
              </Box>

              {/* Certificate PEM */}
              <Box>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  Certificate PEM (upload key)
                </Typography>
                <Box
                  {...getSigPemProps()}
                  sx={{
                    border: '2px dashed',
                    borderColor: signaturePem ? 'success.main' : 'grey.400',
                    borderRadius: 2,
                    p: 2,
                    textAlign: 'center',
                    cursor: 'pointer',
                    bgcolor: 'background.paper',
                  }}
                >
                  <input {...getSigPemInput()} />
                  {signaturePem ? (
                    <Stack direction="row" spacing={1} alignItems="center" justifyContent="center">
                      <CheckCircle color="success" />
                      <Typography>{signaturePem.name}</Typography>
                    </Stack>
                  ) : (
                    <Typography variant="body2">Drop certificate PEM here</Typography>
                  )}
                </Box>
                {hasFieldError('signaturePem') && (
                  <FormHelperText error>{getFieldError('signaturePem')}</FormHelperText>
                )}
              </Box>
            </Stack>
          </>
        )}

        <Divider sx={{ my: 3 }} />

        {/* Metadata */}
        <Box sx={{ mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            2. Metadata
          </Typography>
          <Stack spacing={2}>
            <TextField
              label="Version Name"
              placeholder="1.0.0"
              value={versionName}
              onChange={(e) => setVersionName(e.target.value)}
              error={hasFieldError('versionName')}
              helperText={getFieldError('versionName') || 'SemVer format (e.g., 1.0.0, 2.5.1-beta)'}
              disabled={!metadata}
              fullWidth
            />

            <TextField
              label="Version Code"
              placeholder="1"
              type="number"
              value={versionCode}
              onChange={(e) => setVersionCode(e.target.value)}
              error={hasFieldError('versionCode')}
              helperText={getFieldError('versionCode') || 'Unique integer for this version'}
              disabled={!metadata}
              fullWidth
            />

            <FormControl fullWidth disabled={!metadata}>
              <InputLabel>Track</InputLabel>
              <Select
                value={track}
                onChange={(e) => setTrack(e.target.value as TrackType)}
                label="Track"
              >
                <MenuItem value="alpha">Alpha</MenuItem>
                <MenuItem value="beta">Beta</MenuItem>
                <MenuItem value="production">Production</MenuItem>
              </Select>
              <FormHelperText>
                Default track from settings: {settings?.rustore.defaultTrack || 'production'}
              </FormHelperText>
            </FormControl>
          </Stack>
        </Box>

        <Divider sx={{ my: 3 }} />

        {/* Changelog */}
        <Box sx={{ mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            3. Changelog (Optional)
          </Typography>
          <Stack spacing={1}>
            <TextField
              multiline
              rows={6}
              placeholder="Describe what's new in this version..."
              value={changelog}
              onChange={(e) => setChangelog(e.target.value)}
              disabled={!metadata}
              fullWidth
            />

            {settings?.llm.apiKey && (
              <Button
                variant="outlined"
                startIcon={isGeneratingChangelog ? <CircularProgress size={20} /> : <AutoIcon />}
                onClick={handleGenerateChangelog}
                disabled={!metadata || isGeneratingChangelog}
                sx={{ alignSelf: 'flex-start' }}
              >
                {isGeneratingChangelog ? 'Generating...' : 'Generate with AI'}
              </Button>
            )}
          </Stack>
        </Box>

        <Divider sx={{ my: 3 }} />

        {/* Actions */}
        <Stack direction="row" spacing={2} justifyContent="flex-end">
          <Button
            variant="outlined"
            onClick={handleClearForm}
            disabled={!selectedFile}
          >
            Clear Form
          </Button>
          <Button
            variant="contained"
            size="large"
            onClick={handleReviewAndUpload}
            disabled={!selectedFile || !metadata || validationErrors.length > 0}
            startIcon={<UploadIcon />}
          >
            Review & Upload
          </Button>
        </Stack>
      </Paper>

      {/* Dialogs */}
      <SummaryDialog
        open={summaryOpen}
        onClose={() => setSummaryOpen(false)}
        onConfirm={handleConfirmUpload}
        data={{
          apkFile: selectedFile?.name || '',
          apkSize: selectedFile ? (selectedFile.size / 1024 / 1024).toFixed(2) + ' MB' : '',
          versionName,
          versionCode,
          track,
          changelog,
          warnings: validationWarnings,
        }}
      />

      <ProgressDialog
        open={progressOpen}
        stages={progressStages}
      />

      <SuccessDialog
        open={successOpen}
        onClose={handleSuccessClose}
        data={successData}
      />

      <ErrorDialog
        open={errorOpen}
        onClose={() => setErrorOpen(false)}
        onRetry={handleConfirmUpload}
        data={errorData}
      />
    </Box>
  );
};

export default UploadForm;
