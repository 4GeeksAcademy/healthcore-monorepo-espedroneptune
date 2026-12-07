'use client';

import { useState, useEffect } from 'react';
import { CandidateNote } from '@/types/candidate';
import { apiService } from '@/services/api';
import { LoadingState, ErrorState, EmptyState, SuccessMessage } from '@/components/StateMessages';
import { formatDateTime } from '@/services/utils';

interface CandidateNotesProps {
  candidateId: string;
  candidateName: string;
}

export function CandidateNotes({ candidateId, candidateName }: CandidateNotesProps) {
  const [notes, setNotes] = useState<CandidateNote[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [newNote, setNewNote] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [deleting, setDeleting] = useState<string | null>(null);

  useEffect(() => {
    fetchNotes();
  }, [candidateId]);

  const fetchNotes = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await apiService.getCandidateNotes(candidateId);
      setNotes(data || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load notes');
    } finally {
      setLoading(false);
    }
  };

  const handleAddNote = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();

    if (!newNote.trim()) {
      setSubmitError('Note cannot be empty');
      return;
    }

    try {
      setSubmitting(true);
      setSubmitError(null);
      await apiService.createCandidateNote(candidateId, { content: newNote });
      setSuccess(true);
      setNewNote('');
      await fetchNotes();
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : 'Failed to add note');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteNote = async (noteId: string) => {
    if (!confirm('Are you sure you want to delete this note?')) {
      return;
    }

    try {
      setDeleting(noteId);
      await apiService.deleteCandidateNote(candidateId, noteId);
      setNotes(notes.filter((note) => note.id !== noteId));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete note');
    } finally {
      setDeleting(null);
    }
  };

  return (
    <div style={{ marginTop: '40px', borderTop: '1px solid #e0e0e0', paddingTop: '30px' }}>
      <h2>Internal Notes</h2>

      {success && <SuccessMessage message="Note added successfully!" />}
      {submitError && <ErrorState message={submitError} />}

      <form onSubmit={handleAddNote} style={{ marginBottom: '30px' }}>
        <div className="form-group">
          <label htmlFor="new-note">Add a note for {candidateName}</label>
          <textarea
            id="new-note"
            value={newNote}
            onChange={(e) => setNewNote(e.target.value)}
            placeholder="Write an internal note about this candidate..."
            disabled={submitting}
          />
        </div>
        <button type="submit" className="btn-primary" disabled={submitting || !newNote.trim()}>
          {submitting ? 'Adding...' : 'Add Note'}
        </button>
      </form>

      {loading && <LoadingState message="Loading notes..." />}
      {error && <ErrorState message={error} onRetry={fetchNotes} />}
      {!loading && !error && notes.length === 0 && (
        <EmptyState title="No notes yet" message="Add a note to track your interactions with this candidate." />
      )}

      {!loading && !error && notes.length > 0 && (
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '15px',
          }}
        >
          {notes.map((note) => (
            <div
              key={note.id}
              style={{
                padding: '15px',
                backgroundColor: '#f9f9f9',
                border: '1px solid #e0e0e0',
                borderRadius: '4px',
              }}
            >
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                  marginBottom: '10px',
                }}
              >
                <div>
                  <p style={{ whiteSpace: 'pre-wrap', margin: '0 0 8px 0' }}>{note.content}</p>
                  {note.created_at && (
                    <small style={{ color: '#999' }}>
                      Added on {formatDateTime(note.created_at)}
                    </small>
                  )}
                </div>
                <button
                  className="btn-danger"
                  onClick={() => handleDeleteNote(note.id)}
                  disabled={deleting === note.id}
                  style={{ whiteSpace: 'nowrap', marginLeft: '15px' }}
                >
                  {deleting === note.id ? 'Deleting...' : 'Delete'}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
