import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { authApi } from "../api/endpoints";
import { useAuth } from "../api/auth";
import { getApiError } from "../api/client";
import { homeForRole } from "../components/ProtectedRoute";
import { Button, Card, Field, inputClass } from "../components/ui";

const schema = z
  .object({
    current_password: z.string().min(1, "Required"),
    new_password: z.string().min(8, "Min 8 characters"),
    confirm_password: z.string().min(8, "Min 8 characters"),
  })
  .refine((d) => d.new_password === d.confirm_password, { message: "Passwords do not match", path: ["confirm_password"] });
type FormData = z.infer<typeof schema>;

export default function ChangePassword() {
  const navigate = useNavigate();
  const { refreshMe, user } = useAuth();
  const [serverError, setServerError] = useState<string | null>(null);
  const [ok, setOk] = useState(false);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function onSubmit(data: FormData) {
    setServerError(null);
    try {
      await authApi.changePassword(data);
      setOk(true);
      await refreshMe();
      navigate(user ? homeForRole(user.role) : "/login", { replace: true });
    } catch (err) {
      setServerError(getApiError(err).detail);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <Card title="Change password">
        <form onSubmit={handleSubmit(onSubmit)} className="w-96">
          {user?.must_change_password ? <p className="mb-3 text-sm text-amber-700">You must change your temporary password on first login.</p> : null}
          <Field label="Current password" error={errors.current_password?.message}><input type="password" className={inputClass} {...register("current_password")} /></Field>
          <Field label="New password" error={errors.new_password?.message}><input type="password" className={inputClass} {...register("new_password")} /></Field>
          <Field label="Confirm new password" error={errors.confirm_password?.message}><input type="password" className={inputClass} {...register("confirm_password")} /></Field>
          {serverError ? <div className="mb-3 rounded bg-red-50 p-2 text-sm text-red-700">{serverError}</div> : null}
          {ok ? <div className="mb-3 rounded bg-green-50 p-2 text-sm text-green-700">Password updated.</div> : null}
          <Button type="submit" disabled={isSubmitting} className="w-full">Update password</Button>
        </form>
      </Card>
    </div>
  );
}
