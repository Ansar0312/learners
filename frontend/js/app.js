// App state, data loading and event handling.
import { api, token, setUnauthorizedHandler, ApiError } from "./api.js";
import { $, toast, withBusy, fromLocalInput } from "./ui.js";
import {
  authView, sessionsView, bookingsView, teachView, profileView, certificateView,
  notificationsView, chatsView, chatView, calendarView, weekStart, statsView, adminView,
} from "./views.js";

const view = $("#view");

const state = {
  user: null,
  tab: "sessions", // sessions | bookings | teach | chats | chat | notifications | profile | certificate
  prevTab: "sessions",
  subjects: [],
  // sessions tab
  filter: "All",
  availableOnly: false,
  savedOnly: false,
  sort: "date",
  stats: null,
  adminUsers: [],
  adminQ: "",
  confirmAdmin: null,
  calWeek: weekStart().getTime(),
  calItems: [],
  waiting: [],
  changingPassword: false,
  passwordErrors: [],
  passwordError: "",
  passwordSaving: false,
  q: "",
  recs: [],
  // current tab data: status is "loading" | "ready" | "error"
  status: "loading",
  data: [],
  error: "",
  profile: null,
  profileId: null,
  // notifications & chat
  notifications: { unread: 0, items: [] },
  counts: { unread: 0, messages: 0 },
  chatId: null,
  chat: null,
  draft: "",
  // auth
  authMode: "login",
  authError: "",
  authErrors: [],
  authBusy: false,
  // teach tab
  editing: null,
  form: null,
  formError: "",
  formErrors: [],
  saving: false,
  confirmDel: null,
  // profile editing (extra)
  editingProfile: false,
  profileForm: null,
  profileErrors: [],
  profileSaving: false,
};

let loadSeq = 0; // ignore responses from an older request if the user switched tabs quickly

function render() {
  document.body.classList.toggle("out", !state.user);
  view.setAttribute("aria-busy", String(state.status === "loading"));
  if (!state.user) {
    view.innerHTML = authView({ mode: state.authMode, error: state.authError, errors: state.authErrors, busy: state.authBusy });
    return;
  }
  $("#me").textContent = state.user.username;
  $("#adminTab").hidden = !state.user.is_admin; // only hides the button; the server checks the role
  const navTab = state.tab === "chat" ? "chats" : state.tab;
  document.querySelectorAll(".tab").forEach((b) => b.setAttribute("aria-current", b.dataset.tab === navTab ? "page" : "false"));
  $("#bell").setAttribute("aria-current", state.tab === "notifications" ? "page" : "false");
  const views = {
    sessions: sessionsView, bookings: bookingsView, teach: teachView, profile: profileView, certificate: certificateView,
    notifications: notificationsView, chats: chatsView, chat: chatView, calendar: calendarView, stats: statsView, admin: adminView,
  };
  view.innerHTML = views[state.tab]({ ...state, me: state.user });
  if (state.tab === "chat") {
    const log = $("#chat-log");
    if (log) log.scrollTop = log.scrollHeight;
  }
  showBadges();
}

// ---------- badges & polling (no WebSockets: the browser asks the server every few seconds) ----------
function showBadges() {
  const set = (el, n) => {
    el.hidden = !n;
    el.textContent = n > 9 ? "9+" : String(n);
  };
  set($("#bellBadge"), state.counts.unread);
  set($("#msgBadge"), state.counts.messages);
  $("#bell").setAttribute("aria-label", state.counts.unread ? `Notifications, ${state.counts.unread} unread` : "Notifications");
}

async function updateCounts() {
  if (!state.user) return;
  try {
    state.counts = await api.unreadCount();
    showBadges();
  } catch { /* ignore: polling must never break the page */ }
}

async function pollChat() {
  if (!state.user || state.tab !== "chat" || !state.chat) return;
  const last = state.chat.messages.at(-1)?.id || 0;
  try {
    const fresh = await api.messages(state.chatId, last);
    if (state.tab !== "chat" || !fresh.messages.length) return;
    keepDraft();
    state.chat.messages.push(...fresh.messages.filter((m) => m.id > last));
    const focused = document.activeElement?.name === "body";
    render();
    if (focused) focusChatInput();
  } catch { /* ignore */ }
}

const keepDraft = () => {
  const input = view.querySelector("#chat-form input[name=body]");
  if (input) state.draft = input.value;
};
const focusChatInput = () => {
  const input = view.querySelector("#chat-form input[name=body]");
  if (input) {
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
  }
};

