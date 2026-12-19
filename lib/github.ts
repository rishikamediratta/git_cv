export type GitHubRepository = {
  name: string
  description: string
  language: string | null
  tags: string[]
  tech: string[]
  stars: number
  forks: number
  url: string
  readme_excerpt: string
  languages: Record<string, number>
  topics: string[]
}

export type JDAnalysis = { target_role: string; required_skills: string[]; preferred_skills: string[]; responsibilities: string[]; key_requirements: string[]; experience_level: string; raw_text: string }
export type SkillEvidence = { skill: string; evidence_ids: string[]; reasoning: string }
export type ProjectMatch = { repo_name: string; repo_url: string; relevance_score: number; matched_skills: SkillEvidence[]; evidence_summary: string; evidence_details: string[] }
export type MatchResult = { ranked_projects: ProjectMatch[]; jd_coverage: number; covered_skills: string[]; uncovered_skills: string[] }
export type Resume = { target_role: string; summary: string; skills: string[]; projects: { name: string; url: string; technologies: string[]; bullets: { text: string; evidence_ids: string[]; is_user_provided: boolean }[] }[]; experience: { title: string; company: string; period: string; bullets: string[] }[]; education: { degree: string; institution: string; year: string }[]; certifications: string[] }
export type Evaluation = { match_score: number; scoring_breakdown: string; demonstrated_skills: { skill: string }[]; missing_skills: { skill: string }[]; unsupported_claims: { skill: string; notes: string }[]; jd_coverage: number; improvement_suggestions: string[] }

const configuredApiUrl = process.env.NEXT_PUBLIC_API_URL
const API_BASE_URL = configuredApiUrl ?? (process.env.NODE_ENV === 'production' ? null : 'http://127.0.0.1:8000')

if (!API_BASE_URL) {
  throw new Error('NEXT_PUBLIC_API_URL must be set in production.')
}

const normalizedApiBaseUrl = API_BASE_URL.replace(/\/$/, '')
const REPOSITORY_STORAGE_PREFIX = 'gitcv:repositories:'

export class GitHubApiError extends Error {
  constructor(message: string, public readonly status?: number) {
    super(message)
    this.name = 'GitHubApiError'
  }
}

export function normalizeGitHubUsername(identity: string): string | null {
  const value = identity.trim()
  if (!value) return null

  const urlValue = value.startsWith('http://') || value.startsWith('https://')
    ? value
    : value.startsWith('github.com/') || value.startsWith('www.github.com/')
      ? `https://${value}`
      : null

  if (urlValue) {
    try {
      const url = new URL(urlValue)
      const isGitHubHost = url.hostname === 'github.com' || url.hostname === 'www.github.com'
      const username = url.pathname.split('/').filter(Boolean)[0]
      if (isGitHubHost && username) return username
      return null
    } catch {
      return null
    }
  }

  return value.startsWith('@') ? value.slice(1) : value
}

export async function fetchGitHubRepositories(username: string): Promise<GitHubRepository[]> {
  let response: Response

  try {
    response = await fetch(`${normalizedApiBaseUrl}/api/github/${encodeURIComponent(username)}/repos`)
  } catch {
    throw new GitHubApiError('Unable to reach the GitCV API. Please try again.')
  }

  const payload: unknown = await response.json().catch(() => null)

  if (!response.ok) {
    const detail = isErrorPayload(payload) ? payload.detail : null
    throw new GitHubApiError(detail ?? 'Unable to load GitHub repositories. Please try again.', response.status)
  }

  if (!Array.isArray(payload)) {
    throw new GitHubApiError('GitCV returned an unexpected repository response. Please try again.')
  }

  return payload as GitHubRepository[]
}

export async function analyzeJobDescription(jobDescription: string): Promise<JDAnalysis> {
  return postJson('/api/jd/analyze', { job_description: jobDescription })
}

export async function matchRepositories(repositories: GitHubRepository[], jdAnalysis: JDAnalysis): Promise<MatchResult> {
  return postJson('/api/match', { repositories, jd_analysis: jdAnalysis })
}

export async function generateResume(selectedProjects: ProjectMatch[], jdAnalysis: JDAnalysis, profile: Record<string, unknown>): Promise<Resume> {
  return postJson('/api/resume/generate', { selected_projects: selectedProjects, jd_analysis: jdAnalysis, profile })
}

export async function evaluateResume(resume: Resume, jdAnalysis: JDAnalysis, evidenceIds: string[]): Promise<Evaluation> {
  return postJson('/api/resume/evaluate', { resume, jd_analysis: jdAnalysis, evidence_ids: evidenceIds })
}

export async function exportResumePdf(resume: Resume): Promise<Blob> {
  const response = await fetch(`${normalizedApiBaseUrl}/api/resume/export-pdf`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(resume) })
  if (!response.ok) throw new GitHubApiError('Unable to export the PDF. Please try again.', response.status)
  return response.blob()
}

export function saveGitHubRepositories(username: string, repositories: GitHubRepository[]) {
  window.sessionStorage.setItem(storageKey(username), JSON.stringify(repositories))
}

export function loadGitHubRepositories(username: string): GitHubRepository[] | null {
  const stored = window.sessionStorage.getItem(storageKey(username))
  if (!stored) return null

  try {
    const repositories: unknown = JSON.parse(stored)
    return Array.isArray(repositories) ? repositories as GitHubRepository[] : null
  } catch {
    window.sessionStorage.removeItem(storageKey(username))
    return null
  }
}

function storageKey(username: string) {
  return `${REPOSITORY_STORAGE_PREFIX}${username.toLowerCase()}`
}

export function saveFlowData<T>(username: string, key: string, value: T) {
  window.sessionStorage.setItem(`gitcv:${key}:${username.toLowerCase()}`, JSON.stringify(value))
}

export function loadFlowData<T>(username: string, key: string): T | null {
  try {
    const value = window.sessionStorage.getItem(`gitcv:${key}:${username.toLowerCase()}`)
    return value ? JSON.parse(value) as T : null
  } catch { return null }
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${normalizedApiBaseUrl}${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  } catch { throw new GitHubApiError('Unable to reach the GitCV API. Please try again.') }
  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok) throw new GitHubApiError(isErrorPayload(payload) ? payload.detail : 'GitCV could not complete that step. Please try again.', response.status)
  return payload as T
}

function isErrorPayload(payload: unknown): payload is { detail: string } {
  return Boolean(
    payload
      && typeof payload === 'object'
      && 'detail' in payload
      && typeof payload.detail === 'string',
  )
}
