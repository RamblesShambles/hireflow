import { Activity } from '../lib/api-client';

interface Props {
  activities: Activity[];
}

function stageBadgeColor(stage: string): string {
  const colors: Record<string, string> = {
    applied: 'bg-blue-100 text-blue-700',
    screening: 'bg-yellow-100 text-yellow-700',
    phone_screen: 'bg-orange-100 text-orange-700',
    interview: 'bg-indigo-100 text-indigo-700',
    technical: 'bg-purple-100 text-purple-700',
    offer: 'bg-emerald-100 text-emerald-700',
    hired: 'bg-green-100 text-green-700',
    rejected: 'bg-red-100 text-red-700',
  };
  return colors[stage] || 'bg-gray-100 text-gray-700';
}

function formatTime(timestamp: string): string {
  const date = new Date(timestamp);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);

  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  return `${diffDays}d ago`;
}

export default function ActivityFeed({ activities }: Props) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white shadow-sm">
      <div className="border-b border-gray-200 px-5 py-4">
        <h3 className="text-base font-semibold text-gray-900">Recent Activity</h3>
      </div>
      <div className="divide-y divide-gray-100">
        {activities.length === 0 ? (
          <div className="px-5 py-8 text-center text-sm text-gray-400">
            No recent activity
          </div>
        ) : (
          activities.slice(0, 10).map((activity) => (
            <div key={activity.id} className="flex items-start gap-3 px-5 py-3">
              <div className="mt-0.5 flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-primary-100 text-xs font-semibold text-primary-700">
                {activity.candidate_name
                  .split(' ')
                  .map((n) => n[0])
                  .join('')
                  .slice(0, 2)}
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-sm text-gray-900">
                  <span className="font-medium">{activity.candidate_name}</span>
                  {activity.type === 'new_application' ? (
                    <span> applied for </span>
                  ) : (
                    <span> moved to </span>
                  )}
                  {activity.type === 'stage_change' && (
                    <span
                      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${stageBadgeColor(
                        activity.stage
                      )}`}
                    >
                      {activity.stage.replace('_', ' ')}
                    </span>
                  )}
                  {activity.type === 'stage_change' && <span> for </span>}
                  <span className="font-medium">{activity.job_title}</span>
                </p>
                <p className="mt-0.5 text-xs text-gray-400">
                  {formatTime(activity.timestamp)}
                </p>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
