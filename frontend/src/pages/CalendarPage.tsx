export default function CalendarPage() {
  return (
    <div className="rounded-xl border border-gray-200 bg-white shadow-sm">
      <div className="border-b border-gray-200 px-6 py-4">
        <h2 className="text-lg font-semibold text-gray-900">Interview Calendar</h2>
      </div>
      <div className="p-6">
        <p className="text-sm text-gray-500">No interviews scheduled yet.</p>
      </div>
    </div>
  );
}
