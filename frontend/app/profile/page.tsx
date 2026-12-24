"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { MapPin, Pencil, Plus, Star, Trash2 } from "lucide-react";
import { PageShell } from "@/components/ui/AppHeader";
import { AuthGuard } from "@/components/ui/AuthGuard";
import { Button } from "@/components/ui/Button";
import { ChipGroup } from "@/components/ui/Chip";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SelectField, TextField } from "@/components/ui/Field";
import { SkeletonList } from "@/components/ui/Skeleton";
import { useToast } from "@/components/ui/Toast";
import { api, getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ALLERGENS, CITIES, DIETS } from "@/lib/constants";
import type { Address, AddressInput, Diet, Me } from "@/types/api";

function ProfileForm({ user }: { user: Me }) {
  const { setUser } = useAuth();
  const toast = useToast();
  const [name, setName] = useState(user.name);
  const [city, setCity] = useState(user.city);
  const [diet, setDiet] = useState<Diet>(user.diet);
  const [allergens, setAllergens] = useState<string[]>(user.allergens);
  const [budget, setBudget] = useState(user.default_budget === null ? "" : String(user.default_budget));
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const cityOptions: string[] = (CITIES as readonly string[]).includes(city) ? [...CITIES] : [city, ...CITIES];

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (busy) return;
    if (!name.trim()) return setError("Enter your name.");
    if (budget.trim() !== "" && !(Number(budget) > 0)) return setError("Budget must be a positive amount, or blank.");
    setBusy(true);
    setError(null);
    try {
      const me = await api.updateProfile({
        name: name.trim(),
        city,
        diet,
        allergens,
        default_budget: budget.trim() === "" ? null : Number(budget),
      });
      setUser(me);
      toast.success("Profile saved.");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="card space-y-5 p-5" aria-label="Edit profile">
      <div><p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">Personalize your search</p><h2 className="mt-1 font-display text-xl font-semibold">Your preferences</h2><p className="mt-1 text-sm leading-5 text-ink-soft">Genie uses these details to tailor restaurant and dish results.</p></div>
      {error && <ErrorBanner>{error}</ErrorBanner>}
      <TextField label="Email" value={user.email} disabled readOnly />
      <div className="grid gap-4 sm:grid-cols-2">
        <TextField label="Name" value={name} onChange={(e) => setName(e.target.value)} />
        <SelectField label="City" value={city} onChange={(e) => setCity(e.target.value)} options={cityOptions.map((c) => ({ value: c, label: c }))} />
        <SelectField label="Diet" value={diet} onChange={(e) => setDiet(e.target.value as Diet)} options={DIETS.map((d) => ({ value: d.value, label: d.label }))} />
        <TextField
          label="Default budget"
          type="number"
          inputMode="decimal"
          min={1}
          placeholder="No budget"
          value={budget}
          onChange={(e) => setBudget(e.target.value)}
        />
      </div>
      <ChipGroup label="Allergens to avoid" options={ALLERGENS} value={allergens} onChange={setAllergens} />
      <Button type="submit" loading={busy}>
        Save changes
      </Button>
    </form>
  );
}