const visible = () => document.visibilityState === "visible";
setInterval(() => visible() && updateCounts(), 20000);
setInterval(() => visible() && pollChat(), 4000);
document.addEventListener("visibilitychange", () => visible() && updateCounts());

async function fetchTab() {
  const subject = state.filter === "All" ? undefined : state.filter;
  if (state.tab === "sessions") {
    const [data, recs] = await Promise.all([api.listSessions(subject, state.availableOnly, state.q || undefined, state.savedOnly, state.sort), api.recommended()]);
    return { data, recs };
  }
  if (state.tab === "bookings") {
    const [data, waiting] = await Promise.all([api.myBookings(), api.waitingSessions()]);
    return { data, waiting };
  }
  if (state.tab === "stats") return { stats: await api.stats() };
  if (state.tab === "admin") return { adminUsers: await api.adminUsers(state.adminQ || undefined) };
  if (state.tab === "calendar") {
    const [booked, teaching] = await Promise.all([api.myBookings(), api.mySessions()]);
    const calItems = [
      ...booked.map((b) => ({ ...b.session, role: "learn", tutor: b.session.tutor.username })),
      ...teaching.map((s) => ({ ...s, role: "teach", student: s.student?.username })),
    ];
    return { calItems };
  }
  if (state.tab === "teach") {
    const [data, profile] = await Promise.all([api.mySessions(), api.profile(state.user.id)]);
    return { data, profile };
  }
  if (state.tab === "profile" || state.tab === "certificate") return { profile: await api.profile(state.profileId) };
  if (state.tab === "notifications") return { notifications: await api.notifications() };
  if (state.tab === "chats") return { data: await api.chats() };
  if (state.tab === "chat") return { chat: await api.messages(state.chatId) };
  return {};
}

async function load() {
  const seq = ++loadSeq;
  state.status = "loading";
  state.error = "";
  render();
  try {
    if (!state.subjects.length) state.subjects = await api.subjects();
    const result = await fetchTab();
    if (seq !== loadSeq) return;
    Object.assign(state, result, { status: "ready" });
  } catch (e) {
    if (seq !== loadSeq) return;
    state.status = "error";
    state.error = e.message;
  }
  render();
  if (state.tab === "chat") focusChatInput();
  updateCounts(); // opening a chat or notifications changes the unread numbers
}

// Refresh the current tab without the loading skeleton (after a successful action)
async function refresh() {
  try {
    Object.assign(state, await fetchTab(), { status: "ready" });
  } catch (e) {
    state.status = "error";
    state.error = e.message;
  }
  render();
}

function resetTeachForm() {
  Object.assign(state, { editing: null, form: null, formError: "", formErrors: [], saving: false, confirmDel: null });
  Object.assign(state, { editingProfile: false, profileForm: null, profileErrors: [], profileSaving: false });
  Object.assign(state, { changingPassword: false, passwordErrors: [], passwordError: "", passwordSaving: false });
}

function go(tab, extra = {}) {
  if (!["profile", "certificate", "chat", "notifications"].includes(state.tab)) state.prevTab = state.tab;
  Object.assign(state, { tab }, extra);
  resetTeachForm();
  window.scrollTo({ top: view.offsetTop - 16, behavior: "smooth" });
  return load();
}

function logout(message) {
  token.clear();
  Object.assign(state, {
    user: null, tab: "sessions", data: [], recs: [], profile: null, chat: null, chatId: null, draft: "",
    counts: { unread: 0, messages: 0 }, authMode: "login", authError: message || "", authErrors: [],
  });
  resetTeachForm();
  render();
}
setUnauthorizedHandler((msg) => logout(msg));

