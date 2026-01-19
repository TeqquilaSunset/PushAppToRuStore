import React from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Box,
  Typography,
  Stack,
  CircularProgress,
  LinearProgress,
} from '@mui/material';
import {
  CheckCircle as CheckIcon,
  RadioButtonUnchecked as PendingIcon,
  Error as ErrorIcon,
} from '@mui/icons-material';

interface ProgressDialogProps {
  open: boolean;
  stages: Array<{
    stage: string;
    status: 'pending' | 'in_progress' | 'completed' | 'error';
    message?: string;
  }>;
}

const ProgressDialog: React.FC<ProgressDialogProps> = ({ open, stages }) => {
  const completedCount = stages.filter(s => s.status === 'completed').length;
  const progress = stages.length > 0 ? (completedCount / stages.length) * 100 : 0;

  const getStatusIcon = (status: 'pending' | 'in_progress' | 'completed' | 'error') => {
    switch (status) {
      case 'pending':
        return <PendingIcon color="disabled" />;
      case 'in_progress':
        return <CircularProgress size={24} />;
      case 'completed':
        return <CheckIcon color="success" />;
      case 'error':
        return <ErrorIcon color="error" />;
    }
  };

  return (
    <Dialog open={open} maxWidth="sm" fullWidth>
      <DialogTitle>Uploading to RuStore...</DialogTitle>
      <DialogContent>
        <Stack spacing={2}>
          {/* Overall Progress */}
          <Box>
            <LinearProgress variant="determinate" value={progress} />
            <Typography variant="body2" color="text.secondary" align="center" sx={{ mt: 1 }}>
              {Math.round(progress)}% complete
            </Typography>
          </Box>

          {/* Stages */}
          <Stack spacing={1.5}>
            {stages.map((stage, index) => (
              <Stack
                key={index}
                direction="row"
                spacing={2}
                alignItems="center"
                sx={{
                  opacity: stage.status === 'pending' ? 0.5 : 1,
                  transition: 'opacity 0.3s',
                }}
              >
                <Box sx={{ minWidth: 32, display: 'flex', justifyContent: 'center' }}>
                  {getStatusIcon(stage.status)}
                </Box>
                <Box sx={{ flexGrow: 1 }}>
                  <Typography
                    variant="body1"
                    color={stage.status === 'error' ? 'error' : 'text.primary'}
                    fontWeight={stage.status === 'in_progress' ? 'medium' : 'regular'}
                  >
                    {stage.stage}
                  </Typography>
                  {stage.message && (
                    <Typography variant="body2" color="text.secondary">
                      {stage.message}
                    </Typography>
                  )}
                </Box>
              </Stack>
            ))}
          </Stack>
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Typography variant="body2" color="text.secondary">
          Please wait while we upload your APK...
        </Typography>
      </DialogActions>
    </Dialog>
  );
};

export default ProgressDialog;
