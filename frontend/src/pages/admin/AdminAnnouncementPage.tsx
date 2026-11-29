import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { TextArea } from "@/components/ui/FormControls";
import { Card, ErrorBanner } from "@/components/ui/Misc";
import { useSendAnnouncement } from "@/hooks/useAdmin";
import {
  announcementSchema,
  type AnnouncementFormValues,
} from "@/schemas/admin";

export function AdminAnnouncementPage() {
  const sendAnnouncement = useSendAnnouncement();

  const [serverError, setServerError] = useState<string | null>(null);
  const [successCount, setSuccessCount] = useState<number | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<AnnouncementFormValues>({
    resolver: zodResolver(announcementSchema),
  });

  const title = watch("title") ?? "";
  const message = watch("message") ?? "";

  const onSubmit = async (values: AnnouncementFormValues) => {
    setServerError(null);
    setSuccessCount(null);

    try {
      const result = await sendAnnouncement.mutateAsync(values);
      setSuccessCount(result.recipients_notified);
      reset();
    } catch (err) {
      setServerError(
        err instanceof ApiError
          ? err.message
          : "Couldn't send this announcement."
      );
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <section className="relative overflow-hidden rounded-3xl border border-[#24543d] bg-gradient-to-br from-[#10251a] via-[#0b1510] to-[#11120d] p-6 sm:p-8">
        <div className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-emerald-500/10 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 right-1/3 h-48 w-48 rounded-full bg-[#d6ad4d]/10 blur-3xl" />
        <div className="relative flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-2xl">
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-[#d6ad4d]/30 bg-[#d6ad4d]/10 px-3 py-1.5">
              <span className="h-2 w-2 rounded-full bg-[#d6ad4d]" />
              <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#e7c779]">
                Communication command center
              </span>
            </div>
            <h1 className="text-3xl font-black tracking-tight text-white sm:text-4xl">
              Announcements<span className="text-emerald-400">.</span>
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-6 text-[#a5b8aa]">
              Create and broadcast important platform updates to your active
              Guaranty Tasks community.
            </p>
          </div>

          <div className="flex min-w-[190px] items-center gap-3 rounded-2xl border border-white/10 bg-black/20 p-4">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-emerald-400/20 bg-emerald-400/10 text-emerald-300">
              <svg viewBox="0 0 24 24" fill="none" className="h-6 w-6" stroke="currentColor" strokeWidth="1.7">
                <path d="M3 11v2a2 2 0 0 0 2 2h2l8 4V5l-8 4H5a2 2 0 0 0-2 2Z" strokeLinecap="round" strokeLinejoin="round" />
                <path d="M7 15l1.5 5h3L10 16.5M18 9l3-2M18 15l3 2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>
            <div>
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#8da397]">
                Broadcast channel
              </p>
              <p className="mt-1 text-sm font-bold text-white">Platform-wide</p>
              <p className="mt-0.5 text-[10px] text-emerald-300">Active users</p>
            </div>
          </div>
        </div>
      </section>

      {successCount !== null && (
        <div className="flex items-start gap-3 rounded-2xl border border-emerald-500/30 bg-emerald-500/10 p-4">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-emerald-500/15 text-emerald-300">
            <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" stroke="currentColor" strokeWidth="2">
              <path d="m5 12 4 4L19 6" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
          <div>
            <p className="font-bold text-emerald-300">Announcement sent successfully</p>
            <p className="mt-1 text-sm text-[#b8c9bf]">
              Your announcement was sent to {successCount} active users.
            </p>
          </div>
        </div>
      )}

      {serverError && <ErrorBanner message={serverError} />}

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1.15fr_0.85fr]">
        <Card>
          <div className="mb-6 flex items-start justify-between gap-3">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-emerald-400">
                New broadcast
              </p>
              <h2 className="mt-2 text-xl font-bold text-white">
                Compose announcement
              </h2>
              <p className="mt-1 text-sm text-[#91a198]">
                Write the message your users will receive.
              </p>
            </div>
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#d6ad4d]/20 bg-[#d6ad4d]/10 text-[#e7c779]">
              <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" stroke="currentColor" strokeWidth="1.7">
                <path d="M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L8 18l-4 1 1-4Z" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-5">
            <div>
              <Input
                label="Announcement title"
                error={errors.title?.message}
                placeholder="e.g. Important platform update"
                {...register("title")}
              />
            </div>

            <div>
              <TextArea
                label="Announcement message"
                error={errors.message?.message}
                placeholder="Write your announcement here..."
                {...register("message")}
              />
            </div>

            <div className="rounded-2xl border border-[#294534] bg-[#0b120e] p-4">
              <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-300">
                  <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" stroke="currentColor" strokeWidth="1.7">
                    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM20 8v6M23 11h-6" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </div>
                <div>
                  <p className="text-sm font-bold text-white">Broadcast audience</p>
                  <p className="mt-0.5 text-xs text-[#91a198]">
                    All active users on Guaranty Tasks
                  </p>
                </div>
                <span className="ml-auto rounded-full border border-emerald-500/20 bg-emerald-500/10 px-2.5 py-1 text-[10px] font-bold text-emerald-300">
                  ACTIVE
                </span>
              </div>
            </div>

            <div className="rounded-xl border border-[#d6ad4d]/20 bg-[#d6ad4d]/5 p-3">
              <p className="text-xs leading-5 text-[#c5b98f]">
                Review your announcement carefully. Submitting this form
                broadcasts the message to all active users.
              </p>
            </div>

            <Button type="submit" isLoading={isSubmitting} className="w-full">
              Broadcast to all active users
            </Button>
          </form>
        </Card>

        <div className="flex flex-col gap-5">
          <Card>
            <div className="mb-5 flex items-center justify-between gap-3">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#d6ad4d]">
                  Live preview
                </p>
                <h2 className="mt-1 text-lg font-bold text-white">
                  User announcement
                </h2>
              </div>
              <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-[10px] font-bold tracking-wider text-emerald-300">
                PREVIEW
              </span>
            </div>

            <div className="overflow-hidden rounded-2xl border border-[#294534] bg-[#080e0a]">
              <div className="flex items-center gap-3 border-b border-[#203629] bg-[#101b14] p-4">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-emerald-400/20 bg-emerald-400/10 text-lg font-black text-emerald-300">
                  G
                </div>
                <div>
                  <p className="text-sm font-black tracking-wide text-white">
                    GUARANTY TASKS
                  </p>
                  <p className="mt-0.5 text-[10px] text-[#82968a]">
                    Official platform announcement
                  </p>
                </div>
                <span className="ml-auto h-2 w-2 rounded-full bg-emerald-400" />
              </div>

              <div className="min-h-[210px] p-5">
                <p className="text-[10px] font-bold uppercase tracking-wider text-[#d6ad4d]">
                  Platform update
                </p>
                <h3 className="mt-3 break-words text-lg font-bold text-white">
                  {title || "Your announcement title"}
                </h3>
                <p className="mt-3 whitespace-pre-wrap break-words text-sm leading-7 text-[#a9b9af]">
                  {message || "Your announcement message will appear here as you type. Check how your message looks before broadcasting it to users."}
                </p>
              </div>

              <div className="border-t border-[#203629] px-5 py-3">
                <p className="text-[10px] text-[#718078]">
                  GUARANTY TASKS · Official communication
                </p>
              </div>
            </div>
          </Card>

          <Card>
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#d6ad4d]/20 bg-[#d6ad4d]/10 text-[#e7c779]">
                <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" stroke="currentColor" strokeWidth="1.7">
                  <path d="M12 9v4M12 17h.01M10.3 3.9 2.5 17.4A2 2 0 0 0 4.2 20h15.6a2 2 0 0 0 1.7-2.6L13.7 3.9a2 2 0 0 0-3.4 0Z" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </div>
              <div>
                <p className="text-sm font-bold text-white">Administrator notice</p>
                <p className="text-[10px] text-[#8da397]">Broadcast safety</p>
              </div>
            </div>
            <p className="mt-4 text-sm leading-6 text-[#91a198]">
              Announcements are sent to all active users. Make sure the title
              and message are accurate, clear, and appropriate before sending.
            </p>
          </Card>
        </div>
      </div>
    </div>
  );
}
