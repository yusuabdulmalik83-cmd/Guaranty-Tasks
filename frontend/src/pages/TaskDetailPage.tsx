import { useParams } from "react-router-dom";
import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import {
  Badge,
  Card,
  ErrorBanner,
  Spinner,
  statusTone,
} from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { TextArea } from "@/components/ui/FormControls";
import { ApiError } from "@/lib/api";
import {
  useCompleteTask,
  useMySubmissions,
  useStartTask,
  useSubmitProof,
  useTask,
} from "@/hooks/useTasks";
import {
  submitProofSchema,
  type SubmitProofFormValues,
} from "@/schemas/tasks";

export function TaskDetailPage() {
  const { taskId } = useParams<{ taskId: string }>();
  const { data: task, isLoading, error } = useTask(taskId);
  const { data: submissions } = useMySubmissions();

  const startTask = useStartTask();
  const submitProof = useSubmitProof();
  const completeTask = useCompleteTask();

  const [actionError, setActionError] = useState<string | null>(null);

  const existingSubmission = submissions?.results.find(
    (s) => s.task === taskId
  );

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<SubmitProofFormValues>({
    resolver: zodResolver(submitProofSchema),
  });

  if (isLoading) {
    return (
      <div className="flex justify-center py-16">
        <Spinner />
      </div>
    );
  }

  if (error || !task) {
    return <ErrorBanner message="This task isn't available." />;
  }

  const onStart = async () => {
    setActionError(null);

    try {
      await startTask.mutateAsync(task.id);
    } catch (err) {
      setActionError(
        err instanceof ApiError
          ? err.message
          : "Couldn't start this task."
      );
    }
  };

  const onCompleteTask = async () => {
    if (!existingSubmission) return;

    setActionError(null);

    try {
      await completeTask.mutateAsync(existingSubmission.id);
    } catch (err) {
      setActionError(
        err instanceof ApiError
          ? err.message
          : "Couldn't complete this task."
      );
    }
  };

  const onSubmitProof = async (values: SubmitProofFormValues) => {
    if (!existingSubmission) return;

    setActionError(null);

    try {
      await submitProof.mutateAsync({
        submissionId: existingSubmission.id,
        values,
      });
    } catch (err) {
      setActionError(
        err instanceof ApiError
          ? err.message
          : "Couldn't submit proof."
      );
    }
  };

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#00d084]">
          Task details
        </p>
        <h1 className="mt-1 text-2xl font-bold tracking-tight text-white">
          {task.title}
        </h1>
        <p className="mt-2 text-sm text-[#91a198]">
          Review the task information and complete the required steps.
        </p>
      </div>

      <Card className="overflow-hidden p-0">
        <div className="border-b border-[#233b2c] bg-gradient-to-r from-[#123b29] via-[#10251a] to-[#101713] p-5 sm:p-7">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-[#91a198]">
                Task reward
              </p>
              <p className="mt-2 text-3xl font-extrabold text-[#e8bd55]">
                ${task.reward_amount}
              </p>
            </div>

            <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-[#00d084]/20 bg-[#00d084]/10 text-2xl text-[#00d084]">
              ✓
            </div>
          </div>
        </div>

        <div className="p-5 sm:p-7">
          <h2 className="text-base font-bold text-white">
            About this task
          </h2>

          <p className="mt-3 whitespace-pre-line text-sm leading-7 text-[#b2c1b8]">
            {task.description}
          </p>

          {task.instructions && (
            <div className="mt-5 rounded-xl border border-[#294534] bg-[#0b120e] p-4">
              <p className="text-xs font-bold uppercase tracking-wider text-[#00d084]">
                Instructions
              </p>
              <p className="mt-2 whitespace-pre-line text-sm leading-6 text-[#c4d1c9]">
                {task.instructions}
              </p>
            </div>
          )}

          {task.target_url && (
            <a
              href={task.target_url}
              target="_blank"
              rel="noreferrer"
              className="mt-5 inline-flex items-center gap-2 rounded-xl border border-[#00d084]/30 bg-[#00d084]/10 px-4 py-3 text-sm font-semibold text-[#00d084] transition-colors hover:bg-[#00d084]/20"
            >
              Open task link
              <span>↗</span>
            </a>
          )}
        </div>
      </Card>

      {actionError && <ErrorBanner message={actionError} />}

      {!existingSubmission && (
        <Card>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="font-bold text-white">
                Ready to get started?
              </h2>
              <p className="mt-1 text-sm text-[#91a198]">
                Start this task when you're ready to complete it.
              </p>
            </div>

            <Button
              isLoading={startTask.isPending}
              onClick={onStart}
            >
              Start this task
            </Button>
          </div>
        </Card>
      )}

      {existingSubmission &&
        existingSubmission.status !== "STARTED" && (
          <Card>
            <h2 className="text-base font-bold text-white">
              Your submission
            </h2>

            <div className="mt-3">
              <Badge tone={statusTone(existingSubmission.status)}>
                {existingSubmission.status}
              </Badge>
            </div>

            {existingSubmission.rejection_reason && (
              <div className="mt-4 rounded-xl border border-red-500/20 bg-red-500/10 p-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-red-400">
                  Review feedback
                </p>
                <p className="mt-2 text-sm text-red-300">
                  {existingSubmission.rejection_reason}
                </p>
              </div>
            )}
          </Card>
        )}

      {existingSubmission &&
        existingSubmission.status === "STARTED" &&
        !task.proof_required && (
          <Card>
            <h2 className="text-base font-bold text-white">
              Complete this task
            </h2>
            <p className="mt-2 text-sm text-[#91a198]">
              After completing the task, confirm below to claim your reward.
            </p>
            <Button
              className="mt-5"
              isLoading={completeTask.isPending}
              onClick={onCompleteTask}
            >
              Complete Task & Claim Reward
            </Button>
          </Card>
        )}

      {existingSubmission &&
        existingSubmission.status === "STARTED" &&
        task.proof_required && (
          <Card>
            <div className="mb-5">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#00d084]">
                Final step
              </p>
              <h2 className="mt-1 text-lg font-bold text-white">
                Submit your proof
              </h2>
              <p className="mt-1 text-sm text-[#91a198]">
                Provide the evidence required to verify your completed task.
              </p>
            </div>

            {task.proof_instructions && (
              <div className="mb-5 rounded-xl border border-[#294534] bg-[#0b120e] p-4">
                <p className="text-xs font-bold uppercase tracking-wider text-[#e8bd55]">
                  Proof requirements
                </p>
                <p className="mt-2 whitespace-pre-line text-sm leading-6 text-[#c4d1c9]">
                  {task.proof_instructions}
                </p>
              </div>
            )}

            <form
              onSubmit={handleSubmit(onSubmitProof)}
              className="flex flex-col gap-4"
            >
              <TextArea
                label="Notes (optional)"
                error={errors.proof_text?.message}
                {...register("proof_text")}
              />

              <Input
                label="Proof URL (optional)"
                error={errors.proof_url?.message}
                {...register("proof_url")}
              />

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
