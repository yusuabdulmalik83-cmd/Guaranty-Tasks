import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import {
  Card,
  EmptyState,
  Spinner,
  ErrorBanner,
} from "@/components/ui/Misc";
import {
  useCreateSystemSetting,
  useSystemSettings,
  useUpdateSystemSetting,
} from "@/hooks/useAdmin";
import {
  systemSettingSchema,
  type SystemSettingFormValues,
} from "@/schemas/admin";

export function AdminSettingsPage() {
  const { data, isLoading, isError } = useSystemSettings();
  const createSetting = useCreateSystemSetting();
  const updateSetting = useUpdateSystemSetting();

  const [serverError, setServerError] = useState<string | null>(null);
  const [savingKey, setSavingKey] = useState<string | null>(null);
  const [savedKey, setSavedKey] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<SystemSettingFormValues>({
    resolver: zodResolver(systemSettingSchema),
  });

  const settings = data?.results ?? [];

  const onSubmit = async (values: SystemSettingFormValues) => {
    setServerError(null);
    setSavedKey(null);

    try {
      await createSetting.mutateAsync({
        key: values.key,
        value: values.value || "",
        description: values.description,
      });
      reset();
    } catch (err) {
      setServerError(
        err instanceof ApiError
          ? err.message
          : "Couldn't save this setting."
      );
    }
  };

  const saveSetting = async (key: string, value: string, currentValue: string) => {
    if (value === currentValue || savingKey) return;

    setServerError(null);
    setSavedKey(null);
    setSavingKey(key);

    try {
      await updateSetting.mutateAsync({ key, value });
      setSavedKey(key);
    } catch (err) {
      setServerError(
        err instanceof ApiError
          ? err.message
          : `Couldn't update ${key}.`
      );
    } finally {
      setSavingKey(null);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <section className="relative overflow-hidden rounded-3xl border border-[#176344] bg-gradient-to-br from-[#10291d] via-[#0b1711] to-[#11140e] p-5 sm:p-7">
        <div className="pointer-events-none absolute -right-12 -top-16 h-56 w-56 rounded-full bg-[#00d084]/10 blur-3xl" />
        <div className="relative">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.22em] text-[#e8bd55]">
            <span className="h-2 w-2 rounded-full bg-[#00d084]" />
            Platform configuration
          </div>
          <h1 className="mt-3 text-2xl font-black tracking-tight text-white sm:text-3xl">
            System Settings
          </h1>
          <p className="mt-2 max-w-xl text-sm leading-6 text-[#a5b8ac]">
            Manage system-wide configuration values and control important
            platform settings from one central location.
          </p>

          <div className="mt-6 grid grid-cols-2 gap-3">
            <div className="rounded-2xl border border-[#28533d] bg-black/20 px-4 py-3">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#91a198]">
                Configured settings
              </p>
              <p className="mt-1 text-2xl font-black tabular-nums text-[#00d084]">
                {settings.length}
              </p>
            </div>
            <div className="rounded-2xl border border-[#28533d] bg-black/20 px-4 py-3">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#91a198]">
                Configuration status
              </p>
              <p className="mt-2 text-sm font-bold text-white">
                {isLoading ? "Loading..." : isError ? "Unavailable" : "Available"}
              </p>
            </div>
          </div>
        </div>
      </section>

      {serverError && <ErrorBanner message={serverError} />}

      <Card className="!border-[#28533d] !bg-[#0d1510] !p-4 sm:!p-6">
        <div className="mb-5 flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#176344] bg-[#00d084]/10 text-lg text-[#00d084]">
            +
          </div>
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#e8bd55]">
              New configuration
            </p>
            <h2 className="mt-1 text-lg font-bold text-white">
              Add a system setting
            </h2>
            <p className="mt-1 text-xs leading-5 text-[#91a198]">
              Create a new configuration entry for the platform.
            </p>
          </div>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="grid grid-cols-1 gap-4 md:grid-cols-2"
        >
          <Input
            label="Setting key"
            placeholder="e.g. platform_name"
            error={errors.key?.message}
            {...register("key")}
          />

          <Input
            label="Setting value"
            placeholder="Enter setting value"
            error={errors.value?.message}
            {...register("value")}
          />

          <div className="md:col-span-2">
            <Input
              label="Description"
              placeholder="Explain what this setting controls"
              error={errors.description?.message}
              {...register("description")}
            />
          </div>

          <div className="md:col-span-2">
            <Button
              type="submit"
              isLoading={isSubmitting}
              className="w-full sm:w-auto"
            >
              Add system setting
            </Button>
          </div>
        </form>
      </Card>

      <div className="flex items-end justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-white">
            Existing configurations
          </h2>
          <p className="mt-1 text-xs text-[#91a198]">
            Update a value and leave the field to save it.
          </p>
        </div>
        <span className="rounded-full border border-[#28533d] bg-[#102219] px-3 py-1 text-xs font-bold text-[#00d084]">
          {settings.length} records
        </span>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16">
          <Spinner />
        </div>
      ) : isError ? (
        <Card className="!border-red-900/50 !bg-red-950/20 !p-5">
          <p className="font-semibold text-red-300">
            Unable to load system settings
          </p>
          <p className="mt-1 text-sm text-[#b7a5a5]">
            Check your connection and try again.
          </p>
        </Card>
      ) : settings.length > 0 ? (
        <div className="grid grid-cols-1 gap-3">
          {settings.map((setting) => (
            <Card
              key={setting.id}
              className="!border-[#263b2e] !bg-[#0d1510] !p-4 sm:!p-5"
            >
              <div className="flex flex-col gap-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="break-all font-mono text-sm font-bold text-[#00d084]">
                      {setting.key}
                    </p>
                    {setting.description && (
                      <p className="mt-2 text-sm leading-5 text-[#91a198]">
                        {setting.description}
                      </p>
                    )}
                  </div>
                  <span className="shrink-0 rounded-lg border border-[#28533d] bg-[#102219] px-2 py-1 text-[9px] font-bold uppercase tracking-wider text-[#a5b8ac]">
                    Config
                  </span>
                </div>

                <div className="rounded-xl border border-[#263b2e] bg-[#080e0b] p-3">
                  <label className="mb-2 block text-[10px] font-bold uppercase tracking-wider text-[#91a198]">
                    Setting value
                  </label>
                  <input
                    key={`${setting.id}-${setting.value}`}
                    defaultValue={setting.value}
                    onBlur={(e) => {
                      void saveSetting(
                        setting.key,
                        e.target.value,
                        setting.value
                      );
                    }}
                    className="w-full rounded-xl border border-[#294534] bg-[#0b120e] px-4 py-3 text-sm text-white outline-none transition placeholder:text-[#718078] focus:border-[#00d084] focus:ring-1 focus:ring-[#00d084]/20"
                  />
                  <div className="mt-3 flex items-center justify-between gap-2">
                    <p className="text-[10px] text-[#718078]">
                      Changes save when you leave this field.
                    </p>
                    {savingKey === setting.key ? (
                      <span className="text-[10px] font-bold text-[#e8bd55]">
                        Saving...
                      </span>
                    ) : savedKey === setting.key ? (
                      <span className="text-[10px] font-bold text-[#00d084]">
                        Saved
                      </span>
                    ) : (
                      <span className="text-[10px] text-[#718078]">
                        Ready
                      </span>
                    )}
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState
          title="No settings configured yet"
          description="Create your first system setting using the form above."
        />
      )}
    </div>
  );
}
