import { observeVitals, type VitalBuffer, type VitalName } from "./vitals";

export interface PulseConfig {
    siteKey: string;
    endpoint: string;
    allowLocalhost?: boolean;
}

export function normalizePath(pathname: string): string {
    const clean = pathname.split("?")[0]?.split("#")[0] || "/";
    return clean.startsWith("/") ? clean : `/${clean}`;
}

export function extractReferrerHost(referrer: string, currentHost: string): string | null {
    if (!referrer) return null;
    try {
        const host = new URL(referrer).hostname;
        return host && host !== currentHost ? host : null;
    } catch {
        return null;
    }
}

export function getDeviceType(width: number): "mobile" | "tablet" | "desktop" {
    if (width < 768) return "mobile";
    if (width < 1024) return "tablet";
    return "desktop";
}

export function sendPayload(endpoint: string, payload: Record<string, unknown>): void {
    const body = JSON.stringify(payload);
    if (typeof navigator !== "undefined" && typeof navigator.sendBeacon === "function") {
        const blob = new Blob([body], { type: "text/plain" });
        if (navigator.sendBeacon(endpoint, blob)) return;
    }
    if (typeof fetch === "function") {
        void fetch(endpoint, {
            method: "POST",
            body,
            keepalive: true,
            headers: { "Content-Type": "text/plain" },
        }).catch(() => {});
    }
}

export function initPulse(config: PulseConfig): () => void {
    if (typeof window === "undefined" || typeof navigator === "undefined") return () => {};
    if (navigator.webdriver) return () => {};

    const host = window.location.hostname;
    const isLocal = host === "localhost" || host === "127.0.0.1";
    if (isLocal && !config.allowLocalhost) return () => {};

    let lastPath = "";
    const vitals: VitalBuffer = {};
    let vitalsFlushed = false;

    const trackPageview = () => {
        const path = normalizePath(window.location.pathname);
        if (path === lastPath) return;
        lastPath = path;

        sendPayload(config.endpoint, {
            type: "pageview",
            site_key: config.siteKey,
            path,
            referrer_host: extractReferrerHost(document.referrer, host),
            device_type: getDeviceType(window.innerWidth),
        });
    };

    const flushVitals = () => {
        if (vitalsFlushed) return;
        const entries = Object.entries(vitals) as [VitalName, number][];
        if (entries.length === 0) return;

        vitalsFlushed = true;
        const path = lastPath || normalizePath(window.location.pathname);
        const device = getDeviceType(window.innerWidth);

        for (const [metric_name, value] of entries) {
            sendPayload(config.endpoint, {
                type: "vital",
                site_key: config.siteKey,
                path,
                metric_name,
                value,
                device_type: device,
            });
        }
    };

    const onVisibilityChange = () => {
        if (document.visibilityState === "hidden") flushVitals();
    };

    const origPushState = history.pushState.bind(history);
    history.pushState = (...args) => {
        origPushState(...args);
        trackPageview();
    };

    window.addEventListener("popstate", trackPageview);
    document.addEventListener("visibilitychange", onVisibilityChange);
    window.addEventListener("pagehide", flushVitals);

    const stopVitals = observeVitals(vitals);
    trackPageview();

    return () => {
        history.pushState = origPushState;
        window.removeEventListener("popstate", trackPageview);
        document.removeEventListener("visibilitychange", onVisibilityChange);
        window.removeEventListener("pagehide", flushVitals);
        stopVitals();
    };
}

if (typeof document !== "undefined") {
    const script = document.currentScript as HTMLScriptElement | null;
    const siteKey = script?.dataset.site;
    if (siteKey) {
        const endpoint =
            script.dataset.endpoint || `${new URL(script.src).origin}/api/v1/collect`;
        const allowLocalhost = script.dataset.allowLocalhost === "true";
        initPulse({ siteKey, endpoint, allowLocalhost });
    }
}
