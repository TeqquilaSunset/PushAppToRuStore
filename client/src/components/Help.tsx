import React, { useEffect } from 'react';
import {
  Box,
  Stack,
  Typography,
  Paper,
  Divider,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Link,
  CircularProgress,
  Alert,
} from '@mui/material';
import {
  ExpandMore as ExpandMoreIcon,
  RocketLaunch as RocketIcon,
  Upload as UploadIcon,
  BugReport as BugIcon,
  Description as DocsIcon,
  Info as InfoIcon,
} from '@mui/icons-material';
import { apiClient } from '../services/api';

const Help: React.FC = () => {
  const [appInfo, setAppInfo] = React.useState<{
    name: string;
    version: string;
    buildDate: string;
    license: string;
    repository: string;
  } | null>(null);
  const [loadingInfo, setLoadingInfo] = React.useState(false);

  useEffect(() => {
    const fetchAppInfo = async () => {
      setLoadingInfo(true);
      try {
        const info = await apiClient.getAppInfo();
        setAppInfo(info);
      } catch (error) {
        console.error('Failed to fetch app info:', error);
      } finally {
        setLoadingInfo(false);
      }
    };

    fetchAppInfo();
  }, []);
  return (
    <Stack spacing={3}>
      {/* Getting Started */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Stack direction="row" spacing={1} alignItems="center" mb={2}>
          <RocketIcon color="primary" />
          <Typography variant="h6">Getting Started</Typography>
        </Stack>
        <Stack spacing={2}>
          <Typography variant="body2">
            Welcome to RuStore APK Uploader! This tool helps you automate the process of uploading
            Android APK files to RuStore Console.
          </Typography>
          <Typography variant="body2">
            <strong>Prerequisites:</strong>
          </Typography>
          <Box component="ul" sx={{ pl: 2, m: 0 }}>
            <li>RuStore API credentials (Private Key, Key ID, App Package Name)</li>
            <li>Built APK file ready for distribution</li>
            <li>(Optional) OpenAI-compatible API for changelog generation</li>
          </Box>
          <Typography variant="body2">
            <strong>First Time Setup:</strong>
          </Typography>
          <Box component="ol" sx={{ pl: 2, m: 0 }}>
            <li>Open RuStore Console → API RuStore</li>
            <li>Copy your Key ID and Private Key from the API keys table</li>
            <li>Click the Settings icon in the app header</li>
            <li>Enter your RuStore credentials (Private Key, Key ID, Package Name)</li>
            <li>Click "Test Connection" to verify your credentials</li>
            <li>Click "Save Settings"</li>
          </Box>
          <Alert severity="info" sx={{ mt: 2 }}>
            <Typography variant="body2">
              <strong>Important:</strong> The Private Key is shown only once in RuStore Console.
              Save it securely!
            </Typography>
          </Alert>
        </Stack>
      </Paper>

      <Divider />

      {/* How to Upload APK */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Stack direction="row" spacing={1} alignItems="center" mb={2}>
          <UploadIcon color="primary" />
          <Typography variant="h6">How to Upload APK</Typography>
        </Stack>
        <Stack spacing={2}>
          <Typography variant="body2">
            Follow these steps to upload your APK to RuStore:
          </Typography>
          <Box component="ol" sx={{ pl: 2, m: 0 }}>
            <li>
              <strong>Select APK File:</strong> Click the drop zone or drag & drop your .apk file.
              The app will automatically validate the file and extract metadata.
            </li>
            <li>
              <strong>Review Metadata:</strong> Check the version name and code extracted from the APK.
              You can edit them if needed.
            </li>
            <li>
              <strong>Choose Track:</strong> Select the distribution track (Alpha, Beta, or Production).
            </li>
            <li>
              <strong>Add Changelog (Optional):</strong> Describe what's new in this version.
              Click "Generate with AI" to auto-generate from git diff (requires LLM configuration).
            </li>
            <li>
              <strong>Review & Upload:</strong> Click the "Review & Upload" button to see a summary,
              then confirm to start the upload process.
            </li>
            <li>
              <strong>Track Progress:</strong> Watch the real-time progress of your upload.
            </li>
            <li>
              <strong>Success:</strong> Once uploaded, click the link to view your APK in RuStore Console.
            </li>
          </Box>
        </Stack>
      </Paper>

      <Divider />

      {/* Troubleshooting */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Stack direction="row" spacing={1} alignItems="center" mb={2}>
          <BugIcon color="primary" />
          <Typography variant="h6">Troubleshooting</Typography>
        </Stack>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">Upload fails with "Authentication failed"</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              This error indicates invalid API credentials. Go to Settings and verify:
            </Typography>
            <Box component="ul" sx={{ pl: 2 }}>
              <li><strong>Private Key</strong> - Must include BEGIN/END RSA PRIVATE KEY markers</li>
              <li><strong>Key ID</strong> - Must match the ID from RuStore Console API keys table</li>
              <li><strong>Package Name</strong> - Must be your app's package name (e.g., com.example.app)</li>
            </Box>
            <Typography variant="body2" sx={{ mt: 1 }}>
              Click "Test Connection" to confirm your credentials work.
            </Typography>
          </AccordionDetails>
        </Accordion>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">Where do I get RuStore API credentials?</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              To get your RuStore API credentials:
            </Typography>
            <Box component="ol" sx={{ pl: 2 }}>
              <li>Login to <Link href="https://console.rustore.ru" target="_blank">RuStore Console</Link></li>
              <li>Navigate to <strong>API RuStore</strong> section</li>
              <li>Find your API key in the table (or create a new one)</li>
              <li>Copy the <strong>Key ID</strong> (visible in table)</li>
              <li>Copy the <strong>Private Key</strong> (shown only once!)</li>
            </Box>
            <Typography variant="body2" sx={{ mt: 1 }}>
              See <Link href="https://www.rustore.ru/help/work-with-rustore-api" target="_blank">RuStore API Documentation</Link> for details.
            </Typography>
          </AccordionDetails>
        </Accordion>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">JWE token generation fails</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              Possible causes:
            </Typography>
            <Box component="ul" sx={{ pl: 2 }}>
              <li>System time is off by more than 60 seconds (sync your clock)</li>
              <li>Private key format is incorrect or incomplete</li>
              <li>Key ID doesn't match the key used for signature</li>
            </Box>
          </AccordionDetails>
        </Accordion>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">Version conflict error</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              This happens when the versionCode already exists in RuStore. Increment the version code
              in your APK's build.gradle or manually edit it in the upload form.
            </Typography>
          </AccordionDetails>
        </Accordion>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">APK validation fails</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              Make sure you're uploading a valid APK file. Common issues:
            </Typography>
            <Box component="ul" sx={{ pl: 2 }}>
              <li>File is not a valid APK format</li>
              <li>APK is not signed</li>
              <li>APK exceeds size limit (usually 100MB or 200MB)</li>
            </Box>
          </AccordionDetails>
        </Accordion>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">Changelog generation doesn't work</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              Make sure:
            </Typography>
            <Box component="ul" sx={{ pl: 2 }}>
              <li>LLM API credentials are configured in Settings</li>
              <li>Your git repository is accessible from the APK location</li>
              <li>The API endpoint is reachable (test connection in Settings)</li>
            </Box>
          </AccordionDetails>
        </Accordion>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">Can't see upload history</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              Upload history is stored locally. If it's empty, you haven't uploaded any APKs yet.
              If you expect to see previous uploads, check the "History" tab and verify your filters.
            </Typography>
          </AccordionDetails>
        </Accordion>
      </Paper>

      <Divider />

      {/* FAQ */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Typography variant="h6" gutterBottom>
          Frequently Asked Questions
        </Typography>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">What tracks are available?</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              RuStore supports three distribution tracks:
            </Typography>
            <Box component="ul" sx={{ pl: 2 }}>
              <li><strong>Alpha:</strong> Early testing, limited audience</li>
              <li><strong>Beta:</strong> Public beta testing</li>
              <li><strong>Production:</strong> Release to all users</li>
            </Box>
          </AccordionDetails>
        </Accordion>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">Can I upload multiple APKs at once?</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              Currently, only one APK can be uploaded at a time. Batch upload support is planned for a
              future release.
            </Typography>
          </AccordionDetails>
        </Accordion>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">Is my data secure?</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              Yes. The application runs locally on your machine. API keys are stored in a .env file
              and are never sent anywhere except to the official RuStore API. No data is collected or
              sent to third parties.
            </Typography>
          </AccordionDetails>
        </Accordion>

        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography variant="subtitle2">How is changelog generated?</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">
              If you configure an OpenAI-compatible API, the app will analyze git diff between your
              current version and the previous one. It sends the diff to an LLM which generates a
              structured changelog. You can always edit the generated text before uploading.
            </Typography>
          </AccordionDetails>
        </Accordion>
      </Paper>

      <Divider />

      {/* Application Logs */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Stack direction="row" spacing={1} alignItems="center" mb={2}>
          <DocsIcon color="primary" />
          <Typography variant="h6">Application Logs</Typography>
        </Stack>
        <Stack spacing={1}>
          <Typography variant="body2">
            View detailed application logs in the "Logs" tab. Logs include:
          </Typography>
          <Box component="ul" sx={{ pl: 2, m: 0 }}>
            <li>API requests and responses</li>
            <li>Upload operations</li>
            <li>Error messages with stack traces</li>
            <li>System events</li>
          </Box>
          <Typography variant="body2">
            Logs are stored in <code>app.log</code> on the server and can be filtered by level
            (DEBUG, INFO, WARNING, ERROR) and searched by keywords.
          </Typography>
        </Stack>
      </Paper>

      <Divider />

      {/* API Documentation */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Stack direction="row" spacing={1} alignItems="center" mb={2}>
          <DocsIcon color="primary" />
          <Typography variant="h6">API Documentation</Typography>
        </Stack>
        <Stack spacing={1}>
          <Typography variant="body2">
            For detailed information about RuStore Console API, visit the official documentation:
          </Typography>
          <Link
            href="https://www.rustore.ru/help/sdk"
            target="_blank"
            rel="noopener noreferrer"
            underline="hover"
          >
            RuStore Developer Documentation
          </Link>
        </Stack>
      </Paper>

      <Divider />

      {/* About */}
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Stack direction="row" spacing={1} alignItems="center" mb={2}>
          <InfoIcon color="primary" />
          <Typography variant="h6">About</Typography>
        </Stack>
        <Stack spacing={1}>
          {loadingInfo ? (
            <Stack direction="row" spacing={1} alignItems="center">
              <CircularProgress size={20} />
              <Typography variant="body2" color="text.secondary">
                Loading application information...
              </Typography>
            </Stack>
          ) : appInfo ? (
            <>
              <Typography variant="body2">
                <strong>{appInfo.name}</strong>
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Version: {appInfo.version}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Build Date: {new Date(appInfo.buildDate).toLocaleDateString()}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                License: {appInfo.license}
              </Typography>
              {appInfo.repository && (
                <Link
                  href={appInfo.repository}
                  target="_blank"
                  rel="noopener noreferrer"
                  underline="hover"
                >
                  View on GitHub
                </Link>
              )}
            </>
          ) : (
            <>
              <Typography variant="body2">
                <strong>RuStore APK Uploader</strong>
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Unable to load application information
              </Typography>
            </>
          )}
          <Typography variant="body2">
            An open-source tool for automating APK uploads to RuStore Console.
          </Typography>
        </Stack>
      </Paper>
    </Stack>
  );
};

export default Help;
