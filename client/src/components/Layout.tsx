import React, { useState } from 'react';
import {
  AppBar,
  Box,
  Toolbar,
  Typography,
  IconButton,
  Tab,
  Tabs,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  CircularProgress,
  Chip,
} from '@mui/material';
import {
  Settings as SettingsIcon,
  Help as HelpIcon,
  CloudUpload as CloudUploadIcon,
  History as HistoryIcon,
  Article as LogsIcon,
} from '@mui/icons-material';
import { useApp } from '../contexts/AppContext';
import Settings from './Settings';
import Help from './Help';
import ConnectionAlert from './ConnectionAlert';
import AppLogs from './AppLogs';

interface LayoutProps {
  children: React.ReactNode;
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`app-tabpanel-${index}`}
      aria-labelledby={`app-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

function a11yProps(index: number) {
  return {
    id: `app-tab-${index}`,
    'aria-controls': `app-tabpanel-${index}`,
  };
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const [currentTab, setCurrentTab] = useState(0);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const { connectionStatus } = useApp();

  const handleTabChange = (_event: React.SyntheticEvent, newValue: number) => {
    setCurrentTab(newValue);
  };

  const handleSettingsOpen = () => {
    setSettingsOpen(true);
  };

  const handleSettingsClose = () => {
    setSettingsOpen(false);
  };

  const handleHelpOpen = () => {
    setHelpOpen(true);
  };

  const handleHelpClose = () => {
    setHelpOpen(false);
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      <ConnectionAlert />
      <AppBar position="static" sx={{ zIndex: (theme) => theme.zIndex.drawer + 1 }}>
        <Toolbar variant="dense">
          <CloudUploadIcon sx={{ mr: 2 }} />
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            RuStore APK Uploader
          </Typography>
          {connectionStatus.isInitialCheck && (
            <Chip
              icon={<CircularProgress size={16} color="inherit" />}
              label="Connecting..."
              size="small"
              sx={{ mr: 2 }}
            />
          )}
          <IconButton color="inherit" onClick={handleHelpOpen} title="Help">
            <HelpIcon />
          </IconButton>
          <IconButton color="inherit" onClick={handleSettingsOpen} title="Settings">
            <SettingsIcon />
          </IconButton>
        </Toolbar>
        <Tabs
          value={currentTab}
          onChange={handleTabChange}
          aria-label="app tabs"
          sx={{ bgcolor: 'primary.dark' }}
          textColor="inherit"
          indicatorColor="secondary"
        >
          <Tab icon={<CloudUploadIcon />} label="Upload" {...a11yProps(0)} />
          <Tab icon={<HistoryIcon />} label="History" {...a11yProps(1)} />
          <Tab icon={<LogsIcon />} label="Logs" {...a11yProps(2)} />
        </Tabs>
      </AppBar>

      <Box sx={{ flexGrow: 1, overflow: 'auto', bgcolor: 'background.default' }}>
        <TabPanel value={currentTab} index={0}>
          {React.Children.toArray(children)[0]}
        </TabPanel>
        <TabPanel value={currentTab} index={1}>
          {React.Children.toArray(children)[1]}
        </TabPanel>
        <TabPanel value={currentTab} index={2}>
          <AppLogs />
        </TabPanel>
      </Box>

      <Dialog open={settingsOpen} onClose={handleSettingsClose} maxWidth="md" fullWidth>
        <DialogTitle>Settings</DialogTitle>
        <DialogContent>
          <Settings onClose={handleSettingsClose} />
        </DialogContent>
        <DialogActions>
          <Button onClick={handleSettingsClose}>Close</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={helpOpen} onClose={handleHelpClose} maxWidth="md" fullWidth>
        <DialogTitle>Help</DialogTitle>
        <DialogContent>
          <Help />
        </DialogContent>
        <DialogActions>
          <Button onClick={handleHelpClose}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default Layout;
