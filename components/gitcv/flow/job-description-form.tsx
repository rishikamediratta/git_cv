'use client'

import { ArrowRight } from 'lucide-react'
import { useRouter } from 'next/navigation'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import { analyzeJobDescription, saveFlowData } from '@/lib/github'

export function JobDescriptionForm({ username }: { username?: string }) {
  const router = useRouter()
  const [jobDescription, setJobDescription] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = jobDescription.trim()
    if (!value) return

    if (!username) { setError('Return to the GitHub step and enter a username first.'); return }
    setError(null); setIsLoading(true)
    try {
      const analysis = await analyzeJobDescription(value)
      saveFlowData(username, 'jd', analysis)
      router.push(`/select?username=${encodeURIComponent(username)}`)
    } catch (caughtError) { setError(caughtError instanceof Error ? caughtError.message : 'Unable to analyze the job description.') } finally { setIsLoading(false) }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      <label htmlFor="job-description" className="label-mono text-muted-foreground">
        Job description
      </label>
      <textarea
        id="job-description"
        value={jobDescription}
        onChange={(event) => setJobDescription(event.target.value)}
        placeholder="Paste the job description here..."
        required
        className="flex min-h-52 w-full resize-y border border-input bg-surface px-3 py-3 text-sm leading-relaxed text-foreground transition-colors outline-none placeholder:text-faint focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/40"
      />
      <div className="flex justify-end">
        <Button type="submit" variant="brand" size="lg" disabled={!jobDescription.trim() || isLoading}>
          {isLoading ? 'Analyzing...' : 'Continue'}
          <ArrowRight />
        </Button>
      </div>
      {error ? <p className="label-mono text-destructive" role="alert">{error}</p> : null}
    </form>
  )
}
