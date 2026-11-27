import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useAuth } from "../api/auth";
import { homeForRole } from "../components/ProtectedRoute";
import { getApiError } from "../api/client";
import { Button, Card, Field, inputClass } from "../components/ui";

const schema = z.object({
  identifier: z.string().min(1, "Required"),
  password: z.string().min(1, "Required"),
});
type FormData = z.infer<typeof schema>;

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function onSubmit(data: FormData) {
    setServerError(null);
    try {
      const user = await login(data.identifier, data.password);
      navigate(homeForRole(user.role));
    } catch (err) {
      const e = getApiError(err);
      if (e.code === "ACCOUNT_PENDING") {
        setPending(true);
        setServerError("Your registration is awaiting admin approval.");
      } else if (e.code === "ACCOUNT_DISABLED") {
        setServerError("Your account has been disabled.");
      } else {
        setServerError("Invalid credentials.");
      }
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <Card title="Login">
        <form onSubmit={handleSubmit(onSubmit)} className="w-80">
          <p className="mb-4 text-xs text-gray-500">
            Student code, teacher code, or email + password
          </p>
          <Field label="Student / Teacher code or email" error={errors.identifier?.message}>
            <input className={inputClass} {...register("identifier")} placeholder="STU-2026-0001 / TCH-0001 / ismail.ezzyani.03@gmail.com" />
          </Field>
          <Field label="Password" error={errors.password?.message}>
            <input type="password" className={inputClass} {...register("password")} />
          </Field>
          {serverError ? <div className={`mb-3 rounded p-2 text-sm ${pending ? "bg-amber-50 text-amber-700" : "bg-red-50 text-red-700"}`}>{serverError}</div> : null}
          <Button type="submit" disabled={isSubmitting} className="w-full">Login</Button>
        </form>
        <div className="mt-4 text-sm">
          <Link to="/register" className="text-slate-600 underline">Register as a student</Link>
        </div>
      </Card>
    </div>
  );
}
