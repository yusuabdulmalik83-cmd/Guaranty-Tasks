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
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#00d084]">
            Stay updated
          </p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-white">
            Notifications
          </h1>
          <p className="mt-1 text-sm text-[#91a198]">
            Keep track of your account activity and updates.
          </p>
        </div>

        {hasUnread && (
          <Button
            variant="secondary"
            onClick={() => markAllRead.mutate()}
          >
            Mark all read
          </Button>
        )}
      </div>

      <Card className="flex items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-bold text-white">
            Email notifications
          </h2>
          <p className="mt-1 text-xs text-[#91a198]">
            In-app notifications are always on.
          </p>
        </div>

        <label className="relative inline-flex shrink-0 cursor-pointer items-center">
          <input
            type="checkbox"
            checked={preferences?.email_enabled ?? true}
            onChange={(e) =>
              updatePreferences.mutate(e.target.checked)
            }
            className="peer sr-only"
          />
          <div className="h-6 w-11 rounded-full bg-[#34463b] transition-colors peer-checked:bg-[#08794f] after:absolute after:left-0.5 after:top-0.5 after:h-5 after:w-5 after:rounded-full after:bg-white after:transition-transform peer-checked:after:translate-x-5" />
          <span className="sr-only">Enable email notifications</span>
        </label>
      </Card>

      <div>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-bold text-white">
            Recent activity
          </h2>
          <span className="text-xs text-[#91a198]">
            {notifications.length} notifications
          </span>
        </div>

        {isLoading ? (
          <div className="flex justify-center py-10">
            <Spinner />
          </div>
        ) : notifications.length === 0 ? (
          <EmptyState
            title="You're all caught up"
            description="New account updates and activity will appear here."
          />
        ) : (
          <div className="flex flex-col gap-3">
            {notifications.map((n) => (
              <Card
                key={n.id}
                className={
                  n.is_read
                    ? "p-4"
                    : "border-[#08794f]/50 bg-gradient-to-r from-[#123022] to-[#101713] p-4"
                }
              >
                <div className="flex items-start gap-3">
                  <div
                    className={`mt-1 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
                      n.is_read
                        ? "bg-[#1b2921] text-[#91a198]"
                        : "border border-[#00d084]/20 bg-[#00d084]/10 text-[#00d084]"
                    }`}
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      width="20"
                      height="20"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.8"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
                      <path d="M10 21h4" />
                    </svg>
                  </div>

                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-bold text-white">
                        {n.title}
                      </h3>

                      {!n.is_read && (
                        <span className="h-2 w-2 rounded-full bg-[#00d084]" />
                      )}
                    </div>

                    <p className="mt-1 text-sm leading-relaxed text-[#b2c1b8]">
                      {n.message}
                    </p>

                    <p className="mt-2 text-xs text-[#718278]">
                      {new Date(n.created_at).toLocaleString()}
                    </p>

                    {!n.is_read && (
                      <button
                        onClick={() => markRead.mutate(n.id)}
                        className="mt-3 text-xs font-semibold text-[#00d084] transition-colors hover:text-[#65e9b6]"
                      >
                        Mark as read
                      </button>
                    )}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
