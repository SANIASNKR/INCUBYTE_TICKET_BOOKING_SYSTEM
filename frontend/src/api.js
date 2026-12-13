const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";
const ACCESS_KEY = "gather_access";
const REFRESH_KEY = "gather_refresh";

export function getAccessToken() {
  return sessionStorage.getItem(ACCESS_KEY);
}

export function saveTokens(tokens) {
  sessionStorage.setItem(ACCESS_KEY, tokens.access);
  sessionStorage.setItem(REFRESH_KEY, tokens.refresh);
}

export function clearTokens() {
  sessionStorage.removeItem(ACCESS_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
}

let refreshPromise = null;

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise;
  refreshPromise = (async () => {
    const refresh = sessionStorage.getItem(REFRESH_KEY);
    if (!refresh) {
      clearTokens();
      return null;
    }

    const response = await fetch(`${API_BASE}/auth/token/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
    });
    if (!response.ok) {
      clearTokens();
      return null;
    }
    const tokens = await response.json();
    sessionStorage.setItem(ACCESS_KEY, tokens.access);
    if (tokens.refresh) {
      sessionStorage.setItem(REFRESH_KEY, tokens.refresh);
    }
    return tokens.access;
  })();
  try {
    return await refreshPromise;
  } finally {
    refreshPromise = null;
  }
}

export async function apiRequest(path, options = {}, canRefresh = true) {
  const { skipAuth = false, ...fetchOptions } = options;
  const headers = new Headers(fetchOptions.headers || {});
  if (fetchOptions.body && !(fetchOptions.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const token = skipAuth ? null : getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_BASE}${path}`, { ...fetchOptions, headers });
  if (response.status === 401 && token) {
    if (canRefresh) {
      const nextToken = await refreshAccessToken();
      if (nextToken) return apiRequest(path, options, false);
    }
    clearTokens();
  }

  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message =
      Object.values(data).flat().filter(Boolean).join(" ") ||
      "Something went wrong. Please try again.";
    throw new Error(message);
  }
  return data;
}

function buildEventQuery(filters = {}) {
  if (typeof filters === "string") {
    return filters ? `?search=${encodeURIComponent(filters)}` : "";
  }
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null && String(value).trim() !== "") {
      params.set(key, String(value).trim());
    }
  }
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export const api = {
  listEvents: (filters = {}) =>
    apiRequest(`/events/${buildEventQuery(filters)}`, { skipAuth: true }),
  getEvent: (id) => apiRequest(`/events/${id}/`, { skipAuth: true }),
  createEvent: (event) =>
    apiRequest("/events/", { method: "POST", body: JSON.stringify(event) }),
  updateEvent: (id, event) =>
    apiRequest(`/events/${id}/`, { method: "PUT", body: JSON.stringify(event) }),
  deleteEvent: (id) => apiRequest(`/events/${id}/`, { method: "DELETE" }),
  addSeats: (id, seats) =>
    apiRequest(`/events/${id}/add-seats/`, {
      method: "POST",
      body: JSON.stringify({ seats }),
    }),
  listBookings: () => apiRequest("/bookings/me/"),
  createBooking: (eventId, quantity) =>
    apiRequest(`/events/${eventId}/book/`, {
      method: "POST",
      body: JSON.stringify({ tickets: quantity }),
    }),
  getBooking: (id) => apiRequest(`/bookings/${id}/`),
  cancelBooking: (id) =>
    apiRequest(`/bookings/${id}/cancel/`, { method: "POST" }),
  listOffers: () => apiRequest("/events/offers/", { skipAuth: true }),
  validateOffer: (code, amount) =>
    apiRequest("/events/offers/validate/", {
      method: "POST",
      body: JSON.stringify({ code, amount }),
      skipAuth: true,
    }),
  listGiftCards: () => apiRequest("/events/gift-cards/"),
  purchaseGiftCard: (payload) =>
    apiRequest("/events/gift-cards/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  validateGiftCard: (code) =>
    apiRequest("/events/gift-cards/validate/", {
      method: "POST",
      body: JSON.stringify({ code }),
      skipAuth: true,
    }),
  createPaymentOrder: (payload) =>
    apiRequest("/payments/create-order/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  verifyPayment: (payload) =>
    apiRequest("/payments/verify/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listPayments: () => apiRequest("/payments/me/"),
  getProfile: () => apiRequest("/auth/protected/"),
  register: async (account) => {
    const response = await fetch(`${API_BASE}/auth/register/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(account),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(
        Object.values(data).flat().join(" ") || "Could not register."
      );
    }
    return data;
  },
  login: async (credentials) => {
    const response = await fetch(`${API_BASE}/auth/login/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(credentials),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error("Username or password is incorrect.");
    saveTokens(data);
    return data;
  },
};