// ---------- clicks ----------
view.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-act]");
  if (!b) return;
  const act = b.dataset.act;

  if (act === "mode") {
    Object.assign(state, { authMode: b.dataset.v, authError: "", authErrors: [] });
    return render();
  }
  if (!state.user) return;
  if (act !== "del") state.confirmDel = null;
  const confirmKey = act === "admin-del-session" ? `s${b.dataset.id}` : act === "admin-del-review" ? `r${b.dataset.id}` : null;
  if (state.confirmAdmin !== confirmKey) state.confirmAdmin = null;

  try {
    if (act === "retry") return load();
    if (act === "filter") {
      state.filter = b.dataset.v;
      return load();
    }
    if (act === "profile") return go("profile", { profileId: +b.dataset.id });
    if (act === "certificate") return go("certificate", { profileId: state.profile.user.id });
    if (act === "back") return go(state.tab === "certificate" ? "profile" : state.prevTab);
    if (act === "print") return window.print();
    if (act === "change-password" || act === "cancel-password") {
      Object.assign(state, { changingPassword: act === "change-password", passwordErrors: [], passwordError: "" });
      render();
      return view.querySelector("#password-form input[name=current_password]")?.focus();
    }
    if (act === "save" || act === "unsave") {
      await (act === "save" ? api.saveSession(+b.dataset.id) : api.unsaveSession(+b.dataset.id));
      toast(act === "save" ? "Saved. Find it with the “♥ Saved” filter." : "Removed from saved.");
      return refresh();
    }
    if (act === "join-wait") {
      const r = await withBusy(b, () => api.joinWaitlist(+b.dataset.id));
      toast(`You are #${r.position} in line. If the place frees up, it is booked for you automatically.`);
      return refresh();
    }
    if (act === "leave-wait") {
      await withBusy(b, () => api.leaveWaitlist(+b.dataset.id));
      toast("You left the waitlist.");
      return refresh();
    }
    if (act === "cal-prev" || act === "cal-next" || act === "cal-today") {
      const week = 7 * 86400000;
      state.calWeek = act === "cal-today" ? weekStart().getTime() : weekStart(new Date(state.calWeek + (act === "cal-next" ? week : -week) + 43200000)).getTime();
      return render();
    }
    if (act === "cal-open") return go(b.dataset.tab);
    if (act === "admin-del-session" || act === "admin-del-review") {
      if (state.confirmAdmin !== confirmKey) {  // first click asks, second click removes
        state.confirmAdmin = confirmKey;
        return render();
      }
      state.confirmAdmin = null;
      await withBusy(b, () => (act === "admin-del-session" ? api.adminDeleteSession(+b.dataset.id) : api.adminDeleteReview(+b.dataset.id)));
      toast(act === "admin-del-session" ? "Session removed. The tutor and students were notified." : "Review removed. The author was notified.");
      return refresh();
    }
    if (act === "admin-block" || act === "admin-role") {
      const value = b.dataset.v === "true";
      await withBusy(b, () => (act === "admin-block" ? api.adminSetBlocked(+b.dataset.id, value) : api.adminSetAdmin(+b.dataset.id, value)));
      toast(act === "admin-block" ? (value ? "User blocked." : "User unblocked.") : value ? "Admin role given." : "Admin role removed.");
      return refresh();
    }
    if (act === "export-csv") return exportCsv(state.data);
    if (act === "edit-profile" || act === "cancel-profile") {
      Object.assign(state, { editingProfile: act === "edit-profile", profileForm: null, profileErrors: [] });
      render();
      return view.querySelector("#profile-form input[name=full_name]")?.focus();
    }
    if (act === "open-chat") return go("chat", { chatId: +b.dataset.booking, chat: null, draft: "" });
    if (act === "back-chats") return go("chats");
    if (act === "read-all") {
      await withBusy(b, () => api.readAllNotifications());
      return refresh().then(updateCounts);
    }
    if (act === "open-notif") {
      const { id, kind, booking } = b.dataset;
      await api.readNotification(+id);
      if (kind === "message_received" && booking) return go("chat", { chatId: +booking, chat: null, draft: "" });
      if (kind === "booking_created" || kind === "review_received") return go("teach");
      if (kind === "session_changed" || kind === "session_deleted" || kind === "review_reply" || kind === "waitlist_promoted") return go("bookings");
      return refresh().then(updateCounts);
    }
    if (act === "book") {
      await withBusy(b, () => api.book(+b.dataset.id));
      toast("Session booked.");
      return refresh();
    }
    if (act === "cancel") {
      await withBusy(b, () => api.cancelBooking(+b.dataset.booking));
      toast("Booking cancelled. The place is open again.");
      return refresh();
    }
    if (act === "edit") {
      Object.assign(state, { editing: +b.dataset.id, form: null, formError: "", formErrors: [] });
      render();
      return view.querySelector("input[name=title]")?.focus();
    }
    if (act === "stopedit") {
      resetTeachForm();
      return render();
    }
    if (act === "del") {
      const id = +b.dataset.id;
      if (state.confirmDel !== id) {
        state.confirmDel = id;
        return render();
      }
      await withBusy(b, () => api.deleteSession(id));
      if (state.editing === id) resetTeachForm();
      state.confirmDel = null;
      toast("Session deleted.");
      return refresh();
    }
  } catch (err) {
    toast(err.message, "bad");
    // The data may have changed on the server (e.g. someone else booked first): show the current state
    if (err instanceof ApiError && [400, 403, 404, 409].includes(err.status)) refresh();
  }
});

