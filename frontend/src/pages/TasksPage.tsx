import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { Badge, Card, EmptyState, ErrorBanner, Spinner } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { ApiError } from "@/lib/api";
import { useStartTask, useTasks } from "@/hooks/useTasks";
import type { TaskCategory } from "@/types";

const CATEGORY_LABELS: Record<TaskCategory, string> = {
  SOCIAL_MEDIA: "Social Media",
  WEBSITE_VISIT: "Website Visit",
  SURVEY: "Survey",
  APP_PROMOTION: "App Promotion",
  CONTENT_ENGAGEMENT: "Content Engagement",
  CPA_OFFER: "CPA Offer",
  OTHER: "Other",
};

export function TasksPage() {
  const { data, isLoading, error } = useTasks();
  const startTask = useStartTask();
  const navigate = useNavigate();
  const [actionError, setActionError] = useState<string | null>(null);
  const [startingId, setStartingId] = useState<string | null>(null);

  const onStart = async (taskId: string) => {
    setActionError(null);
    setStartingId(taskId);
    try {
      await startTask.mutateAsync(taskId);
      navigate("/wallet"); // submission created — proof can be added from "My submissions" (wallet page's activity list) for now
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "Couldn't start this task.");
    } finally {
      setStartingId(null);
    }
  };

  if (isLoading) return <Spinner />;
  if (error) return <ErrorBanner message="Couldn't load tasks. Try again shortly." />;

  const tasks = data?.results ?? [];

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold text-ink-900">Available tasks</h1>
      {actionError && <ErrorBanner message={actionError} />}

      {tasks.length === 0 ? (
        <EmptyState title="No tasks available right now" description="Check back soon for new opportunities." />
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {tasks.map((task) => (
            <Card key={task.id}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <Link to={`/tasks/${task.id}`} className="font-medium text-ink-900 hover:underline">
                    {task.title}
                  </Link>
                  <div className="mt-1">
                    <Badge tone="info">{CATEGORY_LABELS[task.category]}</Badge>
                  </div>
                </div>
                <p className="whitespace-nowrap text-lg font-semibold text-brand-700">${task.reward_amount}</p>
              </div>
              <Button
                className="mt-4 w-full"
                isLoading={startingId === task.id}
                onClick={() => onStart(task.id)}
              >
                Start task
              </Button>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
