import { useEffect, useState, type FormEvent } from "react";
import { ArrowRight, Check, Moon, ShieldCheck, Sun } from "lucide-react";
import { useNavigate } from "react-router";
import { PulseMark } from "../../components/Mark";
import { ApiError, apiFetch, pingHealthz, type User } from "../../lib/api";
import { usePulseTheme } from "../../lib/theme";

export function LandingPage() {
    const navigate = useNavigate();
    const { theme, toggleTheme } = usePulseTheme();

    const [mode, setMode] = useState<"login" | "register">("login");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState<string | null>(null);
    const [submitting, setSubmitting] = useState(false);

    useEffect(() => {
        // Silent cold-start warm-up before user clicks Guest Pulse or Enter Pulse
        void pingHealthz();
    }, []);

    async function handleAuthSubmit(e: FormEvent) {
        e.preventDefault();
        setError(null);
        setSubmitting(true);
        try {
            const endpoint = mode === "login" ? "/api/v1/auth/login" : "/api/v1/auth/register";
            await apiFetch<User>(endpoint, {
                method: "POST",
                body: JSON.stringify({ email, password }),
            });
            navigate("/pulse");
        } catch (err) {
            setError(err instanceof ApiError ? err.message : "Could not reach The Pulse.");
        } finally {
            setSubmitting(false);
        }
    }

    return (
        <div className="min-h-screen bg-canvas text-ink">
            {/* Top Bar */}
            <header className="mx-auto flex max-w-[1120px] items-center justify-between px-6 py-5 border-b border-hairline">
                <PulseMark />
                <div className="flex items-center gap-3">
                    <button
                        type="button"
                        onClick={() => navigate("/guest")}
                        className="text-xs font-medium text-muted hover:text-ink transition-colors cursor-pointer"
                    >
                        Guest Pulse
                    </button>
                    <button
                        type="button"
                        onClick={toggleTheme}
                        aria-label={
                            theme === "dark" ? "Switch to Light Pulse" : "Switch to Dark Pulse"
                        }
                        className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-hairline bg-surface text-muted hover:text-ink transition-colors cursor-pointer"
                    >
                        {theme === "dark" ? <Sun size={15} strokeWidth={1.5} /> : <Moon size={15} strokeWidth={1.5} />}
                    </button>
                </div>
            </header>

            <main className="mx-auto max-w-[1120px] px-6 py-14 space-y-16">
                {/* Asymmetric Split Hero + Inline Enter Pulse */}
                <section className="grid gap-10 lg:grid-cols-12 lg:items-start">
                    <div className="lg:col-span-7 space-y-6">
                        <p className="inline-flex items-center gap-2 font-mono text-xs text-muted">
                            <span className="h-1.5 w-1.5 rounded-full bg-good" />
                            <span>AGPLv3 · 1.27 KB gzipped · $0 serverless Postgres</span>
                        </p>

                        <h1 className="text-4xl sm:text-5xl font-semibold tracking-tight leading-[1.08]">
                            Cookie-free web analytics &amp; Core Web Vitals.
                        </h1>

                        <p className="max-w-xl text-base text-muted leading-relaxed">
                            Built for signal, not surveillance. Track pageviews, SPA routes, and P75
                            LCP / INP / CLS in one calm screen—with zero cookies, zero IP storage,
                            and zero ClickHouse bills.
                        </p>

                        <div className="flex flex-wrap items-center gap-3 pt-1">
                            <button
                                type="button"
                                onClick={() => navigate("/guest")}
                                className="inline-flex items-center gap-2 rounded-md bg-accent px-4 py-2.5 text-sm font-medium text-accent-contrast hover:opacity-90 transition-opacity cursor-pointer"
                            >
                                <span>Open Guest Pulse</span>
                                <ArrowRight size={15} strokeWidth={1.5} />
                            </button>
                            <span className="text-xs text-muted">
                                Instant zero-signup demo · live PostgreSQL P75 queries
                            </span>
                        </div>

                        {/* Contextual Micro-Proof Snippet */}
                        <div className="rounded-md border border-hairline bg-surface p-3.5 font-mono text-xs text-muted overflow-x-auto">
                            <span className="text-ink">&lt;script</span> defer src=
                            <span className="text-ink">&quot;https://plainpulse.vercel.app/pulse.js&quot;</span>{" "}
                            data-site=<span className="text-ink">&quot;pp_live_...&quot;</span>
                            <span className="text-ink">&gt;&lt;/script&gt;</span>
                        </div>
                    </div>

                    {/* Inline Enter Pulse Panel */}
                    <div className="lg:col-span-5 rounded-lg border border-hairline bg-surface p-6 space-y-5">
                        <div className="flex items-center justify-between border-b border-hairline pb-3">
                            <div>
                                <h2 className="text-sm font-semibold text-ink">Enter Pulse</h2>
                                <p className="text-xs text-muted">
                                    {mode === "login"
                                        ? "Sign in to your sites"
                                        : "Create an account to track your sites"}
                                </p>
                            </div>
                            <div className="inline-flex rounded-md border border-hairline bg-subtle p-0.5 text-xs">
                                <button
                                    type="button"
                                    onClick={() => {
                                        setMode("login");
                                        setError(null);
                                    }}
                                    className={`rounded px-2.5 py-1 transition-colors cursor-pointer ${
                                        mode === "login"
                                            ? "bg-surface text-ink font-medium"
                                            : "text-muted"
                                    }`}
                                >
                                    Sign in
                                </button>
                                <button
                                    type="button"
                                    onClick={() => {
                                        setMode("register");
                                        setError(null);
                                    }}
                                    className={`rounded px-2.5 py-1 transition-colors cursor-pointer ${
                                        mode === "register"
                                            ? "bg-surface text-ink font-medium"
                                            : "text-muted"
                                    }`}
                                >
                                    Sign up
                                </button>
                            </div>
                        </div>

                        <form onSubmit={handleAuthSubmit} className="space-y-3.5">
                            <div className="space-y-1">
                                <label htmlFor="email" className="block text-xs text-muted">
                                    Email
                                </label>
                                <input
                                    id="email"
                                    type="email"
                                    required
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    placeholder="you@domain.com"
                                    className="w-full rounded-md border border-hairline bg-canvas px-3 py-2 text-sm text-ink placeholder:text-muted focus:outline-none focus:border-ink"
                                />
                            </div>
                            <div className="space-y-1">
                                <label htmlFor="password" className="block text-xs text-muted">
                                    Password
                                </label>
                                <input
                                    id="password"
                                    type="password"
                                    required
                                    minLength={8}
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    placeholder="Minimum 8 characters"
                                    className="w-full rounded-md border border-hairline bg-canvas px-3 py-2 text-sm text-ink placeholder:text-muted focus:outline-none focus:border-ink"
                                />
                            </div>

                            {error && (
                                <p role="alert" className="text-xs text-poor">
                                    {error}
                                </p>
                            )}

                            <button
                                type="submit"
                                disabled={submitting}
                                className="w-full rounded-md bg-accent py-2 text-sm font-medium text-accent-contrast hover:opacity-90 disabled:opacity-50 transition-opacity cursor-pointer"
                            >
                                {submitting
                                    ? "Connecting…"
                                    : mode === "login"
                                      ? "Enter Pulse"
                                      : "Create Pulse Account"}
                            </button>
                        </form>

                        <p className="flex items-center gap-1.5 text-[11px] text-muted">
                            <ShieldCheck size={13} strokeWidth={1.5} />
                            <span>
                                First-party httpOnly cookie for dashboard auth only. Tracked sites
                                set 0 cookies.
                            </span>
                        </p>
                    </div>
                </section>

                {/* Minimalist Monochrome Bento Grid */}
                <section className="grid gap-4 md:grid-cols-12">
                    <div className="md:col-span-5 rounded-lg border border-hairline bg-surface p-5 space-y-3">
                        <p className="text-[11px] font-medium uppercase tracking-widest text-muted">
                            Vital Pulse · P75 SQL
                        </p>
                        <div className="grid grid-cols-3 gap-3 pt-1">
                            <div>
                                <p className="text-xs text-muted">LCP</p>
                                <p className="font-mono text-xl font-semibold tabular-nums text-ink">
                                    1.42s
                                </p>
                                <p className="text-[11px] text-good">Good</p>
                            </div>
                            <div>
                                <p className="text-xs text-muted">INP</p>
                                <p className="font-mono text-xl font-semibold tabular-nums text-ink">
                                    84ms
                                </p>
                                <p className="text-[11px] text-good">Good</p>
                            </div>
                            <div>
                                <p className="text-xs text-muted">CLS</p>
                                <p className="font-mono text-xl font-semibold tabular-nums text-ink">
                                    0.06
                                </p>
                                <p className="text-[11px] text-good">Good</p>
                            </div>
                        </div>
                        <p className="text-xs text-muted">
                            Computed via PostgreSQL <code className="font-mono">PERCENTILE_CONT(0.75)</code>{" "}
                            on an Index-Only covering scan.
                        </p>
                    </div>

                    <div className="md:col-span-4 rounded-lg border border-hairline bg-surface p-5 space-y-2.5">
                        <p className="text-[11px] font-medium uppercase tracking-widest text-muted">
                            Pulse Audit · Zero PII
                        </p>
                        <ul className="space-y-1.5 text-xs text-muted">
                            <li className="flex items-center gap-2">
                                <Check size={13} strokeWidth={1.5} className="text-good shrink-0" />
                                <span>Daily UTC rotating HMAC-SHA256 hash</span>
                            </li>
                            <li className="flex items-center gap-2">
                                <Check size={13} strokeWidth={1.5} className="text-good shrink-0" />
                                <span>Query strings &amp; hash fragments stripped at edge</span>
                            </li>
                            <li className="flex items-center gap-2">
                                <Check size={13} strokeWidth={1.5} className="text-good shrink-0" />
                                <span>Zero-preflight sendBeacon() transport</span>
                            </li>
                        </ul>
                    </div>

                    <div className="md:col-span-3 rounded-lg border border-hairline bg-surface p-5 space-y-2">
                        <p className="text-[11px] font-medium uppercase tracking-widest text-muted">
                            Live Pulse · SSE
                        </p>
                        <p className="font-mono text-2xl font-semibold tabular-nums text-ink">
                            Real-time
                        </p>
                        <p className="text-xs text-muted">
                            Active visitors &amp; live hit stream over Server-Sent Events—no Redis
                            required.
                        </p>
                    </div>
                </section>
            </main>
        </div>
    );
}
