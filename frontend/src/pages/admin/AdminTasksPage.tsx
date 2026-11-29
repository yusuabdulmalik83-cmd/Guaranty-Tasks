import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { ApiError } from "@/lib/api";
import { Badge, Card, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select, TextArea } from "@/components/ui/FormControls";
import {
  useAdminTasks,
  useCreateTask,
  useUpdateTask,
} from "@/hooks/useAdmin";
import {
  adminTaskSchema,
  type AdminTaskFormValues,
} from "@/schemas/admin";
import type { AdminTask } from "@/types";

function TaskMetric({
  label,
  value,
  icon,
  tone,
}: {
  label: string;
  value: string | number;
  icon: string;
  tone: "emerald" | "gold" | "blue";
}) {
  const tones = {
    emerald: "border-emerald-400/20 bg-emerald-400/10 text-emerald-400",
    gold: "border-amber-300/20 bg-amber-300/10 text-amber-300",
    blue: "border-sky-400/20 bg-sky-400/10 text-sky-400",
  };

  return (
    <div className="rounded-2xl border border-white/[0.07] bg-[#101713] p-4 sm:p-5">
      <div className="flex items-center justify-between gap-2">
        <p className="text-[11px] font-medium text-[#91a198] sm:text-xs">
          {label}
        </p>
        <span className={`flex h-9 w-9 items-center justify-center rounded-xl border text-base ${tones[tone]}`}>
          {icon}
        </span>
      </div>
      <p className="mt-3 break-words text-2xl font-black text-white sm:text-3xl">
        {value}
      </p>
      <div className="mt-3 h-1 overflow-hidden rounded-full bg-white/[0.06]">
        <div className={`h-full w-1/2 rounded-full ${tone === "emerald" ? "bg-emerald-400" : tone === "gold" ? "bg-amber-300" : "bg-sky-400"}`} />
      </div>
    </div>
  );
}

