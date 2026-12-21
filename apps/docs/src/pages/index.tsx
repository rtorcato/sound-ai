import Link from '@docusaurus/Link'
import useBaseUrl from '@docusaurus/useBaseUrl'
import CommandBlock from '@rtorcato/shared-docs/components/CommandBlock'
import Siblings from '@rtorcato/shared-docs/components/Siblings'
import Layout from '@theme/Layout'
import ThemedImage from '@theme/ThemedImage'
import type { ReactElement } from 'react'
import styles from './index.module.css'

const SKILLS = [
	{
		name: 'transcribe',
		to: '/docs/skills/transcribe',
		stage: 'v1',
		desc: 'Words with timestamps as Markdown, SRT or VTT. Voice notes to notes in one step.',
		stack: 'whisper.cpp · faster-whisper',
	},
	{
		name: 'voice',
		to: '/docs/skills/voice',
		stage: 'v1',
		desc: 'Narration from a script in a natural voice, ready for a video-ai engine slot.',
		stack: 'Kokoro-82M · say · Piper',
	},
	{
		name: 'audio-cleanup',
		to: '/docs/skills/audio-cleanup',
		stage: 'v1',
		desc: 'Denoise, trim silence, hit -14 or -16 LUFS, convert, and measure.',
		stack: 'ffmpeg · DeepFilterNet',
	},
	{
		name: 'ui-sounds',
		to: '/docs/skills/ui-sounds',
		stage: 'Next',
		desc: 'Tap, toggle, success, error and notify sets, built from tones. No model.',
		stack: 'procedural · WAV/OGG/MP3',
	},
]

const GUIDES = [
	{
		name: 'Clean up a podcast episode',
		to: '/docs/guides/podcast-episode',
		desc: 'Raw takes in, a mastered episode and its transcript out.',
	},
	{
		name: 'Voice notes to Markdown',
		to: '/docs/guides/voice-notes',
		desc: 'Drop a voice memo in, get clean notes with timestamps out. All local.',
	},
	{
		name: 'Narrate a video-ai video',
		to: '/docs/guides/narrate-video',
		desc: "Plug voice into video-ai's engine slot. No change to video-ai.",
	},
]

const STEPS = [
	[
		'Brief',
		'Tell the agent what you need: a script to voice, a file to clean, or a recording to transcribe.',
	],
	['Pick a model', 'It picks a local model first and asks before it uses any paid API.'],
	['Render', 'Audio is generated or processed on your machine with ffmpeg and the model.'],
	['Check', 'Loudness, peaks and clipping are measured, and you get the numbers with the file.'],
]

/** Decorative bars: a fixed pattern, not a recording. */
const BARS = Array.from(
	{ length: 56 },
	(_, i) => 0.25 + 0.75 * Math.abs(Math.sin(i * 0.55) * Math.cos(i * 0.17))
)

function Wave({ level, tone }: { level: number; tone: 'before' | 'after' }): ReactElement {
	return (
		<svg
			className={styles.wave}
			viewBox="0 0 224 40"
			role="img"
			aria-label={`Illustrative ${tone} waveform`}
		>
			<title>{`Illustrative ${tone} waveform`}</title>
			{BARS.map((b, i) => {
				const h = Math.max(3, b * level * 38)
				return (
					<rect
						// biome-ignore lint/suspicious/noArrayIndexKey: static decorative bars
						key={i}
						className={tone === 'after' ? styles.barAfter : styles.barBefore}
						x={i * 4}
						y={20 - h / 2}
						width="2.4"
						height={h}
						rx="1.2"
					/>
				)
			})}
		</svg>
	)
}

