# RuStore APK Uploader - Frontend

Frontend application for RuStore APK Uploader built with React + Vite and Material-UI.

## Features

- **APK Upload Form**: Drag & drop interface for uploading APK files to RuStore
- **Automatic Validation**: APK metadata extraction and validation
- **Version Management**: Automatic version code conflict detection
- **Changelog Generation**: AI-powered changelog generation from git diff
- **Upload History**: Track all previous uploads with filtering and search
- **Settings Management**: Configure RuStore and LLM API credentials
- **Real-time Progress**: Track upload progress with detailed stages

## Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool
- **TypeScript** - Type safety
- **Material-UI (MUI)** - UI component library
- **Axios** - HTTP client
- **React Dropzone** - File upload

## Project Structure

```
client/
├── public/              # Static assets
├── src/
│   ├── components/      # React components
│   │   ├── dialogs/     # Modal dialogs
│   │   ├── Layout.tsx   # Main layout with tabs
│   │   ├── UploadForm.tsx
│   │   ├── UploadHistory.tsx
│   │   ├── Settings.tsx
│   │   └── Help.tsx
│   ├── contexts/        # React Context
│   │   └── AppContext.tsx
│   ├── services/        # API client
│   │   └── api.ts
│   ├── types/           # TypeScript types
│   │   └── api.ts
│   ├── utils/           # Utility functions
│   ├── App.tsx          # Root component
│   ├── main.tsx         # Entry point
│   └── index.css        # Global styles
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts       # Vite configuration
```

## Installation

```bash
cd client
npm install
```

## Development

Run the development server:

```bash
npm run dev
```

The app will be available at `http://localhost:3000`.

Note: Make sure the backend API is running at `http://localhost:8000` (or configure the proxy in `vite.config.ts`).

## Build

Build for production:

```bash
npm run build
```

The output will be in the `dist/` directory.

## Preview

Preview the production build:

```bash
npm run preview
```

## API Integration

The frontend communicates with the backend via REST API. See `src/types/api.ts` for TypeScript interfaces and `src/services/api.ts` for the API client implementation.

Base URL: `http://localhost:8000/api` (proxied in development)

### Key Endpoints

- `POST /apk/validate` - Validate APK file
- `POST /upload` - Upload APK to RuStore
- `GET /history` - Get upload history
- `GET /settings` - Get application settings
- `PUT /settings` - Update settings

## Component Overview

### Layout
Main application layout with header, tabs, and navigation.

### UploadForm
Form for uploading APK files with:
- Drag & drop file selection
- Metadata extraction and editing
- Track selection
- AI changelog generation
- Summary confirmation dialog

### UploadHistory
Table view of upload history with:
- Filtering by status, track, and search
- Pagination
- Detailed view dialog
- Real-time refresh

### Settings
Settings management for:
- RuStore API credentials
- LLM API configuration
- Application preferences
- Connection testing

### Help
Built-in help documentation with:
- Getting started guide
- Upload instructions
- Troubleshooting tips
- FAQ

## State Management

The app uses React Context API for global state:

- `AppContext` - Provides history, settings, notifications, and health status

## Styling

The app uses Material-UI's theming system. Customize the theme in `src/App.tsx`:

```typescript
const theme = createTheme({
  palette: {
    primary: { main: '#1976d2' },
    secondary: { main: '#dc004e' },
  },
  typography: {
    fontFamily: '"Roboto", "Helvetica", "Arial", sans-serif',
  },
});
```

## Environment Variables

No environment variables are required for the frontend. All API configuration is done through the backend settings.

## Error Handling

- API errors are caught and displayed in error dialogs
- Form validation errors are shown inline
- Toast notifications for user feedback (TODO: implement snackbar)

## Browser Support

- Chrome (recommended)
- Firefox
- Edge
- Safari

## Contributing

When adding new features:

1. Add TypeScript types in `src/types/api.ts`
2. Add API methods in `src/services/api.ts`
3. Create components in `src/components/`
4. Update Context if global state is needed
5. Add error handling and loading states
6. Test with the backend running

## License

MIT
