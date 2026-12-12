export const CITIES = [
  "Ahmedabad",
  "Pune",
  "Chandigarh",
  "Delhi",
  "Mumbai",
];

export const CATEGORIES = ["Shows", "Movies", "Plays", "Sports"];

export const ADMIN_CATEGORIES = [
  "Shows",
  "Movies",
  "Plays",
  "Sports",
  "Concert",
  "Conference",
  "Other",
];

export function formatINR(value) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(value || 0));
}

export function formatEventDate(value) {
  return new Intl.DateTimeFormat("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(value));
}
