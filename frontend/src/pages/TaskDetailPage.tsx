import { useParams } from "react-router-dom";
import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import { Badge, Card, ErrorBanner, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { TextArea } from "@/components/ui/FormControls";
import { ApiError } from "@/lib/api";
import { useMySubmissions, useStartTask, useSubmitProof, useTask } from "@/hooks/useTasks";
import { submitProofSchema, type SubmitProofFormValues } from "@/schemas/tasks";

export function TaskDetailPage() {
  const { taskId } = useParams<{ taskId: string }>();
  const { data: task, isLoading, error } = useTask(taskId);
  const { data: submissions } = useMySubmissions();
  const startTask = useStartTask();
  const submitProof = useSubmitProof();
  const [actionError, setActionError] = useState<string | null>(null);

  const existingSubmission = submissions?.results.find((s) => s.task === taskId);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<SubmitProofFormValues>({ resolver: zodResolver(submitProofSchema) });

  if (isLoading) return <Spinner />;
  if (error || !task) return <ErrorBanner message="This task isn't available." />;

  const onStart = async () => {
    setActionError(null);
    try {
      await startTask.mutateAsync(task.id);
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "Couldn't start this task.");
    }
  };

  const onSubmitProof = async (values: SubmitProofFormValues) => {
    if (!existingSubmission) return;
    setActionError(null);
    try {
      await submitProof.mutateAsync({ submissionId: existingSubmission.id, values });
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "Couldn't submit proof.");
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <Card>
        <div className="flex items-start justify-between gap-3">
          <h1 className="text-xl font-semibold text-ink-900">{task.title}</h1>
          <p className="whitespace-nowrap text-xl font-semibold text-brand-700">${task.reward_amount}</p>
        </div>
        <p className="mt-3 text-sm text-ink-600">{task.description}</p>
        {task.instructions && (
          <div className="mt-4 rounded-lg bg-ink-50 p-3">
            <p className="text-xs font-medium uppercase text-ink-400">Instructions</p>
            <p className="mt-1 text-sm text-ink-700">{task.instructions}</p>
          </div>
        )}
        {task.target_url && (
          <a
            href={task.target_url}
            target="_blank"
            rel="noreferrer"
            className="mt-3 inline-block text-sm text-brand-700 hover:underline"
          >
            Open task link →
          </a>
        )}
      </Card>

      {actionError && <ErrorBanner message={actionError} />}

      {!existingSubmission && (
        <Button isLoading={startTask.isPending} onClick={onStart}>
          Start this task
        </Button>
      )}

      {existingSubmission && existingSubmission.status !== "STARTED" && (
        <Card>
          <p className="text-sm text-ink-500">Your submission</p>
          <Badge tone={statusTone(existingSubmission.status)}>{existingSubmission.status}</Badge>
          {existingSubmission.rejection_reason && (
            <p className="mt-2 text-sm text-red-600">{existingSubmission.rejection_reason}</p>
          )}
        </Card>
      )}

      {existingSubmission && existingSubmission.status === "STARTED" && (
        <Card>
          <p className="mb-3 font-medium text-ink-900">Submit your proof</p>
          {task.proof_instructions && <p className="mb-3 text-sm text-ink-500">{task.proof_instructions}</p>}
          <form onSubmit={handleSubmit(onSubmitProof)} className="flex flex-col gap-3">
            <TextArea label="Notes (optional)" error={errors.proof_text?.message} {...register("proof_text")} />
            <Input label="Proof URL (optional)" error={errors.proof_url?.message} {...register("proof_url")} />
            <Input
              label="Reference ID (optional)"
              error={errors.proof_reference_id?.message}
              {...register("proof_reference_id")}
            />
            <Button type="submit" isLoading={isSubmitting}>
              Submit proof
            </Button>
          </form>
        </Card>
      )}
    </div>
  );
}
