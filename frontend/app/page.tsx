"use client";
import React, { useEffect, useState } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import {
  GraduationCap,
  Search,
  ArrowRight,
  Globe,
  Atom,
  Calculator,
  FlaskConical,
  CodeXml,
  BookOpen,
  Dna,
  BadgeCheck,
  Menu,
  Clock,
  ShieldCheck,
  Video,
} from "lucide-react";
import Image from "next/image";
type Row = Record<string, any>;
const base = "/api/v1/",
  pub = base + "public/",
  files = base + "files/";
const money = (n: number) =>
  "৳" + (n / 100).toLocaleString("en-BD", { maximumFractionDigits: 2 });
const date = (x: string) =>
  new Date(x).toLocaleString("en-GB", {
    timeZone: "Asia/Dhaka",
    dateStyle: "medium",
    timeStyle: "short",
  });
const client = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: true } },
});
async function api(path: string, data?: any) {
  const file = data instanceof FormData;
  const r = await fetch(base + path, {
    method: data ? "POST" : "GET",
    headers: data
      ? {
          "X-Instant": "1",
          ...(file ? {} : { "Content-Type": "application/json" }),
        }
      : {},
    body: data ? (file ? data : JSON.stringify(data)) : undefined,
    signal: AbortSignal.timeout(20000),
  });
  if (r.status === 401 && path === "dashboard") return null;
  const value = await r.json();
  if (!r.ok)
    throw Error(
      Array.isArray(value.detail)
        ? value.detail.map((x: Row) => x.loc.at(-1) + " " + x.msg).join(", ")
        : value.detail || "Request failed",
    );
  return value;
}
const labels: Row = {
  rate: "Hourly rate (৳)",
  amount: "Amount (৳)",
  budget: "Maximum budget (৳)",
  starts: "Start · Dhaka",
  ends: "End · Dhaka",
  new: "New password",
  confirm: "Confirm password",
  code: "Authenticator code",
  account: "Payout mobile",
  sender: "Sender mobile",
  reference: "Transaction ID",
  minimum: "Minimum withdrawal (৳)",
  hold: "Reservation minutes",
  verification: "Verification minutes",
  student_id: "Student ID",
  document: "Student ID photograph",
  weeks: "Repeat for weeks",
  subjects: "Subjects, comma separated",
  topics: "Topics, comma separated",
  solving: "Problem solving",
  note: "Details",
  advance: "Advance %",
  commission: "Commission %",
  bkash: "bKash",
  nagad: "Nagad",
};
const cash = ["amount", "budget", "rate"];
function Form({
  fields,
  submit,
  action,
  defaults = {},
  extra,
}: {
  fields: string;
  submit: string;
  action: (d: Row) => Promise<any>;
  defaults?: Row;
  extra?: (d: Row) => React.ReactNode;
}) {
  const {
    register,
    handleSubmit,
    watch,
    formState: { isSubmitting },
  } = useForm();
  const [error, set] = useState("");
  const specs = fields
    .split(" ")
    .filter(Boolean)
    .map((s) => s.split(":"));
  return (
    <form
      className="fields"
      onSubmit={handleSubmit(async (d) => {
        set("");
        try {
          for (const [k, type] of specs) {
            if (type?.startsWith("file")) {
              const f = d[k]?.[0];
              if (!f) {
                delete d[k];
                continue;
              }
              const fd = new FormData();
              fd.append("file", f);
              d[k] = await api("files/" + type.slice(4), fd);
            }
            if (type === "datetime-local") {
              if (d[k]) d[k] += ":00+06:00";
              else delete d[k];
            }
            if (type === "number") {
              if (d[k] === "") {
                delete d[k];
                continue;
              }
              if (cash.includes(k)) {
                const [a, b = ""] = d[k].split(".");
                d[k] = Number(a) * 100 + Number(b.padEnd(2, "0"));
              } else d[k] = Number(d[k]);
            }
          }
          if (d.confirm !== undefined && d.confirm !== (d.new ?? d.password))
            throw Error("Passwords must match");
          if (
            d.phone &&
            !z
              .string()
              .regex(/^01[3-9]\d{8}$/)
              .safeParse(d.phone).success
          )
            throw Error("Enter a valid Bangladeshi mobile number");
          await action(d);
        } catch (e: any) {
          set(e.message);
        }
      })}
    >
      {specs.map(([k, type, opt]) => {
        const title = labels[k] || k.replaceAll("_", " "),
          value = type?.startsWith("file") ? undefined : defaults[k],
          props = {
            ...register(k),
            required: opt !== "?" && type !== "checkbox",
            defaultValue:
              cash.includes(k) && value != null ? value / 100 : value,
          };
        return (
          <label key={k}>
            {title}
            {opt === "?" ? " (optional)" : ""}
            {type?.startsWith("=") ? (
              <select {...props}>
                {type
                  .slice(1)
                  .split("|")
                  .map((v) => (
                    <option key={v}>{v.replaceAll("_", " ")}</option>
                  ))}
              </select>
            ) : type === "textarea" ? (
              <textarea {...props} />
            ) : (
              <input
                {...props}
                defaultChecked={type === "checkbox" ? !!value : undefined}
                type={type?.startsWith("file") ? "file" : type || "text"}
                accept={
                  type?.startsWith("file")
                    ? "image/png,image/jpeg,image/webp"
                    : undefined
                }
                min={type === "number" ? 0 : undefined}
                step={
                  cash.includes(k)
                    ? ".01"
                    : type === "datetime-local"
                      ? 1800
                      : undefined
                }
                minLength={
                  k === "new" ||
                  (k === "password" && fields.includes("institution"))
                    ? 10
                    : undefined
                }
              />
            )}
          </label>
        );
      })}
      {extra?.(watch())}
      {error && <p role="alert">{error}</p>}
      <button className="solid" disabled={isSubmitting}>
        {isSubmitting ? "Saving…" : submit}
      </button>
    </form>
  );
}
function go(to: string) {
  location.hash = to;
  window.scrollTo(0, 0);
}
const subjects = [
  "Mathematics",
  "Physics",
  "Chemistry",
  "Biology",
  "English",
  "Programming",
];
const icons = [Calculator, Atom, FlaskConical, Dna, BookOpen, CodeXml];
const initial = {
  name: "InstantTutor",
  tagline: "Learn Anytime. Teach Anytime. Earn Anytime.",
  primary: "#059669",
  secondary: "#0F172A",
};
export default function Page() {
  return (
    <QueryClientProvider client={client}>
      <Site />
    </QueryClientProvider>
  );
}
function Site() {
  const [route, R] = useState("home"),
    [bn, B] = useState(false),
    [q, Q] = useState(""),
    [filters, F] = useState<Row>({}),
    [menu, M] = useState(false),
    [msg, S] = useState(""),
    [local, L] = useState(""),
    [modal, D] = useState<React.ReactNode>(null);
  const tr = (en: string, b: string) => (bn ? b : en);
  useEffect(() => {
    const change = () => {
      R(
        location.hash.slice(1) ||
          (location.pathname.replace(/\/$/, "") === "/admin"
            ? "Admin"
            : "home"),
      );
      M(false);
      D(null);
      S("");
      L("");
      window.scrollTo(0, 0);
    };
    change();
    addEventListener("hashchange", change);
    return () => removeEventListener("hashchange", change);
  }, []);
  const config = useQuery({
    queryKey: ["config"],
    queryFn: () => api("config"),
    refetchInterval: 30000,
  });
  const dash = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api("dashboard"),
    refetchInterval: 30000,
  });
  const d = dash.data,
    u = d?.user,
    t = d?.application,
    admin = u?.admin,
    approved = t?.status === "Approved";
  const brand = config.data?.brand || initial,
    s = config.data?.settings || {};
  useEffect(() => {
    document.title = brand.name + " · " + brand.tagline;
    document.documentElement.lang = bn ? "bn" : "en";
    let link = document.querySelector<HTMLLinkElement>('link[rel="icon"]');
    if (!link) {
      link = document.createElement("link");
      link.rel = "icon";
      document.head.appendChild(link);
    }
    link.href = brand.icon ? pub + brand.icon : "/cap.svg";
  }, [brand, bn]);
  const [page, id] = route.split("=");
  const params = new URLSearchParams(
    page === "profile" ? { tutor: id } : { ...filters, q },
  );
  const results = useQuery({
    queryKey: ["search", params.toString()],
    queryFn: () => api("tutors?" + params),
    enabled: ["home", "find", "profile"].includes(page),
  });
  async function save(path: string, data: Row = {}, target?: string) {
    const v = await api(path, data);
    D(null);
    await client.invalidateQueries();
    if (target) go(target);
    S(
      v.localLink
        ? "Development email link ready."
        : path === "register" || path === "forgot"
          ? "Check your email for a link."
          : "Saved successfully.",
    );
    L(v.localLink || "");
    return v;
  }
  function button(
    label: string,
    path: string,
    data: Row = {},
    target?: string,
  ) {
    return (
      <button
        className="outline"
        onClick={() => {
          if (confirm(label + "?"))
            save(path, data, target).catch((e) => S(e.message));
        }}
      >
        {label}
      </button>
    );
  }
  function open(
    title: string,
    fields: string,
    path: string,
    data: Row = {},
    defaults: Row = {},
    target?: string,
  ) {
    return (
      <button
        className="outline"
        onClick={() =>
          D(
            <>
              <h2>{title}</h2>
              <Form
                fields={fields}
                defaults={defaults}
                submit={title}
                action={(x) => save(path, { ...data, ...x }, target)}
              />
            </>,
          )
        }
      >
        {title}
      </button>
    );
  }
  const home = () => {
    Q("");
    F({});
    go("find");
  };
  const logo = (
    <button className="logo" onClick={() => go("home")}>
      {brand.logo ? (
        <img src={pub + brand.logo} alt="" />
      ) : (
        <span>
          <GraduationCap size={27} />
        </span>
      )}
      {brand.name}
    </button>
  );
  const search = (
    <form
      className="search"
      onSubmit={(e) => {
        e.preventDefault();
        F({});
        go("find");
      }}
    >
      <Search size={22} />
      <input
        value={q}
        onChange={(e) => Q(e.target.value)}
        aria-label="Search tutors"
        placeholder={tr(
          "Try “Calculus” or “Binary Search”",
          "বিষয় অথবা টপিক লিখুন",
        )}
      />
      <button className="solid">
        {tr("Find a tutor", "টিউটর খুঁজুন")}
        <ArrowRight size={17} />
      </button>
    </form>
  );
  const listing = results.isFetching ? (
    <p className="animate-pulse">Finding tutors…</p>
  ) : results.error ? (
    <p role="alert">
      Could not load tutors.{" "}
      <button onClick={() => results.refetch()}>Retry</button>
    </p>
  ) : results.data?.length ? (
    <div className="gridcards">
      {results.data.map((x: Row) => (
        <article key={x.id}>
          <img className="avatar" src={pub + x.photo} alt="" />
          <h3>
            {x.name} <BadgeCheck />
          </h3>
          <p>
            {x.institution} · {x.details.department}
          </p>
          <p>
            {x.details.subjects} · {x.details.language}
          </p>
          <b>
            {x.reviews ? "★ " + x.rating + " (" + x.reviews + ")" : "New Tutor"}{" "}
            · {money(x.rate)}/hr
          </b>
          <button className="solid" onClick={() => go("profile=" + x.id)}>
            View profile <ArrowRight size={16} />
          </button>
        </article>
      ))}
    </div>
  ) : (
    <article>
      <h3>{tr("No matching tutors yet", "এখনো কোনো টিউটর পাওয়া যায়নি")}</h3>
      <p>Post your question so verified tutors can offer help.</p>
      <a href={u ? "#Problems" : "#Student"}>Post a problem →</a>
    </article>
  );
  const intro = (
    <>
      <section className="hero wrap">
        <div>
          <span className="eyebrow">
            <span /> {tr("1-on-1 online tutoring", "একান্ত অনলাইন ক্লাস")}
          </span>
          <h1>
            {tr("Learn what you need,", "যা শিখতে চান,")}{" "}
            <em>{tr("when you need it.", "যখনই দরকার।")}</em>
          </h1>
          <p>
            {tr(
              "Book verified student tutors in Bangladesh by the hour. Get help with a single topic or prepare for an exam.",
              "বাংলাদেশের যাচাইকৃত শিক্ষার্থী টিউটরদের সঙ্গে ঘণ্টা হিসেবে পড়ুন।",
            )}
          </p>
          {search}
          <div className="quick">
            {tr("Popular", "জনপ্রিয়")}{" "}
            {["Calculus", "Physics", "Python"].map((v) => (
              <button
                key={v}
                onClick={() => {
                  Q(v);
                  F({});
                  go("find");
                }}
              >
                {v}
              </button>
            ))}
          </div>
        </div>
        <Image
          src="/study.png"
          width={510}
          height={510}
          alt="Student taking an online lesson"
          priority
        />
      </section>
      <section className="tint">
        <div className="wrap">
          <div className="row">
            <h2>{tr("Explore by subject", "বিষয় বেছে নিন")}</h2>
            <button onClick={home}>
              {tr("View all tutors", "সব টিউটর")} <ArrowRight size={16} />
            </button>
          </div>
          <div className="subjects">
            {subjects.map((v, i) => {
              const Icon = icons[i];
              return (
                <button
                  key={v}
                  onClick={() => {
                    Q(v);
                    F({});
                    go("find");
                  }}
                >
                  <span>
                    <Icon />
                  </span>
                  {tr(
                    v,
                    [
                      "গণিত",
                      "পদার্থবিজ্ঞান",
                      "রসায়ন",
                      "জীববিজ্ঞান",
                      "ইংরেজি",
                      "প্রোগ্রামিং",
                    ][i],
                  )}
                </button>
              );
            })}
          </div>
        </div>
      </section>
      <section className="wrap pad">
        <h2>Top-rated tutors</h2>
        {listing}
      </section>
      {how()}
    </>
  );
  function how() {
    return (
      <section className="wrap pad">
        <h2>How it works</h2>
        <div className="gridcards">
          {[<Search key="s" />, <ShieldCheck key="v" />, <Video key="c" />].map(
            (icon, i) => (
              <article key={i}>
                {icon}
                <h3>
                  {["Find your tutor", "Reserve a time", "Join your class"][i]}
                </h3>
                <p>
                  {
                    [
                      "Search by subject or post a problem and compare offers.",
                      "Pay " +
                        (s.advance ?? 30) +
                        "% in advance. We verify the receipt before confirming your class.",
                      "Meet on Google Meet or Zoom. Confirm the duration and pay the balance.",
                    ][i]
                  }
                </p>
              </article>
            ),
          )}
        </div>
        <h2>Frequently asked questions</h2>
        {[
          [
            "Can I book just one class?",
            "Yes. Choose a time in half-hour increments.",
          ],
          [
            "How do tutors earn?",
            "Approved tutors set their hourly fee and receive " +
              (100 - (s.commission ?? 15)) +
              "% after payment verification.",
          ],
          [
            "How do I get help?",
            s.support ||
              "Use Report a problem in your booking to contact an administrator.",
          ],
        ].map(([a, b]) => (
          <details key={a}>
            <summary>{a}</summary>
            <p>{b}</p>
          </details>
        ))}
      </section>
    );
  }
  function profile(x: Row) {
    if (!x) return listing;
    const a = x.details,
      choices: string[] = [];
    for (const slot of x.slots)
      for (
        let ms =
          Math.ceil(Math.max(Date.now(), Date.parse(slot.starts)) / 1800000) *
          1800000;
        ms < Date.parse(slot.ends);
        ms += 1800000
      )
        if (!x.busy.some((v: string) => Date.parse(v) === ms))
          choices.push(new Date(ms).toISOString());
    return (
      <div className="split">
        <article>
          <img className="avatar" src={pub + x.photo} alt="" />
          <h2>
            {x.name} <BadgeCheck />
          </h2>
          <p>
            {x.institution} · {a.department} · {a.year}
          </p>
          <p>
            {a.qualifications} · {a.language} · {a.level}
          </p>
          <p>{a.bio}</p>
          <b>{a.subjects}</b>
          <p>{a.topics}</p>
          <h3>
            {x.reviews
              ? "★ " + x.rating + " · " + x.reviews + " reviews"
              : "New Tutor"}{" "}
            · {x.completed} completed
          </h3>
          <Feedback items={x.feedback} />
        </article>
        <article>
          <h2>{money(x.rate)} / hour</h2>
          {!u ? (
            <a href="#Student">Log in to book →</a>
          ) : !choices.length ? (
            "No available times"
          ) : (
            <BookingForm
              x={x}
              choices={choices}
              percent={s.advance}
              save={save}
            />
          )}
        </article>
      </div>
    );
  }
  const auth = [
    "Student",
    "Tutor",
    "Admin",
    "register",
    "forgot",
    "verify",
    "reset",
    "password",
  ].includes(page);
  const passwordFields = "new:password confirm:password";
  function authForm() {
    const login = ["Student", "Tutor", "Admin"].includes(page);
    const title = login
      ? "Log in as " + page
      : (
          {
            register: "Register as Student",
            forgot: "Forgot password",
            verify: "Verify email",
            reset: "Reset password",
            password: "Change password",
          } as Row
        )[page];
    return (
      <article className="auth">
        <h2>{title}</h2>
        <Form
          key={page}
          fields={
            login
              ? page === "Admin"
                ? "email password:password code:text:?"
                : "email:email password:password"
              : page === "register"
                ? "name email:email phone:tel institution password:password confirm:password"
                : page === "verify"
                  ? ""
                  : page === "forgot"
                    ? "email:email"
                    : page === "reset"
                      ? passwordFields
                      : "password:password " + passwordFields
          }
          submit={login ? "Log in" : title}
          action={async (data) => {
            if (login) {
              const v = await api("login", { ...data, role: page });
              await client.invalidateQueries();
              go(
                v.rotate
                  ? "password"
                  : page === "Tutor"
                    ? "Teaching"
                    : "Overview",
              );
            } else
              await save(
                ["verify", "reset"].includes(page) ? "redeem" : page,
                { ...data, token: id },
                ["register", "forgot"].includes(page)
                  ? undefined
                  : location.pathname.replace(/\/$/, "") === "/admin"
                    ? "Admin"
                    : "Student",
              );
          }}
        />
        {page !== "Admin" && (
          <div className="links">
            <a href="#Student">Log in as Student</a>
            <a href="#Tutor">Log in as Tutor</a>
            <a href="#register">Register as Student</a>
            <a href="#apply">Become a Tutor</a>
          </div>
        )}
        <a href="#forgot">Forgot password?</a>
      </article>
    );
  }
  function booking(b: Row) {
    const student = b.student === u.id,
      teacher = b.tutor === u.id,
      path = "bookings/" + b.id,
      status = b.status,
      first = status === "Awaiting advance",
      amount = first ? b.advance : b.total - b.advance;
    const methods = ["bkash", "nagad"].filter((k) => s[k]);
    const review = d.reviews.find((r: Row) => r.booking === b.id);
    return (
      <article key={b.id}>
        <span className="tag">{status}</span>
        {["Confirmed", "Scheduled"].includes(status) && (
          <Countdown starts={b.starts} />
        )}
        <h3>
          #{b.id} · {b.subject} / {b.topic}
        </h3>
        <p>
          {b.student_name} with {b.tutor_name} · {b.description}
        </p>
        <p>
          <Clock size={16} /> {date(b.starts)} — {date(b.ends)} · Dhaka
        </p>
        <p>
          {money(b.rate)}/hr · Estimate {money(b.estimate)} · Advance{" "}
          {money(b.advance)} · Balance {money(b.estimate - b.advance)}
        </p>
        {b.actual && (
          <b>
            {b.actual} minutes · {money(Math.round((b.rate * b.actual) / 60))}
          </b>
        )}
        {b.meeting && ["Scheduled", "In progress"].includes(status) && (
          <a
            className="solid"
            target="_blank"
            rel="noreferrer"
            href={b.meeting}
          >
            Join class
          </a>
        )}
        {student && (first || status === "Awaiting final") && (
          <>
            <h3>Due {money(amount)}</h3>
            {first && <p>Reserve until {date(b.expires)}</p>}
            {methods.length ? (
              <>
                <p>
                  Send only to{" "}
                  {methods.map((k) => labels[k] + " " + s[k]).join(" or ")}.
                  Never share a PIN or OTP.
                </p>
                {open(
                  "Submit payment",
                  "method:=" +
                    methods.join("|") +
                    " sender reference amount:number evidence:fileevidence:?",
                  path + "/payments",
                  {},
                  { amount },
                )}
              </>
            ) : (
              <p>Collection is not enabled. Do not send money.</p>
            )}
          </>
        )}
        {first && button("Cancel", path, { action: "Cancel" })}
        {["Confirmed", "Scheduled"].includes(status) && (
          <>
            {teacher &&
              open("Save meeting link", "note:url", path, {
                action: "Meeting",
              })}
            {!admin &&
              open("Request reschedule", "starts:datetime-local", path, {
                action: "Reschedule",
              })}
          </>
        )}
        {status === "Rescheduling" && (
          <>
            <p>Requested {date(b.proposal)}</p>
            {b.proposer !== u.id &&
              ["Accept", "Decline"].map((action) => (
                <span key={action}>{button(action, path, { action })}</span>
              ))}
          </>
        )}
        {teacher &&
          status === "Scheduled" &&
          button("Start class", path, { action: "Start" })}
        {teacher &&
          status === "In progress" &&
          open("Submit duration", "minutes:number", path, { action: "Finish" })}
        {student &&
          status === "Confirm duration" &&
          button("Confirm " + b.actual + " minutes", path, {
            action: "Confirm",
            minutes: b.actual,
          })}
        {[
          "Confirmed",
          "Scheduled",
          "Rescheduling",
          "In progress",
          "Confirm duration",
          "Awaiting final",
          "Completed",
        ].includes(status) &&
          open(
            "Report a problem or request refund",
            "note:textarea evidence:fileevidence:?",
            path,
            { action: "Dispute" },
            {},
            "Disputes",
          )}
        {student &&
          status === "Completed" &&
          open(
            review ? "Edit review" : "Rate & review tutor",
            [
              "overall",
              "teaching",
              "knowledge",
              "communication",
              "punctuality",
              "solving",
              "value",
            ]
              .map((k) => k + ":number")
              .join(" ") + " feedback:textarea recommend:checkbox:?",
            "reviews/" + b.id,
            {},
            { ...review, ...review?.categories },
          )}
        {review && (
          <p>
            ★ {review.overall} · {review.feedback} {review.response}
          </p>
        )}
        {review && teacher && (
          <>
            {open("Respond", "note:textarea", "reviews/" + b.id + "/action", {
              action: "Respond",
            })}
            {open("Report review", "note", "reviews/" + b.id + "/action", {
              action: "Report",
            })}
          </>
        )}
        {admin && review && (
          <>
            {review.reported}
            {button(
              review.hidden ? "Restore review" : "Hide review",
              "reviews/" + b.id + "/action",
              { action: review.hidden ? "Restore" : "Hide" },
            )}
          </>
        )}
      </article>
    );
  }
  function dashboard() {
    if (dash.isLoading) return <p>Loading your account…</p>;
    if (!u)
      return (
        <article className="auth">
          <h2>{page === "apply" ? "Become a tutor" : "Sign in to continue"}</h2>
          <p>
            Use one account for learning and teaching. Apply after verifying
            your email.
          </p>
          <a className="solid" href="#register">
            Register as Student
          </a>{" "}
          <a href="#Student">Log in</a>
        </article>
      );
    const tabs = admin
      ? [
          "Overview",
          "Applications",
          "Accounts",
          "Bookings",
          "Payments",
          "Withdrawals",
          "Disputes",
          "Reports",
          "Settings",
          "Branding",
          "Audit",
          "Notifications",
          "Account",
        ]
      : [
          "Overview",
          "Bookings",
          "Problems",
          "Payments",
          "Disputes",
          "Notifications",
          ...(approved
            ? ["Teaching", "Availability", "Wallet", "Withdrawals"]
            : ["apply"]),
          "Account",
        ];
    const w = d.wallets[0] || {};
    const list = (items: Row[], render: (x: Row) => React.ReactNode) =>
      items.length ? (
        items.map((x, i) => (
          <React.Fragment key={x.id ?? i}>{render(x)}</React.Fragment>
        ))
      ) : (
        <article>Nothing here yet.</article>
      );
    const record = (x: Row) => (
      <article>
        {Object.entries(x).map(([k, v]) => (
          <div key={k}>
            <b>{k.replaceAll("_", " ")} </b>
            {[
              "amount",
              "cash",
              "commission",
              "available",
              "reserved",
              "lifetime",
              "withdrawn",
            ].includes(k)
              ? money(v)
              : k === "created"
                ? date(v)
                : typeof v === "object"
                  ? JSON.stringify(v)
                  : String(v)}
          </div>
        ))}
      </article>
    );
    const metrics = admin
      ? {
          Students: d.users.length,
          "Verified tutors": d.applications.filter(
            (a: Row) => a.status === "Approved",
          ).length,
          "Pending receipts": d.payments.filter(
            (a: Row) => a.status === "Pending",
          ).length,
          Bookings: d.bookings.length,
          Commission: money(
            d.ledger.reduce((n: number, a: Row) => n + a.commission, 0),
          ),
          "Open disputes": d.disputes.filter((a: Row) => a.status === "Open")
            .length,
        }
      : page === "Wallet"
        ? {
            Available: money(w.available || 0),
            Reserved: money(w.reserved || 0),
            Lifetime: money(w.lifetime || 0),
            Withdrawn: money(w.withdrawn || 0),
          }
        : {
            Bookings: d.bookings.length,
            "Payments due": d.bookings.filter(
              (b: Row) =>
                b.student === u.id &&
                ["Awaiting advance", "Awaiting final"].includes(b.status),
            ).length,
            Unread: d.notifications.filter((a: Row) => !a.seen).length,
          };
    const stats = (
      <div className="gridcards">
        {Object.entries(metrics).map(([k, v]) => (
          <article key={k}>
            {k}
            <h2>{v}</h2>
          </article>
        ))}
      </div>
    );
    function panel() {
      switch (page) {
        case "Overview":
          return (
            <>
              {stats}
              <h3>Active bookings</h3>
              {list(
                d.bookings.filter(
                  (b: Row) =>
                    !["Refunded", "Cancelled", "Expired", "Completed"].includes(
                      b.status,
                    ),
                ),
                booking,
              )}
            </>
          );
        case "Bookings":
          return list(d.bookings, booking);
        case "Notifications":
          return (
            <>
              {button("Mark all read", "read")}
              {list(d.notifications, (x) => (
                <article>
                  {x.seen ? "" : "● "}
                  {x.message}
                  <p>{date(x.created)}</p>
                </article>
              ))}
            </>
          );
        case "apply":
          return approved ? (
            <a href="#Teaching">Teaching dashboard</a>
          ) : (
            <article>
              <p>
                {u.name} · {u.email} · {u.institution} · {u.phone}
              </p>
              <h3>
                {t?.status} {t?.reason}
              </h3>
              {(!t || ["Rejected", "Resubmit"].includes(t.status)) && (
                <Form
                  fields="photo:filephoto department student_id document:filedocument institutional_email:email:? year qualifications subjects topics level language bio:textarea rate:number method:=bkash|nagad account"
                  submit="Submit application"
                  action={(x) => save("apply", x)}
                />
              )}
            </article>
          );
        case "Teaching":
          return (
            approved && (
              <>
                {open(
                  "Edit teaching profile",
                  "subjects topics language bio:textarea rate:number paused:checkbox:? photo:filephoto:?",
                  "profile",
                  {},
                  { ...t.details, ...t },
                )}
                {list(
                  d.bookings.filter((b: Row) => b.tutor === u.id),
                  booking,
                )}
              </>
            )
          );
        case "Availability":
          return (
            <>
              {open(
                "Add availability",
                "starts:datetime-local ends:datetime-local weeks:number",
                "slots",
                {},
                { weeks: 1 },
              )}
              {list(d.slots, (x) => (
                <article>
                  {date(x.starts)} — {date(x.ends)}{" "}
                  {button("Remove", "slots/" + x.id + "/remove")}
                </article>
              ))}
            </>
          );
        case "Wallet":
          return (
            <>
              {stats}
              <p>
                Minimum withdrawal ৳{s.minimum} · {t?.method} {t?.account}
              </p>
              {open(
                "Request withdrawal",
                "amount:number",
                "withdrawals",
                { request_key: crypto.randomUUID() },
                {},
                "Withdrawals",
              )}
              {open(
                "Change payout account",
                "method:=bkash|nagad account password:password",
                "destination",
              )}
              <h3>Ledger</h3>
              {list(d.ledger, record)}
            </>
          );
        case "Problems":
          return (
            <>
              {open(
                "Post a problem",
                "title subject topic description:textarea level language starts:datetime-local minutes:number budget:number attachment:fileproblem:?",
                "problems",
              )}
              {list(d.problems, (p) => (
                <article>
                  <span className="tag">{p.status}</span>
                  <h3>
                    {p.title} · {money(p.budget)}
                  </h3>
                  <p>{Object.values(p.details).join(" · ")}</p>
                  <p>
                    {date(p.starts)} · {p.minutes} min
                  </p>
                  {p.attachment && (
                    <a href={files + p.attachment}>Attachment</a>
                  )}
                  {d.interests
                    .filter((a: Row) => a.problem === p.id)
                    .map((a: Row) => (
                      <article key={a.id}>
                        <a href={"#profile=" + a.tutor}>
                          {a.name} · {a.institution}
                        </a>
                        <p>
                          {a.message} · {money(a.rate)}/hr · {date(a.starts)}
                        </p>
                        {p.status === "Open" &&
                          (p.mine
                            ? button(
                                "Select and reserve",
                                "bookings",
                                {
                                  ...p.details,
                                  tutor: a.tutor,
                                  interest: a.id,
                                  minutes: p.minutes,
                                  starts: a.starts,
                                  rate: a.rate,
                                },
                                "Bookings",
                              )
                            : button(
                                "Withdraw interest",
                                "interests/" + a.id + "/remove",
                              ))}
                      </article>
                    ))}
                  {!p.mine &&
                    approved &&
                    !d.interests.some((a: Row) => a.problem === p.id) &&
                    open(
                      "Interested",
                      "message:textarea rate:number starts:datetime-local",
                      "problems/" + p.id,
                      {},
                      { rate: t.rate },
                    )}
                </article>
              ))}
            </>
          );
        case "Applications":
          return list(d.applications, (x) => (
            <article>
              <h3>
                {d.users.find((v: Row) => v.id === x.id)?.name} · {x.status}
              </h3>
              <a href={files + x.document} target="_blank">
                Inspect ID
              </a>{" "}
              ·{" "}
              <a href={files + x.photo} target="_blank">
                Photo
              </a>
              {record(x.details)}
              {money(x.rate)}/hr{" "}
              {[
                "Under review",
                "Approved",
                "Rejected",
                "Resubmit",
                "Suspended",
              ].map((action) => (
                <span key={action}>
                  {open(action, "note", "applications/" + x.id, { action })}
                </span>
              ))}
            </article>
          ));
        case "Accounts":
          return list(d.users, (x) => (
            <article>
              {record(x)}
              {button(x.disabled ? "Restore" : "Suspend", "users/" + x.id, {
                action: x.disabled ? "Restore" : "Suspend",
              })}
              {open("Warn", "note", "users/" + x.id, { action: "Warn" })}
            </article>
          ));
        case "Payments":
          return list(d.payments, (x) => (
            <article>
              {record(x)}
              {x.evidence && <a href={files + x.evidence}>Receipt</a>}
              {admin && x.status === "Pending" && (
                <>
                  {open("Verify received funds", "note", "payments/" + x.id, {
                    action: "Verify",
                  })}
                  {open("Reject", "note", "payments/" + x.id, {
                    action: "Reject",
                  })}
                </>
              )}
            </article>
          ));
        case "Withdrawals":
          return list(d.withdrawals, (x) => (
            <article>
              {record(x)}
              {(admin
                ? (
                    {
                      Pending: ["Approved", "Rejected"],
                      Approved: ["Processing", "Failed"],
                      Processing: ["Completed", "Failed"],
                    } as Row
                  )[x.status] || []
                : x.status === "Pending"
                  ? ["Cancelled"]
                  : []
              ).map((action: string) => (
                <span key={action}>
                  {action === "Completed"
                    ? open(
                        "Record payout",
                        "reference",
                        "withdrawals/" + x.id,
                        { action },
                      )
                    : button(action, "withdrawals/" + x.id, { action })}
                </span>
              ))}
            </article>
          ));
        case "Disputes":
          return list(d.disputes, (x) => (
            <article>
              <h3>
                Booking #{x.booking} · {x.status}
              </h3>
              {d.messages
                .filter((m: Row) => m.dispute === x.id)
                .map((m: Row) => (
                  <p key={m.id}>
                    {date(m.created)} · {m.message}{" "}
                    {m.evidence && <a href={files + m.evidence}>Evidence</a>}
                  </p>
                ))}
              {x.status === "Open" && (
                <>
                  {open(
                    "Reply",
                    "note:textarea evidence:fileevidence:?",
                    "disputes/" + x.id,
                    { action: "Reply" },
                  )}
                  {admin && (
                    <>
                      {open("Resolve", "note", "disputes/" + x.id, {
                        action: "Resolve",
                      })}
                      {open(
                        "Record refund",
                        "note reference",
                        "disputes/" + x.id,
                        { action: "Refund" },
                      )}
                    </>
                  )}
                </>
              )}
            </article>
          ));
        case "Settings":
          return (
            admin && (
              <Form
                defaults={s}
                fields="advance:number commission:number minimum:number hold:number verification:number bkash:tel:? nagad:tel:? support:text:? announcement:text:? cancellation:textarea refund:textarea password:password"
                submit="Update settings"
                action={async (x) => {
                  if (confirm("Apply to future bookings?"))
                    await save("settings", x);
                }}
              />
            )
          );
        case "Branding":
          return (
            admin && (
              <>
                <Form
                  fields="name tagline primary:color secondary:color logo:filebrand:? dark:filebrand:? icon:filebrand:?"
                  defaults={brand}
                  action={(x) => save("brand", { ...brand, ...x })}
                  submit="Publish branding"
                  extra={(x) => <h3 style={{ color: x.primary }}>{x.name}</h3>}
                />
                {list(d.versions, (x) => (
                  <article>
                    {date(x.created)} · {x.data.name}{" "}
                    {button("Restore version", "brand", x.data)}
                  </article>
                ))}
              </>
            )
          );
        case "Reports":
          return (
            admin && (
              <>
                {stats}
                {["payments", "withdrawals", "ledger", "refunds"].map((key) => (
                  <button
                    key={key}
                    className="outline"
                    disabled={!d[key].length}
                    onClick={() => download(key, d[key])}
                  >
                    {key} CSV
                  </button>
                ))}
                <h3>Receipt reconciliation</h3>
                {d.reconciliation.length ? (
                  list(d.reconciliation, record)
                ) : (
                  <p>
                    All recorded receipts less refunds match the cash ledger.
                  </p>
                )}
                <h3>Commission and net cash flow</h3>
                {d.trends.length > 0 && (
                  <button
                    className="outline"
                    onClick={() => download("trends", d.trends)}
                  >
                    Export trends
                  </button>
                )}
                {list(d.trends, record)}
                <h3>Tutor wallets</h3>
                {list(d.wallets, record)}
              </>
            )
          );
        case "Audit":
          return admin && list(d.audit, record);
        default:
          return (
            <>
              {record(u)}
              {open("Update mobile", "phone:tel password:password", "mobile")}
              <h3>Active sessions</h3>
              {d.sessions.map((v: Row, i: number) => (
                <p key={i}>Expires {date(v.expires)}</p>
              ))}
              {button("Log out other devices", "revoke")}
            </>
          );
      }
    }
    return (
      <div className="dash">
        <aside>
          {tabs.map((k) => (
            <a key={k} className={page === k ? "active" : ""} href={"#" + k}>
              {k === "apply" ? "Become a Tutor" : k}
            </a>
          ))}
          <a href="#password">Change password</a>
          {button("Log out", "logout", {}, "home")}
        </aside>
        <section key={page}>
          <h2>{page === "apply" ? "Become a Tutor" : page}</h2>
          {panel()}
        </section>
      </div>
    );
  }
  return (
    <div
      style={
        {
          "--green": brand.primary,
          "--ink": brand.secondary,
        } as React.CSSProperties
      }
    >
      <header>
        <div className="wrap bar">
          {logo}
          <button className="mobile" aria-label="Menu" onClick={() => M(!menu)}>
            <Menu />
          </button>
          <nav className={menu ? "show" : ""}>
            <button onClick={home}>{tr("Find a tutor", "টিউটর খুঁজুন")}</button>
            <a href="#how">{tr("How it works", "কীভাবে কাজ করে")}</a>
            <a href="#apply">{tr("Become a tutor", "টিউটর হোন")}</a>
          </nav>
          <div className="actions">
            <button onClick={() => B(!bn)}>
              <Globe size={17} />
              {bn ? "EN" : "বাংলা"}
            </button>
            {u ? (
              <a className="solid" href="#Overview">
                Dashboard
              </a>
            ) : (
              <>
                <a href="#Student">{tr("Log in", "লগ ইন")}</a>
                <a className="solid" href="#register">
                  {tr("Get started", "শুরু করুন")}
                </a>
              </>
            )}
          </div>
        </div>
      </header>
      {s.announcement && <center>{s.announcement}</center>}
      {msg && (
        <div role="status">
          {msg} {local && <a href={local}>Open local email</a>}{" "}
          <button onClick={() => S("")}>×</button>
        </div>
      )}
      {config.error && <p role="alert">Service unavailable. Please refresh.</p>}
      <main>
        {page === "home" ? (
          intro
        ) : page === "how" ? (
          how()
        ) : (
          <section className="wrap pad">
            {auth ? (
              authForm()
            ) : page === "find" ? (
              <>
                <h2>Find a tutor</h2>
                {search}
                <details>
                  <summary>Filters and sorting</summary>
                  <Form
                    fields="institution:text:? subject:text:? topic:text:? language:text:? level:text:? minimum:number:? maximum:number:? rating:number:? at:datetime-local:? sort:=Rating|Lowest_fee|Highest_fee|Earliest|Completed|Most_reviewed"
                    submit="Apply filters"
                    action={async (x) =>
                      F({
                        ...x,
                        minimum: (x.minimum || 0) * 100,
                        maximum: (x.maximum || 100000) * 100,
                        sort: x.sort.replaceAll("_", " "),
                      })
                    }
                  />
                </details>
                {listing}
                {filters.page > 1 && (
                  <button
                    onClick={() => F({ ...filters, page: filters.page - 1 })}
                  >
                    Previous
                  </button>
                )}
                {results.data?.length === 12 && (
                  <button
                    onClick={() =>
                      F({ ...filters, page: (filters.page || 1) + 1 })
                    }
                  >
                    Next
                  </button>
                )}
              </>
            ) : page === "profile" ? (
              profile(results.data?.[0])
            ) : page === "policies" ? (
              <article>
                <h2>Privacy</h2>
                <p>
                  We store account, booking and transaction information.
                  Approved profiles and session reviews are public. Verification
                  documents are restricted to administrators. Keep contact
                  details out of public fields.
                </p>
                <h2>Terms</h2>
                <p>
                  Use accurate details. Join on time and confirm only the
                  minutes taught. Never share payment credentials.
                </p>
                <h2>Cancellation</h2>
                <p>{s.cancellation}</p>
                <h2>Refunds</h2>
                <p>{s.refund}</p>
                <h2>Support</h2>
                <p>{s.support || "Open a dispute through your booking."}</p>
              </article>
            ) : (
              dashboard()
            )}
          </section>
        )}
      </main>
      <footer>
        <div className="wrap row">
          <div>
            {logo}
            <p>{brand.tagline}</p>
          </div>
          <a href="#policies">
            Privacy · Terms · Cancellations · Refunds · Support
          </a>
        </div>
      </footer>
      {modal && (
        <dialog
          ref={(el) => {
            if (el && !el.open) el.showModal();
          }}
          onCancel={() => D(null)}
        >
          <button className="close" aria-label="Close" onClick={() => D(null)}>
            ×
          </button>
          {modal}
        </dialog>
      )}
    </div>
  );
}
function BookingForm({ x, choices, percent, save }: Row) {
  const [duration, set] = useState(60),
    [start, time] = useState(choices[0]),
    [sub, subject] = useState(x.details.subjects.split(",")[0]),
    [topic, choose] = useState(x.details.topics.split(",")[0]);
  const total = Math.round((x.rate * duration) / 60),
    advance = Math.round((total * percent) / 100);
  return (
    <>
      <label>
        Subject
        <select onChange={(e) => subject(e.target.value)}>
          {x.details.subjects.split(",").map((v: string) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </label>
      <label>
        Topic
        <select onChange={(e) => choose(e.target.value)}>
          {x.details.topics.split(",").map((v: string) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </label>
      <label>
        Start · Dhaka
        <select onChange={(e) => time(e.target.value)}>
          {choices.map((v: string) => (
            <option key={v} value={v}>
              {date(v)}
            </option>
          ))}
        </select>
      </label>
      <label>
        Minutes
        <select value={duration} onChange={(e) => set(+e.target.value)}>
          {[30, 60, 90, 120, 150, 180, 240].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </label>
      <p>
        {money(total)} total · {money(advance)} advance ·{" "}
        {money(total - advance)} remaining
      </p>
      <Form
        fields="description:textarea"
        submit="Book now"
        action={(d) =>
          save(
            "bookings",
            {
              ...d,
              tutor: x.id,
              subject: sub,
              topic,
              starts: start,
              minutes: duration,
              rate: x.rate,
            },
            "Bookings",
          )
        }
      />
    </>
  );
}
function download(key: string, data: Row[]) {
  const csv = [Object.keys(data[0]), ...data.map(Object.values)]
    .map((r) =>
      r
        .map(
          (v) =>
            '"' +
            String(v ?? "")
              .replace(/^[=+@-]/, "'$&")
              .replaceAll('"', '""') +
            '"',
        )
        .join(","),
    )
    .join("\n");
  const el = document.createElement("a");
  el.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  el.download = key + ".csv";
  el.click();
  URL.revokeObjectURL(el.href);
}
function Countdown({ starts }: { starts: string }) {
  const [now, set] = useState(Date.now());
  useEffect(() => {
    const timer = setInterval(() => set(Date.now()), 10000);
    return () => clearInterval(timer);
  }, []);
  const n = Math.ceil((Date.parse(starts) - now) / 60000);
  return (
    <p>
      {n <= 0
        ? "Scheduled start reached"
        : "Starts in " + Math.floor(n / 60) + "h " + (n % 60) + "m"}
    </p>
  );
}
function Feedback({ items }: { items: Row[] }) {
  const [order, set] = useState("Newest");
  if (!items.length) return null;
  return (
    <>
      <p>
        {Math.round(
          (100 * items.filter((r) => r.recommend).length) / items.length,
        )}
        % recommend this tutor
      </p>
      <details>
        <summary>Rating breakdown</summary>
        {[5, 4, 3, 2, 1].map((star) => (
          <div key={star}>
            {star} ★{" "}
            <meter
              value={items.filter((r) => r.overall === star).length}
              max={items.length}
            />{" "}
            {items.filter((r) => r.overall === star).length}
          </div>
        ))}
        {Object.keys(items[0].categories).map((k) => (
          <p key={k}>
            {labels[k] || k} ·{" "}
            {(
              items.reduce((a, r) => a + r.categories[k], 0) / items.length
            ).toFixed(1)}{" "}
            / 5
          </p>
        ))}
      </details>
      <label>
        Sort reviews
        <select onChange={(e) => set(e.target.value)}>
          <option>Newest</option>
          <option>Highest</option>
          <option>Lowest</option>
        </select>
      </label>
      {[...items]
        .sort((a, b) =>
          order === "Newest"
            ? 0
            : (a.overall - b.overall) * (order === "Highest" ? -1 : 1),
        )
        .map((r, i) => (
          <article key={i}>
            ★ {r.overall} · Verified session · {r.topic} · {date(r.created)}
            <p>{r.feedback}</p>
            {r.response}
          </article>
        ))}
    </>
  );
}
