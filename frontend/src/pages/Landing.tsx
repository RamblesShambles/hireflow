import { Link } from 'react-router-dom';

const features = [
  {
    title: 'Kanban Pipeline',
    description:
      'Drag and drop candidates through customizable hiring stages. See your entire pipeline at a glance.',
    icon: (
      <svg className="h-7 w-7" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 4.5v15m6-15v15m-10.875 0h15.75c.621 0 1.125-.504 1.125-1.125V5.625c0-.621-.504-1.125-1.125-1.125H4.125C3.504 4.5 3 5.004 3 5.625v12.75c0 .621.504 1.125 1.125 1.125Z" />
      </svg>
    ),
  },
  {
    title: 'Interview Scheduling',
    description:
      'Coordinate interviews with a weekly calendar view. Schedule phone screens, video calls, and on-site meetings.',
    icon: (
      <svg className="h-7 w-7" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" d="M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 0 1 2.25-2.25h13.5A2.25 2.25 0 0 1 21 7.5v11.25m-18 0A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75m-18 0v-7.5A2.25 2.25 0 0 1 5.25 9h13.5A2.25 2.25 0 0 1 21 11.25v7.5" />
      </svg>
    ),
  },
  {
    title: 'Team Scorecards',
    description:
      'Structured interview evaluations with multi-dimensional scoring. Compare candidates objectively.',
    icon: (
      <svg className="h-7 w-7" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" d="M11.48 3.499a.562.562 0 0 1 1.04 0l2.125 5.111a.563.563 0 0 0 .475.345l5.518.442c.499.04.701.663.321.988l-4.204 3.602a.563.563 0 0 0-.182.557l1.285 5.385a.562.562 0 0 1-.84.61l-4.725-2.885a.562.562 0 0 0-.586 0L6.982 20.54a.562.562 0 0 1-.84-.61l1.285-5.386a.562.562 0 0 0-.182-.557l-4.204-3.602a.562.562 0 0 1 .321-.988l5.518-.442a.563.563 0 0 0 .475-.345L11.48 3.5Z" />
      </svg>
    ),
  },
  {
    title: 'Hiring Analytics',
    description:
      'Track time-to-hire, conversion rates, and candidate sources. Data-driven decisions for your recruiting process.',
    icon: (
      <svg className="h-7 w-7" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 0 1 3 19.875v-6.75ZM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V8.625ZM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V4.125Z" />
      </svg>
    ),
  },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-white">
      {/* Navigation */}
      <nav className="border-b border-gray-100">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <img src="/logo.png" alt="HireFlow" className="h-8 w-8" />
            <span className="text-xl font-bold text-gray-900">HireFlow</span>
          </div>
          <div className="flex items-center gap-4">
            <Link
              to="/dashboard"
              className="rounded-lg bg-primary-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition-colors hover:bg-primary-700"
            >
              Open Dashboard
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="mx-auto max-w-7xl px-6 py-20 text-center">
        <h1 className="text-5xl font-extrabold tracking-tight text-gray-900 sm:text-6xl">
          Hire Smarter,{' '}
          <span className="text-primary-600">Faster</span>
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg text-gray-600">
          The modern applicant tracking system for growing teams. Track candidates through
          every stage, schedule interviews, and make data-driven hiring decisions.
        </p>
        <div className="mt-10 flex items-center justify-center gap-4">
          <Link
            to="/dashboard"
            className="rounded-lg bg-primary-600 px-6 py-3 text-base font-semibold text-white shadow-md transition-all hover:bg-primary-700 hover:shadow-lg"
          >
            Get Started
          </Link>
          <a
            href="#features"
            className="rounded-lg border border-gray-300 px-6 py-3 text-base font-semibold text-gray-700 transition-colors hover:bg-gray-50"
          >
            Learn More
          </a>
        </div>
      </section>

      {/* Dashboard Preview */}
      <section className="mx-auto max-w-7xl px-6 pb-16">
        <div className="overflow-hidden rounded-2xl border border-gray-200 bg-gray-50 shadow-xl">
          <div className="flex items-center gap-2 border-b border-gray-200 bg-gray-100 px-4 py-3">
            <div className="h-3 w-3 rounded-full bg-red-400" />
            <div className="h-3 w-3 rounded-full bg-yellow-400" />
            <div className="h-3 w-3 rounded-full bg-green-400" />
            <span className="ml-4 text-xs text-gray-400">HireFlow Dashboard</span>
          </div>
          <div className="p-6">
            {/* Mock summary cards */}
            <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
              {[
                { label: 'Open Jobs', value: '3', color: 'bg-indigo-50 text-indigo-600' },
                { label: 'Total Candidates', value: '15', color: 'bg-emerald-50 text-emerald-600' },
                { label: 'Interviews Today', value: '4', color: 'bg-amber-50 text-amber-600' },
                { label: 'Offers Pending', value: '1', color: 'bg-purple-50 text-purple-600' },
              ].map((card) => (
                <div key={card.label} className="rounded-xl border border-gray-200 bg-white p-4">
                  <p className="text-xs font-medium text-gray-500">{card.label}</p>
                  <p className="mt-1 text-2xl font-bold text-gray-900">{card.value}</p>
                </div>
              ))}
            </div>
            {/* Mock funnel bars */}
            <div className="mt-6 space-y-2">
              {[
                { stage: 'Applied', pct: 100 },
                { stage: 'Screening', pct: 65 },
                { stage: 'Interview', pct: 40 },
                { stage: 'Offer', pct: 15 },
                { stage: 'Hired', pct: 8 },
              ].map((row) => (
                <div key={row.stage} className="flex items-center gap-3">
                  <span className="w-20 text-xs font-medium text-gray-500">{row.stage}</span>
                  <div className="flex-1">
                    <div
                      className="h-5 rounded-r bg-primary-500 transition-all"
                      style={{ width: `${row.pct}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="bg-gray-50 py-20">
        <div className="mx-auto max-w-7xl px-6">
          <div className="text-center">
            <h2 className="text-3xl font-bold tracking-tight text-gray-900">
              Everything you need to hire great people
            </h2>
            <p className="mx-auto mt-4 max-w-2xl text-gray-600">
              From job posting to offer letter, HireFlow keeps your entire hiring process
              organized and efficient.
            </p>
          </div>

          <div className="mt-16 grid grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-4">
            {features.map((feature) => (
              <div
                key={feature.title}
                className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm transition-shadow hover:shadow-md"
              >
                <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary-100 text-primary-600">
                  {feature.icon}
                </div>
                <h3 className="mt-4 text-base font-semibold text-gray-900">
                  {feature.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-gray-600">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20">
        <div className="mx-auto max-w-4xl px-6 text-center">
          <h2 className="text-3xl font-bold tracking-tight text-gray-900">
            Ready to streamline your hiring?
          </h2>
          <p className="mt-4 text-lg text-gray-600">
            Start tracking candidates in minutes. No setup required.
          </p>
          <Link
            to="/dashboard"
            className="mt-8 inline-block rounded-lg bg-primary-600 px-8 py-3 text-base font-semibold text-white shadow-md transition-all hover:bg-primary-700 hover:shadow-lg"
          >
            Open Dashboard
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-200 bg-gray-50 py-8">
        <div className="mx-auto max-w-7xl px-6 text-center text-sm text-gray-500">
          HireFlow &mdash; Applicant Tracking System
        </div>
      </footer>
    </div>
  );
}
