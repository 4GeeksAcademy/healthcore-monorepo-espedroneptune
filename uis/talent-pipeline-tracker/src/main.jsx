import { useCallback, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { CandidatesPageContent } from './components/CandidatesPageContent.jsx';
import { CandidateDetailPage } from './components/CandidateDetailPage.jsx';
import './styles.css';

function App() {
	if (!window.history.state?.talentPipelineEntry && !window.history.state?.talentPipelineNavigation) {
		window.history.replaceState(
			{ ...window.history.state, talentPipelineEntry: true },
			'',
			window.location.href,
		);
	}
	const [path, setPath] = useState(`${window.location.pathname}${window.location.search}`);

	useEffect(() => {
		const handlePopState = () => {
			setPath(`${window.location.pathname}${window.location.search}`);
		};
		window.addEventListener('popstate', handlePopState);
		return () => window.removeEventListener('popstate', handlePopState);
	}, []);

	const navigate = useCallback((to, { replace = false } = {}) => {
		const method = replace ? 'replaceState' : 'pushState';
		window.history[method]({ talentPipelineNavigation: true }, '', to);
		setPath(`${window.location.pathname}${window.location.search}`);
		window.scrollTo(0, 0);
	}, []);

	const router = {
		push: navigate,
		replace: (to) => navigate(to, { replace: true }),
		back: () => {
			if (window.history.state?.talentPipelineNavigation) {
				window.history.back();
			} else {
				navigate('/');
			}
		},
	};
	const [pathname, search = ''] = path.split('?');
	const searchParams = new URLSearchParams(search);
	const detail = pathname.match(/^\/candidates\/([^/]+)\/?$/);

	return (
		<>
			<header className="tracker-header">
				<div className="tracker-header-inner">
					<a
						href="/"
						onClick={(event) => {
							event.preventDefault();
							navigate('/');
						}}
						className="tracker-brand"
					>
						<span className="tracker-brand-mark">HC</span>
						<span>
							<strong>HealthCore</strong>
							<small>PEOPLE &amp; TALENT</small>
						</span>
					</a>
					<div className="header-meta">
						TALENT PIPELINE <span>·</span> AUSTIN HQ
					</div>
				</div>
			</header>
			<main className="tracker-main">
				{detail ? (
					<CandidateDetailPage
						key={detail[1]}
						candidateId={decodeURIComponent(detail[1])}
						router={router}
					/>
				) : (
					<CandidatesPageContent
						router={router}
						searchParams={searchParams}
					/>
				)}
			</main>
			<footer className="tracker-footer">
				HEALTHCORE DIGITAL <span>RECRUITMENT OPERATIONS</span>
			</footer>
		</>
	);
}

createRoot(document.getElementById('root')).render(<App />);
