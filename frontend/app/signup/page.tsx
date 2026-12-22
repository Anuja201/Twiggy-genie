"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AuthShell } from "@/components/ui/AuthShell";
import { Button } from "@/components/ui/Button";
import { ChipGroup } from "@/components/ui/Chip";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SelectField, TextField } from "@/components/ui/Field";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ALLERGENS, CITIES, DIETS } from "@/lib/constants";
import type { Diet, SignupRequest } from "@/types/api";

export default function SignupPage() {
  const router = useRouter();
  const { signup, status } = useAuth();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [city, setCity] = useState<string>(CITIES[0]);
  const [diet, setDiet] = useState<Diet>("veg");
  const [allergens, setAllergens] = useState<string[]>([]);
  const [budget, setBudget] = useState("");
  const [line1, setLine1] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (status === "authed") router.replace("/genie");
  }, [status, router]);

  const validate = (): Record<string, string> => {
    const errs: Record<string, string> = {};
    if (!name.trim()) errs.name = "Enter your name.";
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) errs.email = "Enter a valid email address.";
    if (password.length < 8) errs.password = "Use at least 8 characters.";
    if (budget.trim() !== "" && !(Number(budget) > 0)) errs.budget = "Enter a positive amount, or leave blank.";
    return errs;
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (busy) return;
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;
    const body: SignupRequest = {
      name: name.trim(),
      email: email.trim(),
      password,
      city,
      diet,
      allergens,
      default_budget: budget.trim() === "" ? null : Number(budget),
      ...(line1.trim() ? { address: { label: "Home", line1: line1.trim(), city } } : {}),
    };
    setBusy(true);
    setFormError(null);
    try {
      await signup(body);
      router.replace("/genie");
    } catch (err) {
      setFormError(getErrorMessage(err));
      setBusy(false);
    }
  };

  return (
    <AuthShell wide title="Make your first wish" subtitle="Tell us how you eat so the genie never suggests the wrong thing.">
      <form onSubmit={submit} className="space-y-5">
        {formError && <ErrorBanner>{formError}</ErrorBanner>}
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField label="Name" autoComplete="name" value={name} error={errors.name} onChange={(e) => setName(e.target.value)} />
          <TextField
            label="Email"
            type="email"
            autoComplete="email"
            value={email}
            error={errors.email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <TextField
          label="Password"
          type="password"
          autoComplete="new-password"
          hint="At least 8 characters."
          value={password}
          error={errors.password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <div className="grid gap-4 sm:grid-cols-2">
          <SelectField
            label="City"
            value={city}
            onChange={(e) => setCity(e.target.value)}
            options={CITIES.map((c) => ({ value: c, label: c }))}
          />
          <SelectField
            label="Diet"
            value={diet}
            onChange={(e) => setDiet(e.target.value as Diet)}
            options={DIETS.map((d) => ({ value: d.value, label: d.label }))}
          />
        </div>
        <ChipGroup
          label="Allergens to avoid"
          options={ALLERGENS}
          value={allergens}
          onChange={setAllergens}
          hint="Dishes containing these are hidden from your results."
        />
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField
            label="Default budget (optional)"
            type="number"
            inputMode="decimal"
            min={1}
            placeholder="e.g. 500"
            value={budget}
            error={errors.budget}
            onChange={(e) => setBudget(e.target.value)}
          />
          <TextField
            label="Delivery address (optional)"
            autoComplete="street-address"
            placeholder="Flat, street, area"
            value={line1}
            onChange={(e) => setLine1(e.target.value)}
          />
        </div>
        <Button type="submit" size="lg" loading={busy} className="w-full">
          Create account
        </Button>
      </form>
      <p className="mt-6 text-sm text-ink-soft">
        Already have an account?{" "}
        <Link href="/login" className="font-semibold text-chili-dark underline-offset-2 hover:underline">
          Log in
        </Link>
      </p>
    </AuthShell>
  );
}