let searchTimer;
let adminSearchTimer;
view.addEventListener("input", (e) => {
  if (e.target.dataset.act !== "admin-search") return;
  clearTimeout(adminSearchTimer);
  adminSearchTimer = setTimeout(async () => {
    state.adminQ = e.target.value.trim();
    await refresh();
    const input = view.querySelector('[data-act="admin-search"]');
    input?.focus();
    input?.setSelectionRange(input.value.length, input.value.length);
  }, 350);
});

view.addEventListener("input", (e) => {
  if (e.target.dataset.act !== "search") return;
  clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    state.q = e.target.value.trim();
    await load();
    const input = view.querySelector("[data-act=search]"); // keep typing after the re-render
    if (input) {
      input.focus();
      input.setSelectionRange(input.value.length, input.value.length);
    }
  }, 350);
});

view.addEventListener("change", (e) => {
  if (e.target.dataset.act === "sort") {
    state.sort = e.target.value;
    return load();
  }
  if (e.target.dataset.act === "saved-only") {
    state.savedOnly = e.target.checked;
    return load();
  }
  if (e.target.dataset.act === "available") {
    state.availableOnly = e.target.checked;
    load();
  }
  if (e.target.dataset.act === "online") {
    const place = view.querySelector("#session-form input[name=place]");
    if (e.target.checked && place && !place.value.trim()) place.value = "Online";
  }
});

// ---------- forms ----------
view.addEventListener("input", (e) => {
  if (e.target.name === "bio" && e.target.form?.id === "profile-form") {
    const c = view.querySelector("#bio-count");
    if (c) c.textContent = `${e.target.value.length}/300`;
  }
});

view.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const values = Object.fromEntries(new FormData(f));

  if (f.id === "auth") {
    const reg = state.authMode === "register";
    state.authErrors = [];
    if (reg && values.password !== values.password2) {
      state.authError = "Passwords don’t match.";
      return render();
    }
    state.authBusy = true;
    state.authError = "";
    render();
    try {
      const res = reg ? await api.register(values.username.trim(), values.password) : await api.login(values.username.trim(), values.password);
      token.set(res.access_token);
      state.user = res.user;
      toast(reg ? "Account created." : `Welcome back, ${res.user.username}.`);
      state.authBusy = false;
      return load();
    } catch (err) {
      state.authError = err.message;
      state.authErrors = err.errors || [];
    }
    state.authBusy = false;
    return render();
  }

  if (f.id === "profile-form") {
    state.profileForm = values; // keep what the user typed if saving fails
    state.profileErrors = [];
    const body = {
      full_name: values.full_name.trim(), major: values.major.trim(), bio: values.bio.trim(),
      study_year: values.study_year ? +values.study_year : null,
    };
    state.profileSaving = true;
    render();
    try {
      await api.updateProfile(body);
      toast("Profile saved.");
      Object.assign(state, { editingProfile: false, profileForm: null, profileSaving: false });
      return refresh();
    } catch (err) {
      state.profileErrors = err.errors || [];
      state.profileSaving = false;
      if (!state.profileErrors.length) toast(err.message, "bad");
      return render();
    }
  }

  if (f.id === "password-form") {
    state.passwordErrors = [];
    state.passwordError = "";
    if (values.new_password !== values.new_password2) {
      state.passwordErrors = [{ field: "new_password2", message: "The passwords do not match." }];
      return render();
    }
    state.passwordSaving = true;
    render();
    try {
      await api.changePassword(values.current_password, values.new_password);
      Object.assign(state, { changingPassword: false, passwordSaving: false });
      toast("Password changed. Use the new one next time you log in.");
      return render();
    } catch (err) {
      Object.assign(state, { passwordErrors: err.errors || [], passwordError: err.errors?.length ? "" : err.message, passwordSaving: false });
      return render();
    }
  }

  if (f.id === "chat-form") {
    const input = f.querySelector("input[name=body]");
    const body = input.value.trim();
    if (!body) return input.focus();
    const btn = f.querySelector("button[type=submit]");
    try {
      const msg = await withBusy(btn, () => api.sendMessage(state.chatId, body));
      if (!state.chat.messages.some((m) => m.id === msg.id)) state.chat.messages.push(msg);
      state.draft = "";
      render();
      focusChatInput();
    } catch (err) {
      toast(err.message, "bad");
    }
    return;
  }

  if (f.classList.contains("reply-form")) {
    const reply = (values.reply || "").trim();
    if (!reply) return toast("Write a reply first.", "bad");
    try {
      await withBusy(f.querySelector("button[type=submit]"), () => api.replyToReview(+f.dataset.review, reply));
      toast("Reply published.");
      return refresh();
    } catch (err) {
      return toast(err.message, "bad");
    }
  }

  if (f.classList.contains("review-form")) {
    if (!values.rating) return toast("Choose 1 to 5 stars first.", "bad");
    const btn = f.querySelector("button[type=submit]");
    try {
      await withBusy(btn, () => api.review(+f.dataset.booking, +values.rating, values.comment || null));
      toast("Thank you! Your review is published.");
      return refresh();
    } catch (err) {
      return toast(err.message, "bad");
    }
  }

  if (f.id === "session-form") {
    state.form = values; // keep what the user typed if the request fails
    state.formErrors = [];
    if (!values.title.trim() || !values.place.trim() || !values.starts_at) {
      state.formError = "Fill in title, date and place.";
      return render();
    }
    if (new Date(values.starts_at) <= new Date()) {
      state.formError = "Choose a date and time in the future.";
      return render();
    }
    const body = {
      title: values.title.trim(),
      subject: values.subject,
      starts_at: fromLocalInput(values.starts_at),
      place: values.place.trim(),
      is_online: values.is_online === "on",
      duration_minutes: Number(values.duration_minutes || 60),
    };
    const repeat = Number(values.repeat_weeks || 1);
    if (!state.editing && repeat > 1) body.repeat_weeks = repeat;
    state.saving = true;
    state.formError = "";
    render();
    try {
      if (state.editing) {
        await api.updateSession(state.editing, body);
        toast("Session updated.");
      } else {
        await api.createSession(body);
        toast(repeat > 1 ? `${repeat} weekly sessions created.` : body.is_online ? "Online session created with a private video-call link." : "Session created.");
      }
      resetTeachForm();
      return refresh();
    } catch (err) {
      state.saving = false;
      state.formError = err.message;
      state.formErrors = err.errors || [];
      return render();
    }
  }
});

