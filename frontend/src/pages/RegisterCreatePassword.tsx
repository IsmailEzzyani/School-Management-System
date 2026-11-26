import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { authApi } from "../api/endpoints";
import { getApiError } from "../api/client";
import { Button, Card, Field, inputClass } from "../components/ui";

const schema = z
  .object({
    password: z.string().min(8, "Min 8 characters"),
    confirm_password: z.string().min(8, "Min 8 characters"),
  })
  .refine((d) => d.password === d.confirm_password, { message: "Passwords do not match", path: ["confirm_password"] });
type FormData = z.infer<typeof schema>;

export default function RegisterCreatePassword() {
  const navigate = useNavigate();
  const location = useLocation();
  const studentCode = (location.state as { student_code?: string } | null)?.student_code ?? "";
  const [serverError, setServerError] = useState<string | null>(null);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function onSubmit(data: FormData) {
    setServerError(null);
    try {
      await authApi.registerStep2({ student_code: studentCode, password: data.password, confirm_password: data.confirm_password });
      navigate("/login", { state: { message: "Password created. Awaiting admin approval." } });
    } catch (err) {
      setServerError(getApiError(err).detail);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <Card title="Create Password">
        <form onSubmit={handleSubmit(onSubmit)} className="w-96">
          <p className="mb-4 text-xs text-gray-500">Step 2 of 2</p>
          <Field label="Your student code">
            <input className={`${inputClass} bg-gray-100 font-mono`} value={studentCode} readOnly />
          </Field>
          <Field label="Password (min 8 chars)" error={errors.password?.message}><input type="password" className={inputClass} {...register("password")} /></Field>
          <Field label="Confirm password" error={errors.confirm_password?.message}><input type="password" className={inputClass} {...register("confirm_password")} /></Field>
          {serverError ? <div className="mb-3 rounded bg-red-50 p-2 text-sm text-red-700">{serverError}</div> : null}
          <Button type="submit" disabled={isSubmitting || !studentCode} className="w-full">Create password</Button>
        </form>
      </Card>
    </div>
  );
}
