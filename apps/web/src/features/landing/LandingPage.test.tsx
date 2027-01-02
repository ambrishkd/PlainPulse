import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { LandingPage } from "./LandingPage";

describe("LandingPage", () => {
    it("renders brand mark, dynamic version tag, Guest Pulse CTA, and inline Enter Pulse form", () => {
        vi.stubGlobal(
            "fetch",
            vi.fn(() => Promise.resolve(new Response(null, { status: 200 }))),
        );

        render(
            <MemoryRouter>
                <LandingPage />
            </MemoryRouter>,
        );

        expect(screen.getByText("PlainPulse")).toBeTruthy();
        expect(screen.getByText(/^v\d+\.\d+\.\d+$/)).toBeTruthy();
        expect(screen.getByText("Open Guest Pulse")).toBeTruthy();
        expect(screen.getByRole("button", { name: "Enter Pulse" })).toBeTruthy();

        vi.unstubAllGlobals();
    });
});
