# HealthCore Talent Pipeline Tracker - Quick Start Guide

## 🚀 Getting Started (5 minutes)

### 1. Navigate to Project
```bash
cd uis/talent-pipeline-tracker
```

### 2. Install Dependencies
```bash
npm install
```

### 3. Start Development Server
```bash
npm run dev
```

**Output:** Server running at `http://localhost:3000`

### 4. Open in Browser
- **Local:** http://localhost:3000
- **GitHub Codespaces:** Use forwarded port URL

## ✨ What You Can Do

### View Candidates
1. Home page loads with list of all Executive Assistant candidates
2. See Name, Email, Position, Status, Stage columns
3. Status and Stage shown as colored badges

### Search Candidates
1. Type a name or email in the search box
2. Results update instantly (no page reload)
3. Clear search to see all candidates

### Filter Candidates
1. Use Status dropdown (Received, In progress, Selected, Discarded)
2. Use Stage dropdown (Pending review, Under review, Personal interview, etc.)
3. Combine both filters
4. Click "Clear Filters" to reset

### View Candidate Details
1. Click "View Details" on any candidate
2. See complete profile:
   - Contact info (email with mailto, phone with tel links)
   - Professional info (experience, LinkedIn, CV links)
   - Application dates
   - Current status and stage
   - Internal notes

### Update Status or Stage
1. On detail page, use Status or Stage dropdown
2. Select new value
3. Update happens instantly
4. See success message
5. No page reload needed

### Add Internal Notes
1. Scroll to "Internal Notes" section
2. Write a note in textarea
3. Click "Add Note"
4. Note appears immediately with timestamp
5. Notes persist for future reference

### Delete a Note
1. Click "Delete" button on the note
2. Confirm deletion
3. Note is removed immediately

### Register New Candidate
1. Click "+ New Candidate" button
2. Fill form:
   - Full Name (required)
   - Email (required, must be valid format)
   - Phone (required)
   - Position Applied For (required)
   - Years of Experience (required)
   - LinkedIn URL (optional)
   - CV URL (optional)
3. Click "Register Candidate"
4. Redirected to new candidate's detail page

### Edit Candidate
1. On candidate detail page, click "Edit Candidate"
2. Form shows current information
3. Update any fields
4. Click "Update Candidate"
5. Returns to detail view on success

## 🛠️ Build & Production

### Build for Production
```bash
npm run build
```

### Start Production Server
```bash
npm start
```

## 📁 Project Structure

```
app/              - Next.js app pages
  layout.tsx      - Root layout with header
  page.tsx        - Candidate list
  globals.css     - Styling
  candidates/[id]/page.tsx  - Detail page

components/       - React components
  CandidateList.tsx         - Candidate table
  CandidateForm.tsx         - Registration/edit form
  CandidateNotes.tsx        - Notes management
  StatusStageControl.tsx    - Status/stage selectors
  CandidateFilters.tsx      - Search/filter controls
  StateMessages.tsx         - Loading/error/empty states

services/
  api.ts          - API client functions
  utils.ts        - Utility functions & label mappings

types/
  candidate.ts    - TypeScript type definitions
```

## 🔧 Configuration

Edit `.env.local` to change API settings:
```env
NEXT_PUBLIC_API_BASE_URL=https://playground.4geeks.com/tracker/api/v1
```

## 📊 API Information

**Base URL:** `https://playground.4geeks.com/tracker/api/v1`

**Key Endpoints:**
- GET `/records` - List candidates
- GET `/records/:id` - Get candidate
- POST `/records` - Create candidate
- PUT `/records/:id` - Update candidate
- PATCH `/records/:id` - Update status/stage
- GET `/records/:id/notes` - Get notes
- POST `/records/:id/notes` - Add note
- DELETE `/records/:id/notes/:note_id` - Delete note

**API Docs:** https://playground.4geeks.com/tracker/api/v1/docs

## 🐛 Troubleshooting

### "Cannot load candidates"
- Check API base URL in `.env.local`
- Verify API server is accessible
- Check browser network tab for errors

### "Port 3000 already in use"
- Kill process: `lsof -ti:3000 | xargs kill -9`
- Or use different port: modify start command

### "Form validation errors"
- Ensure email format is valid (user@domain.com)
- URLs must start with http/https
- All required fields (marked with *) must be filled

### "Build fails"
- Delete `.next` folder: `rm -rf .next`
- Reinstall dependencies: `rm -rf node_modules && npm install`
- Clear cache: `npm cache clean --force`

## 📚 Documentation

- **Detailed README:** See `README.md`
- **Implementation Details:** See `IMPLEMENTATION_SUMMARY.md`
- **API Documentation:** https://playground.4geeks.com/tracker/api/v1/docs
- **Project Brief:** See `pipeline_tracker_briefing.md`

## 🎯 Key Features

✅ Real-time search and filtering
✅ Immediate status/stage updates
✅ Internal notes management
✅ Candidate registration and editing
✅ Full TypeScript support
✅ Responsive design
✅ Comprehensive error handling
✅ No page reloads for updates
✅ Professional UI/UX
✅ Production-ready code

## 🚀 Next Steps

1. Start the dev server (`npm run dev`)
2. Explore the interface
3. Try searching and filtering
4. View a candidate detail page
5. Add a note
6. Update status/stage
7. Register a new candidate

---

**Happy recruiting with HealthCore Talent Pipeline Tracker! 🎉**
