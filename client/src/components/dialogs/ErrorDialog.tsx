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
  Alert,
  Paper,
} from '@mui/material';
import {
  Error as ErrorIcon,
  Refresh as RetryIcon,
} from '@mui/icons-material';

interface ErrorDialogProps {
  open: boolean;
  onClose: () => void;
  onRetry: () => void;
  data: {
    message: string;
    details: string;
    suggestion: string;
  } | null;
}

const ErrorDialog: React.FC<ErrorDialogProps> = ({ open, onClose, onRetry, data }) => {
  if (!data) return null;

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>
        <Stack direction="row" spacing={1} alignItems="center">
          <ErrorIcon color="error" sx={{ fontSize: 32 }} />
          <Typography variant="h5" component="span">
            Upload Failed
          </Typography>
        </Stack>
      </DialogTitle>
      <DialogContent>
        <Stack spacing={2}>
          <Alert severity="error">
            <Typography variant="body1" fontWeight="medium">
              {data.message}
            </Typography>
          </Alert>

          {data.details && (
            <Paper variant="outlined" sx={{ p: 2, bgcolor: 'background.default' }}>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                Details
              </Typography>
              <Typography variant="body2" component="pre" sx={{ whiteSpace: 'pre-wrap', fontSize: '0.875rem' }}>
                {data.details}
              </Typography>
            </Paper>
          )}

          {data.suggestion && (
            <Box>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                What to do
              </Typography>
              <Typography variant="body2">
                {data.suggestion}
              </Typography>
            </Box>
          )}
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose} color="inherit">
          Close
        </Button>
        <Button onClick={onRetry} variant="contained" startIcon={<RetryIcon />} autoFocus>
          Retry
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default ErrorDialog;
