<script>
	import { onMount } from 'svelte';

	let inputText = '';
	let prediction = null;
	let loading = false;
	let error = null;
	let languages = [];
	let apiStatus = 'checking...';

	const API_URL = 'http://localhost:8000';

	onMount(async () => {
		await checkHealth();
		await fetchLanguages();
	});

	async function checkHealth() {
		try {
			const response = await fetch(`${API_URL}/health`);
			const data = await response.json();
			apiStatus = data.model_trained ? 'ready' : 'not trained';
		} catch (err) {
			apiStatus = 'offline';
			error = "Cannot connect to backend. Make sure it's running on port 8000";
		}
	}

	async function fetchLanguages() {
		try {
			const response = await fetch(`${API_URL}/languages`);
			if (response.ok) {
				const data = await response.json();
				languages = data.languages;
			}
		} catch (err) {
			console.error('Failed to fetch languages:', err);
		}
	}

	async function classifyText() {
		if (!inputText.trim()) {
			error = 'Please enter some text';
			return;
		}

		loading = true;
		error = null;
		prediction = null;

		try {
			const response = await fetch(`${API_URL}/predict`, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json'
				},
				body: JSON.stringify({ text: inputText })
			});

			if (!response.ok) {
				throw new Error('Prediction failed');
			}

			const data = await response.json();
			prediction = data;
		} catch (err) {
			error = err.message || 'Failed to classify text. Make sure the backend is running.';
		} finally {
			loading = false;
		}
	}

	function clearForm() {
		inputText = '';
		prediction = null;
		error = null;
	}

	function getSortedProbabilities() {
		if (!prediction?.probabilities) return [];
		return Object.entries(prediction.probabilities)
			.sort((a, b) => b[1] - a[1])
			.map(([lang, prob]) => ({ lang, prob }));
	}

	const examples = [
		{ text: 'यी कुराहरू म तिमीहरूलाई अहिले भन्दैछु।', label: 'Nepali' },
		{ text: 'दस ले पास है जाने जब्बए क्वे तुकु अपुडी चैली दीन।', label: 'Kumaoni' },
		{ text: 'अस मसीह दे रहें परमात्मा दे उप्पर ऐसा गे परोसा रखनेयांन', label: 'Dogri' },
		{ text: 'वैन अपण मुंड पर गोळि चलाई यांसे वैक मुंड फटी गे।', label: 'Garhwali' }
	];

	function loadExample(text) {
		inputText = text;
		prediction = null;
		error = null;
	}
</script>

<svelte:head>
	<link rel="preconnect" href="https://fonts.googleapis.com" />
	<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
	<link
		href="https://fonts.googleapis.com/css2?family=Crimson+Pro:wght@400;600;700&family=Libre+Baskerville:wght@400;700&display=swap"
		rel="stylesheet"
	/>
</svelte:head>

