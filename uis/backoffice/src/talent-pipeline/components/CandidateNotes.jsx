import { useCallback, useEffect, useState } from 'react';
import { apiService } from '../services/api.js';
import { formatDateTime } from '../services/utils.js';
import { EmptyState, ErrorState, LoadingState, SuccessMessage } from './StateMessages.jsx';

export function CandidateNotes({ candidateId, candidateName }) {
  const [notes, setNotes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [submitError, setSubmitError] = useState('');
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState('');
  const [success, setSuccess] = useState(false);

  const load = useCallback(async () => {
    try {
      setLoading(true);
      setError('');
      const result = await apiService.getCandidateNotes(candidateId);
      if (!Array.isArray(result)) throw new Error('unexpected response');
      setNotes(result);
    } catch {
      setError('Notes could not be loaded. Check your connection and try again.');
    } finally {
      setLoading(false);
    }
  }, [candidateId]);

  useEffect(() => {
    load();
  }, [load]);

  const add = async (event) => {
    event.preventDefault();
    if (!text.trim()) {
      setSubmitError('Note cannot be empty');
      return;
    }
    try {
      setBusy(true);
      setSubmitError('');
      await apiService.createCandidateNote(candidateId, { content: text });
      setText('');
      setSuccess(true);
      await load();
      setTimeout(() => setSuccess(false), 2500);
    } catch {
      setSubmitError('The note could not be added. Please try again.');
    } finally {
      setBusy(false);
    }
  };

  const remove = async (noteId) => {
    if (!window.confirm('Are you sure you want to delete this note?')) return;
    try {
      setDeleting(noteId);
      setError('');
      await apiService.deleteCandidateNote(candidateId, noteId);
      setNotes((current) => current.filter((note) => note.id !== noteId));
    } catch {
      setError('The note could not be deleted. Please try again.');
    } finally {
      setDeleting('');
    }
  };

  return (
    <section className="notes-section">
      <div className="section-heading">
        <div>
          <p className="tracker-eyebrow">CANDIDATE ACTIVITY</p>
          <h2>Internal notes</h2>
        </div>
        <span className="notes-count">{notes.length}</span>
      </div>
      <form className="note-form" onSubmit={add}>
        <label htmlFor="new-note">Add a note for {candidateName}</label>
        <textarea
          id="new-note"
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="Write an internal note about this candidate…"
          disabled={busy}
        />
        <button className="btn-primary" disabled={busy || !text.trim()}>
          {busy ? 'Adding…' : 'Add note'}
        </button>
      </form>
      {success && <SuccessMessage message="Note added successfully." />}
      {submitError && <ErrorState message={submitError} />}
      {error && <ErrorState message={error} onRetry={load} />}
      {loading ? (
        <LoadingState message="Loading notes…" />
      ) : !error && notes.length === 0 ? (
        <EmptyState title="No notes yet" message="Add a note to track your interactions with this candidate." />
      ) : !error ? (
        <div className="notes-list">
          {notes.map((note) => (
            <article className="note-card" key={note.id}>
              <p>{note.content}</p>
              <div>
                <small>{note.created_at ? formatDateTime(note.created_at) : 'Internal note'}</small>
                <button
                  className="note-delete"
                  type="button"
                  onClick={() => remove(note.id)}
                  disabled={deleting === note.id}
                >
                  {deleting === note.id ? 'Deleting…' : 'Delete'}
                </button>
              </div>
            </article>
          ))}
        </div>
      ) : null}
    </section>
  );
}
