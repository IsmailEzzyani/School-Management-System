import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { authApi } from "../api/endpoints";
import { getApiError } from "../api/client";
import { Button, Card, Field, inputClass } from "../components/ui";

const schema = z.object({
  full_name: z.string().min(1, "Required"),
  age: z.coerce.number().int().min(5, "Age 5-100").max(100, "Age 5-100"),
  phone: z.string().min(1, "Required"),
  email: z.string().email("Valid email required"),
});
type FormData = z.infer<typeof schema>;

export default function Register() {
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function onSubmit(data: FormData) {
    setServerError(null);
    try {
      const res = await authApi.registerStep1(data);
      navigate("/register/create-password", { state: { student_code: res.student_code } });
    } catch (err) {
      setServerError(getApiError(err).detail);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <Card title="Register as a student">
        <form onSubmit={handleSubmit(onSubmit)} className="w-96">
          <p className="mb-4 text-xs text-gray-500">Step 1 of 2 — your account stays pending until an admin approves it.</p>
          <Field label="Full name" error={errors.full_name?.message}><input className={inputClass} {...register("full_name")} /></Field>
          <Field label="Age" error={errors.age?.message}><input type="number" className={inputClass} {...register("age")} /></Field>
          <Field label="Phone" error={errors.phone?.message}><input className={inputClass} {...register("phone")} /></Field>
          <Field label="Email" error={errors.email?.message}><input type="email" className={inputClass} {...register("email")} /></Field>
          {serverError ? <div className="mb-3 rounded bg-red-50 p-2 text-sm text-red-700">{serverError}</div> : null}
          <Button type="submit" disabled={isSubmitting} className="w-full">Continue</Button>
        </form>
      </Card>
    </div>
  );
}
