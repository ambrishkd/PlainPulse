import { useEffect, useState } from "react";

const MESSAGES = [
    "Waking The Pulse…",
    "Warming serverless PostgreSQL…",
    "Preparing daily privacy salt…",
    "Almost ready — free-tier cold start…",
];

interface ColdStartNoticeProps {
    isLoading: boolean;
    onRetry?: () => void;
}

export function ColdStartNotice({ isLoading, onRetry }: ColdStartNoticeProps) {
    const [visible, setVisible] = useState(false);
    const [index, setIndex] = useState(0);
    const [stalled, setStalled] = useState(false);

    useEffect(() => {
        if (!isLoading) return;

        const showTimer = window.setTimeout(() => {
            setVisible(true);
            setIndex(0);
            setStalled(false);
        }, 1500);
        const stallTimer = window.setTimeout(() => setStalled(true), 45000);
        const rotateTimer = window.setInterval(() => {
            setIndex((prev) => (prev + 1) % MESSAGES.length);
        }, 3500);

        return () => {
            window.clearTimeout(showTimer);
            window.clearTimeout(stallTimer);
            window.clearInterval(rotateTimer);
            setVisible(false);
            setStalled(false);
        };
    }, [isLoading]);

    if (!isLoading || !visible) return null;

    return (
        <div
            role="status"
            aria-live="polite"
            className="flex items-center justify-between gap-4 rounded-md border border-hairline bg-surface px-4 py-2.5 text-xs text-muted"
        >
            <span className="inline-flex items-center gap-2">
                <span className="h-1.5 w-1.5 rounded-full bg-good animate-pulse" />
                <span>{MESSAGES[index]}</span>
            </span>
            {stalled && onRetry && (
                <button
                    type="button"
                    onClick={onRetry}
                    className="font-medium text-ink underline underline-offset-4 cursor-pointer"
                >
                    Retry connection
                </button>
            )}
        </div>
    );
}
