'use client'

import { ArrowRight, GitFork, Star } from 'lucide-react'
import { useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  fetchGitHubRepositories,
  loadGitHubRepositories,
  loadFlowData,
  matchRepositories,
  saveGitHubRepositories,
  saveFlowData,
  type GitHubRepository, type JDAnalysis, type MatchResult,
} from '@/lib/github'
import { cn } from '@/lib/utils'

export function RepoSelection({ username }: { username?: string }) {
  const router = useRouter()
  const [selected, setSelected] = useState<string[]>([])
  const [repositories, setRepositories] = useState<GitHubRepository[]>([])
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(Boolean(username))
  const [analysis, setAnalysis] = useState<JDAnalysis | null>(null)
  const [matchResult, setMatchResult] = useState<MatchResult | null>(null)

  useEffect(() => {
    let isActive = true

    async function loadRepositories() {
      if (!username) {
        setError('Enter a GitHub username to load repositories.')
        setIsLoading(false)
        return
      }

      const storedRepositories = loadGitHubRepositories(username)
      const storedAnalysis = loadFlowData<JDAnalysis>(username, 'jd')
      if (!storedAnalysis) {
        setError('Job-description analysis is missing. Return to the previous step and try again.')
        setIsLoading(false)
        return
      }
      setAnalysis(storedAnalysis)
      if (storedRepositories) {
        setRepositories(storedRepositories)
        setIsLoading(false)
        return
      }

      try {
        const fetchedRepositories = await fetchGitHubRepositories(username)
        if (!isActive) return
        saveGitHubRepositories(username, fetchedRepositories)
        setRepositories(fetchedRepositories)
      } catch (caughtError) {
        if (!isActive) return
        setError(
          caughtError instanceof Error
            ? caughtError.message
            : 'Unable to load GitHub repositories. Please try again.',
        )
      } finally {
        if (isActive) setIsLoading(false)
      }
    }

    void loadRepositories()

    return () => {
      isActive = false
    }
  }, [username])

  useEffect(() => {
    if (!analysis || repositories.length === 0) return
    const currentAnalysis = analysis
    let active = true
    async function rank() {
      try {
        const result = await matchRepositories(repositories, currentAnalysis)
        if (!active) return
        setMatchResult(result)
        setSelected(result.ranked_projects.filter((item) => item.relevance_score > 0).slice(0, 3).map((item) => item.repo_name))
      } catch (caughtError) { if (active) setError(caughtError instanceof Error ? caughtError.message : 'Unable to rank repositories.') }
    }
    void rank()
    return () => { active = false }
  }, [analysis, repositories])

  function toggleRepository(name: string) {
    setSelected((current) =>
      current.includes(name)
        ? current.filter((repo) => repo !== name)
        : [...current, name],
    )
  }

  function continueToPreview() {
    if (!username || !matchResult) return
    saveFlowData(username, 'selected', matchResult.ranked_projects.filter((project) => selected.includes(project.repo_name)))
    router.push(`/preview?username=${encodeURIComponent(username)}`)
  }

  return (
    <div className="border border-border bg-surface">
      <div className="flex items-center justify-between border-b border-border px-4 py-2.5">
        <span className="label-mono flex items-center gap-2 text-muted-foreground">
          <span aria-hidden className="size-1.5 bg-brand" />/ repositories
        </span>
        <span className="label-mono text-faint">{selected.length} selected</span>
      </div>

      {analysis ? <div className="border-b border-border bg-background/40 px-4 py-3 text-sm text-muted-foreground"><span className="font-medium text-foreground">{analysis.target_role || 'Target role'}</span> · Required: {analysis.required_skills.join(', ') || 'No skills extracted'}</div> : null}
      <ul>
        {isLoading ? (
          <li className="p-4 text-sm text-muted-foreground">Loading repositories...</li>
        ) : error ? (
          <li className="p-4 text-sm text-destructive" role="alert">{error}</li>
        ) : repositories.length === 0 ? (
          <li className="p-4 text-sm text-muted-foreground">No public repositories found for this account.</li>
        ) : repositories.map((repo) => {
          const isSelected = selected.includes(repo.name)
          const match = matchResult?.ranked_projects.find((item) => item.repo_name === repo.name)
          return (
            <li key={repo.name} className="border-b border-border last:border-b-0">
              <button
                type="button"
                aria-pressed={isSelected}
                onClick={() => toggleRepository(repo.name)}
                className={cn(
                  'flex w-full flex-col gap-3 p-4 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ring',
                  isSelected ? 'bg-brand-muted' : 'hover:bg-background/40',
                )}
              >
                <div className="flex items-center justify-between gap-3">
                  <span className="truncate font-mono text-sm text-foreground">{repo.name}</span>
                  <span className="flex items-center gap-2">{match ? <Badge variant="brand" size="sm">{Math.round(match.relevance_score * 100)}% match</Badge> : null}{isSelected ? <Badge variant="brand" size="sm">selected</Badge> : null}</span>
                </div>
                <p className="text-sm leading-relaxed text-muted-foreground">{repo.description}</p>
                <div className="flex flex-wrap items-center gap-1.5">
                  {Object.keys(repo.languages || {}).length > 0 ? Object.keys(repo.languages).map((tech) => <Badge key={tech} size="sm">{tech}</Badge>) : repo.tech.map((tech) => <Badge key={tech} size="sm">{tech}</Badge>)}
                </div>
                {match ? <p className="text-xs text-muted-foreground">{match.evidence_summary}</p> : null}
                {repo.readme_excerpt ? <p title={repo.readme_excerpt} className="line-clamp-2 text-xs leading-relaxed text-faint">README: {repo.readme_excerpt}</p> : null}
                <div className="flex items-center gap-4">
                  <span className="label-mono inline-flex items-center gap-1 text-faint"><Star className="size-3" />{repo.stars}</span>
                  <span className="label-mono inline-flex items-center gap-1 text-faint"><GitFork className="size-3" />{repo.forks}</span>
                </div>
              </button>
            </li>
          )
        })}
      </ul>

      <div className="flex items-center justify-between gap-4 border-t border-border p-4">
        <span className="label-mono text-faint">live GitHub repository data</span>
        <Button type="button" variant="brand" size="lg" onClick={continueToPreview} disabled={selected.length === 0 || isLoading || Boolean(error) || !matchResult}>
          Continue
          <ArrowRight />
        </Button>
      </div>
    </div>
  )
}
