'use client'

import { Download, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'

import { Button } from '@/components/ui/button'
import { evaluateResume, exportResumePdf, generateResume, loadFlowData, saveFlowData, type Evaluation, type JDAnalysis, type ProjectMatch, type Resume } from '@/lib/github'

export function ResumeWorkspace({ username }: { username: string }) {
  const [analysis, setAnalysis] = useState<JDAnalysis | null>(null)
  const [projects, setProjects] = useState<ProjectMatch[]>([])
  const [resume, setResume] = useState<Resume | null>(null)
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null)
  const [profile, setProfile] = useState({ name: '', email: '', location: '', github_url: `https://github.com/${username}` })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setAnalysis(loadFlowData<JDAnalysis>(username, 'jd'))
    setProjects(loadFlowData<ProjectMatch[]>(username, 'selected') ?? [])
    setResume(loadFlowData<Resume>(username, 'resume'))
  }, [username])

  async function createResume() {
    if (!analysis || projects.length === 0) { setError('Selected repository evidence is missing. Return to the selection step.'); return }
    setLoading(true); setError(null)
    try {
      const generated = await generateResume(projects, analysis, profile)
      updateResume(generated)
      await evaluateChanges(generated)
    } catch (caughtError) { setError(caughtError instanceof Error ? caughtError.message : 'Unable to generate the resume.') } finally { setLoading(false) }
  }

  function updateResume(nextResume: Resume) {
    setResume(nextResume)
    saveFlowData(username, 'resume', nextResume)
  }

  async function evaluateChanges(candidate = resume) {
    if (!analysis || !candidate) return
    setLoading(true); setError(null)
    try {
      const evidenceIds = projects.flatMap((project) => project.matched_skills.flatMap((skill) => skill.evidence_ids))
      setEvaluation(await evaluateResume(candidate, analysis, evidenceIds))
    } catch (caughtError) { setError(caughtError instanceof Error ? caughtError.message : 'Unable to evaluate the edited resume.') } finally { setLoading(false) }
  }

  async function downloadPdf() {
    if (!resume) return
    try {
      const blob = await exportResumePdf(resume)
      const url = URL.createObjectURL(blob); const link = document.createElement('a')
      link.href = url; link.download = 'gitcv-resume.pdf'; link.click(); URL.revokeObjectURL(url)
    } catch (caughtError) { setError(caughtError instanceof Error ? caughtError.message : 'Unable to export the PDF.') }
  }

  if (!analysis || projects.length === 0) return <p className="p-6 text-muted-foreground">Resume data is missing. Return to the selection step to choose matched repositories.</p>
  return <div className="grid border-t border-border lg:grid-cols-[minmax(0,1fr)_320px]">
    <div className="grid-backdrop border-b border-border p-6 md:p-10 lg:border-b-0 lg:border-r">
      {!resume ? <section className="mx-auto max-w-2xl border border-paper-border bg-paper p-6 text-paper-foreground shadow-sm md:p-10">
        <h2 className="text-xl font-semibold">Add your details</h2><p className="mt-1 text-sm text-paper-muted">Only information you enter is treated as user-provided evidence.</p>
        <div className="mt-5 grid gap-3 sm:grid-cols-2">{(['name', 'email', 'location', 'github_url'] as const).map((field) => <label key={field} className="text-sm capitalize">{field.replace('_', ' ')}<input value={profile[field]} onChange={(event) => setProfile({ ...profile, [field]: event.target.value })} className="mt-1 w-full border border-paper-border bg-white px-3 py-2" /></label>)}</div>
        <Button className="mt-6" variant="brand" onClick={createResume} disabled={loading}>{loading ? 'Generating...' : 'Generate evidence-based resume'}<Sparkles /></Button>
      </section> : <ResumeDocument resume={resume} onChange={updateResume} />}
    </div>
    <aside className="flex flex-col">
      <div className="flex flex-col gap-4 border-b border-border p-6 md:p-8">
        <span className="label-mono text-faint">jd / resume match</span>
        <div className="flex items-end gap-2"><span className="text-6xl font-semibold leading-none tracking-tight text-foreground">{evaluation?.match_score ?? '—'}</span><span className="label-mono mb-2 text-brand">% match</span></div>
        <div className="h-1.5 w-full bg-surface-2"><div className="h-full bg-brand" style={{ width: `${evaluation?.match_score ?? 0}%` }} /></div>
        <span className="label-mono text-faint">{evaluation ? `${evaluation.jd_coverage}% JD coverage` : 'Calculated after generation'}</span>
        {resume ? <><Button variant="outline" onClick={() => void evaluateChanges()} disabled={loading}>Evaluate changes</Button><Button variant="brand" onClick={downloadPdf}><Download />Export PDF</Button></> : null}
      </div>
      <div className="flex flex-col gap-4 p-6 md:p-8"><span className="label-mono text-muted-foreground">evidence / gaps</span>
        <SkillGroup title="Demonstrated" skills={evaluation?.demonstrated_skills.map((item) => item.skill) ?? []} />
        <SkillGroup title="Not demonstrated in available evidence" skills={evaluation?.missing_skills.map((item) => item.skill) ?? []} />
        {evaluation?.unsupported_claims.map((item) => <p key={item.skill} className="text-xs text-destructive">Unsupported: {item.skill}</p>)}
      </div>
    </aside>
    {error ? <p className="col-span-full border-t border-border p-4 text-sm text-destructive" role="alert">{error}</p> : null}
  </div>
}

function ResumeDocument({ resume, onChange }: { resume: Resume; onChange: (resume: Resume) => void }) {
  return <article className="mx-auto max-w-2xl border border-paper-border bg-paper p-6 text-paper-foreground shadow-sm md:p-10">
    <header className="border-b border-paper-border pb-5"><h2 className="text-2xl font-semibold">{resume.target_role || 'Tailored Resume'}</h2><textarea aria-label="Professional summary" value={resume.summary} onChange={(event) => onChange({ ...resume, summary: event.target.value })} className="mt-3 w-full resize-y bg-transparent text-sm leading-relaxed text-paper-muted outline-none" /></header>
    <section className="mt-5"><h3 className="font-mono text-[0.65rem] uppercase tracking-[0.14em] text-paper-muted">Skills</h3><p contentEditable suppressContentEditableWarning onBlur={(event) => onChange({ ...resume, skills: event.currentTarget.textContent?.split(',').map((item) => item.trim()).filter(Boolean) ?? [] })} className="mt-2 text-sm">{resume.skills.join(', ')}</p></section>
    <section className="mt-5"><h3 className="font-mono text-[0.65rem] uppercase tracking-[0.14em] text-paper-muted">Projects</h3>{resume.projects.map((project, projectIndex) => <div key={project.name} className="mt-4"><h4 className="font-medium">{project.name}</h4><p className="text-xs text-paper-muted">{project.technologies.join(' · ')}</p><ul className="mt-2 space-y-1">{project.bullets.map((bullet, bulletIndex) => <li key={bulletIndex} contentEditable suppressContentEditableWarning onBlur={(event) => { const projects = structuredClone(resume.projects); projects[projectIndex].bullets[bulletIndex].text = event.currentTarget.textContent ?? ''; onChange({ ...resume, projects }) }} className="text-sm leading-relaxed text-paper-muted">• {bullet.text}</li>)}</ul></div>)}</section>
  </article>
}

function SkillGroup({ title, skills }: { title: string; skills: string[] }) { return skills.length ? <div><p className="mb-1 text-xs font-medium">{title}</p><p className="text-xs text-muted-foreground">{skills.join(', ')}</p></div> : null }
