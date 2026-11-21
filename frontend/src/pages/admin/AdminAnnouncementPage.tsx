import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { TextArea } from "@/components/ui/FormControls";
import { Card, ErrorBanner } from "@/components/ui/Misc";
import { useSendAnnouncement } from "@/hooks/useAdmin";
import { announcementSchema, type AnnouncementFormValues } from "@/schemas/admin";

export function AdminAnnouncementPage() {
  const sendAnnouncement = useSendAnnouncement();
  const [serverError, setServerError] = useState<string | null>(null);
  const [successCount, setSuccessCount] = useState<number | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<AnnouncementFormValues>({ resolver: zodResolver(announcementSchema) });

  const onSubmit = async (values: AnnouncementFormValues) => {
    setServerError(null);
    setSuccessCount(null);
    try {
      const result = await sendAnnouncement.mutateAsync(values);
      setSuccessCount(result.recipients_notified);
      reset();
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Couldn't send this announcement.");
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold text-ink-900">Send announcement</h1>
      <Card>
        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
          {serverError && <ErrorBanner message={serverError} />}
          {successCount !== null && (
            <p className="text-sm text-brand-700">Sent to {successCount} active users.</p>
          )}
          <Input label="Title" error={errors.title?.message} {...register("title")} />
          <TextArea label="Message" error={errors.message?.message} {...register("message")} />
          <Button type="submit" isLoading={isSubmitting}>
            Broadcast to all active users
          </Button>
        </form>
      </Card>
    </div>
  );
}
