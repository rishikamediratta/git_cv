import { ResumeWorkspace } from '@/components/gitcv/flow/resume-workspace'
import { PageHeader } from '@/components/gitcv/page-header'
import { SiteNav } from '@/components/gitcv/site-nav'

type PreviewPageProps = {
  searchParams: Promise<{ username?: string }>
}
export default async function PreviewPage({ searchParams }: PreviewPageProps) {
  const { username } = await searchParams
  const normalizedUsername = username?.replace(/^https?:\/\/(www\.)?github\.com\//, '').replace(/\/$/, '') || 'aditirao'

  return (
    <div className="min-h-screen bg-background">
      <SiteNav />
      <main className="mx-auto w-full max-w-7xl px-6 lg:px-10">
        <section className="border-x border-t border-border">
          <div className="px-6 py-10 md:px-12 md:py-14">
            <PageHeader
              index="04"
              eyebrow="Resume preview"
              title="A resume assembled from selected evidence."
              description="Generate, review, edit, evaluate, and export an evidence-backed resume."
            />
          </div>

          <ResumeWorkspace username={normalizedUsername} />
        </section>
      </main>
    </div>
  )
}
