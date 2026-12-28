import { beforeEach, describe, expect, it, vi } from "vitest";
import {
    extractReferrerHost,
    getDeviceType,
    initPulse,
    normalizePath,
} from "../src/index";

describe("Pulse Tag helpers", () => {
    it("strips query params and hashes from paths", () => {
        expect(normalizePath("/transactions?token=secret#top")).toBe("/transactions");
        expect(normalizePath("/")).toBe("/");
    });

    it("extracts external referrer hostname only and drops same-origin", () => {
        expect(
            extractReferrerHost(
                "https://github.com/ambrishkd/MoneySlate?tab=readme",
                "moneyslate.vercel.app",
            ),
        ).toBe("github.com");
        expect(
            extractReferrerHost("https://moneyslate.vercel.app/dashboard", "moneyslate.vercel.app"),
        ).toBeNull();
        expect(extractReferrerHost("", "moneyslate.vercel.app")).toBeNull();
    });

    it("classifies viewport widths cleanly", () => {
        expect(getDeviceType(390)).toBe("mobile");
        expect(getDeviceType(820)).toBe("tablet");
        expect(getDeviceType(1440)).toBe("desktop");
    });
});

describe("initPulse lifecycle", () => {
    beforeEach(() => {
        Object.defineProperty(navigator, "webdriver", {
            value: false,
            configurable: true,
        });
    });

    it("tracks initial pageview and SPA pushState transitions via sendBeacon", () => {
        const beaconSpy = vi.fn(() => true);
        Object.defineProperty(navigator, "sendBeacon", {
            value: beaconSpy,
            configurable: true,
        });

        const cleanup = initPulse({
            siteKey: "pp_live_test123",
            endpoint: "https://plainpulse.vercel.app/api/v1/collect",
            allowLocalhost: true,
        });

        expect(beaconSpy).toHaveBeenCalledTimes(1);

        history.pushState({}, "", "/dashboard?month=dec");
        expect(beaconSpy).toHaveBeenCalledTimes(2);

        history.pushState({}, "", "/dashboard?month=jan");
        expect(beaconSpy).toHaveBeenCalledTimes(2);

        cleanup();
    });

    it("skips localhost tracking unless allowLocalhost is true", () => {
        const beaconSpy = vi.fn(() => true);
        Object.defineProperty(navigator, "sendBeacon", {
            value: beaconSpy,
            configurable: true,
        });

        const cleanup = initPulse({
            siteKey: "pp_live_test123",
            endpoint: "https://plainpulse.vercel.app/api/v1/collect",
            allowLocalhost: false,
        });

        expect(beaconSpy).not.toHaveBeenCalled();
        cleanup();
    });

    it("skips tracking when navigator.webdriver is true", () => {
        const beaconSpy = vi.fn(() => true);
        Object.defineProperty(navigator, "sendBeacon", {
            value: beaconSpy,
            configurable: true,
        });
        Object.defineProperty(navigator, "webdriver", {
            value: true,
            configurable: true,
        });

        const cleanup = initPulse({
            siteKey: "pp_live_test123",
            endpoint: "https://plainpulse.vercel.app/api/v1/collect",
            allowLocalhost: true,
        });

        expect(beaconSpy).not.toHaveBeenCalled();
        cleanup();
    });
});
