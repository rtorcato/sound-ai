import type { SidebarsConfig } from '@docusaurus/plugin-content-docs'

const section = (label: string, items: string[]) => ({
	type: 'category' as const,
	label,
	className: 'jt-sidebar-section',
	collapsible: false,
	collapsed: false,
	items,
})

const sidebars: SidebarsConfig = {
	docs: [
		section('Get started', ['intro', 'getting-started', 'cli']),
		section('Skills', [
			'skills/transcribe',
			'skills/voice',
			'skills/audio-cleanup',
			'skills/ui-sounds',
		]),
		section('Review', ['review']),
		section('Guides', ['guides/podcast-episode', 'guides/voice-notes', 'guides/narrate-video']),
		section('Reference', ['loudness-targets', 'companion-skills']),
	],
}

export default sidebars