export default function Home(): ReactElement {
	const mark = { light: useBaseUrl('/img/logo.svg'), dark: useBaseUrl('/img/logo-dark.svg') }
	return (
		<Layout
			title="sound-ai"
			description="Agent skills for audio: transcripts, voices and clean audio. Local models first. Skills are planned; none have shipped yet."
		>
			<header className={styles.hero}>
				<div className={styles.heroInner}>
					<ThemedImage className={styles.mark} alt="" sources={mark} />
					<h1 className={styles.wordmark}>
						sound-<span>ai</span>
					</h1>
					<p className={styles.tagline}>
						Voices, transcripts and clean audio, produced by your agent.
					</p>
					<p className={styles.tagline2}>
						Agent skills for Claude and any agent that reads SKILL.md.
					</p>
					<div className={styles.demo}>
						<div className={styles.wavePanel}>
							<div className={styles.waveRow}>
								<span className={styles.waveLabel}>Before</span>
								<Wave level={0.55} tone="before" />
							</div>
							<div className={styles.waveRow}>
								<span className={styles.waveLabel}>After · audio-cleanup</span>
								<Wave level={1} tone="after" />
							</div>
							<p className={styles.caption}>Illustration of the planned audio-cleanup result.</p>
						</div>
						<ol className={styles.steps}>
							{STEPS.map(([title, text], i) => (
								<li key={title}>
									<span className={styles.stepNum}>{String(i + 1).padStart(2, '0')}</span>
									<div>
										<strong>{title}</strong>
										<p>{text}</p>
									</div>
								</li>
							))}
						</ol>
					</div>
					<ul className={styles.pills}>
						<li>Local models first</li>
						<li>No subscription needed</li>
						<li>Paid APIs only when you say so</li>
					</ul>
					<div className={styles.buttons}>
						<Link className="button button--primary button--lg" to="/docs">
							Get started →
						</Link>
						<Link
							className="button button--secondary button--outline button--lg"
							to="/docs/skills/audio-cleanup"
						>
							Browse skills
						</Link>
					</div>
					<div className={styles.cli}>
						<div className={styles.cliLabel}>
							<span>or use the CLI</span>
						</div>
						<CommandBlock
							commands={[
								'uv tool install git+https://github.com/rtorcato/sound-ai',
								'sound-ai doctor',
							]}
						/>
						<p className={styles.cliNote}>
							<code>doctor</code> checks Python, ffmpeg, the whisper engine and the voice engines.{' '}
							<Link to="/docs/cli">CLI docs →</Link>
						</p>
					</div>
					<p className={styles.note}>
						Planned: no skill has shipped yet. Needs ffmpeg and Python 3.10+. Model downloads will
						happen on first use.
					</p>
				</div>
			</header>
			<main>
				<section className={styles.section}>
					<div className={styles.head}>
						<h2 className={styles.h2}>Skills</h2>
						<p className={styles.sub}>
							Three skills in v1, UI sounds next. All are planned; none have shipped yet.
						</p>
					</div>
					<div className={styles.grid}>
						{SKILLS.map((s) => (
							<Link key={s.name} className={styles.card} to={s.to}>
								<div className={styles.top}>
									<code className={styles.name}>{s.name}</code>
									<span className={styles.chip}>{s.stage} · Planned</span>
								</div>
								<p>{s.desc}</p>
								<span className={styles.stack}>{s.stack}</span>
							</Link>
						))}
					</div>
				</section>
				<section className={styles.section}>
					<div className={styles.head}>
						<h2 className={styles.h2}>Guides</h2>
						<p className={styles.sub}>End-to-end recipes that chain the skills.</p>
					</div>
					<div className={styles.grid}>
						{GUIDES.map((g) => (
							<Link key={g.name} className={styles.card} to={g.to}>
								<span className={styles.name}>{g.name}</span>
								<p>{g.desc}</p>
								<span className={styles.stack}>Read the guide →</span>
							</Link>
						))}
					</div>
				</section>
				<section className={styles.section}>
					<div className={styles.head}>
						<h2 className={styles.h2}>Works with</h2>
						<p className={styles.sub}>
							The other agent-skill repos. Sound plugs into the same projects.
						</p>
					</div>
					<div className={styles.grid}>
						<a className={styles.card} href="https://github.com/rtorcato/video-ai">
							<span className={styles.name}>video-ai</span>
							<p>Narration and transcripts for video.</p>
						</a>
						<a className={styles.card} href="https://github.com/rtorcato/design-ai">
							<span className={styles.name}>design-ai</span>
							<p>UI sounds for apps.</p>
						</a>
					</div>
				</section>
			</main>
			<Siblings self="@rtorcato/sound-ai" />
		</Layout>
	)
}
