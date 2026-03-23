export default function CandidatesPage() {
  return (
    <div className="rounded-xl border border-gray-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-gray-200 px-6 py-4">
        <h2 className="text-lg font-semibold text-gray-900">Candidates</h2>
        <button className="rounded-lg bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 transition-colors">
          + Add Candidate
        </button>
      </div>
      <div className="p-6">
        <p className="text-sm text-gray-500">No candidates yet.</p>
      </div>
    </div>
  );
}
