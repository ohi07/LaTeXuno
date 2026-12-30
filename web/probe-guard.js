// Copyright 2026 Abdur Rahman Ohi
// SPDX-License-Identifier: Apache-2.0
// A generation counter for the glyph probe. A response is only rendered when no
// input has changed since the request started, so a slow answer for an older
// project, compiler or font cannot replace the current result.
(function (root, factory) {
    const api = factory();
    if (typeof module === "object" && module.exports) module.exports = api;
    else root.ProbeGuard = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
    function createProbeGuard() {
        let generation = 0;
        return {
            /** Start a request and return the token it must present to be rendered. */
            next() {
                generation += 1;
                return generation;
            },
            /** Discard anything already in flight. */
            invalidate() {
                generation += 1;
            },
            /** True when the inputs have not changed since the token was issued. */
            isCurrent(token) {
                return token === generation;
            },
        };
    }
    return { createProbeGuard };
});