<div class="page-wrapper">
	<div class="grain-overlay"></div>
	<div class="wood-texture"></div>

	<div class="content-container">
		<!-- Ornamental Header -->
		<header class="header-section">
			<div class="decorative-line top"></div>
			<h1 class="main-title">
				<span class="title-ornament">❦</span>
				भाषा पहचानकर्ता
				<span class="title-ornament">❦</span>
			</h1>
			<p class="subtitle">Dialect Recognition · Machine Learning</p>
			<div class="decorative-line bottom"></div>

			<div class="status-badge status-{apiStatus}">
				<span class="status-dot"></span>
				{apiStatus === 'ready'
					? 'System Ready'
					: apiStatus === 'offline'
						? 'Disconnected'
						: 'Initializing...'}
			</div>
		</header>

		<!-- Main Input Panel -->
		<div class="panel main-panel">
			<div class="panel-border"></div>

			<div class="input-section">
				<label class="input-label">
					<span class="label-ornament">✦</span> Devanagari Text Input
				</label>
				<textarea
					bind:value={inputText}
					placeholder="क्हाणी तां जीणे दा सैः अनुभव है..."
					class="text-input"
					rows="5"
					disabled={loading}
				></textarea>
			</div>

			<div class="examples-section">
				<span class="examples-label">Sample Texts:</span>
				<div class="example-chips">
					{#each examples as example}
						<button
							on:click={() => loadExample(example.text)}
							class="example-chip"
							disabled={loading}
						>
							{example.label}
						</button>
					{/each}
				</div>
			</div>

			<div class="action-buttons">
				<button on:click={classifyText} disabled={loading || !inputText.trim()} class="btn-primary">
					{#if loading}
						<span class="loading-spinner"></span>
						Analyzing...
					{:else}
						⚡ Classify Text
					{/if}
				</button>
				<button on:click={clearForm} disabled={loading} class="btn-secondary"> ↺ Reset </button>
			</div>
		</div>

		{#if error}
			<div class="error-panel">
				<span class="error-icon">⚠</span>
				<p>{error}</p>
			</div>
		{/if}

		{#if prediction}
			<div class="panel results-panel">
				<div class="panel-border"></div>

				<h2 class="section-title">
					<span class="title-ornament-small">✧</span>
					Classification Results
					<span class="title-ornament-small">✧</span>
				</h2>

				<div class="prediction-card">
					<div class="prediction-label">Identified Language</div>
					<div class="prediction-value">{prediction.predicted_language}</div>
					<div class="prediction-underline"></div>
				</div>

				<div class="romanized-section">
					<div class="romanized-label">Romanization:</div>
					<div class="romanized-text">{prediction.romanized_text}</div>
				</div>

				<div class="confidence-section">
					<h3 class="confidence-title">Confidence Distribution</h3>
					<div class="confidence-bars">
						{#each getSortedProbabilities() as { lang, prob }, i}
							<div class="confidence-item" style="animation-delay: {i * 0.1}s">
								<div class="confidence-header">
									<span class="lang-name">{lang}</span>
									<span class="confidence-value">{(prob * 100).toFixed(1)}%</span>
								</div>
								<div class="confidence-bar-track">
									<div
										class="confidence-bar-fill {lang === prediction.predicted_language
											? 'primary'
											: 'secondary'}"
										style="width: {prob * 100}%"
									></div>
								</div>
							</div>
						{/each}
					</div>
				</div>
			</div>
		{/if}

		{#if languages.length > 0}
			<div class="panel languages-panel">
				<div class="panel-border"></div>
				<h3 class="section-title-small">
					Supported Dialects ({languages.length})
				</h3>
				<div class="language-tags">
					{#each languages as language, i}
						<span class="language-tag" style="animation-delay: {i * 0.05}s">
							{language}
						</span>
					{/each}
				</div>
			</div>
		{/if}

		<footer class="footer">
			<div class="footer-ornament">※ ※ ※</div>
			<p class="footer-text">Powered by TF-IDF & Logistic Regression</p>
		</footer>
	</div>
</div>

<style>
	:global(body) {
		margin: 0;
		padding: 0;
		overflow-x: hidden;
	}

	.page-wrapper {
		min-height: 100vh;
		position: relative;
		background: linear-gradient(135deg, #f5e6d3 0%, #d4b896 50%, #c9a876 100%);
		font-family: 'Crimson Pro', serif;
	}

	.grain-overlay {
		position: fixed;
		top: 0;
		left: 0;
		width: 100%;
		height: 100%;
		background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 400 400' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='3.5' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E");
		opacity: 0.15;
		pointer-events: none;
		z-index: 1;
	}

	.wood-texture {
		position: fixed;
		top: 0;
		left: 0;
		width: 100%;
		height: 100%;
		background: repeating-linear-gradient(
			90deg,
			transparent,
			transparent 2px,
			rgba(101, 67, 33, 0.03) 2px,
			rgba(101, 67, 33, 0.03) 4px
		);
		pointer-events: none;
		z-index: 2;
	}

	.content-container {
		position: relative;
		z-index: 3;
		max-width: 900px;
		margin: 0 auto;
		padding: 3rem 1.5rem;
	}

	/* Header */
	.header-section {
		text-align: center;
		margin-bottom: 3rem;
		animation: fadeInDown 0.8s ease-out;
	}

	.decorative-line {
		height: 2px;
		background: linear-gradient(to right, transparent, #654321, transparent);
		margin: 1rem auto;
		width: 60%;
		position: relative;
	}

	.decorative-line.top::before,
	.decorative-line.top::after,
	.decorative-line.bottom::before,
	.decorative-line.bottom::after {
		content: '';
		position: absolute;
		width: 8px;
		height: 8px;
		background: #654321;
		border-radius: 50%;
		top: -3px;
	}

	.decorative-line.top::before {
		left: 0;
	}
	.decorative-line.top::after {
		right: 0;
	}
	.decorative-line.bottom::before {
		left: 0;
	}
	.decorative-line.bottom::after {
		right: 0;
	}

	.main-title {
		font-family: 'Libre Baskerville', serif;
		font-size: 3.5rem;
		font-weight: 700;
		color: #3d2817;
		margin: 1.5rem 0;
		text-shadow: 2px 2px 4px rgba(101, 67, 33, 0.15);
		letter-spacing: 0.02em;
	}

	.title-ornament {
		color: #8b6f47;
		font-size: 2rem;
		margin: 0 1rem;
		display: inline-block;
		animation: float 3s ease-in-out infinite;
	}

	.subtitle {
		font-size: 1.1rem;
		color: #654321;
		font-weight: 400;
		letter-spacing: 0.2em;
		text-transform: uppercase;
		margin-top: 0.5rem;
	}

	.status-badge {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		margin-top: 1.5rem;
		padding: 0.6rem 1.5rem;
		background: rgba(245, 230, 211, 0.6);
		border: 2px solid #8b6f47;
		border-radius: 2rem;
		font-size: 0.85rem;
		font-weight: 600;
		letter-spacing: 0.05em;
		text-transform: uppercase;
		color: #654321;
		backdrop-filter: blur(10px);
	}

	.status-dot {
		width: 8px;
		height: 8px;
		border-radius: 50%;
		background: #8b6f47;
		animation: pulse 2s ease-in-out infinite;
	}

	.status-ready .status-dot {
		background: #5a8f5a;
		box-shadow: 0 0 10px #5a8f5a;
	}

	.status-offline .status-dot {
		background: #a64b4b;
		box-shadow: 0 0 10px #a64b4b;
	}

	/* Panels */
	.panel {
		background: linear-gradient(145deg, #f9f3e9, #ecdfc9);
		border: 3px solid #8b6f47;
		border-radius: 1rem;
		padding: 2.5rem;
		margin-bottom: 2rem;
		position: relative;
		box-shadow:
			0 10px 30px rgba(101, 67, 33, 0.2),
			inset 0 1px 0 rgba(255, 255, 255, 0.5);
		animation: fadeInUp 0.8s ease-out backwards;
	}

	.main-panel {
		animation-delay: 0.2s;
	}

	.results-panel {
		animation-delay: 0.3s;
	}

	.languages-panel {
		animation-delay: 0.4s;
	}

	.panel-border {
		position: absolute;
		top: 10px;
		left: 10px;
		right: 10px;
		bottom: 10px;
		border: 1px solid rgba(139, 111, 71, 0.3);
		border-radius: 0.7rem;
		pointer-events: none;
	}

	/* Input Section */
	.input-section {
		margin-bottom: 1.5rem;
	}

	.input-label {
		display: block;
		font-size: 1rem;
		font-weight: 600;
		color: #3d2817;
		margin-bottom: 0.75rem;
		letter-spacing: 0.03em;
	}

	.label-ornament {
		color: #8b6f47;
		margin-right: 0.5rem;
	}

	.text-input {
		width: 100%;
		padding: 1rem;
		background: rgba(255, 255, 255, 0.7);
		border: 2px solid #c9a876;
		border-radius: 0.5rem;
		font-family: 'Crimson Pro', serif;
		font-size: 1.1rem;
		color: #3d2817;
		resize: vertical;
		transition: all 0.3s ease;
		box-shadow: inset 0 2px 4px rgba(101, 67, 33, 0.1);
	}

	.text-input:focus {
		outline: none;
		border-color: #8b6f47;
		background: rgba(255, 255, 255, 0.9);
		box-shadow:
			inset 0 2px 4px rgba(101, 67, 33, 0.1),
			0 0 0 3px rgba(139, 111, 71, 0.2);
	}

	.text-input::placeholder {
		color: #a08968;
		opacity: 0.7;
	}

	/* Examples */
	.examples-section {
		margin-bottom: 1.5rem;
	}

	.examples-label {
		font-size: 0.9rem;
		color: #654321;
		font-weight: 600;
		margin-bottom: 0.5rem;
		display: block;
	}

	.example-chips {
		display: flex;
		flex-wrap: wrap;
		gap: 0.75rem;
	}

	.example-chip {
		padding: 0.5rem 1rem;
		background: rgba(139, 111, 71, 0.15);
		border: 1.5px solid #8b6f47;
		border-radius: 0.5rem;
		font-family: 'Crimson Pro', serif;
		font-size: 0.9rem;
		font-weight: 600;
		color: #3d2817;
		cursor: pointer;
		transition: all 0.3s ease;
	}

	.example-chip:hover:not(:disabled) {
		background: rgba(139, 111, 71, 0.3);
		transform: translateY(-2px);
		box-shadow: 0 4px 8px rgba(101, 67, 33, 0.2);
	}

	.example-chip:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	/* Buttons */
	.action-buttons {
		display: flex;
		gap: 1rem;
	}

	.btn-primary,
	.btn-secondary {
		padding: 1rem 2rem;
		border: none;
		border-radius: 0.5rem;
		font-family: 'Crimson Pro', serif;
		font-size: 1rem;
		font-weight: 700;
		letter-spacing: 0.05em;
		cursor: pointer;
		transition: all 0.3s ease;
		text-transform: uppercase;
		position: relative;
		overflow: hidden;
	}

	.btn-primary {
		flex: 1;
		background: linear-gradient(135deg, #654321, #8b6f47);
		color: #f9f3e9;
		box-shadow: 0 4px 15px rgba(101, 67, 33, 0.4);
	}

	.btn-primary:hover:not(:disabled) {
		transform: translateY(-2px);
		box-shadow: 0 6px 20px rgba(101, 67, 33, 0.5);
	}

	.btn-primary:active:not(:disabled) {
		transform: translateY(0);
	}

	.btn-primary:disabled {
		opacity: 0.6;
		cursor: not-allowed;
	}

	.btn-secondary {
		padding: 1rem 1.5rem;
		background: rgba(212, 184, 150, 0.4);
		color: #3d2817;
		border: 2px solid #8b6f47;
	}

	.btn-secondary:hover:not(:disabled) {
		background: rgba(212, 184, 150, 0.6);
		transform: translateY(-2px);
	}

	.loading-spinner {
		display: inline-block;
		width: 16px;
		height: 16px;
		border: 2px solid rgba(249, 243, 233, 0.3);
		border-top-color: #f9f3e9;
		border-radius: 50%;
		animation: spin 0.8s linear infinite;
		margin-right: 0.5rem;
	}

	/* Error Panel */
	.error-panel {
		background: linear-gradient(135deg, #f9e8e8, #f4d4d4);
		border: 2px solid #a64b4b;
		border-radius: 0.75rem;
		padding: 1.5rem;
		margin-bottom: 2rem;
		display: flex;
		align-items: center;
		gap: 1rem;
		animation: shake 0.5s ease-out;
	}

	.error-icon {
		font-size: 1.5rem;
		color: #a64b4b;
	}

	.error-panel p {
		margin: 0;
		color: #6d2b2b;
		font-weight: 600;
	}

	/* Results */
	.section-title {
		font-family: 'Libre Baskerville', serif;
		font-size: 1.8rem;
		font-weight: 700;
		color: #3d2817;
		text-align: center;
		margin-bottom: 2rem;
	}

	.title-ornament-small {
		color: #8b6f47;
		margin: 0 0.75rem;
		font-size: 1rem;
	}

	.prediction-card {
		background: linear-gradient(135deg, rgba(139, 111, 71, 0.2), rgba(139, 111, 71, 0.1));
		border: 2px solid #8b6f47;
		border-radius: 0.75rem;
		padding: 2rem;
		text-align: center;
		margin-bottom: 2rem;
		position: relative;
		overflow: hidden;
		animation: slideIn 0.6s ease-out;
	}

	.prediction-card::before {
		content: '';
		position: absolute;
		top: 0;
		left: -100%;
		width: 100%;
		height: 100%;
		background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.3), transparent);
		animation: shine 2s ease-in-out 0.5s;
	}

	.prediction-label {
		font-size: 0.9rem;
		font-weight: 600;
		color: #654321;
		letter-spacing: 0.1em;
		text-transform: uppercase;
		margin-bottom: 0.5rem;
	}

	.prediction-value {
		font-family: 'Libre Baskerville', serif;
		font-size: 2.5rem;
		font-weight: 700;
		color: #3d2817;
		margin-bottom: 0.5rem;
	}

	.prediction-underline {
		width: 60px;
		height: 3px;
		background: #8b6f47;
		margin: 0 auto;
		border-radius: 2px;
	}

	/* Romanized Section */
	.romanized-section {
		background: rgba(139, 111, 71, 0.08);
		border-left: 4px solid #8b6f47;
		padding: 1.25rem;
		border-radius: 0.5rem;
		margin-bottom: 2rem;
	}

	.romanized-label {
		font-size: 0.85rem;
		font-weight: 600;
		color: #654321;
		margin-bottom: 0.5rem;
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	.romanized-text {
		font-family: 'Courier New', monospace;
		font-size: 1rem;
		color: #3d2817;
		line-height: 1.6;
	}

	/* Confidence Section */
	.confidence-section {
		margin-top: 2rem;
	}

	.confidence-title {
		font-size: 1.2rem;
		font-weight: 600;
		color: #3d2817;
		margin-bottom: 1.5rem;
		text-align: center;
	}

	.confidence-bars {
		display: flex;
		flex-direction: column;
		gap: 1.25rem;
	}

	.confidence-item {
		animation: fadeInLeft 0.5s ease-out backwards;
	}

	.confidence-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 0.5rem;
	}

	.lang-name {
		font-weight: 600;
		color: #3d2817;
		font-size: 1rem;
	}

	.confidence-value {
		font-weight: 700;
		color: #654321;
		font-family: 'Courier New', monospace;
	}

	.confidence-bar-track {
		height: 12px;
		background: rgba(139, 111, 71, 0.15);
		border-radius: 1rem;
		overflow: hidden;
		border: 1px solid rgba(139, 111, 71, 0.3);
	}

	.confidence-bar-fill {
		height: 100%;
		border-radius: 1rem;
		transition: width 1s cubic-bezier(0.4, 0, 0.2, 1);
		position: relative;
		overflow: hidden;
	}

	.confidence-bar-fill.primary {
		background: linear-gradient(90deg, #654321, #8b6f47, #a08968);
		box-shadow: 0 0 10px rgba(139, 111, 71, 0.5);
	}

	.confidence-bar-fill.secondary {
		background: rgba(139, 111, 71, 0.4);
	}

	/* Languages Panel */
	.section-title-small {
		font-size: 1.1rem;
		font-weight: 600;
		color: #3d2817;
		margin-bottom: 1.25rem;
		text-align: center;
		letter-spacing: 0.05em;
	}

	.language-tags {
		display: flex;
		flex-wrap: wrap;
		gap: 0.75rem;
		justify-content: center;
	}

	.language-tag {
		padding: 0.5rem 1.25rem;
		background: rgba(139, 111, 71, 0.15);
		border: 1.5px solid #8b6f47;
		border-radius: 2rem;
		font-size: 0.9rem;
		font-weight: 600;
		color: #3d2817;
		animation: fadeIn 0.5s ease-out backwards;
	}

	/* Footer */
	.footer {
		text-align: center;
		margin-top: 3rem;
		padding-top: 2rem;
		border-top: 2px solid rgba(139, 111, 71, 0.3);
	}

	.footer-ornament {
		color: #8b6f47;
		font-size: 1.2rem;
		letter-spacing: 0.5rem;
		margin-bottom: 0.75rem;
	}

	.footer-text {
		color: #654321;
		font-size: 0.9rem;
		font-weight: 400;
		letter-spacing: 0.05em;
	}

	/* Animations */
	@keyframes fadeInDown {
		from {
			opacity: 0;
			transform: translateY(-30px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@keyframes fadeInUp {
		from {
			opacity: 0;
			transform: translateY(30px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@keyframes fadeInLeft {
		from {
			opacity: 0;
			transform: translateX(-20px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}

	@keyframes fadeIn {
		from {
			opacity: 0;
		}
		to {
			opacity: 1;
		}
	}

	@keyframes float {
		0%,
		100% {
			transform: translateY(0);
		}
		50% {
			transform: translateY(-10px);
		}
	}

	@keyframes pulse {
		0%,
		100% {
			opacity: 1;
		}
		50% {
			opacity: 0.5;
		}
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	@keyframes shake {
		0%,
		100% {
			transform: translateX(0);
		}
		25% {
			transform: translateX(-10px);
		}
		75% {
			transform: translateX(10px);
		}
	}

	@keyframes slideIn {
		from {
			opacity: 0;
			transform: scale(0.95);
		}
		to {
			opacity: 1;
			transform: scale(1);
		}
	}

	@keyframes shine {
		to {
			left: 100%;
		}
	}

	/* Responsive */
	@media (max-width: 768px) {
		.main-title {
			font-size: 2.5rem;
		}

		.panel {
			padding: 1.5rem;
		}

		.action-buttons {
			flex-direction: column;
		}

		.title-ornament {
			font-size: 1.5rem;
		}
	}
</style>