function AddressForm({
  initial,
  defaultCity,
  onSave,
  onCancel,
}: {
  initial?: Address;
  defaultCity: string;
  onSave: (a: AddressInput) => Promise<void>;
  onCancel: () => void;
}) {
  const [label, setLabel] = useState(initial?.label ?? "Home");
  const [line1, setLine1] = useState(initial?.line1 ?? "");
  const [city, setCity] = useState(initial?.city ?? defaultCity);
  const [isDefault, setIsDefault] = useState(initial?.is_default ?? false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!label.trim() || !line1.trim()) return setError("Label and address are required.");
    setBusy(true);
    setError(null);
    try {
      await onSave({
        label: label.trim(),
        line1: line1.trim(),
        city,
        lat: initial?.lat ?? null,
        lng: initial?.lng ?? null,
        is_default: isDefault,
      });
    } catch (err) {
      setError(getErrorMessage(err));
      setBusy(false);
    }
  };

  const cityOptions: string[] = (CITIES as readonly string[]).includes(city) ? [...CITIES] : [city, ...CITIES];

  return (
    <form onSubmit={submit} className="space-y-4 rounded-xl border border-line bg-cream p-4" aria-label={initial ? "Edit address" : "Add address"}>
      {error && <ErrorBanner>{error}</ErrorBanner>}
      <div className="grid gap-4 sm:grid-cols-2">
        <TextField label="Label" value={label} onChange={(e) => setLabel(e.target.value)} />
        <SelectField label="City" value={city} onChange={(e) => setCity(e.target.value)} options={cityOptions.map((c) => ({ value: c, label: c }))} />
      </div>
      <TextField label="Address" value={line1} onChange={(e) => setLine1(e.target.value)} placeholder="Flat, street, area" />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={isDefault} onChange={(e) => setIsDefault(e.target.checked)} className="h-4 w-4 accent-[#D3361D]" />
        Use as default delivery address
      </label>
      <div className="flex gap-2">
        <Button type="submit" loading={busy}>
          Save address
        </Button>
        <Button variant="ghost" onClick={onCancel} disabled={busy}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

function Addresses({ defaultCity }: { defaultCity: string }) {
  const toast = useToast();
  const [items, setItems] = useState<Address[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<string | "new" | null>(null);

  const load = useCallback(async () => {
    try {
      setItems(await api.listAddresses());
      setError(null);
    } catch (e) {
      setError(getErrorMessage(e));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const remove = async (a: Address) => {
    try {
      await api.deleteAddress(a.id);
      toast.success("Address removed.");
      await load();
    } catch (e) {
      toast.error(getErrorMessage(e));
    }
  };

  return (
    <section className="card space-y-4 p-5" aria-label="Addresses">
      <div className="flex items-center justify-between">
        <div><p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">Where to bring it</p><h2 className="mt-1 font-display text-xl font-semibold">Delivery addresses</h2></div>
        {editing !== "new" && (
          <Button size="sm" variant="secondary" onClick={() => setEditing("new")}>
            <Plus className="h-3.5 w-3.5" aria-hidden="true" /> Add
          </Button>
        )}
      </div>
      {error && <ErrorBanner>{error}</ErrorBanner>}
      {editing === "new" && (
        <AddressForm
          defaultCity={defaultCity}
          onCancel={() => setEditing(null)}
          onSave={async (a) => {
            await api.createAddress(a);
            setEditing(null);
            toast.success("Address added.");
            await load();
          }}
        />
      )}
      {items === null && !error ? (
        <SkeletonList rows={2} />
      ) : items && items.length === 0 && editing !== "new" ? (
        <p className="text-sm text-ink-soft">No saved addresses. Add one so the genie knows where to deliver.</p>
      ) : (
        <ul className="space-y-3">
          {items?.map((a) =>
            editing === a.id ? (
              <li key={a.id}>
                <AddressForm
                  initial={a}
                  defaultCity={defaultCity}
                  onCancel={() => setEditing(null)}
                  onSave={async (input) => {
                    await api.updateAddress(a.id, input);
                    setEditing(null);
                    toast.success("Address updated.");
                    await load();
                  }}
                />
              </li>
            ) : (
              <li key={a.id} className="flex items-start gap-3 rounded-2xl border border-line bg-paper p-3.5 transition hover:border-saffron/70">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white text-chili shadow-sm"><MapPin className="h-4 w-4" aria-hidden="true" /></span>
                <div className="min-w-0 flex-1 text-sm">
                  <p className="flex items-center gap-2 font-semibold">
                    {a.label}
                    {a.is_default && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-saffron-soft px-2 py-0.5 text-xs font-medium text-saffron-dark">
                        <Star className="h-3 w-3" aria-hidden="true" /> Default
                      </span>
                    )}
                  </p>
                  <p className="text-ink-soft">
                    {a.line1}, {a.city}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setEditing(a.id)}
                  aria-label={`Edit address ${a.label}`}
                  className="rounded-lg p-1.5 text-ink-soft hover:bg-saffron-soft hover:text-ink"
                >
                  <Pencil className="h-4 w-4" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  onClick={() => void remove(a)}
                  aria-label={`Delete address ${a.label}`}
                  className="rounded-lg p-1.5 text-ink-soft hover:bg-chili-soft hover:text-chili-dark"
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              </li>
            ),
          )}
        </ul>
      )}
    </section>
  );
}

function ProfileContent() {
  const { user } = useAuth();
  return (
    <PageShell title="Profile" subtitle="Your diet and allergens are applied to every search.">
      {user && (
        <>
        <section className="mb-6 flex items-center gap-4 rounded-2xl border border-line bg-ink p-5 text-cream sm:p-6" aria-label="Account summary">
          <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-saffron text-lg font-bold text-ink">{user.name.trim().charAt(0).toUpperCase()}</span>
          <div className="min-w-0"><p className="font-display text-xl font-semibold">{user.name}</p><p className="mt-0.5 truncate text-sm text-cream/70">{user.email}</p><p className="mt-2 text-xs font-medium text-saffron">Delivery city · {user.city}</p></div>
        </section>
        <div className="grid gap-5 lg:grid-cols-2">
          <ProfileForm user={user} />
          <Addresses defaultCity={user.city} />
        </div>
        </>
      )}
    </PageShell>
  );
}

export default function ProfilePage() {
  return (
    <AuthGuard>
      <ProfileContent />
    </AuthGuard>
  );
}
