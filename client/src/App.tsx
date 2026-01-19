import { ThemeProvider, createTheme, CssBaseline } from '@mui/material';
import { AppProvider } from './contexts/AppContext';
import Layout from './components/Layout';
import UploadForm from './components/UploadForm';
import UploadHistory from './components/UploadHistory';

const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
    background: {
      default: '#f5f5f5',
      paper: '#ffffff',
    },
  },
  typography: {
    fontFamily: '"Roboto", "Helvetica", "Arial", sans-serif',
  },
});

function AppContent() {
  return (
    <Layout>
      <UploadForm />
      <UploadHistory />
    </Layout>
  );
}

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <AppProvider>
        <AppContent />
      </AppProvider>
    </ThemeProvider>
  );
}

export default App;
