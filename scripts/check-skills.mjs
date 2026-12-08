#!/usr/bin/env node
// Enforces the skill rules in CLAUDE.md. Node built-ins only.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { basename, join, relative, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..')
const SKILLS = join(ROOT, 'skills')
const MAX_BYTES = 1024 * 1024
const MAX_SKILL_LINES = 500
const BANNED_WEIGHTS = [/\.onnx$/i, /\.gguf$/i, /\.safetensors$/i, /\.bin$/i, /\.pt$/i, /\.ckpt$/i]
const AUDIO = [/\.wav$/i, /\.mp3$/i, /\.m4a$/i, /\.ogg$/i, /\.flac$/i]
// Audio may live only in test fixtures and the docs demo of the review page (generated tones, no model).
const AUDIO_OK = [join('tests', 'fixtures'), join('apps', 'docs', 'static', 'demo')]
const LICENCE = ['LICENSE', 'LICENSE.md', 'LICENSE.txt', 'LICENCE', 'LICENCE.md', 'LICENCE.txt']
// Non-commercial, revenue-capped or otherwise non-permissive: never a default.
const DENYLIST = [
	'F5-TTS',
	'XTTS-v2',
	'MusicGen',
	'AudioGen',
	'MMAudio',
	'YuE2',
	'AudioLDM2',
	'TangoFlux',
	'Moonshine legacy non-English',
]
const SKIP_DIRS = new Set(['node_modules', '.git', 'output', '.docusaurus', 'build', '.venv'])

const errors = []
const fail = (msg) => errors.push(msg)

function frontmatter(text) {
	const m = text.replace(/^﻿/, '').match(/^---\r?\n([\s\S]*?)\r?\n---/)
	if (!m) return null
	const out = {}
	for (const line of m[1].split(/\r?\n/)) {
		const kv = line.match(/^([A-Za-z0-9_-]+):\s*(.*)$/)
		if (kv) out[kv[1]] = kv[2].trim().replace(/^(["'])(.*)\1$/, '$2')
	}
	return out
}

function* walk(dir) {
	for (const entry of readdirSync(dir, { withFileTypes: true })) {
		if (SKIP_DIRS.has(entry.name)) continue
		const p = join(dir, entry.name)
		if (entry.isDirectory()) yield* walk(p)
		else if (entry.isFile()) yield p
	}
}

// A line that says the model is opt-in / not a default is allowed to name it.
const OPT_IN =
	/\b(opt-in|opt in|not a default|never a default|non-default|not default|denied|licen[cs]e)\b/i

const dirs = existsSync(SKILLS)
	? readdirSync(SKILLS, { withFileTypes: true }).filter((d) => d.isDirectory())
	: []

for (const d of dirs) {
	const dir = join(SKILLS, d.name)
	const rel = `skills/${d.name}`
	const skillMd = join(dir, 'SKILL.md')
	if (!existsSync(skillMd)) {
		fail(`${rel}: missing SKILL.md`)
	} else {
		const text = readFileSync(skillMd, 'utf8')
		const fm = frontmatter(text)
		if (!fm) fail(`${rel}/SKILL.md: missing frontmatter`)
		else {
			if (fm.name !== d.name)
				fail(
					`${rel}/SKILL.md: frontmatter name "${fm.name ?? ''}" does not match folder "${d.name}"`
				)
			if (!fm.description) fail(`${rel}/SKILL.md: missing description`)
		}
		const lines = text.split(/\r?\n/).length
		if (lines > MAX_SKILL_LINES)
			fail(`${rel}/SKILL.md: ${lines} lines, limit is ${MAX_SKILL_LINES}`)
	}
	const prov = join(dir, 'PROVENANCE.txt')
	if (existsSync(prov)) {
		if (!LICENCE.some((f) => existsSync(join(dir, f))))
			fail(`${rel}: PROVENANCE.txt present but no licence file`)
		const commit = readFileSync(prov, 'utf8').match(/^Commit:\s*(\S+)/im)
		if (!commit || !/^[0-9a-f]{40}$/i.test(commit[1]))
			fail(`${rel}/PROVENANCE.txt: Commit must be a 40-character hash`)
	}
	// Licence denylist: a denied model may be mentioned only on a line that marks it opt-in.
	for (const file of walk(dir)) {
		if (!/\.(md|txt|json|ya?ml|py|mjs|js|sh)$/i.test(file)) continue
		const frel = relative(ROOT, file)
		readFileSync(file, 'utf8')
			.split(/\r?\n/)
			.forEach((line, i) => {
				for (const name of DENYLIST) {
					if (line.toLowerCase().includes(name.toLowerCase()) && !OPT_IN.test(line))
						fail(
							`${frel}:${i + 1}: names ${name} without marking it opt-in (non-permissive licence)`
						)
				}
			})
	}
}

for (const file of walk(ROOT)) {
	const rel = relative(ROOT, file)
	const name = basename(file)
	if (BANNED_WEIGHTS.some((re) => re.test(name)))
		fail(`${rel}: model weights must not be committed`)
	else if (AUDIO.some((re) => re.test(name)) && !AUDIO_OK.some((dir) => rel.startsWith(dir + sep)))
		fail(
			`${rel}: audio files must not be committed (only under tests/fixtures/ or apps/docs/static/demo/)`
		)
	else if (statSync(file).size > MAX_BYTES) fail(`${rel}: over ${MAX_BYTES / 1024} KiB`)
}

if (errors.length) {
	console.error(
		`check-skills: ${errors.length} problem(s)\n${errors.map((e) => `  - ${e}`).join('\n')}`
	)
	process.exit(1)
}
console.log(`check-skills: ok (${dirs.length} skill${dirs.length === 1 ? '' : 's'})`)
