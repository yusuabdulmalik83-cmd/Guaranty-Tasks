import { Button } from "@/components/ui/Button";
import { Card, EmptyState, Spinner } from "@/components/ui/Misc";
import {
  useMarkAllNotificationsRead,
  useMarkNotificationRead,
  useNotificationPreferences,
  useNotifications,
  useUpdateNotificationPreferences,
} from "@/hooks/useNotifications";

export function NotificationsPage() {
  const { data, isLoading } = useNotifications();
  const markRead = useMarkNotificationRead();
  const markAllRead = useMarkAllNotificationsRead();
  const { data: preferences } = useNotificationPreferences();
  const updatePreferences = useUpdateNotificationPreferences();

  const notifications = data?.results ?? [];
  const hasUnread = notifications.some((n) => !n.is_read);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-ink-900">Notifications</h1>
        {hasUnread && (
          <Button variant="ghost" onClick={() => markAllRead.mutate()}>
            Mark all read
          </Button>
        )}
      </div>

      <Card className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-ink-900">Email notifications</p>
          <p className="text-xs text-ink-500">In-app notifications are always on.</p>
        </div>
        <label className="relative inline-flex cursor-pointer items-center">
          <input
            type="checkbox"
            checked={preferences?.email_enabled ?? true}
            onChange={(e) => updatePreferences.mutate(e.target.checked)}
            className="peer sr-only"
          />
          <div className="h-6 w-11 rounded-full bg-ink-200 transition-colors peer-checked:bg-brand-600 after:absolute after:left-0.5 after:top-0.5 after:h-5 after:w-5 after:rounded-full after:bg-white after:transition-transform peer-checked:after:translate-x-5" />
        </label>
      </Card>

      {isLoading ? (
        <Spinner />
      ) : notifications.length === 0 ? (
        <EmptyState title="You're all caught up" />
      ) : (
        <div className="flex flex-col gap-2">
          {notifications.map((n) => (
            <Card key={n.id} className={n.is_read ? "" : "border-brand-200 bg-brand-50/40"}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-sm font-medium text-ink-900">{n.title}</p>
                  <p className="text-sm text-ink-500">{n.message}</p>
                  <p className="mt-1 text-xs text-ink-400">{new Date(n.created_at).toLocaleString()}</p>
                </div>
                {!n.is_read && (
                  <button
                    onClick={() => markRead.mutate(n.id)}
                    className="whitespace-nowrap text-xs font-medium text-brand-700 hover:underline"
                  >
                    Mark read
                  </button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
