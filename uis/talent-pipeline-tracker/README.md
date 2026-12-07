# HealthCore Talent Pipeline Tracker

A modern recruitment management application for HealthCore Digital's People & Talent department. This application replaces spreadsheet-based candidate management with a centralized, professional interface for tracking and managing recruitment processes.

## Features

✅ **Candidate List** - View all candidates with key information at a glance
✅ **Search & Filter** - Find candidates by name/email and filter by status and stage
✅ **Candidate Details** - Access complete candidate profiles with contact and professional information
✅ **Status & Stage Management** - Update recruitment status and stage without page reloads
✅ **Internal Notes** - Add, view, and delete internal notes for each candidate
✅ **Candidate Registration** - Register new candidates through a guided form
✅ **Candidate Editing** - Update existing candidate information
✅ **Real-time Feedback** - Loading, success, and error states for all operations

## Technology Stack

- **Framework:** Next.js 15 (App Router)
- **Language:** TypeScript
- **Styling:** CSS3
- **State Management:** React Hooks (useState, useEffect)
- **API:** Native Fetch API with async/await
- **Backend:** External REST API (4Geeks Playground)

## Project Structure

```
talent-pipeline-tracker/
├── app/
│   ├── layout.tsx              # Root layout with header
│   ├── page.tsx                # Candidate list page
│   ├── globals.css             # Global styles
│   └── candidates/
│       └── [id]/
│           └── page.tsx        # Candidate detail and edit page
├── components/
│   ├── StateMessages.tsx       # Loading, error, empty states
│   ├── CandidateFilters.tsx   # Search and filter toolbar
│   ├── CandidateList.tsx      # Candidate table
│   ├── CandidateForm.tsx      # Registration and edit form
│   ├── CandidateNotes.tsx     # Notes management
│   └── StatusStageControl.tsx # Status and stage selectors
├── services/
│   ├── api.ts                 # API service layer
│   └── utils.ts               # Utility functions and label mappings
├── types/
│   └── candidate.ts           # TypeScript type definitions
├── .env.local                 # Environment configuration
└── package.json               # Project dependencies
```

## Setup and Installation

### Prerequisites
- Node.js 22+
- npm or compatible package manager

### Installation

1. Navigate to the project directory:
   ```bash
   cd uis/talent-pipeline-tracker
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Configure environment variables:
   ```bash
   cp .env.example .env.local
   ```
   The default API base URL is already configured.

### Running the Application

Start the development server:
```bash
npm run dev -- --hostname 0.0.0.0
```

The application will be available at:
- **Local:** http://localhost:3000
- **GitHub Codespaces:** Use the port forwarding URL provided by Codespaces

### Building for Production

```bash
npm run build
npm start
```

## API Integration

The application uses the 4Geeks Playground REST API:

**Base URL:** `https://playground.4geeks.com/tracker/api/v1`

