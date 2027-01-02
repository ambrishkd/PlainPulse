import { BrowserRouter, Navigate, Route, Routes } from "react-router";
import { LandingPage } from "./features/landing/LandingPage";

function PlaceholderPulse({ mode }: { mode: "guest" | "auth" }) {
    return (
        <div className="min-h-screen bg-canvas text-ink flex items-center justify-center p-6">
            <div className="rounded-lg border border-hairline bg-surface p-6 text-center space-y-2">
                <p className="font-mono text-xs text-muted">
                    {mode === "guest" ? "GUEST PULSE" : "THE PULSE"}
                </p>
                <p className="text-sm">Dashboard wiring arrives in Step 5.6.</p>
            </div>
        </div>
    );
}

export function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/" element={<LandingPage />} />
                <Route path="/guest" element={<PlaceholderPulse mode="guest" />} />
                <Route path="/pulse" element={<PlaceholderPulse mode="auth" />} />
                <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
        </BrowserRouter>
    );
}
