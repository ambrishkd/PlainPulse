export type VitalName = "LCP" | "INP" | "CLS";

export interface VitalBuffer {
    LCP?: number;
    INP?: number;
    CLS?: number;
}

interface LayoutShiftEntry extends PerformanceEntry {
    value: number;
    hadRecentInput: boolean;
}

interface EventTimingEntry extends PerformanceEntry {
    interactionId?: number;
}

export function observeVitals(buffer: VitalBuffer): () => void {
    if (typeof PerformanceObserver === "undefined") return () => {};

    const observers: PerformanceObserver[] = [];

    const watch = (
        type: string,
        opts: Record<string, unknown>,
        cb: (entries: PerformanceEntryList) => void,
    ) => {
        try {
            const po = new PerformanceObserver((list) => cb(list.getEntries()));
            po.observe({ type, buffered: true, ...opts } as PerformanceObserverInit);
            observers.push(po);
        } catch {
            // Unsupported metric in this browser; fail silently
        }
    };

    watch("largest-contentful-paint", {}, (entries) => {
        const last = entries[entries.length - 1];
        if (last) buffer.LCP = Math.round(last.startTime);
    });

    let clsValue = 0;
    watch("layout-shift", {}, (entries) => {
        for (const raw of entries) {
            const entry = raw as LayoutShiftEntry;
            if (!entry.hadRecentInput) {
                clsValue += entry.value;
                buffer.CLS = Math.round(clsValue * 1000) / 1000;
            }
        }
    });

    let maxInp = 0;
    watch("event", { durationThreshold: 40 }, (entries) => {
        for (const raw of entries) {
            const entry = raw as EventTimingEntry;
            if (entry.interactionId && entry.duration > maxInp) {
                maxInp = entry.duration;
                buffer.INP = Math.round(maxInp);
            }
        }
    });

    return () => observers.forEach((po) => po.disconnect());
}
