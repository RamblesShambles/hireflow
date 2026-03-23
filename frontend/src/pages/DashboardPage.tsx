export default function DashboardPage() {
  return (
    <div>
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Open Jobs', value: '—', color: 'bg-primary-50 text-primary-700' },
          { label: 'Total Candidates', value: '—', color: 'bg-emerald-50 text-emerald-700' },
          { label: 'Interviews Today', value: '—', color: 'bg-amber-50 text-amber-700' },
          { label: 'Offers Pending', value: '—', color: 'bg-rose-50 text-rose-700' },
        ].map((card) => (
          <div
            key={card.label}
            className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm"
          >
            <p className="text-sm font-medium text-gray-500">{card.label}</p>
            <p className={`mt-2 text-3xl font-bold ${card.color.split(' ')[1]}`}>
              {card.value}
            </p>
          </div>
        ))}
      </div>

      <div className="mt-8 rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">Recent Activity</h2>
        <p className="mt-4 text-sm text-gray-500">No recent activity yet.</p>
      </div>
    </div>
  );
}
