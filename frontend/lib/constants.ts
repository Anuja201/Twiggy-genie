import type { Diet, OrderStatus } from "@/types/api";

export const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"] as const;

export const DIETS: { value: Diet; label: string }[] = [
  { value: "veg", label: "Vegetarian" },
  { value: "nonveg", label: "Non-vegetarian" },
  { value: "jain", label: "Jain" },
  { value: "eggetarian", label: "Eggetarian" },
];

export const ALLERGENS: { value: string; label: string }[] = [
  { value: "dairy", label: "Dairy" },
  { value: "gluten", label: "Gluten" },
  { value: "soy", label: "Soy" },
  { value: "peanut", label: "Peanut" },
  { value: "tree_nut", label: "Tree nut" },
  { value: "egg", label: "Egg" },
  { value: "shellfish", label: "Shellfish" },
];

export function allergenLabel(v: string): string {
  return ALLERGENS.find((a) => a.value === v)?.label ?? v.replace(/_/g, " ");
}

export const ORDER_STEPS: OrderStatus[] = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];

export const TERMINAL_STATUSES: string[] = ["DELIVERED", "CANCELLED"];

export const HIGH_VALUE_DEFAULT = 2000;