function TaskForm({
  task,
  onDone,
}: {
  task?: AdminTask;
  onDone: () => void;
}) {
  const createTask = useCreateTask();
  const updateTask = useUpdateTask();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<AdminTaskFormValues>({
    resolver: zodResolver(adminTaskSchema),
    defaultValues: task
      ? {
          title: task.title,
          description: task.description || "",
          category: task.category,
          reward_amount: task.reward_amount,
          instructions: task.instructions || "",
          target_url: task.target_url || "",
          proof_required: task.proof_required,
          proof_instructions: task.proof_instructions || "",
          daily_limit: task.daily_limit?.toString() || "",
          max_completions: task.max_completions?.toString() || "",
          status: task.status,
        }
      : {
          proof_required: true,
          status: "DRAFT",
          category: "OTHER",
        },
  });

  const onSubmit = async (values: AdminTaskFormValues) => {
    setServerError(null);

    const payload = {
      ...values,
      daily_limit: values.daily_limit ? Number(values.daily_limit) : null,
      max_completions: values.max_completions
        ? Number(values.max_completions)
        : null,
    };

    try {
      if (task) {
        await updateTask.mutateAsync({ taskId: task.id, payload });
      } else {
        await createTask.mutateAsync(payload);
      }
      onDone();
    } catch (err) {
      setServerError(
        err instanceof ApiError ? err.message : "Couldn't save this task."
      );
    }
  };

  return (
    <section className="overflow-hidden rounded-3xl border border-emerald-400/20 bg-[#101713]">
      <div className="border-b border-white/[0.07] bg-[#0d2118] p-5 sm:p-6">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-emerald-300">
          Task configuration / Editor
        </p>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-black text-white">
              {task ? "Edit platform task" : "Create new task"}
            </h2>
            <p className="mt-1 text-xs text-emerald-100/55">
              Configure task details, rewards and completion requirements.
            </p>
          </div>
          <span className="rounded-xl border border-amber-300/20 bg-amber-300/[0.08] px-3 py-2 text-[10px] font-bold text-amber-200">
            {task ? "EDIT MODE" : "NEW TASK"}
          </span>
        </div>
      </div>

      <div className="p-4 sm:p-6">
        {serverError && (
          <div className="mb-4 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-300">
            {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <Input
                label="Task title"
                error={errors.title?.message}
                {...register("title")}
              />
            </div>

            <div className="sm:col-span-2">
              <TextArea
                label="Description"
                error={errors.description?.message}
                {...register("description")}
              />
            </div>

            <Select
              label="Category"
              error={errors.category?.message}
              {...register("category")}
            >
              {[
                "SOCIAL_MEDIA",
                "WEBSITE_VISIT",
                "SURVEY",
                "APP_PROMOTION",
                "CONTENT_ENGAGEMENT",
                "CPA_OFFER",
                "OTHER",
              ].map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </Select>

            <Input
              label="Reward amount"
              error={errors.reward_amount?.message}
              {...register("reward_amount")}
            />

            <div className="sm:col-span-2">
              <TextArea
                label="Task instructions"
                error={errors.instructions?.message}
                {...register("instructions")}
              />
            </div>

            <div className="sm:col-span-2">
              <Input
                label="Target URL"
                error={errors.target_url?.message}
                {...register("target_url")}
              />
            </div>

            <Input
              label="Daily limit (optional)"
              error={errors.daily_limit?.message}
              {...register("daily_limit")}
            />

            <Input
              label="Maximum completions (optional)"
              error={errors.max_completions?.message}
              {...register("max_completions")}
            />
          </div>

          <div className="rounded-2xl border border-emerald-400/15 bg-[#0b120e] p-4">
            <label className="flex cursor-pointer items-center gap-3">
              <input
                type="checkbox"
                {...register("proof_required")}
                className="h-4 w-4 accent-emerald-400"
              />
              <span className="text-sm font-bold text-white">
                Proof required
              </span>
            </label>
            <p className="mt-2 pl-7 text-xs leading-5 text-[#849188]">
              Require users to submit evidence before their task can be reviewed.
              Disable this for tasks that can be completed without proof.
            </p>
          </div>

          <TextArea
            label="Proof instructions"
            error={errors.proof_instructions?.message}
            {...register("proof_instructions")}
          />

          <Select
            label="Task status"
            error={errors.status?.message}
            {...register("status")}
          >
            {[
              "DRAFT",
              "ACTIVE",
              "PAUSED",
              "EXPIRED",
              "COMPLETED",
              "ARCHIVED",
            ].map((status) => (
              <option key={status} value={status}>
                {status}
              </option>
            ))}
          </Select>

          <div className="flex flex-col gap-3 border-t border-white/[0.08] pt-5 sm:flex-row">
            <Button type="submit" isLoading={isSubmitting}>
              {task ? "Save changes" : "Create task"}
            </Button>
            <Button type="button" variant="ghost" onClick={onDone}>
              Cancel
            </Button>
          </div>
        </form>
      </div>
    </section>
  );
}

export function AdminTasksPage() {
  const { data, isLoading } = useAdminTasks();
  const [editingTask, setEditingTask] = useState<AdminTask | null>(null);
  const [creating, setCreating] = useState(false);

  const tasks = data?.results ?? [];
  const activeTasks = tasks.filter((task) => task.status === "ACTIVE").length;
  const draftTasks = tasks.filter((task) => task.status === "DRAFT").length;
  const totalRewards = tasks.reduce(
    (total, task) => total + Number(task.reward_amount || 0),
    0
  );

  return (
    <div className="mx-auto flex w-full max-w-[1500px] flex-col gap-6 pb-8">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]" />
            <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-emerald-400">
              Administration / Platform
            </p>
          </div>
          <h1 className="mt-2 text-2xl font-black tracking-tight text-white sm:text-3xl">
            Task Management<span className="text-emerald-400">.</span>
          </h1>
          <p className="mt-1 text-xs text-[#849188] sm:text-sm">
            Create, configure and manage earning opportunities.
          </p>
        </div>

        {!creating && !editingTask && (
          <Button onClick={() => setCreating(true)}>
            + New task
          </Button>
        )}
      </header>

      <section className="relative overflow-hidden rounded-3xl border border-emerald-400/20 bg-[#0d2118] p-5 sm:p-7">
        <div className="pointer-events-none absolute -right-12 -top-20 h-64 w-64 rounded-full border-[35px] border-emerald-400/[0.05]" />
        <div className="relative flex flex-wrap items-center justify-between gap-5">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-emerald-300/70">
              Opportunity control center
            </p>
            <h2 className="mt-2 text-2xl font-black text-white sm:text-3xl">
              Manage platform tasks
            </h2>
            <p className="mt-2 max-w-xl text-xs leading-5 text-emerald-100/55">
              Control task availability, user rewards, proof requirements and
              completion limits from one place.
            </p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-black/20 px-5 py-4">
            <p className="text-[10px] font-semibold tracking-wider text-emerald-100/50">
              TASK OPERATIONS
            </p>
            <p className="mt-2 text-sm font-bold text-amber-200">
              GUARANTY TASKS ✦
            </p>
          </div>
        </div>
      </section>

      {!isLoading && (
        <section className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <TaskMetric
            label="Total tasks"
            value={tasks.length}
            icon="▤"
            tone="emerald"
          />
          <TaskMetric
            label="Active tasks"
            value={activeTasks}
            icon="✓"
            tone="emerald"
          />
          <TaskMetric
            label="Draft tasks"
            value={draftTasks}
            icon="✎"
            tone="blue"
          />
          <TaskMetric
            label="Combined listed rewards"
            value={`$${totalRewards.toLocaleString()}`}
            icon="$"
            tone="gold"
          />
        </section>
      )}

      {creating && <TaskForm onDone={() => setCreating(false)} />}

      {editingTask && (
        <TaskForm
          task={editingTask}
          onDone={() => setEditingTask(null)}
        />
      )}

      <section>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white">Platform tasks</h2>
            <p className="mt-1 text-[11px] text-[#849188]">
              Review task details, rewards and publishing status.
            </p>
          </div>
          <span className="rounded-lg border border-emerald-400/20 bg-emerald-400/[0.07] px-3 py-2 text-[10px] font-bold text-emerald-300">
            {tasks.length} TASKS
          </span>
        </div>

        {isLoading ? (
          <div className="flex min-h-52 items-center justify-center rounded-2xl border border-white/[0.07] bg-[#101713]">
            <Spinner />
          </div>
        ) : tasks.length === 0 ? (
          <div className="rounded-2xl border border-white/[0.07] bg-[#101713] px-5 py-12 text-center">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-emerald-400/20 bg-emerald-400/10 text-2xl text-emerald-400">
              ▤
            </div>
            <p className="mt-4 font-bold text-white">No tasks available</p>
            <p className="mt-1 text-xs text-[#849188]">
              Create your first task to get started.
            </p>
          </div>
        ) : (
          <div className="grid gap-3">
            {tasks.map((task) => (
              <article
                key={task.id}
                className="rounded-2xl border border-white/[0.07] bg-[#101713] p-4 transition duration-200 hover:border-emerald-400/25 sm:p-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="flex min-w-0 items-start gap-3">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-emerald-400/20 bg-emerald-400/10 text-lg text-emerald-400">
                      ◈
                    </div>
                    <div className="min-w-0">
                      <h3 className="break-words text-sm font-bold text-white sm:text-base">
                        {task.title}
                      </h3>
                      <p className="mt-1 break-words text-xs text-[#849188]">
                        {task.description || "No task description provided."}
                      </p>
                    </div>
                  </div>
                  <Badge tone={statusTone(task.status)}>
                    {task.status}
                  </Badge>
                </div>

                <div className="mt-4 flex flex-wrap gap-2">
                  <Badge tone="info">{task.category}</Badge>
                  <Badge tone="neutral">
                    Reward: ${task.reward_amount}
                  </Badge>
                  <Badge tone={task.proof_required ? "warning" : "success"}>
                    {task.proof_required ? "Proof required" : "No proof"}
                  </Badge>
                </div>

                <div className="mt-4 grid grid-cols-2 gap-3 border-t border-white/[0.06] pt-4 sm:grid-cols-3">
                  <div>
                    <p className="text-[10px] text-[#849188]">Daily limit</p>
                    <p className="mt-1 text-sm font-bold text-white">
                      {task.daily_limit ?? "Unlimited"}
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] text-[#849188]">Max completions</p>
                    <p className="mt-1 text-sm font-bold text-white">
                      {task.max_completions ?? "Unlimited"}
                    </p>
                  </div>
                  <div className="col-span-2 sm:col-span-1">
                    <p className="text-[10px] text-[#849188]">Task ID</p>
                    <p className="mt-1 break-all text-xs font-semibold text-emerald-400">
                      {task.id}
                    </p>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.06] pt-4">
                  <span className="text-[10px] text-[#849188]">
                    Task configuration and publishing
                  </span>
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setCreating(false);
                      setEditingTask(task);
                    }}
                  >
                    Edit task
                  </Button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <footer className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300/15 bg-[#111711] px-5 py-4">
        <div>
          <p className="text-xs font-bold text-white">
            GUARANTY TASKS <span className="text-amber-300">✦</span>
          </p>
          <p className="mt-1 text-[10px] text-[#78877e]">
            Task creation, rewards and opportunity administration
          </p>
        </div>
        <span className="text-[9px] font-bold tracking-[0.15em] text-emerald-300">
          TASK CONTROL CENTER
        </span>
      </footer>
    </div>
  );
}
