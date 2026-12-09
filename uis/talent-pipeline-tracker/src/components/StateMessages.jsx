export function LoadingState({message='Loading…'}){return <div className="state-card" role="status"><span className="spinner"/>{message}</div>}
export function ErrorState({message,onRetry}){return <div className="state-card state-error" role="alert"><strong>Something went wrong</strong><p>{message}</p>{onRetry&&<button className="btn-secondary" onClick={onRetry}>Retry</button>}</div>}
export function EmptyState({title,message,action}){return <div className="state-card empty-state"><span className="empty-mark">—</span><h3>{title}</h3><p>{message}</p>{action&&<button className="btn-primary" onClick={action.onClick}>{action.label}</button>}</div>}
export function SuccessMessage({message}){return <div className="success-message" role="status">{message}</div>}