// ---------- header ----------
document.querySelectorAll(".tab").forEach((b) => (b.onclick = () => go(b.dataset.tab)));
$("#me").onclick = () => state.user && go("profile", { profileId: state.user.id });
$("#bell").onclick = () => state.user && go("notifications");
$("#logout").onclick = () => logout();
// Light theme by default; the button switches to dark and the choice is remembered.
if (localStorage.getItem("theme") === "dark") document.documentElement.dataset.theme = "dark";
$("#theme").onclick = () => {
  const r = document.documentElement;
  r.dataset.theme = r.dataset.theme === "dark" ? "light" : "dark";
  localStorage.setItem("theme", r.dataset.theme);
};

// ---------- start ----------
(async function start() {
  if (token.get()) {
    try {
      state.user = await api.me();
      return load();
    } catch (err) {
      // 401 is handled by setUnauthorizedHandler (token removed). Other errors: show them on the login screen.
      if (err.status !== 401) state.authError = err.message;
    }
  }
  state.status = "ready";
  render();
})();

// ---------- extras: CSV export, "/" shortcut, installable app ----------
function exportCsv(bookings) {
  const cell = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const rows = [["Title", "Subject", "Tutor", "Starts", "Length (min)", "Place", "Online", "My rating"]].concat(
    bookings.map((b) => [b.session.title, b.session.subject, b.session.tutor.username, new Date(b.session.starts_at).toLocaleString("en-GB"),
      b.session.duration_minutes, b.session.place, b.session.is_online ? "yes" : "no", b.review?.rating ?? ""])
  );
  const blob = new Blob(["\ufeff" + rows.map((r) => r.map(cell).join(",")).join("\r\n")], { type: "text/csv;charset=utf-8" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "my-bookings.csv" });
  a.click();
  URL.revokeObjectURL(a.href);
  toast("Downloaded my-bookings.csv");
}

document.addEventListener("keydown", (e) => {
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
  if (e.key === "/" && !typing && state.user && !e.metaKey && !e.ctrlKey) {
    e.preventDefault();
    if (state.tab !== "sessions") go("sessions");
    setTimeout(() => view.querySelector('[data-act="search"]')?.focus(), 50);
  }
});

if ("serviceWorker" in navigator && location.protocol !== "file:") navigator.serviceWorker.register("/sw.js").catch(() => {});
