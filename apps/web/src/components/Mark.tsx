interface MarkProps {
    showVersion?: boolean;
}

export function PulseMark({ showVersion = true }: MarkProps) {
    return (
        <div className="inline-flex items-center gap-2.5 select-none">
            <svg
                width="24"
                height="16"
                viewBox="0 0 24 16"
                fill="none"
                aria-hidden="true"
                className="text-ink"
            >
                <path
                    d="M1 10H7.5L11 3L14.5 13L17 10H23"
                    stroke="currentColor"
                    strokeWidth="1.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                />
            </svg>
            <span className="inline-flex items-start gap-1">
                <span className="text-[15px] font-semibold tracking-tight text-ink">
                    PlainPulse
                </span>
                {showVersion && (
                    <span className="font-mono text-[10px] leading-none text-muted tabular-nums mt-0.5">
                        v{__APP_VERSION__}
                    </span>
                )}
            </span>
        </div>
    );
}
