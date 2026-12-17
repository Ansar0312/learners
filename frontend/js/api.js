// All HTTP calls to the FastAPI backend go through this file.
import { API_BASE } from "./config.js";

const TOKEN_KEY = "learners-token"; // only the JWT is kept in the browser; all data lives in PostgreSQL

export const token = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  constructor(status, message, errors = []) {
    super(message);
    this.status = status;
    this.errors = errors; // [{field, message}] for 422 validation errors
  }
}

let onUnauthorized = () => {};
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn; };

async function request(path, { method = "GET", body, query } = {}) {
  const url = new URL(API_BASE + path, location.origin);
  for (const [k, v] of Object.entries(query || {})) {
    if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, v);
  }
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const t = token.get();
  if (t) headers.Authorization = `Bearer ${t}`;

  let res;
  try {
    res = await fetch(url, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError(0, "Can't reach the server. Check that the backend is running.");
  }
  if (res.status === 204) return null;

  let data = null;
  try { data = await res.json(); } catch { /* empty or non-JSON body */ }

  if (!res.ok) {
    const message = typeof data?.detail === "string" ? data.detail : `Request failed (${res.status}).`;
    if (res.status === 401 && t) onUnauthorized(message); // expired/invalid token → back to login
    throw new ApiError(res.status, message, data?.errors || []);
  }
  return data;
}

export const api = {
  // auth
  register: (username, password) => request("/api/auth/register", { method: "POST", body: { username, password } }),
  login: (username, password) => request("/api/auth/login", { method: "POST", body: { username, password } }),
  me: () => request("/api/auth/me"),
  // meta
  subjects: () => request("/api/subjects"),
  // sessions (main resource, full CRUD)
  listSessions: (subject, available, q, saved, sort) =>
    request("/api/sessions", { query: { subject, available: available || undefined, q, saved: saved || undefined, sort: sort === "date" ? undefined : sort } }),
  stats: () => request("/api/stats"),
  // admin (extra): the server answers 403 to everyone who is not an admin
  adminUsers: (q) => request("/api/admin/users", { query: { q } }),
  adminSetBlocked: (id, value) => request(`/api/admin/users/${id}/blocked`, { method: "PUT", body: { value } }),
  adminSetAdmin: (id, value) => request(`/api/admin/users/${id}/admin`, { method: "PUT", body: { value } }),
  adminDeleteSession: (id) => request(`/api/admin/sessions/${id}`, { method: "DELETE" }),
  adminDeleteReview: (id) => request(`/api/admin/reviews/${id}`, { method: "DELETE" }),
  mySessions: () => request("/api/sessions/mine"),
  getSession: (id) => request(`/api/sessions/${id}`),
  createSession: (data) => request("/api/sessions", { method: "POST", body: data }),
  updateSession: (id, data) => request(`/api/sessions/${id}`, { method: "PATCH", body: data }),
  deleteSession: (id) => request(`/api/sessions/${id}`, { method: "DELETE" }),
  // booking workflow
  book: (sessionId) => request(`/api/sessions/${sessionId}/book`, { method: "POST" }),
  myBookings: () => request("/api/bookings/me"),
  cancelBooking: (bookingId) => request(`/api/bookings/${bookingId}/cancel`, { method: "POST" }),
  // extra features
  recommended: () => request("/api/sessions/recommended"),
  review: (bookingId, rating, comment) => request(`/api/bookings/${bookingId}/review`, { method: "POST", body: { rating, comment } }),
  profile: (userId) => request(`/api/users/${userId}/profile`),
  changePassword: (current_password, new_password) => request("/api/auth/password", { method: "POST", body: { current_password, new_password } }),
  // saved sessions and waitlist
  saveSession: (id) => request(`/api/sessions/${id}/save`, { method: "PUT" }),
  unsaveSession: (id) => request(`/api/sessions/${id}/save`, { method: "DELETE" }),
  joinWaitlist: (id) => request(`/api/sessions/${id}/waitlist`, { method: "POST" }),
  leaveWaitlist: (id) => request(`/api/sessions/${id}/waitlist`, { method: "DELETE" }),
  waitingSessions: () => request("/api/sessions", { query: { waiting: true } }),
  updateProfile: (data) => request("/api/users/me", { method: "PATCH", body: data }),
  replyToReview: (reviewId, reply) => request(`/api/reviews/${reviewId}/reply`, { method: "POST", body: { reply } }),
  // notifications
  notifications: () => request("/api/notifications"),
  unreadCount: () => request("/api/notifications/unread-count"),
  readNotification: (id) => request(`/api/notifications/${id}/read`, { method: "POST" }),
  readAllNotifications: () => request("/api/notifications/read-all", { method: "POST" }),
  // chat
  chats: () => request("/api/chats"),
  messages: (bookingId, afterId = 0) => request(`/api/bookings/${bookingId}/messages`, { query: { after_id: afterId || undefined } }),
  sendMessage: (bookingId, body) => request(`/api/bookings/${bookingId}/messages`, { method: "POST", body: { body } }),
};
