import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card, EmptyState, Spinner } from "@/components/ui/Misc";
import { useCreateSystemSetting, useSystemSettings, useUpdateSystemSetting } from "@/hooks/useAdmin";
import { systemSettingSchema, type SystemSettingFormValues } from "@/schemas/admin";

export function AdminSettingsPage() {
  const { data, isLoading } = useSystemSettings();
  const createSetting = useCreateSystemSetting();
  const updateSetting = useUpdateSystemSetting();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<SystemSettingFormValues>({ resolver: zodResolver(systemSettingSchema) });

  const onSubmit = async (values: SystemSettingFormValues) => {
    setServerError(null);
    try {
      await createSetting.mutateAsync({ key: values.key, value: values.value || "", description: values.description });
      reset();
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Couldn't save this setting.");
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-xl font-semibold text-ink-900">System Settings</h1>

      <Card>
        <p className="mb-3 font-medium text-ink-900">Add a setting</p>
        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-3 md:grid-cols-3">
          {serverError && <p className="col-span-full text-sm text-red-600">{serverError}</p>}
          <Input label="Key" error={errors.key?.message} {...register("key")} />
          <Input label="Value" error={errors.value?.message} {...register("value")} />
          <Input label="Description" error={errors.description?.message} {...register("description")} />
          <Button type="submit" isLoading={isSubmitting} className="md:col-span-3">
            Add setting
          </Button>
        </form>
      </Card>

      {isLoading ? (
        <Spinner />
      ) : data && data.results.length > 0 ? (
        <div className="flex flex-col gap-2">
          {data.results.map((setting) => (
            <Card key={setting.id} className="flex items-center justify-between gap-3">
              <div>
                <p className="font-mono text-sm font-medium text-ink-900">{setting.key}</p>
                {setting.description && <p className="text-xs text-ink-400">{setting.description}</p>}
              </div>
              <input
                defaultValue={setting.value}
                onBlur={(e) => {
                  if (e.target.value !== setting.value) {
                    updateSetting.mutate({ key: setting.key, value: e.target.value });
                  }
                }}
                className="rounded-lg border border-ink-200 px-3 py-1.5 text-sm"
              />
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState title="No settings configured yet" />
      )}
    </div>
  );
}
