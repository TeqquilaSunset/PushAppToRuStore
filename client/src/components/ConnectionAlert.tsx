import React from 'react';
import {
  Alert,
  AlertTitle,
  Box,
  Button,
  Collapse,
  IconButton,
  Typography,
} from '@mui/material';
import {
  Close as CloseIcon,
  WifiOff as DisconnectedIcon,
  CheckCircle as ConnectedIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material';
import { useApp } from '../contexts/AppContext';

const ConnectionAlert: React.FC = () => {
  const { connectionStatus, checkHealth } = useApp();
  const [open, setOpen] = React.useState(true);

  const formatTime = (date: Date | null): string => {
    if (!date) return '';
    return date.toLocaleTimeString('ru-RU', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  };

  const handleRetry = () => {
    checkHealth();
  };

  const handleClose = () => {
    setOpen(false);
  };

  // Don't show alert during initial check
  if (connectionStatus.isInitialCheck) {
    return null;
  }

  // Don't show anything if connected
  if (connectionStatus.connected) {
    return (
      <Box
        sx={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          zIndex: 9999,
          display: 'flex',
          justifyContent: 'center',
          pointerEvents: 'none',
        }}
      >
        <Collapse in={open} sx={{ pointerEvents: 'auto' }}>
          <Alert
            severity="success"
            icon={<ConnectedIcon fontSize="inherit" />}
            variant="filled"
            sx={{
              borderRadius: 0,
              '& .MuiAlert-message': {
                display: 'flex',
                alignItems: 'center',
                gap: 1,
              },
            }}
            action={
              <IconButton
                aria-label="close"
                color="inherit"
                size="small"
                onClick={handleClose}
              >
                <CloseIcon fontSize="inherit" />
              </IconButton>
            }
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Typography variant="body2">
                {connectionStatus.message}
              </Typography>
              <Typography variant="caption" sx={{ opacity: 0.8 }}>
                Last check: {formatTime(connectionStatus.lastCheck)}
              </Typography>
            </Box>
          </Alert>
        </Collapse>
      </Box>
    );
  }

  return (
    <Box
      sx={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        zIndex: 9999,
        display: 'flex',
        justifyContent: 'center',
        pointerEvents: 'none',
      }}
    >
      <Collapse in={open} sx={{ pointerEvents: 'auto', width: '100%' }}>
        <Alert
          severity="error"
          icon={<DisconnectedIcon fontSize="inherit" />}
          variant="filled"
          sx={{
            borderRadius: 0,
            '& .MuiAlert-message': {
              width: '100%',
            },
          }}
          action={
            <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
              <Button
                color="inherit"
                size="small"
                startIcon={<RefreshIcon />}
                onClick={handleRetry}
              >
                Retry
              </Button>
              <IconButton
                aria-label="close"
                color="inherit"
                size="small"
                onClick={handleClose}
              >
                <CloseIcon fontSize="inherit" />
              </IconButton>
            </Box>
          }
        >
          <AlertTitle>Server Connection Lost</AlertTitle>
          <Box>
            <Typography variant="body2" sx={{ mb: 0.5 }}>
              {connectionStatus.message}
            </Typography>
            <Typography variant="caption" sx={{ opacity: 0.9, display: 'block', mb: 0.5 }}>
              Make sure the backend server is running on http://localhost:8000
            </Typography>
            <Typography variant="caption" sx={{ opacity: 0.9 }}>
              Last check: {formatTime(connectionStatus.lastCheck)}
              {' • '}Auto-retrying every 30 seconds
            </Typography>
          </Box>
        </Alert>
      </Collapse>
    </Box>
  );
};

export default ConnectionAlert;
