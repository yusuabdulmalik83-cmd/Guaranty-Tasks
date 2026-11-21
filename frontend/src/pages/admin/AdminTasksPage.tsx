import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { ApiError } from "@/lib/api";
import { Badge, Card, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select, TextArea } from "@/components/ui/FormControls";
import { useAdminTasks, useCreateTask, useUpdateTask } from "@/hooks/useAdmin";
import { adminTaskSchema, type AdminTaskFormValues } from "@/schemas/admin";
import type { AdminTask } from "@/types";

function TaskForm({ task, onDone }: { task?: AdminTask; onDone: () => void }) {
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
      : { proof_required: true, status: "DRAFT", category: "OTHER" },
  });

  const onSubmit = async (values: AdminTaskFormValues) => {
    setServerError(null);
    const payload = {
      ...values,
      daily_limit: values.daily_limit ? Number(values.daily_limit) : null,
      max_completions: values.max_completions ? Number(values.max_completions) : null,
    };
    try {
      if (task) {
        await updateTask.mutateAsync({ taskId: task.id, payload });
      } else {
        await createTask.mutateAsync(payload);
      }
      onDone();
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Couldn't save this task.");
    }
  };

  return (
    <Card>
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
        {serverError && <p className="text-sm text-red-600">{serverError}</p>}
        <Input label="Title" error={errors.title?.message} {...register("title")} />
        <TextArea label="Description" error={errors.description?.message} {...register("description")} />
        <div className="grid grid-cols-2 gap-3">
          <Select label="Category" error={errors.category?.message} {...register("category")}>
            {["SOCIAL_MEDIA", "WEBSITE_VISIT", "SURVEY", "APP_PROMOTION", "CONTENT_ENGAGEMENT", "CPA_OFFER", "OTHER"].map(
              (c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              )
            )}
          </Select>
          <Input label="Reward amount" error={errors.reward_amount?.message} {...register("reward_amount")} />
        </div>
        <TextArea label="Instructions" error={errors.instructions?.message} {...register("instructions")} />
        <Input label="Target URL" error={errors.target_url?.message} {...register("target_url")} />
        <div className="grid grid-cols-2 gap-3">
          <Input label="Daily limit (optional)" error={errors.daily_limit?.message} {...register("daily_limit")} />
          <Input
            label="Max completions (optional)"
            error={errors.max_completions?.message}
            {...register("max_completions")}
          />
        </div>
        <label className="flex items-center gap-2 text-sm text-ink-700">
          <input type="checkbox" {...register("proof_required")} />
          Proof required
        </label>
        <TextArea
          label="Proof instructions"
          error={errors.proof_instructions?.message}
          {...register("proof_instructions")}
        />
        <Select label="Status" error={errors.status?.message} {...register("status")}>
          {["DRAFT", "ACTIVE", "PAUSED", "EXPIRED", "COMPLETED", "ARCHIVED"].map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </Select>
        <div className="flex gap-2">
          <Button type="submit" isLoading={isSubmitting}>
            {task ? "Save changes" : "Create task"}
          </Button>
          <Button type="button" variant="ghost" onClick={onDone}>
            Cancel
          </Button>
        </div>
      </form>
    </Card>
  );
}

export function AdminTasksPage() {
  const { data, isLoading } = useAdminTasks();
  const [editingTask, setEditingTask] = useState<AdminTask | null>(null);
  const [creating, setCreating] = useState(false);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-ink-900">Tasks</h1>
        {!creating && !editingTask && <Button onClick={() => setCreating(true)}>New task</Button>}
      </div>

      {creating && <TaskForm onDone={() => setCreating(false)} />}
      {editingTask && <TaskForm task={editingTask} onDone={() => setEditingTask(null)} />}

      {isLoading ? (
        <Spinner />
      ) : (
        <div className="flex flex-col gap-2">
          {data?.results.map((task) => (
            <Card key={task.id} className="flex items-center justify-between">
              <div>
                <p className="font-medium text-ink-900">{task.title}</p>
                <div className="mt-1 flex gap-2">
                  <Badge tone={statusTone(task.status)}>{task.status}</Badge>
                  <Badge tone="info">${task.reward_amount}</Badge>
                </div>
              </div>
              <Button variant="secondary" onClick={() => setEditingTask(task)}>
                Edit
              </Button>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