### Endpoints Used

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/records` | Fetch candidates with optional filters |
| GET | `/records/:id` | Get a single candidate's details |
| POST | `/records` | Register a new candidate |
| PUT | `/records/:id` | Update all candidate fields |
| PATCH | `/records/:id` | Update status or stage only |
| GET | `/records/:id/notes` | Retrieve candidate notes |
| POST | `/records/:id/notes` | Add a note to a candidate |
| DELETE | `/records/:id/notes/:note_id` | Delete a note |

### API Response Schema

**Candidate Object:**
```typescript
{
  id: string;
  full_name: string;
  email: string;
  phone: string;
  position: string;
  linkedin_url: string | null;
  cv_url: string | null;
  status: "received" | "in_progress" | "selected" | "discarded";
  stage: "pending" | "review" | "personal_interview" | "technical_interview" | "offer_presented";
  experience_years: number;
  notes_count: number;
  applied_at: string;
  updated_at: string;
}
```

**Note Object:**
```typescript
{
  id: string;
  content: string;
  created_at?: string;
  updated_at?: string;
}
```

## Usage Guide

### Viewing Candidates

1. The home page (`/`) displays all candidates in a table
2. Each row shows: Name, Email, Position, Status, Stage
3. Click "View Details" to open the candidate's detail page

### Searching Candidates

1. Enter a name or email in the search field
2. Results update automatically without page reload
3. Search works across the full name and email fields

### Filtering Candidates

1. Use the "Status" dropdown to filter by recruitment status
2. Use the "Stage" dropdown to filter by recruitment stage
3. Both filters can be used together
4. Click "Clear Filters" to remove all active filters

### Viewing Candidate Details

1. Click "View Details" on any candidate in the list
2. The detail page shows:
   - Contact information (email, phone)
   - Professional information (experience, LinkedIn, CV links)
   - Application details (applied date, last updated)
   - Current status and stage
   - Internal notes

### Updating Status or Stage

1. On the candidate detail page, locate the status or stage selector
2. Select a new value from the dropdown
3. The update is submitted immediately without page reload
4. A success message confirms the update

**Available Status Values:**
- Received
- In progress
- Selected
- Discarded

**Available Stage Values:**
- Pending review
- Under review
- Personal interview
- Technical interview
- Offer presented

### Managing Internal Notes

1. Scroll to the "Internal Notes" section on the detail page
2. Write a note in the textarea
3. Click "Add Note" to save
4. Existing notes appear below with timestamps
5. Click "Delete" on any note with confirmation

### Registering a New Candidate

1. Click the "+ New Candidate" button on the home page
2. Fill in all required fields:
   - Full Name
   - Email
   - Phone
   - Position Applied For
   - Years of Experience
3. Optionally add:
   - LinkedIn Profile URL
   - CV/Resume URL
4. Click "Register Candidate"
5. After successful submission, you'll be redirected to the candidate's detail page

### Editing a Candidate

1. On the candidate detail page, click "Edit Candidate"
2. Update any fields as needed
3. Click "Update Candidate"
4. The page will return to the detail view after success

## TypeScript Types

The application uses comprehensive TypeScript types defined in `types/candidate.ts`:

- **Candidate** - Full candidate object from API
- **CandidateStatus** - Union type of status values
- **CandidateStage** - Union type of stage values
- **CandidateNote** - Note object structure
- **CreateCandidatePayload** - Required fields for registration
- **UpdateCandidatePayload** - Fields for updating candidate
- **PatchCandidatePayload** - Fields for patching status/stage
- **CandidateFilters** - Filter parameters for queries

## State Management

The application uses React Hooks for state management:

- **useState** - Component-level state for form data, loading states, errors
- **useEffect** - Fetching data on component mount and URL parameter changes
- **useSearchParams** - Reading and managing filter parameters from URL
- **useRouter** - Navigation between pages
- **useParams** - Accessing dynamic route parameters

## Error Handling

All API requests include comprehensive error handling:

1. **Network Errors** - Displays user-friendly error messages
2. **HTTP Errors** - Parses error details from API responses
3. **Validation Errors** - Form validation with field-specific messages
4. **Unexpected Responses** - Handles empty or malformed responses

Each error state includes a "Retry" button for user recovery.

## Development Notes

### Adding a New Feature

1. Create TypeScript types for new data structures
2. Add API service methods in `services/api.ts`
3. Create UI components in `components/`
4. Update types in `types/candidate.ts` if needed
5. Add utility functions to `services/utils.ts` as needed

### Code Style

- Use TypeScript for type safety
- Prefer functional components with hooks
- Keep components small and focused
- Use descriptive variable and function names
- Add comments for complex logic only

### Testing

Currently, the application focuses on functionality and usability. Test the following:

1. **Search** - Verify search works with partial names and emails
2. **Filters** - Test status, stage, and combined filters
3. **CRUD Operations** - Create, read, update, delete candidates and notes
4. **Navigation** - Verify URL parameters persist when navigating back
5. **Error States** - Test with network disabled or invalid inputs
6. **Responsive Design** - Test on mobile, tablet, and desktop screens

## Browser Compatibility

The application uses modern browser features and is tested on:
- Chrome/Chromium 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Performance Considerations

- Candidates are fetched on every URL parameter change
- Notes are fetched when viewing candidate details
- API requests include proper error handling and loading states
- CSS is minimal to reduce bundle size
- No unnecessary re-renders with proper hook dependencies

## Security

- API credentials are not stored in the application
- Sensitive candidate information is not logged to console
- Form inputs are validated before submission
- URLs are validated for LinkedIn and CV links
- Delete operations require user confirmation

## Accessibility

The application aims for WCAG 2.1 Level AA compliance:
- Semantic HTML structure
- Form labels properly associated with inputs
- Color contrast meets accessibility standards
- Keyboard navigation supported
- Loading states and error messages are clear

## Known Limitations

1. No authentication/authorization (backend provides access control)
2. No data export or reporting features
3. No bulk operations on candidates
4. Notes are not searchable
5. No duplicate candidate detection

## Future Enhancements

Potential improvements for future versions:
- Advanced filtering with date ranges
- Candidate activity timeline
- Email notifications for status changes
- Bulk import from CSV
- Custom fields per company
- Advanced search with query syntax
- Notes search and filtering
- Role-based access control
- Audit logging for changes

## Troubleshooting

### Cannot connect to API
- Verify `NEXT_PUBLIC_API_BASE_URL` in `.env.local`
- Check CORS settings if running locally
- Ensure the API server is accessible and running

### Form validation not working
- Clear browser cache and reload
- Check browser console for JavaScript errors
- Verify all required fields are filled

### Candidates not updating
- Check network tab in browser developer tools
- Verify API responses in network tab
- Confirm status/stage values are valid

### Port already in use
- Change the port with `--port 3001` flag
- Or kill the process using port 3000

## Support

For issues or questions about the application, refer to:
- API Documentation: https://playground.4geeks.com/tracker/api/v1/docs
- Project Briefing: See `pipeline_tracker_briefing.md`
- Code Comments: See inline comments in components and services

## License

This project is part of the 4Geeks Academy AI Engineering Track.
