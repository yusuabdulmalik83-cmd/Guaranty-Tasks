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

    const task = data?.results.find((item) => item.id === taskId);
    const taskWindow = task?.target_url
      ? window.open("about:blank", "_blank")
      : null;

    try {
      await startTask.mutateAsync(taskId);

      navigate(`/tasks/${taskId}`);

      if (task?.target_url) {
        if (taskWindow) {
          taskWindow.location.href = task.target_url;
        } else {
          setActionError(
            "Your browser blocked the task website. Allow pop-ups and try again."
          );
        }
      }
    } catch (err) {
      const alreadyStarted =
        err instanceof ApiError &&
        err.message.toLowerCase().includes("already started or completed");

      if (alreadyStarted && task?.target_url) {
        navigate(`/tasks/${taskId}`);
        if (taskWindow) {
          taskWindow.location.href = task.target_url;
        } else {
          setActionError(
            "Your browser blocked the task website. Allow pop-ups and try again."
          );
        }
      } else {
        taskWindow?.close();
        setActionError(
          err instanceof ApiError ? err.message : "Couldn't start this task."
        );
      }
    } finally {
      setStartingId(null);
    }
  };

  if (isLoading) return <Spinner />;
  if (error) {
    return <ErrorBanner message="Couldn't load tasks. Try again shortly." />;
  }

  const tasks = data?.results ?? [];

  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#00d084]">
          Earn rewards
        </p>
        <h1 className="mt-2 text-2xl font-extrabold tracking-tight text-white">
          Available Tasks
        </h1>
        <p className="mt-1 text-sm text-[#91a198]">
          Complete tasks and earn rewards into your wallet.
        </p>
      </div>

      {actionError && <ErrorBanner message={actionError} />}

      <div className="flex items-center justify-between rounded-2xl border border-[#233b2c] bg-[#101713] px-4 py-3">
        <span className="text-sm text-[#91a198]">Available opportunities</span>
        <span className="rounded-full border border-[#00d084]/20 bg-[#00d084]/10 px-3 py-1 text-sm font-bold text-[#00d084]">
          {tasks.length}
        </span>
      </div>

      {tasks.length === 0 ? (
        <EmptyState
          title="No tasks available right now"
          description="Check back soon for new opportunities."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {tasks.map((task) => (
            <Card
              key={task.id}
              className="flex h-full flex-col justify-between gap-5"
            >
              <div>
                <div className="mb-4 flex items-start justify-between gap-3">
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[#00d084]/20 bg-[#00d084]/10 text-xl text-[#00d084]">
                    ◆
                  </div>
                  <Badge tone="info">
                    {CATEGORY_LABELS[task.category]}
                  </Badge>
                </div>

                <Link
                  to={`/tasks/${task.id}`}
                  className="text-base font-bold text-white transition hover:text-[#00d084]"
                >
                  {task.title}
                </Link>

                <div className="mt-5 rounded-xl border border-[#e8bd55]/15 bg-[#e8bd55]/5 p-3">
                  <p className="text-[10px] font-bold uppercase tracking-widest text-[#91a198]">
                    Task reward
                  </p>
                  <p className="mt-1 text-2xl font-extrabold text-[#e8bd55]">
                    ${task.reward_amount}
                  </p>
                </div>
              </div>

              <Button
                className="w-full"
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
