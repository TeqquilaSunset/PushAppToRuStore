import React, { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  TextField,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Button,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Stack,
  Alert,
  CircularProgress,
  Pagination,
} from '@mui/material';
import {
  Search as SearchIcon,
  Visibility as ViewIcon,
  FilterList as FilterIcon,
  Refresh as RefreshIcon,
  CheckCircle as SuccessIcon,
  Error as ErrorIcon,
} from '@mui/icons-material';
import { apiClient } from '../services/api';
import { useApp } from '../contexts/AppContext';
import type { UploadHistoryItem, UploadDetails } from '../types/api';

interface HistoryFilters {
  status: string;
  track: string;
  search: string;
}

const UploadHistory: React.FC = () => {
  const { history, isLoadingHistory, refreshHistory } = useApp();

  const [filters, setFilters] = useState<HistoryFilters>({
    status: 'all',
    track: 'all',
    search: '',
  });

  const [filteredHistory, setFilteredHistory] = useState<UploadHistoryItem[]>([]);
  const [selectedUpload, setSelectedUpload] = useState<UploadDetails | null>(null);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [loadingDetails, setLoadingDetails] = useState(false);

  // Pagination
  const [page, setPage] = useState(1);
  const itemsPerPage = 10;

  // Apply filters
  useEffect(() => {
    let filtered = [...history];

    // Status filter
    if (filters.status !== 'all') {
      filtered = filtered.filter(item => item.status === filters.status);
    }

    // Track filter
    if (filters.track !== 'all') {
      filtered = filtered.filter(item => item.track.toLowerCase() === filters.track.toLowerCase());
    }

    // Search filter
    if (filters.search) {
      const searchLower = filters.search.toLowerCase();
      filtered = filtered.filter(item =>
        item.version.name.toLowerCase().includes(searchLower) ||
        item.apkFile.name.toLowerCase().includes(searchLower) ||
        item.version.code.toString().includes(searchLower)
      );
    }

    // Sort by timestamp (newest first)
    filtered.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());

    setFilteredHistory(filtered);
    setPage(1); // Reset to first page when filters change
  }, [history, filters]);

  const handleFilterChange = (field: keyof HistoryFilters, value: string) => {
    setFilters(prev => ({ ...prev, [field]: value }));
  };

  const handleClearFilters = () => {
    setFilters({
      status: 'all',
      track: 'all',
      search: '',
    });
  };

  const handleViewDetails = async (uploadId: string) => {
    setLoadingDetails(true);
    setDetailsOpen(true);

    try {
      const details = await apiClient.getUploadDetails(uploadId);
      setSelectedUpload(details);
    } catch (error) {
      console.error('Failed to load upload details:', error);
    } finally {
      setLoadingDetails(false);
    }
  };

  const handleCloseDetails = () => {
    setDetailsOpen(false);
    setSelectedUpload(null);
  };

  // Format file size
  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024 * 1024) {
      return (bytes / 1024).toFixed(2) + ' KB';
    }
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  };

  // Format date
  const formatDate = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleString('ru-RU', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  // Get track color
  const getTrackColor = (track: string): 'success' | 'warning' | 'info' | 'default' => {
    switch (track.toLowerCase()) {
      case 'production':
        return 'success';
      case 'beta':
        return 'warning';
      case 'alpha':
        return 'info';
      default:
        return 'default';
    }
  };

  // Pagination
  const totalPages = Math.ceil(filteredHistory.length / itemsPerPage);
  const paginatedHistory = filteredHistory.slice(
    (page - 1) * itemsPerPage,
    page * itemsPerPage
  );

  return (
    <Box sx={{ maxWidth: 1200, mx: 'auto' }}>
      <Paper sx={{ p: 3 }}>
        <Stack spacing={3}>
          {/* Header */}
          <Stack direction="row" spacing={2} alignItems="center" justifyContent="space-between">
            <Typography variant="h5">Upload History</Typography>
            <IconButton onClick={refreshHistory} disabled={isLoadingHistory}>
              {isLoadingHistory ? <CircularProgress size={24} /> : <RefreshIcon />}
            </IconButton>
          </Stack>

          {/* Filters */}
          <Paper variant="outlined" sx={{ p: 2 }}>
            <Stack spacing={2}>
              <Stack direction="row" spacing={1} alignItems="center">
                <FilterIcon />
                <Typography variant="subtitle2">Filters</Typography>
              </Stack>

              <Stack direction="row" spacing={2} flexWrap="wrap">
                {/* Search */}
                <TextField
                  placeholder="Search by version or APK name..."
                  value={filters.search}
                  onChange={(e) => handleFilterChange('search', e.target.value)}
                  size="small"
                  sx={{ minWidth: 250, flexGrow: 1 }}
                  InputProps={{
                    startAdornment: <SearchIcon sx={{ mr: 1, color: 'text.secondary' }} />,
                  }}
                />

                {/* Status Filter */}
                <FormControl size="small" sx={{ minWidth: 150 }}>
                  <InputLabel>Status</InputLabel>
                  <Select
                    value={filters.status}
                    onChange={(e) => handleFilterChange('status', e.target.value)}
                    label="Status"
                  >
                    <MenuItem value="all">All</MenuItem>
                    <MenuItem value="success">Success</MenuItem>
                    <MenuItem value="error">Error</MenuItem>
                  </Select>
                </FormControl>

                {/* Track Filter */}
                <FormControl size="small" sx={{ minWidth: 150 }}>
                  <InputLabel>Track</InputLabel>
                  <Select
                    value={filters.track}
                    onChange={(e) => handleFilterChange('track', e.target.value)}
                    label="Track"
                  >
                    <MenuItem value="all">All</MenuItem>
                    <MenuItem value="alpha">Alpha</MenuItem>
                    <MenuItem value="beta">Beta</MenuItem>
                    <MenuItem value="production">Production</MenuItem>
                  </Select>
                </FormControl>

                {/* Clear Filters */}
                <Button
                  variant="outlined"
                  size="small"
                  onClick={handleClearFilters}
                  disabled={
                    filters.status === 'all' &&
                    filters.track === 'all' &&
                    !filters.search
                  }
                >
                  Clear
                </Button>
              </Stack>

              {/* Results count */}
              <Typography variant="body2" color="text.secondary">
                Showing {filteredHistory.length} of {history.length} uploads
              </Typography>
            </Stack>
          </Paper>

          {/* Table */}
          {filteredHistory.length === 0 ? (
            <Alert severity="info">
              {history.length === 0
                ? 'No uploads yet. Upload your first APK to see it here.'
                : 'No uploads match the current filters.'}
            </Alert>
          ) : (
            <>
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Date</TableCell>
                      <TableCell>Version</TableCell>
                      <TableCell>Track</TableCell>
                      <TableCell>APK File</TableCell>
                      <TableCell>Status</TableCell>
                      <TableCell align="right">Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {paginatedHistory.map((item) => (
                      <TableRow key={item.id} hover>
                        <TableCell>
                          <Typography variant="body2">
                            {formatDate(item.timestamp)}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Stack>
                            <Typography variant="body2" fontWeight="medium">
                              {item.version.name}
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              Code: {item.version.code}
                            </Typography>
                          </Stack>
                        </TableCell>
                        <TableCell>
                          <Chip
                            label={item.track}
                            color={getTrackColor(item.track)}
                            size="small"
                          />
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" noWrap sx={{ maxWidth: 200 }}>
                            {item.apkFile.name}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            {formatFileSize(item.apkFile.sizeBytes)}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Stack direction="row" spacing={1} alignItems="center">
                            {item.status === 'success' ? (
                              <SuccessIcon color="success" fontSize="small" />
                            ) : (
                              <ErrorIcon color="error" fontSize="small" />
                            )}
                            <Typography variant="body2">
                              {item.status === 'success' ? 'Success' : 'Error'}
                            </Typography>
                          </Stack>
                        </TableCell>
                        <TableCell align="right">
                          <IconButton
                            size="small"
                            onClick={() => handleViewDetails(item.id)}
                            color="primary"
                          >
                            <ViewIcon fontSize="small" />
                          </IconButton>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>

              {/* Pagination */}
              {totalPages > 1 && (
                <Box sx={{ display: 'flex', justifyContent: 'center' }}>
                  <Pagination
                    count={totalPages}
                    page={page}
                    onChange={(_e, value) => setPage(value)}
                    color="primary"
                  />
                </Box>
              )}
            </>
          )}
        </Stack>
      </Paper>

      {/* Details Dialog */}
      <Dialog open={detailsOpen} onClose={handleCloseDetails} maxWidth="md" fullWidth>
        <DialogTitle>Upload Details</DialogTitle>
        <DialogContent>
          {loadingDetails ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
              <CircularProgress />
            </Box>
          ) : selectedUpload ? (
            <Stack spacing={2}>
              {/* Status */}
              <Alert severity={selectedUpload.status === 'success' ? 'success' : 'error'}>
                <Typography variant="subtitle2" fontWeight="medium">
                  {selectedUpload.status === 'success' ? 'Upload Successful' : 'Upload Failed'}
                </Typography>
              </Alert>

              {/* Basic Info */}
              <Paper variant="outlined" sx={{ p: 2 }}>
                <Typography variant="subtitle2" gutterBottom>
                  Basic Information
                </Typography>
                <Stack spacing={1}>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Date & Time
                    </Typography>
                    <Typography variant="body2">
                      {formatDate(selectedUpload.timestamp)}
                    </Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      APK File
                    </Typography>
                    <Typography variant="body2">
                      {selectedUpload.apkFile.name} ({formatFileSize(selectedUpload.apkFile.sizeBytes)})
                    </Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Version
                    </Typography>
                    <Typography variant="body2">
                      {selectedUpload.version.name} (code: {selectedUpload.version.code})
                    </Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Track
                    </Typography>
                    <Chip
                      label={selectedUpload.track}
                      color={getTrackColor(selectedUpload.track)}
                      size="small"
                    />
                  </Box>
                </Stack>
              </Paper>

              {/* Changelog */}
              {selectedUpload.changelog && (
                <Paper variant="outlined" sx={{ p: 2 }}>
                  <Typography variant="subtitle2" gutterBottom>
                    Changelog
                  </Typography>
                  <Typography
                    variant="body2"
                    component="pre"
                    sx={{ whiteSpace: 'pre-wrap', fontSize: '0.875rem' }}
                  >
                    {selectedUpload.changelog}
                  </Typography>
                </Paper>
              )}

              {/* Notes */}
              {selectedUpload.notes && (
                <Paper variant="outlined" sx={{ p: 2 }}>
                  <Typography variant="subtitle2" gutterBottom>
                    Notes
                  </Typography>
                  <Typography variant="body2">
                    {selectedUpload.notes}
                  </Typography>
                </Paper>
              )}

              {/* RuStore URL */}
              {selectedUpload.rustoreUrl && (
                <Button
                  variant="outlined"
                  href={selectedUpload.rustoreUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  fullWidth
                >
                  Open in RuStore Console
                </Button>
              )}

              {/* Error Details */}
              {selectedUpload.error && (
                <Alert severity="error">
                  <Typography variant="subtitle2" gutterBottom>
                    Error Details
                  </Typography>
                  <Typography variant="body2">{selectedUpload.error.message}</Typography>
                </Alert>
              )}

              {/* API Response */}
              {selectedUpload.apiResponse && (
                <Paper variant="outlined" sx={{ p: 2 }}>
                  <Typography variant="subtitle2" gutterBottom>
                    API Response
                  </Typography>
                  <Typography
                    variant="body2"
                    component="pre"
                    sx={{ whiteSpace: 'pre-wrap', fontSize: '0.875rem' }}
                  >
                    {JSON.stringify(selectedUpload.apiResponse, null, 2)}
                  </Typography>
                </Paper>
              )}

              {/* Git Info */}
              {selectedUpload.gitInfo && (
                <Paper variant="outlined" sx={{ p: 2 }}>
                  <Typography variant="subtitle2" gutterBottom>
                    Git Information
                  </Typography>
                  <Stack spacing={1}>
                    <Box>
                      <Typography variant="caption" color="text.secondary">
                        Commit
                      </Typography>
                      <Typography variant="body2" fontFamily="monospace">
                        {selectedUpload.gitInfo.commit}
                      </Typography>
                    </Box>
                    <Box>
                      <Typography variant="caption" color="text.secondary">
                        Branch
                      </Typography>
                      <Typography variant="body2">{selectedUpload.gitInfo.branch}</Typography>
                    </Box>
                    {selectedUpload.gitInfo.tag && (
                      <Box>
                        <Typography variant="caption" color="text.secondary">
                          Tag
                        </Typography>
                        <Typography variant="body2">{selectedUpload.gitInfo.tag}</Typography>
                      </Box>
                    )}
                  </Stack>
                </Paper>
              )}
            </Stack>
          ) : null}
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseDetails}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default UploadHistory;
