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
  Chip,
} from '@mui/material';
import {
  CheckCircle as CheckIcon,
  OpenInNew as OpenIcon,
} from '@mui/icons-material';

interface SuccessDialogProps {
  open: boolean;
  onClose: () => void;
  data: {
    rustoreUrl: string;
    version: string;
    track: string;
  } | null;
}

const SuccessDialog: React.FC<SuccessDialogProps> = ({ open, onClose, data }) => {
  if (!data) return null;

  const handleOpenRuStore = () => {
    window.open(data.rustoreUrl, '_blank');
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>
        <Stack direction="row" spacing={1} alignItems="center">
          <CheckIcon color="success" sx={{ fontSize: 32 }} />
          <Typography variant="h5" component="span">
            Upload Successful!
          </Typography>
        </Stack>
      </DialogTitle>
      <DialogContent>
        <Stack spacing={2}>
          <Alert severity="success" sx={{ mt: 1 }}>
            <Typography variant="body1">
              Your APK has been successfully uploaded to RuStore
            </Typography>
          </Alert>

          <Box>
            <Typography variant="subtitle2" color="text.secondary">
              Version
            </Typography>
            <Typography variant="body1" fontWeight="medium">
              {data.version}
            </Typography>
          </Box>

          <Box>
            <Typography variant="subtitle2" color="text.secondary">
              Track
            </Typography>
            <Chip
              label={data.track}
              color={data.track === 'Production' ? 'success' : 'default'}
              size="small"
            />
          </Box>

          <Box>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              RuStore Console
            </Typography>
            <Button
              variant="outlined"
              startIcon={<OpenIcon />}
              onClick={handleOpenRuStore}
              fullWidth
            >
              Open in RuStore Console
            </Button>
          </Box>
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose} variant="contained" autoFocus>
          OK
        </Button>
      </DialogActions>
    </Dialog>
  );
};

// Import Alert component separately
import { Alert } from '@mui/material';

export default SuccessDialog;
