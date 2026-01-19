import React from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Box,
  Typography,
  Stack,
  Divider,
  Chip,
  Alert,
  Paper,
} from '@mui/material';

interface SummaryDialogProps {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void;
  data: {
    apkFile: string;
    apkSize: string;
    versionName: string;
    versionCode: string;
    track: string;
    changelog: string;
    warnings: string[];
  };
}

const SummaryDialog: React.FC<SummaryDialogProps> = ({
  open,
  onClose,
  onConfirm,
  data,
}) => {
  const changelogPreview = data.changelog
    ? data.changelog.split('\n').slice(0, 3)
    : ['No changelog provided'];

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>Ready to Upload</DialogTitle>
      <DialogContent>
        <Stack spacing={2}>
          {/* Warnings */}
          {data.warnings.length > 0 && (
            <Alert severity="warning">
              <Typography variant="subtitle2">Please review the warnings:</Typography>
              {data.warnings.map((warning, i) => (
                <Typography key={i} variant="body2">
                  • {warning}
                </Typography>
              ))}
            </Alert>
          )}

          {/* Summary */}
          <Paper variant="outlined" sx={{ p: 2 }}>
            <Stack spacing={2}>
              <Box>
                <Typography variant="subtitle2" color="text.secondary">
                  APK File
                </Typography>
                <Typography variant="body1">
                  {data.apkFile} ({data.apkSize})
                </Typography>
              </Box>

              <Divider />

              <Box>
                <Typography variant="subtitle2" color="text.secondary">
                  Version
                </Typography>
                <Typography variant="body1">
                  {data.versionName} (code: {data.versionCode})
                </Typography>
              </Box>

              <Divider />

              <Box>
                <Typography variant="subtitle2" color="text.secondary">
                  Track
                </Typography>
                <Chip
                  label={data.track.charAt(0).toUpperCase() + data.track.slice(1)}
                  color={data.track === 'production' ? 'error' : data.track === 'beta' ? 'warning' : 'info'}
                  size="small"
                />
              </Box>

              <Divider />

              <Box>
                <Typography variant="subtitle2" color="text.secondary">
                  Changelog Preview
                </Typography>
                <Box
                  sx={{
                    bgcolor: 'background.default',
                    p: 1.5,
                    borderRadius: 1,
                    fontFamily: 'monospace',
                    fontSize: '0.875rem',
                  }}
                >
                  {changelogPreview.map((line, i) => (
                    <Typography key={i} variant="body2" component="div">
                      {line}
                    </Typography>
                  ))}
                  {data.changelog.split('\n').length > 3 && (
                    <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                      ... and {data.changelog.split('\n').length - 3} more lines
                    </Typography>
                  )}
                </Box>
              </Box>
            </Stack>
          </Paper>

          <Alert severity="info">
            <Typography variant="body2">
              Click "Upload to RuStore" to start the upload process. You can cancel by clicking "Cancel".
            </Typography>
          </Alert>
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose} color="inherit">
          Cancel
        </Button>
        <Button onClick={onConfirm} variant="contained" autoFocus>
          Upload to RuStore
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default SummaryDialog;
