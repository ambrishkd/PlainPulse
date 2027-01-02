export interface User {
    id: string;
    email: string;
}

export class ApiError extends Error {
    status: number;
    constructor(status: number, message: string) {
        super(message);
        this.status = status;
    }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await fetch(path, {
        credentials: "include",
        headers: {
            "Content-Type": "application/json",
            ...init?.headers,
        },
        ...init,
    });

    if (!response.ok) {
        let detail = `Request failed (${response.status})`;
        try {
            const body = (await response.json()) as { detail?: string };
            if (body.detail) detail = body.detail;
        } catch {
            // Keep generic fallback message
        }
        throw new ApiError(response.status, detail);
    }

    if (response.status === 204) return undefined as T;
    return (await response.json()) as T;
}

export function pingHealthz(): Promise<void> {
    return fetch("/healthz", { method: "GET" })
        .then(() => undefined)
        .catch(() => undefined);
}
