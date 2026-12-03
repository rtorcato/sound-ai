import type { SidebarsConfig } from '@docusaurus/plugin-content-docs'

type Html = { type: 'html'; value: string; defaultStyle?: boolean }
const label = (text: string): Html => ({
	type: 'html',
	value: `<span class="jt-nav-label jt-nav-label--section">${text}</span>`,
})

const sidebars: SidebarsConfig = {
	docs: [
		label('Get started'),
		'intro',
		'getting-started',
		label('Skills'),
		'skills/transcribe',
		'skills/voice',
		'skills/audio-cleanup',
		'skills/ui-sounds',
		label('Guides'),
		'guides/podcast-episode',
		'guides/voice-notes',
		'guides/narrate-video',
		label('Reference'),
		'loudness-targets',
	],
}

export default sidebars
