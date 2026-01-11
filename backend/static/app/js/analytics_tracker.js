/**
 * User Interaction Analytics Tracker
 * 
 * Tracks user interactions (clicks, focus, input, etc.) and sends to backend.
 */

class AnalyticsTracker {
    constructor() {
        this.endpoint = "/api/analytics/log/";
        this.sessionId = this.getOrCreateSessionId();
        this.buffer = [];
        this.bufferSize = 10;
        this.flushInterval = 5000; // 5 seconds
        this.pageLoadTime = Date.now();
        this.focusStartTime = null;
        this.initialized = false;
    }

    /**
     * Initialize tracker and start logging
     */
    init() {
        if (this.initialized) return;
        
        // Skip tracking on admin/analytics pages
        if (this.shouldSkipTracking()) {
            return;
        }
        
        this.initialized = true;
        this.logPageView();
        this.attachListeners();
        this.startAutoFlush();
        
        // Log page leave on beforeunload
        window.addEventListener("beforeunload", () => {
            this.logPageLeave();
            this.flush(true); // Synchronous flush on page leave
        });
    }

    /**
     * Check if tracking should be skipped for current page
     */
    shouldSkipTracking() {
        const path = window.location.pathname;
        const skipPaths = [
            '/admin/',
            '/analytics/',
            '/api/analytics/',
        ];
        
        return skipPaths.some(skipPath => path.startsWith(skipPath));
    }

    /**
     * Get or create session ID
     */
    getOrCreateSessionId() {
        let sessionId = sessionStorage.getItem("analytics_session_id");
        if (!sessionId) {
            sessionId = this.generateUUID();
            sessionStorage.setItem("analytics_session_id", sessionId);
        }
        return sessionId;
    }

    /**
     * Generate UUID v4
     */
    generateUUID() {
        return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function(c) {
            const r = Math.random() * 16 | 0;
            const v = c === "x" ? r : (r & 0x3 | 0x8);
            return v.toString(16);
        });
    }

    /**
     * Log event
     */
    logEvent(eventType, data = {}) {
        const event = {
            session_id: this.sessionId,
            event_type: eventType,
            page: window.location.pathname,
            timestamp: new Date().toISOString(),
            ...data
        };

        this.buffer.push(event);

        // Flush if buffer is full
        if (this.buffer.length >= this.bufferSize) {
            this.flush();
        }
    }

    /**
     * Log page view
     */
    logPageView() {
        this.logEvent("PAGE_VIEW", {
            element_type: "page",
            event_data: {
                url: window.location.href,
                referrer: document.referrer,
                screen_width: window.screen.width,
                screen_height: window.screen.height
            }
        });
    }

    /**
     * Log page leave
     */
    logPageLeave() {
        const duration = Date.now() - this.pageLoadTime;
        this.logEvent("PAGE_LEAVE", {
            element_type: "page",
            duration: duration,
            event_data: {
                time_spent_seconds: Math.round(duration / 1000)
            }
        });
    }

    /**
     * Attach event listeners
     */
    attachListeners() {
        // Click tracking
        document.addEventListener("click", (e) => {
            const target = e.target.closest("[data-track]") || e.target;
            this.logEvent("CLICK", {
                element_id: target.id || null,
                element_type: target.tagName.toLowerCase(),
                event_data: {
                    text: target.textContent?.substring(0, 100),
                    classes: target.className,
                    track_label: target.getAttribute("data-track")
                }
            });
        });

        // Focus tracking for inputs
        document.addEventListener("focusin", (e) => {
            if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") {
                this.focusStartTime = Date.now();
                this.logEvent("FOCUS", {
                    element_id: e.target.id || e.target.name || null,
                    element_type: e.target.tagName.toLowerCase(),
                    event_data: {
                        type: e.target.type,
                        name: e.target.name
                    }
                });
            }
        });

        // Blur tracking with duration
        document.addEventListener("focusout", (e) => {
            if ((e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") && this.focusStartTime) {
                const duration = Date.now() - this.focusStartTime;
                this.logEvent("BLUR", {
                    element_id: e.target.id || e.target.name || null,
                    element_type: e.target.tagName.toLowerCase(),
                    duration: duration,
                    event_data: {
                        type: e.target.type,
                        name: e.target.name,
                        has_value: e.target.value.length > 0
                    }
                });
                this.focusStartTime = null;
            }
        });

        // Form submission tracking
        document.addEventListener("submit", (e) => {
            const form = e.target;
            this.logEvent("SUBMIT", {
                element_id: form.id || null,
                element_type: "form",
                event_data: {
                    action: form.action,
                    method: form.method,
                    fields_count: form.elements.length
                }
            });
        });

        // Scroll tracking (throttled)
        let scrollTimeout;
        let maxScroll = 0;
        window.addEventListener("scroll", () => {
            const scrollPercentage = Math.round(
                (window.scrollY / (document.documentElement.scrollHeight - window.innerHeight)) * 100
            );
            maxScroll = Math.max(maxScroll, scrollPercentage);

            clearTimeout(scrollTimeout);
            scrollTimeout = setTimeout(() => {
                this.logEvent("SCROLL", {
                    element_type: "window",
                    event_data: {
                        scroll_percentage: scrollPercentage,
                        max_scroll: maxScroll
                    }
                });
            }, 1000);
        });

        // Error tracking
        window.addEventListener("error", (e) => {
            this.logEvent("ERROR", {
                element_type: "javascript",
                event_data: {
                    message: e.message,
                    filename: e.filename,
                    lineno: e.lineno,
                    colno: e.colno
                }
            });
        });
    }

    /**
     * Start auto flush interval
     */
    startAutoFlush() {
        setInterval(() => {
            if (this.buffer.length > 0) {
                this.flush();
            }
        }, this.flushInterval);
    }

    /**
     * Flush buffer to backend
     */
    flush(synchronous = false) {
        if (this.buffer.length === 0) return;

        const data = {
            events: [...this.buffer]
        };

        this.buffer = [];

        if (synchronous) {
            // Synchronous request (for page unload)
            const blob = new Blob([JSON.stringify(data)], {type: "application/json"});
            navigator.sendBeacon(this.endpoint, blob);
        } else {
            // Asynchronous request
            fetch(this.endpoint, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": this.getCSRFToken()
                },
                body: JSON.stringify(data)
            }).catch(err => {
                console.error("Failed to send analytics:", err);
            });
        }
    }

    /**
     * Get CSRF token from cookie
     */
    getCSRFToken() {
        const name = "csrftoken";
        const cookies = document.cookie.split(";");
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + "=")) {
                return cookie.substring(name.length + 1);
            }
        }
        return "";
    }

    /**
     * Track custom event
     */
    trackCustom(eventName, data = {}) {
        this.logEvent("CUSTOM", {
            element_type: "custom",
            event_data: {
                event_name: eventName,
                ...data
            }
        });
    }

    /**
     * Track hint view
     */
    trackHintView(hintId, hintLevel) {
        this.logEvent("HINT_VIEW", {
            element_id: hintId,
            element_type: "hint",
            event_data: {
                hint_level: hintLevel
            }
        });
    }
}

// Initialize tracker when DOM is ready
const tracker = new AnalyticsTracker();

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => tracker.init());
} else {
    tracker.init();
}

// Expose tracker globally for manual tracking
window.analyticsTracker = tracker;
