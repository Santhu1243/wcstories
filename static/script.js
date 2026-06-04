document.addEventListener("DOMContentLoaded", () => {
    const AUTH_TAB_STORAGE_KEY = "wc_auth_tab_id";
    const AUTH_TAB_PARAM = "tab_id";
    const track = document.getElementById("storyTrack");
    const storyCards = track ? Array.from(track.querySelectorAll(".story-card")) : [];
    const scrollButtons = document.querySelectorAll("[data-story-scroll]");
    const storyModal = document.getElementById("storyModal");
    const storyCloseButtons = document.querySelectorAll("[data-close-story]");
    const storyModalMedia = storyModal ? storyModal.querySelector("[data-story-modal-media]") : null;
    const storyModalCategory = storyModal ? storyModal.querySelector("[data-story-modal-category]") : null;
    const storyModalTitle = storyModal ? storyModal.querySelector("[data-story-modal-title]") : null;
    const storyModalDescription = storyModal ? storyModal.querySelector("[data-story-modal-description]") : null;
    const storyModalAuthor = storyModal ? storyModal.querySelector("[data-story-modal-author]") : null;
    const plannerModal = document.getElementById("plannerModal");
    const plannerOpenButtons = document.querySelectorAll("[data-open-planner]");
    const plannerCloseButtons = document.querySelectorAll("[data-close-planner]");
    const entityModal = document.getElementById("entityModal");
    const entityOpenRows = document.querySelectorAll("[data-entity-open]");
    const entityCloseButtons = document.querySelectorAll("[data-entity-close]");
    const entityModalType = document.getElementById("entityModalType");
    const entityModalTitle = document.getElementById("entityModalTitle");
    const entityModalSubtitle = document.getElementById("entityModalSubtitle");
    const entityModalLicense = document.getElementById("entityModalLicense");
    const entityModalStatus = document.getElementById("entityModalStatus");
    const entityModalExtra = document.getElementById("entityModalExtra");
    const dashboardModals = document.querySelectorAll(".dashboard-modal");
    const dashboardModalOpenButtons = document.querySelectorAll("[data-open-dashboard-modal]");
    const dashboardModalCloseButtons = document.querySelectorAll("[data-close-dashboard-modal]");
    const dashboardDropdowns = Array.from(document.querySelectorAll(".dashboard-dropdown"));
    const confirmForms = document.querySelectorAll("[data-confirm-form]");
    const festivalCalendar = document.querySelector("[data-festival-calendar]");
    const festivalMonthSelect = festivalCalendar ? festivalCalendar.querySelector("[data-festival-month]") : null;
    const festivalYearSelect = festivalCalendar ? festivalCalendar.querySelector("[data-festival-year]") : null;
    const festivalMonthLabel = festivalCalendar ? festivalCalendar.querySelector("[data-festival-month-label]") : null;
    const festivalSummary = festivalCalendar ? festivalCalendar.querySelector("[data-festival-summary]") : null;
    const festivalStatus = festivalCalendar ? festivalCalendar.querySelector("[data-festival-status]") : null;
    const festivalGrid = festivalCalendar ? festivalCalendar.querySelector("[data-festival-grid]") : null;
    const festivalDetailTitle = festivalCalendar ? festivalCalendar.querySelector("[data-festival-detail-title]") : null;
    const festivalDetailDate = festivalCalendar ? festivalCalendar.querySelector("[data-festival-detail-date]") : null;
    const festivalDetailList = festivalCalendar ? festivalCalendar.querySelector("[data-festival-detail-list]") : null;
    const weddingDatesInput = document.querySelector("[data-wedding-dates-input]");
    const weddingDateInput = document.querySelector("[data-wedding-date-input]");
    const weddingDateDisplay = document.querySelector("[data-wedding-date-display]");
    const weddingDateHelper = document.querySelector("[data-wedding-date-helper]");
    const weddingDateBadge = document.querySelector("[data-wedding-date-badge]");
    const weddingDatesChipList = document.querySelector("[data-wedding-dates-chip-list]");
    const vendorCalendar = document.querySelector("[data-vendor-calendar]");
    const vendorCalendarDayButtons = vendorCalendar
        ? Array.from(vendorCalendar.querySelectorAll("[data-vendor-calendar-day]"))
        : [];
    const vendorSelectedSummary = vendorCalendar
        ? vendorCalendar.querySelector("[data-vendor-selected-summary]")
        : null;
    const vendorSelectedChipList = vendorCalendar
        ? vendorCalendar.querySelector("[data-vendor-selected-chip-list]")
        : null;
    const vendorActiveLabel = vendorCalendar
        ? vendorCalendar.querySelector("[data-vendor-active-label]")
        : null;
    const vendorEventsLabel = vendorCalendar
        ? vendorCalendar.querySelector("[data-vendor-events-label]")
        : null;
    const vendorAvailabilityTitle = vendorCalendar
        ? vendorCalendar.querySelector("[data-vendor-availability-title]")
        : null;
    const vendorAvailabilityCopy = vendorCalendar
        ? vendorCalendar.querySelector("[data-vendor-availability-copy]")
        : null;
    const vendorAvailabilityButton = vendorCalendar
        ? vendorCalendar.querySelector("[data-vendor-availability-button]")
        : null;
    const vendorSelectedDateInputs = vendorCalendar
        ? Array.from(vendorCalendar.querySelectorAll("input[name='calendar_selected_date']"))
        : [];
    const vendorSelectedDatesInputs = vendorCalendar
        ? Array.from(vendorCalendar.querySelectorAll("[data-vendor-selected-dates-input]"))
        : [];
    const vendorSelectedDateQueryInput = vendorCalendar
        ? vendorCalendar.querySelector("input[name='selected_date']")
        : null;
    const vendorSelectedDatesQueryInput = vendorCalendar
        ? vendorCalendar.querySelector("input[name='selected_dates']")
        : null;
    const countdownRoots = Array.from(document.querySelectorAll("[data-countdown-root]"));
    const supportChatWidget = document.querySelector("[data-support-chat-widget]");
    const supportAdminPanels = Array.from(document.querySelectorAll("[data-support-admin-panel]"));
    const vendorSupportPanel = document.querySelector("[data-vendor-support-panel]");
    const dashboardSearchForms = Array.from(document.querySelectorAll("[data-dashboard-module-search]"));
    const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    // Cloud scroll scene (initialised below)


    let storyAutoScrollFrame = null;
    let storyCenterUpdateFrame = null;
    let storyAutoScrollPaused = false;
    let storyModalTrigger = null;
    let lastStoryFrameTime = 0;
    let festivalPayload = null;
    let festivalSelectedDates = festivalCalendar
        ? (festivalCalendar.dataset.initialSelectedDate || "").split(",").filter(Boolean).sort()
        : [];
    let festivalFocusedDate = festivalSelectedDates[0] || "";
    let festivalRequestController = null;
    let vendorSelectedDates = vendorCalendarDayButtons
        .filter((button) => button.dataset.selected === "true")
        .map((button) => button.dataset.date)
        .sort();
    let vendorActiveDate = vendorCalendarDayButtons.find((button) => button.dataset.active === "true")?.dataset.date || vendorSelectedDates[0] || "";

    const createAuthTabId = () => {
        if (window.crypto && typeof window.crypto.randomUUID === "function") {
            return window.crypto.randomUUID();
        }

        return `tab-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
    };

    const getAuthTabId = () => {
        let tabId = window.sessionStorage.getItem(AUTH_TAB_STORAGE_KEY);
        if (!tabId) {
            tabId = createAuthTabId();
            window.sessionStorage.setItem(AUTH_TAB_STORAGE_KEY, tabId);
        }
        return tabId;
    };

    const authTabId = getAuthTabId();

    const buildWebSocketUrl = (path) => {
        if (!path) {
            return "";
        }

        const socketUrl = new URL(path, window.location.href);
        socketUrl.protocol = socketUrl.protocol === "https:" ? "wss:" : "ws:";
        return socketUrl.toString();
    };

    const getCsrfToken = (root) => root?.querySelector("input[name='csrfmiddlewaretoken']")?.value || "";

    const requestJson = async (url, options = {}) => {
        const response = await fetch(url, {
            credentials: "same-origin",
            headers: {
                Accept: "application/json",
                "X-Requested-With": "XMLHttpRequest",
                ...(options.headers || {}),
            },
            ...options,
        });
        const payload = await response.json().catch(() => ({}));

        if (!response.ok) {
            if (payload.redirect_url) {
                window.location.href = payload.redirect_url;
            }
            const error = new Error(payload.error || "Request failed.");
            error.payload = payload;
            throw error;
        }

        return payload;
    };

    const postJsonForm = (url, fields, csrfToken) => {
        const body = new URLSearchParams();
        Object.entries(fields).forEach(([key, value]) => {
            body.set(key, value);
        });

        return requestJson(url, {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                "X-CSRFToken": csrfToken,
            },
            body: body.toString(),
        });
    };

    const postSupportMessageForm = (url, { message, files }, csrfToken, onProgress) => new Promise((resolve, reject) => {
        const body = new FormData();
        body.set("message", message || "");
        (files || []).forEach((file) => body.append("attachments", file));

        const xhr = new XMLHttpRequest();
        xhr.open("POST", url);
        xhr.withCredentials = true;
        xhr.setRequestHeader("Accept", "application/json");
        xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");
        if (csrfToken) {
            xhr.setRequestHeader("X-CSRFToken", csrfToken);
        }

        xhr.upload.addEventListener("progress", (event) => {
            if (event.lengthComputable && typeof onProgress === "function") {
                onProgress(Math.round((event.loaded / event.total) * 100));
            }
        });

        xhr.addEventListener("load", () => {
            const payload = JSON.parse(xhr.responseText || "{}");
            if (xhr.status >= 200 && xhr.status < 300) {
                if (typeof onProgress === "function") {
                    onProgress(100);
                }
                resolve(payload);
                return;
            }

            if (payload.redirect_url) {
                window.location.href = payload.redirect_url;
            }
            const error = new Error(payload.error || "Request failed.");
            error.payload = payload;
            reject(error);
        });

        xhr.addEventListener("error", () => reject(new Error("Network error while uploading.")));
        xhr.send(body);
    });

    const formatSupportFileSize = (bytes) => {
        const size = Number(bytes) || 0;
        if (size >= 1024 * 1024) {
            return `${(size / (1024 * 1024)).toFixed(size >= 10 * 1024 * 1024 ? 0 : 1)} MB`;
        }
        if (size >= 1024) {
            return `${Math.round(size / 1024)} KB`;
        }
        return `${size} B`;
    };

    const getSupportFileExtension = (fileName) => {
        const normalizedName = String(fileName || "").toLowerCase();
        const dotIndex = normalizedName.lastIndexOf(".");
        return dotIndex >= 0 ? normalizedName.slice(dotIndex) : "";
    };

    const createSupportAttachmentManager = (root, input, tray, statusNode) => {
        const maxBytes = Number.parseInt(root?.dataset.attachmentMaxBytes || "10485760", 10);
        const maxFiles = Number.parseInt(root?.dataset.attachmentMaxFiles || "5", 10);
        const allowedExtensions = (input?.getAttribute("accept") || "")
            .split(",")
            .map((item) => item.trim().toLowerCase())
            .filter(Boolean);
        let files = [];

        const setStatus = (message = "", tone = "", progress = null) => {
            if (!statusNode) {
                return;
            }
            statusNode.className = `support-upload-status${tone ? ` is-${tone}` : ""}`;
            statusNode.innerHTML = "";
            if (!message) {
                return;
            }

            const text = document.createElement("span");
            text.textContent = message;
            statusNode.appendChild(text);
            if (progress !== null) {
                const bar = document.createElement("span");
                bar.className = "support-upload-status__bar";
                const fill = document.createElement("span");
                fill.style.width = `${Math.max(0, Math.min(100, progress))}%`;
                bar.appendChild(fill);
                statusNode.appendChild(bar);
            }
        };

        const render = () => {
            if (!tray) {
                return;
            }
            tray.innerHTML = "";
            tray.classList.toggle("is-empty", files.length === 0);
            files.forEach((file, index) => {
                const item = document.createElement("span");
                item.className = "support-attachment-chip";

                const icon = document.createElement("span");
                icon.className = "support-attachment-chip__icon";
                icon.textContent = getSupportFileExtension(file.name).replace(".", "").slice(0, 4).toUpperCase() || "FILE";

                const copy = document.createElement("span");
                copy.className = "support-attachment-chip__copy";
                const name = document.createElement("strong");
                name.textContent = file.name;
                const size = document.createElement("span");
                size.textContent = formatSupportFileSize(file.size);
                copy.append(name, size);

                const remove = document.createElement("button");
                remove.type = "button";
                remove.className = "support-attachment-chip__remove";
                remove.setAttribute("aria-label", `Remove ${file.name}`);
                remove.textContent = "x";
                remove.addEventListener("click", () => {
                    files = files.filter((_, fileIndex) => fileIndex !== index);
                    if (input) {
                        input.value = "";
                    }
                    setStatus("");
                    render();
                });

                item.append(icon, copy, remove);
                tray.appendChild(item);
            });
        };

        const addFiles = (incomingFiles) => {
            const nextFiles = Array.from(incomingFiles || []);
            if (!nextFiles.length) {
                return;
            }
            const errors = [];

            if (files.length + nextFiles.length > maxFiles) {
                errors.push(`Attach up to ${maxFiles} files.`);
            }

            nextFiles.forEach((file) => {
                const extension = getSupportFileExtension(file.name);
                if (maxBytes && file.size > maxBytes) {
                    errors.push(`${file.name} is larger than ${formatSupportFileSize(maxBytes)}.`);
                }
                if (allowedExtensions.length && !allowedExtensions.includes(extension)) {
                    errors.push(`${file.name} is not an allowed file type.`);
                }
            });

            if (errors.length) {
                setStatus(errors[0], "error");
                if (input) {
                    input.value = "";
                }
                return;
            }

            files = files.concat(nextFiles);
            setStatus(`${files.length} file${files.length === 1 ? "" : "s"} ready.`, "success");
            render();
        };

        input?.addEventListener("change", () => addFiles(input.files));
        root?.addEventListener("dragover", (event) => {
            if (!event.dataTransfer?.types?.includes("Files")) {
                return;
            }
            event.preventDefault();
            root.classList.add("is-dragover");
        });
        root?.addEventListener("dragleave", (event) => {
            if (!root.contains(event.relatedTarget)) {
                root.classList.remove("is-dragover");
            }
        });
        root?.addEventListener("drop", (event) => {
            if (!event.dataTransfer?.files?.length) {
                return;
            }
            event.preventDefault();
            root.classList.remove("is-dragover");
            addFiles(event.dataTransfer.files);
        });

        render();
        return {
            getFiles: () => files.slice(),
            hasFiles: () => files.length > 0,
            clear: () => {
                files = [];
                if (input) {
                    input.value = "";
                }
                setStatus("");
                render();
            },
            setStatus,
        };
    };

    const formatSupportTimestamp = (() => {
        const timeFormatter = new Intl.DateTimeFormat(undefined, {
            hour: "numeric",
            minute: "2-digit",
        });
        const fullFormatter = new Intl.DateTimeFormat(undefined, {
            month: "short",
            day: "numeric",
            hour: "numeric",
            minute: "2-digit",
        });

        return (rawTimestamp) => {
            if (!rawTimestamp) {
                return "";
            }

            const timestamp = new Date(rawTimestamp);
            if (Number.isNaN(timestamp.getTime())) {
                return "";
            }

            const now = new Date();
            const isSameDay = now.toDateString() === timestamp.toDateString();
            return isSameDay ? timeFormatter.format(timestamp) : fullFormatter.format(timestamp);
        };
    })();

    const sortSupportConversations = (conversations) => conversations
        .slice()
        .sort((left, right) => {
            const leftTime = left?.latest_message_at ? Date.parse(left.latest_message_at) : 0;
            const rightTime = right?.latest_message_at ? Date.parse(right.latest_message_at) : 0;
            return rightTime - leftTime;
        });

    const normalizeSupportSearch = (value) => String(value || "").trim().toLocaleLowerCase();

    const getSupportConversationParticipant = (conversation) => (
        conversation?.participant || conversation?.customer || conversation?.vendor || {}
    );

    const prepareSupportConversationForSearch = (conversation) => {
        const participant = getSupportConversationParticipant(conversation);
        return {
            ...conversation,
            _searchIndex: [
                participant.name,
                participant.business_name,
                participant.owner_name,
                participant.phone,
                participant.email,
                participant.license_number,
            ].map(normalizeSupportSearch).join(" "),
        };
    };

    const createSupportMessageNode = (message, viewerRole) => {
        const wrapper = document.createElement("div");
        const isOwnMessage = message.sender_role === viewerRole;
        const otherRole = viewerRole === "superadmin" ? (message.sender_role || "customer") : "superadmin";
        wrapper.className = `support-message support-message--${isOwnMessage ? viewerRole : otherRole}`;

        const meta = document.createElement("div");
        meta.className = "support-message__meta";
        meta.textContent = `${isOwnMessage ? "You" : message.sender_name} • ${formatSupportTimestamp(message.created_at)}`;

        const bubble = document.createElement("div");
        bubble.className = "support-message__bubble";
        if (message.body) {
            const body = document.createElement("div");
            body.className = "support-message__body";
            body.textContent = message.body;
            bubble.appendChild(body);
        }

        const attachments = Array.isArray(message.attachments) ? message.attachments : [];
        if (attachments.length) {
            const attachmentList = document.createElement("div");
            attachmentList.className = "support-message__attachments";
            attachments.forEach((attachment) => {
                const link = document.createElement("a");
                link.className = `support-message__attachment${attachment.is_image ? " is-image" : ""}`;
                link.href = attachment.download_url;
                link.target = "_blank";
                link.rel = "noopener";

                if (attachment.is_image) {
                    const image = document.createElement("img");
                    image.src = attachment.download_url;
                    image.alt = attachment.name || "Attachment";
                    image.loading = "lazy";
                    link.appendChild(image);
                }

                const details = document.createElement("span");
                details.className = "support-message__attachment-details";
                const name = document.createElement("strong");
                name.textContent = attachment.name || "Attachment";
                const size = document.createElement("span");
                size.textContent = formatSupportFileSize(attachment.size);
                details.append(name, size);
                link.appendChild(details);
                attachmentList.appendChild(link);
            });
            bubble.appendChild(attachmentList);
        }

        wrapper.append(meta, bubble);
        return wrapper;
    };

    const renderSupportMessageList = (container, messages, viewerRole, emptyText) => {
        container.innerHTML = "";
        if (!messages.length) {
            const emptyState = document.createElement("div");
            emptyState.className = "wc-support-chat__state";
            emptyState.textContent = emptyText;
            container.appendChild(emptyState);
            return;
        }

        const list = document.createElement("div");
        list.className = "support-message-list";
        messages.forEach((message) => {
            list.appendChild(createSupportMessageNode(message, viewerRole));
        });
        container.appendChild(list);
        container.scrollTop = container.scrollHeight;
    };

    const replaceConversationIdInUrl = (template, conversationId) => template.replace("/0/", `/${conversationId}/`);

    const syncAuthTabIdInLocation = () => {
        const currentUrl = new URL(window.location.href);
        if (currentUrl.searchParams.get(AUTH_TAB_PARAM) === authTabId) {
            return;
        }

        currentUrl.searchParams.set(AUTH_TAB_PARAM, authTabId);
        window.history.replaceState({}, "", currentUrl.toString());
    };

    const isSameOriginNavigableHref = (href) => {
        if (!href || href.startsWith("#") || href.startsWith("javascript:") || href.startsWith("mailto:") || href.startsWith("tel:")) {
            return false;
        }

        try {
            const parsedUrl = new URL(href, window.location.href);
            return parsedUrl.origin === window.location.origin;
        } catch (error) {
            return false;
        }
    };

    const appendAuthTabIdToLink = (link) => {
        const href = link.getAttribute("href");
        if (!isSameOriginNavigableHref(href)) {
            return;
        }

        const parsedUrl = new URL(href, window.location.href);
        parsedUrl.searchParams.set(AUTH_TAB_PARAM, authTabId);
        link.setAttribute("href", parsedUrl.toString());
    };

    const appendAuthTabIdToForm = (form) => {
        let tabInput = form.querySelector(`input[name="${AUTH_TAB_PARAM}"]`);
        if (!tabInput) {
            tabInput = document.createElement("input");
            tabInput.type = "hidden";
            tabInput.name = AUTH_TAB_PARAM;
            form.appendChild(tabInput);
        }
        tabInput.value = authTabId;
    };

    const clickedInteractiveElement = (target) => {
        if (!target) {
            return false;
        }

        return Boolean(target.closest("a, button, input, select, textarea, label, form, summary, .dashboard-dropdown, [data-row-action-button]"));
    };

    const initCountdownDisplays = () => {
        if (!countdownRoots.length) {
            return;
        }

        const dayMs = 24 * 60 * 60 * 1000;
        const hourMs = 60 * 60 * 1000;
        const minuteMs = 60 * 1000;
        const secondMs = 1000;
        const dateFormatter = new Intl.DateTimeFormat("en-IN", {
            day: "2-digit",
            month: "short",
            year: "numeric",
        });

        const parseIsoDate = (isoDate) => {
            if (!isoDate) {
                return null;
            }

            const [year, month, day] = isoDate.split("-").map((value) => Number.parseInt(value, 10));
            if (!year || !month || !day) {
                return null;
            }

            return {
                start: new Date(year, month - 1, day, 0, 0, 0, 0),
                end: new Date(year, month - 1, day, 23, 59, 59, 999),
            };
        };

        const buildDigitMarkup = (value, length, digitClassName, placeholder = false) => {
            const rawDigits = placeholder
                ? Array.from({ length }, () => "-")
                : String(Math.max(value, 0)).padStart(length, "0").slice(-length).split("");

            return rawDigits
                .map((digit) => `<span class="${digitClassName}${placeholder ? ` ${digitClassName}--placeholder` : ""}">${digit}</span>`)
                .join("");
        };

        const updateCountdownRoot = (root) => {
            const mode = root.dataset.countdownMode || "widget";
            const targetDate = parseIsoDate(root.dataset.countdownDate || "");
            const countdownValue = root.querySelector("[data-countdown-value]");
            const countdownEmpty = root.querySelector("[data-countdown-empty]");
            const countdownMeta = root.querySelector("[data-countdown-meta]");
            const countdownDays = root.querySelector("[data-countdown-days]");
            const countdownHours = root.querySelector("[data-countdown-hours]");
            const countdownMinutes = root.querySelector("[data-countdown-minutes]");
            const countdownSeconds = root.querySelector("[data-countdown-seconds]");
            const countdownDateLabel = root.querySelector("[data-countdown-date-label]");
            const countdownStatus = root.querySelector("[data-countdown-status]");
            const countdownTodayLabel = root.querySelector("[data-countdown-today-label]");
            const countdownTotal = root.querySelector("[data-countdown-total]");
            const countdownMessage = root.querySelector("[data-countdown-message]");
            const today = new Date();
            const todayAtMidnight = new Date(today.getFullYear(), today.getMonth(), today.getDate());

            if (countdownTodayLabel) {
                countdownTodayLabel.textContent = dateFormatter.format(todayAtMidnight);
            }

            if (!targetDate) {
                root.dataset.countdownState = "empty";
                if (countdownValue) {
                    countdownValue.textContent = "--";
                }
                if (countdownEmpty) {
                    countdownEmpty.textContent = "Venue date not selected";
                }
                if (countdownMeta) {
                    countdownMeta.textContent = "Select your venue date";
                }
                if (countdownDateLabel) {
                    countdownDateLabel.textContent = "Venue date not selected";
                }
                if (countdownStatus) {
                    countdownStatus.textContent = "Waiting for a saved date";
                }
                if (countdownTotal) {
                    countdownTotal.textContent = "--";
                }
                if (countdownDays) {
                    countdownDays.innerHTML = buildDigitMarkup(0, 3, "countdown-stack__digit", true);
                }
                if (countdownHours) {
                    countdownHours.innerHTML = buildDigitMarkup(0, 2, "countdown-stack__digit", true);
                }
                if (countdownMinutes) {
                    countdownMinutes.innerHTML = buildDigitMarkup(0, 2, "countdown-stack__digit", true);
                }
                if (countdownSeconds) {
                    countdownSeconds.innerHTML = buildDigitMarkup(0, 2, "countdown-stack__digit", true);
                }
                if (countdownMessage) {
                    countdownMessage.textContent = "Save your wedding or venue date in the planner to start this countdown.";
                }
                return;
            }

            const remainingCalendarDays = Math.max(
                Math.floor((targetDate.start.getTime() - todayAtMidnight.getTime()) / dayMs),
                0,
            );
            const remainingMs = Math.max(targetDate.end.getTime() - today.getTime(), 0);
            const remainingDays = Math.floor(remainingMs / dayMs);
            const remainingHours = Math.floor((remainingMs % dayMs) / hourMs);
            const remainingMinutes = Math.floor((remainingMs % hourMs) / minuteMs);
            const remainingSeconds = Math.floor((remainingMs % minuteMs) / secondMs);
            root.dataset.countdownState = "ready";

            if (countdownValue) {
                countdownValue.textContent = String(remainingCalendarDays);
            }
            if (countdownMeta) {
                countdownMeta.textContent = dateFormatter.format(targetDate.start);
            }
            if (countdownDateLabel) {
                countdownDateLabel.textContent = dateFormatter.format(targetDate.start);
            }
            if (countdownStatus) {
                countdownStatus.textContent = remainingMs > 0 ? "Live and ticking" : "The selected date has passed";
            }
            if (countdownTotal) {
                countdownTotal.textContent = String(remainingCalendarDays);
            }
            if (countdownDays) {
                countdownDays.innerHTML = buildDigitMarkup(remainingDays, 3, "countdown-stack__digit");
            }
            if (countdownHours) {
                countdownHours.innerHTML = buildDigitMarkup(remainingHours, 2, "countdown-stack__digit");
            }
            if (countdownMinutes) {
                countdownMinutes.innerHTML = buildDigitMarkup(remainingMinutes, 2, "countdown-stack__digit");
            }
            if (countdownSeconds) {
                countdownSeconds.innerHTML = buildDigitMarkup(remainingSeconds, 2, "countdown-stack__digit");
            }
            if (countdownMessage) {
                countdownMessage.textContent = remainingMs > 0
                    ? "This countdown updates every second based on your saved wedding date."
                    : "Your saved wedding date has passed, so the countdown stays at 0.";
            }
        };

        countdownRoots.forEach((root) => {
            updateCountdownRoot(root);
            const refreshMs = (root.dataset.countdownMode || "widget") === "page" ? secondMs : 60000;
            window.setInterval(() => updateCountdownRoot(root), refreshMs);
        });
    };

    const initCloudScrollScene = () => {
        const scene = document.querySelector("[data-cloud-scroll-scene]");
        const customerContent = document.querySelector("[data-customer-page-content]");
        const canvas = scene ? scene.querySelector(".cloud-canvas") : null;
        const hint = scene ? scene.querySelector("[data-cloud-hint]") : null;
        const primaryFrame = scene ? scene.querySelector("[data-cloud-primary]") : null;
        const secondaryFrame = scene ? scene.querySelector("[data-cloud-secondary]") : null;
        const frameBasePath = scene?.dataset.cloudFrameBase || "";
        const frameCount = Number.parseInt(scene?.dataset.cloudFrameCount || "0", 10);
        const loadedFrameIndexes = new Set();
        const preloadedFrameIndexes = new Set();
        const preloadHandles = new Map();
        const frameSlots = [
            {
                element: primaryFrame,
                frameIndex: 0,
                pendingFrameIndex: null,
                ready: Boolean(primaryFrame?.complete && primaryFrame?.naturalWidth),
            },
            {
                element: secondaryFrame,
                frameIndex: 0,
                pendingFrameIndex: null,
                ready: Boolean(secondaryFrame?.complete && secondaryFrame?.naturalWidth),
            },
        ];
        let visibleSlotIndex = 0;
        let fallbackFrameIndex = 0;
        let preloadCursor = 1;
        let preloadTimer = null;
        let cloudFrameRequest = null;
        let requestCloudFrameUpdate = () => {};
        let renderedCloudProgress = null;
        const CLOUD_PROGRESS_EASE = 0.22;
        const CLOUD_PROGRESS_SNAP_THRESHOLD = 0.0012;

        if (customerContent) {
            customerContent.style.opacity = "1";
            customerContent.style.transform = "none";
            customerContent.style.visibility = "visible";
        }

        if (!scene || !canvas || !primaryFrame || !secondaryFrame || !frameBasePath || !frameCount) {
            return;
        }

        const clamp = (value, min, max) => Math.min(Math.max(value, min), max);
        const frameSources = Array.from({ length: frameCount }, (_, index) => (
            `${frameBasePath}${String(index).padStart(4, "0")}.webp`
        ));

        const getAlternateSlotIndex = (slotIndex) => (slotIndex === 0 ? 1 : 0);

        const setSlotVisibility = (slotIndex, opacity, zIndex) => {
            const slot = frameSlots[slotIndex];
            if (!slot?.element) {
                return;
            }

            const shouldShow = opacity > 0.001;
            slot.element.style.opacity = opacity.toFixed(3);
            slot.element.style.zIndex = zIndex;
            slot.element.classList.toggle("cloud-frame--active", shouldShow);
        };

        const hideSlot = (slotIndex) => {
            setSlotVisibility(slotIndex, 0, "1");
        };

        const findReadySlot = (frameIndex) => frameSlots.findIndex((slot) => (
            slot.ready && slot.pendingFrameIndex === null && slot.frameIndex === frameIndex
        ));

        const findAnyReadySlot = () => {
            const preferredSlot = frameSlots[visibleSlotIndex];
            if (preferredSlot?.ready && preferredSlot.pendingFrameIndex === null) {
                return visibleSlotIndex;
            }

            const alternateSlotIndex = getAlternateSlotIndex(visibleSlotIndex);
            const alternateSlot = frameSlots[alternateSlotIndex];
            if (alternateSlot?.ready && alternateSlot.pendingFrameIndex === null) {
                return alternateSlotIndex;
            }

            return -1;
        };

        const findLoadedFallbackFrame = (targetFrameIndex) => {
            if (loadedFrameIndexes.has(targetFrameIndex)) {
                return targetFrameIndex;
            }

            for (let offset = 1; offset < frameCount; offset += 1) {
                const previousFrameIndex = targetFrameIndex - offset;
                if (previousFrameIndex >= 0 && loadedFrameIndexes.has(previousFrameIndex)) {
                    return previousFrameIndex;
                }

                const nextFrameIndex = targetFrameIndex + offset;
                if (nextFrameIndex < frameCount && loadedFrameIndexes.has(nextFrameIndex)) {
                    return nextFrameIndex;
                }
            }

            return fallbackFrameIndex;
        };

        const markFrameLoaded = (frameIndex) => {
            if (frameIndex < 0 || frameIndex >= frameCount) {
                return;
            }

            loadedFrameIndexes.add(frameIndex);
            window.requestAnimationFrame(() => requestCloudFrameUpdate());
        };

        const finalizeSlotFrame = (slotIndex, frameIndex) => {
            const slot = frameSlots[slotIndex];
            if (!slot?.element) {
                return;
            }

            const displayedFrameIndex = Number(slot.element.dataset.frameIndex || "-1");
            if (displayedFrameIndex !== frameIndex) {
                return;
            }

            slot.pendingFrameIndex = null;
            slot.frameIndex = frameIndex;
            slot.ready = Boolean(slot.element.complete && slot.element.naturalWidth);

            if (!slot.ready) {
                return;
            }

            markFrameLoaded(frameIndex);
        };

        const queueSlotFrame = (slotIndex, frameIndex) => {
            const slot = frameSlots[slotIndex];
            if (!slot?.element || frameIndex < 0 || frameIndex >= frameCount) {
                return false;
            }

            if (slot.frameIndex === frameIndex && slot.ready && slot.pendingFrameIndex === null) {
                return true;
            }

            if (!loadedFrameIndexes.has(frameIndex)) {
                preloadFrame(frameIndex);
                return false;
            }

            if (slot.pendingFrameIndex === frameIndex) {
                return false;
            }

            slot.pendingFrameIndex = frameIndex;
            slot.ready = false;
            hideSlot(slotIndex);
            slot.element.dataset.frameIndex = String(frameIndex);
            slot.element.src = frameSources[frameIndex];

            if (slot.element.complete && slot.element.naturalWidth) {
                const decodePromise = typeof slot.element.decode === "function"
                    ? slot.element.decode().catch(() => {})
                    : Promise.resolve();
                decodePromise.then(() => finalizeSlotFrame(slotIndex, frameIndex));
            }

            return false;
        };

        const preloadFrame = (frameIndex) => {
            if (frameIndex < 0 || frameIndex >= frameCount || preloadedFrameIndexes.has(frameIndex)) {
                return;
            }

            preloadedFrameIndexes.add(frameIndex);

            const preloader = new Image();
            preloader.decoding = "async";
            preloader.loading = "eager";

            if (frameIndex < 6) {
                preloader.fetchPriority = "high";
            }

            preloader.onload = () => {
                preloadHandles.delete(frameIndex);
                markFrameLoaded(frameIndex);
            };
            preloader.onerror = () => {
                preloadHandles.delete(frameIndex);
            };
            preloadHandles.set(frameIndex, preloader);
            preloader.src = frameSources[frameIndex];
        };

        const preloadWindow = (centerFrameIndex) => {
            for (let index = Math.max(centerFrameIndex - 4, 0); index <= Math.min(centerFrameIndex + 18, frameCount - 1); index += 1) {
                preloadFrame(index);
            }
        };

        const preloadRemainingFrames = () => {
            preloadTimer = null;

            let loadedThisTick = 0;
            while (preloadCursor < frameCount && loadedThisTick < 14) {
                preloadFrame(preloadCursor);
                preloadCursor += 1;
                loadedThisTick += 1;
            }

            if (preloadCursor < frameCount) {
                preloadTimer = window.setTimeout(preloadRemainingFrames, 32);
            }
        };

        const showSingleSlot = (slotIndex) => {
            const alternateSlotIndex = getAlternateSlotIndex(slotIndex);
            visibleSlotIndex = slotIndex;
            setSlotVisibility(slotIndex, 1, "2");
            hideSlot(alternateSlotIndex);
            fallbackFrameIndex = frameSlots[slotIndex].frameIndex;
        };

        const showFallbackFrame = (preferredFrameIndex = fallbackFrameIndex) => {
            const preferredSlotIndex = findReadySlot(preferredFrameIndex);
            if (preferredSlotIndex !== -1) {
                showSingleSlot(preferredSlotIndex);
                return;
            }

            const readySlotIndex = findAnyReadySlot();
            if (readySlotIndex !== -1) {
                showSingleSlot(readySlotIndex);
            }
        };

        const showBlendedSlots = (lowerSlotIndex, upperSlotIndex, upperFrameOpacity) => {
            visibleSlotIndex = lowerSlotIndex;
            setSlotVisibility(lowerSlotIndex, 1 - upperFrameOpacity, "2");
            setSlotVisibility(upperSlotIndex, upperFrameOpacity, "3");
            fallbackFrameIndex = upperFrameOpacity > 0.5
                ? frameSlots[upperSlotIndex].frameIndex
                : frameSlots[lowerSlotIndex].frameIndex;
        };

        frameSlots.forEach((slot, slotIndex) => {
            slot.element.dataset.frameIndex = "0";
            slot.element.addEventListener("load", () => {
                const frameIndex = Number(slot.element.dataset.frameIndex || "-1");
                const decodePromise = typeof slot.element.decode === "function"
                    ? slot.element.decode().catch(() => {})
                    : Promise.resolve();
                decodePromise.then(() => finalizeSlotFrame(slotIndex, frameIndex));
            });
            slot.element.addEventListener("error", () => {
                const frameIndex = Number(slot.element.dataset.frameIndex || "-1");
                if (slot.pendingFrameIndex === frameIndex) {
                    slot.pendingFrameIndex = null;
                    slot.ready = false;
                }
            });
        });

        if (frameSlots.some((slot) => slot.ready && slot.frameIndex === 0)) {
            loadedFrameIndexes.add(0);
        }

        const setFrameBlend = (progress) => {
            const frameProgress = progress * (frameCount - 1);
            const lowerFrameIndex = Math.floor(frameProgress);
            const upperFrameIndex = Math.min(lowerFrameIndex + 1, frameCount - 1);
            const frameBlendAmount = frameProgress - lowerFrameIndex;
            const upperFrameOpacity = frameBlendAmount * frameBlendAmount * (3 - (2 * frameBlendAmount));
            const lowerFrameReady = loadedFrameIndexes.has(lowerFrameIndex);
            const upperFrameReady = upperFrameIndex === lowerFrameIndex || loadedFrameIndexes.has(upperFrameIndex);

            preloadWindow(lowerFrameIndex);

            if (!lowerFrameReady) {
                queueSlotFrame(getAlternateSlotIndex(visibleSlotIndex), findLoadedFallbackFrame(lowerFrameIndex));
                showFallbackFrame();
                return;
            }

            const lowerSlotIndex = findReadySlot(lowerFrameIndex);
            if (lowerSlotIndex === -1) {
                queueSlotFrame(getAlternateSlotIndex(visibleSlotIndex), lowerFrameIndex);
                showFallbackFrame(lowerFrameIndex);
                return;
            }

            if (!upperFrameReady) {
                preloadFrame(upperFrameIndex);
                showSingleSlot(lowerSlotIndex);
                return;
            }

            if (upperFrameIndex === lowerFrameIndex || upperFrameOpacity <= 0.001) {
                showSingleSlot(lowerSlotIndex);
                return;
            }

            const upperSlotIndex = getAlternateSlotIndex(lowerSlotIndex);
            const upperSlotReady = frameSlots[upperSlotIndex].ready
                && frameSlots[upperSlotIndex].pendingFrameIndex === null
                && frameSlots[upperSlotIndex].frameIndex === upperFrameIndex;

            if (!upperSlotReady) {
                queueSlotFrame(upperSlotIndex, upperFrameIndex);
                showSingleSlot(lowerSlotIndex);
                return;
            }

            showBlendedSlots(lowerSlotIndex, upperSlotIndex, upperFrameOpacity);
        };

        const readCloudScrollProgress = () => {
            const scrollDistance = scene.offsetHeight - window.innerHeight;
            return scrollDistance > 0
                ? clamp(-scene.getBoundingClientRect().top / scrollDistance, 0, 1)
                : 1;
        };

        const updateCloudScrollFrame = () => {
            cloudFrameRequest = null;

            const targetProgress = readCloudScrollProgress();
            if (renderedCloudProgress === null || prefersReducedMotion.matches) {
                renderedCloudProgress = targetProgress;
            } else {
                const progressDelta = targetProgress - renderedCloudProgress;
                renderedCloudProgress += progressDelta * CLOUD_PROGRESS_EASE;

                if (Math.abs(targetProgress - renderedCloudProgress) < CLOUD_PROGRESS_SNAP_THRESHOLD) {
                    renderedCloudProgress = targetProgress;
                }
            }

            const progress = clamp(renderedCloudProgress, 0, 1);
            const wash = clamp((progress - 0.72) / 0.28, 0, 1);
            const targetFrameIndex = Math.round(targetProgress * (frameCount - 1));

            scene.style.setProperty("--cloud-progress", progress.toFixed(4));
            scene.style.setProperty("--cloud-wash", wash.toFixed(4));
            preloadWindow(targetFrameIndex);
            setFrameBlend(progress);

            if (hint) {
                hint.style.opacity = String(clamp(1 - (targetProgress / 0.12), 0, 1));
            }

            if (Math.abs(targetProgress - progress) >= CLOUD_PROGRESS_SNAP_THRESHOLD && !prefersReducedMotion.matches) {
                cloudFrameRequest = window.requestAnimationFrame(updateCloudScrollFrame);
            }
        };

        requestCloudFrameUpdate = () => {
            if (cloudFrameRequest) {
                return;
            }

            cloudFrameRequest = window.requestAnimationFrame(updateCloudScrollFrame);
        };

        updateCloudScrollFrame();
        preloadWindow(0);
        preloadTimer = window.setTimeout(preloadRemainingFrames, 20);
        window.addEventListener("scroll", requestCloudFrameUpdate, { passive: true });
        window.addEventListener("resize", requestCloudFrameUpdate);
        bindMediaQueryChange(prefersReducedMotion, requestCloudFrameUpdate);
    };


    const bindStoryPauseHandlers = (card) => {
        card.addEventListener("mouseenter", pauseStoryAutoScroll);
        card.addEventListener("mouseleave", resumeStoryAutoScroll);
    };

    const releaseBodyModalLock = () => {
        const hasOpenModal = document.querySelector(".planner-modal--visible, .entity-modal--visible, .dashboard-modal--visible, .story-modal--visible");
        if (!hasOpenModal) {
            document.body.classList.remove("body-modal-open");
        }
    };

    const openStoryModal = (card) => {
        if (!storyModal || !card) {
            return;
        }

        const image = card.querySelector(".story-image");
        const category = card.querySelector(".story-category")?.textContent.trim() || "";
        const title = card.querySelector(".story-content h3")?.textContent.trim() || "Customer Story";
        const description = card.querySelector(".story-content p")?.textContent.trim() || "";
        const author = card.querySelector(".story-author")?.textContent.trim() || "";

        storyModalTrigger = card;

        if (storyModalMedia) {
            storyModalMedia.replaceChildren();
            if (image) {
                storyModalMedia.appendChild(image.cloneNode(true));
            }
        }

        if (storyModalCategory) {
            storyModalCategory.textContent = category;
        }

        if (storyModalTitle) {
            storyModalTitle.textContent = title;
        }

        if (storyModalDescription) {
            storyModalDescription.textContent = description;
        }

        if (storyModalAuthor) {
            storyModalAuthor.textContent = author;
            storyModalAuthor.hidden = !author;
        }

        pauseStoryAutoScroll();
        storyModal.classList.add("story-modal--visible");
        storyModal.setAttribute("aria-hidden", "false");
        document.body.classList.add("body-modal-open");
        storyModal.querySelector("[data-close-story]")?.focus({ preventScroll: true });
    };

    const closeStoryModal = () => {
        if (!storyModal) {
            return;
        }

        storyModal.classList.remove("story-modal--visible");
        storyModal.setAttribute("aria-hidden", "true");
        releaseBodyModalLock();
        resumeStoryAutoScroll();

        if (storyModalTrigger && typeof storyModalTrigger.focus === "function") {
            storyModalTrigger.focus({ preventScroll: true });
        }
        storyModalTrigger = null;
    };

    const openPlannerModal = () => {
        if (!plannerModal) {
            return;
        }
        plannerModal.classList.add("planner-modal--visible");
        document.body.classList.add("body-modal-open");
    };

    const closePlannerModal = () => {
        if (!plannerModal) {
            return;
        }
        plannerModal.classList.remove("planner-modal--visible");
        releaseBodyModalLock();
    };

    const openEntityModal = (row) => {
        if (!entityModal || !row) {
            return;
        }

        entityModalType.textContent = row.dataset.entityType || "Details";
        entityModalTitle.textContent = row.dataset.entityTitle || "Record Details";
        entityModalSubtitle.textContent = row.dataset.entitySubtitle || "";
        entityModalLicense.textContent = row.dataset.entityLicense || "-";
        entityModalStatus.textContent = row.dataset.entityStatus || "-";
        entityModalExtra.textContent = row.dataset.entityExtra || "";
        entityModal.classList.add("entity-modal--visible");
        document.body.classList.add("body-modal-open");
    };

    const closeEntityModal = () => {
        if (!entityModal) {
            return;
        }
        entityModal.classList.remove("entity-modal--visible");
        releaseBodyModalLock();
    };

    const openDashboardModal = (modalId) => {
        const modal = document.getElementById(modalId);
        if (!modal) {
            return;
        }

        modal.classList.add("dashboard-modal--visible");
        document.body.classList.add("body-modal-open");
    };

    const closeDashboardModal = (modal) => {
        if (!modal) {
            return;
        }

        modal.classList.remove("dashboard-modal--visible");
        releaseBodyModalLock();
    };

    const hasStoryOverflow = () => {
        if (!track) {
            return false;
        }

        return track.scrollWidth > track.clientWidth;
    };

    const getStoryGap = () => {
        if (!track) {
            return 0;
        }

        const styles = window.getComputedStyle(track);
        return Number.parseFloat(styles.columnGap || styles.gap || "0") || 0;
    };

    const getStoryLoopBoundary = () => {
        if (!track || !storyCards.length) {
            return 0;
        }

        const firstClone = track.querySelector(".story-card[data-story-clone='true']");
        if (firstClone) {
            return firstClone.offsetLeft - storyCards[0].offsetLeft;
        }

        const lastOriginalCard = storyCards[storyCards.length - 1];
        return (lastOriginalCard.offsetLeft - storyCards[0].offsetLeft) + lastOriginalCard.offsetWidth + getStoryGap();
    };

    const appendStoryCloneSet = () => {
        if (!track || !storyCards.length) {
            return;
        }

        storyCards.forEach((card) => {
            const clone = card.cloneNode(true);
            clone.dataset.storyClone = "true";
            bindStoryPauseHandlers(clone);
            track.appendChild(clone);
        });
    };

    const updateCenteredStoryCard = () => {
        storyCenterUpdateFrame = null;

        if (!track) {
            return;
        }

        const visibleCards = Array.from(track.querySelectorAll(".story-card"));
        if (!visibleCards.length) {
            return;
        }

        const trackRect = track.getBoundingClientRect();
        const trackCenter = trackRect.left + (trackRect.width / 2);
        let centeredCard = null;
        let centeredIndex = -1;
        let shortestDistance = Number.POSITIVE_INFINITY;

        visibleCards.forEach((card, index) => {
            const cardRect = card.getBoundingClientRect();
            const cardCenter = cardRect.left + (cardRect.width / 2);
            const distance = Math.abs(trackCenter - cardCenter);

            if (distance < shortestDistance) {
                shortestDistance = distance;
                centeredCard = card;
                centeredIndex = index;
            }
        });

        visibleCards.forEach((card, index) => {
            card.classList.toggle("story-card--center", card === centeredCard);
            card.classList.toggle("story-card--near-center", Math.abs(index - centeredIndex) === 1);
        });
    };

    const requestCenteredStoryUpdate = () => {
        if (!track || storyCenterUpdateFrame) {
            return;
        }

        storyCenterUpdateFrame = window.requestAnimationFrame(updateCenteredStoryCard);
    };

    const ensureStoryLoopContent = () => {
        if (!track || !storyCards.length) {
            return;
        }

        if (!track.querySelector(".story-card[data-story-clone='true']")) {
            appendStoryCloneSet();
        }

        let loopBoundary = getStoryLoopBoundary();

        while (loopBoundary && track.scrollWidth < (track.clientWidth + loopBoundary)) {
            appendStoryCloneSet();
            loopBoundary = getStoryLoopBoundary();
        }
    };

    const stepStoryAutoScroll = (timestamp) => {
        if (!track) {
            return;
        }

        if (!lastStoryFrameTime) {
            lastStoryFrameTime = timestamp;
        }

        const elapsed = timestamp - lastStoryFrameTime;
        lastStoryFrameTime = timestamp;

        if (!storyAutoScrollPaused && !prefersReducedMotion.matches && hasStoryOverflow()) {
            const loopBoundary = getStoryLoopBoundary();
            const nextScrollLeft = track.scrollLeft + ((elapsed * 28) / 1000);

            if (loopBoundary > 0 && nextScrollLeft >= loopBoundary) {
                track.scrollLeft = nextScrollLeft - loopBoundary;
            } else {
                track.scrollLeft = nextScrollLeft;
            }

            updateCenteredStoryCard();
        }

        storyAutoScrollFrame = window.requestAnimationFrame(stepStoryAutoScroll);
    };

    const startStoryAutoScroll = () => {
        if (!track || storyAutoScrollFrame || prefersReducedMotion.matches || !hasStoryOverflow()) {
            return;
        }

        lastStoryFrameTime = 0;
        storyAutoScrollFrame = window.requestAnimationFrame(stepStoryAutoScroll);
    };

    const stopStoryAutoScroll = () => {
        if (!storyAutoScrollFrame) {
            return;
        }

        window.cancelAnimationFrame(storyAutoScrollFrame);
        storyAutoScrollFrame = null;
        lastStoryFrameTime = 0;
    };

    const pauseStoryAutoScroll = () => {
        storyAutoScrollPaused = true;
    };

    const resumeStoryAutoScroll = () => {
        if (storyModal && storyModal.classList.contains("story-modal--visible")) {
            return;
        }
        storyAutoScrollPaused = false;
    };

    const syncStoryAutoScroll = () => {
        ensureStoryLoopContent();
        requestCenteredStoryUpdate();

        if (prefersReducedMotion.matches || !hasStoryOverflow()) {
            stopStoryAutoScroll();
            return;
        }

        startStoryAutoScroll();
    };

    const escapeHtml = (value) => String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");

    const bindMediaQueryChange = (mediaQueryList, listener) => {
        if (!mediaQueryList || typeof listener !== "function") {
            return;
        }

        if (typeof mediaQueryList.addEventListener === "function") {
            mediaQueryList.addEventListener("change", listener);
            return;
        }

        if (typeof mediaQueryList.addListener === "function") {
            mediaQueryList.addListener(listener);
        }
    };

    const parseIsoDate = (value) => {
        if (!value) {
            return null;
        }

        const [year, month, day] = value.split("-").map(Number);
        return new Date(year, month - 1, day);
    };

    const formatReadableDate = (value) => {
        const parsedDate = parseIsoDate(value);
        if (!parsedDate) {
            return "";
        }

        return new Intl.DateTimeFormat("en-IN", {
            day: "numeric",
            month: "long",
            year: "numeric",
        }).format(parsedDate);
    };

    const renderVendorSelectedChips = (selectedDates) => {
        if (!vendorSelectedChipList) {
            return;
        }

        if (!selectedDates.length) {
            vendorSelectedChipList.innerHTML = "<span class=\"vendor-calendar-selection-chip vendor-calendar-selection-chip--empty\">No dates selected</span>";
            return;
        }

        vendorSelectedChipList.innerHTML = selectedDates.map((selectedDate) => (
            `<span class="vendor-calendar-selection-chip">${escapeHtml(formatReadableDate(selectedDate))}</span>`
        )).join("");
    };

    const updateVendorCalendarSelection = () => {
        if (!vendorCalendar) {
            return;
        }

        const selectedDateSet = new Set(vendorSelectedDates);
        const selectedAvailableCount = vendorCalendarDayButtons.filter((button) => (
            selectedDateSet.has(button.dataset.date) && button.classList.contains("vendor-calendar-day--available")
        )).length;
        const selectedCount = vendorSelectedDates.length;
        const activeLabel = vendorActiveDate ? formatReadableDate(vendorActiveDate) : "No active day";

        vendorCalendarDayButtons.forEach((button) => {
            const isSelected = selectedDateSet.has(button.dataset.date);
            const isActive = button.dataset.date === vendorActiveDate;
            button.dataset.selected = isSelected ? "true" : "false";
            button.dataset.active = isActive ? "true" : "false";
            button.classList.toggle("vendor-calendar-day--selected", isSelected);
            button.classList.toggle("vendor-calendar-day--active", isActive);
        });

        vendorSelectedDateInputs.forEach((input) => {
            input.value = vendorActiveDate;
        });
        vendorSelectedDatesInputs.forEach((input) => {
            input.value = vendorSelectedDates.join(",");
        });
        if (vendorSelectedDateQueryInput) {
            vendorSelectedDateQueryInput.value = vendorActiveDate;
        }
        if (vendorSelectedDatesQueryInput) {
            vendorSelectedDatesQueryInput.value = vendorSelectedDates.join(",");
        }

        if (vendorSelectedSummary) {
            vendorSelectedSummary.textContent = `${selectedCount} selected date${selectedCount === 1 ? "" : "s"}`;
        }

        renderVendorSelectedChips(vendorSelectedDates);

        if (vendorActiveLabel) {
            vendorActiveLabel.textContent = activeLabel;
        }
        if (vendorEventsLabel) {
            vendorEventsLabel.textContent = activeLabel;
        }

        if (vendorAvailabilityTitle) {
            if (!selectedCount) {
                vendorAvailabilityTitle.textContent = "No dates selected";
            } else if (selectedCount === 1) {
                vendorAvailabilityTitle.textContent = selectedAvailableCount === 1
                    ? "Available on this date"
                    : "Not available on this date";
            } else {
                vendorAvailabilityTitle.textContent = `${selectedAvailableCount} of ${selectedCount} selected dates available`;
            }
        }

        if (vendorAvailabilityCopy) {
            if (!selectedCount) {
                vendorAvailabilityCopy.textContent = "Select one or more dates from the calendar to update customer visibility.";
            } else if (selectedCount === 1) {
                vendorAvailabilityCopy.textContent = `Toggle this status so customers can find your venue photos for ${activeLabel}.`;
            } else {
                vendorAvailabilityCopy.textContent = "Apply availability for all selected dates at once. Click a green date again to unselect it.";
            }
        }

        if (vendorAvailabilityButton) {
            vendorAvailabilityButton.disabled = !selectedCount;
            vendorAvailabilityButton.classList.toggle("btn-light", selectedCount === 1 && selectedAvailableCount === 1);
            vendorAvailabilityButton.classList.toggle("btn-primary", !(selectedCount === 1 && selectedAvailableCount === 1));

            if (!selectedCount) {
                vendorAvailabilityButton.textContent = "Select Dates First";
            } else if (selectedCount === 1) {
                vendorAvailabilityButton.textContent = selectedAvailableCount === 1
                    ? "Remove Availability"
                    : "Mark as Available";
            } else {
                vendorAvailabilityButton.textContent = selectedAvailableCount === selectedCount
                    ? "Remove Availability for Selected Dates"
                    : "Mark Selected Dates as Available";
            }
        }
    };

    const renderWeddingDateChips = (selectedDates) => {
        if (!weddingDatesChipList) {
            return;
        }

        if (!selectedDates.length) {
            weddingDatesChipList.innerHTML = "<span class=\"wedding-date-chip wedding-date-chip--empty\">No dates selected yet</span>";
            return;
        }

        weddingDatesChipList.innerHTML = selectedDates.map((selectedDate) => (
            `<span class="wedding-date-chip">${escapeHtml(formatReadableDate(selectedDate))}</span>`
        )).join("");
    };

    const updateWeddingDateSelection = (selectedDates, focusedDate = "", festivals = []) => {
        const primaryDate = selectedDates[0] || "";

        if (weddingDatesInput) {
            weddingDatesInput.value = selectedDates.join(",");
        }

        if (weddingDateInput) {
            weddingDateInput.value = primaryDate;
        }

        if (weddingDateDisplay) {
            weddingDateDisplay.textContent = primaryDate
                ? `${formatReadableDate(primaryDate)}${selectedDates.length > 1 ? ` + ${selectedDates.length - 1} more` : ""}`
                : "Choose one or more wedding dates from the custom calendar below";
        }

        if (weddingDateBadge) {
            weddingDateBadge.textContent = selectedDates.length
                ? `${selectedDates.length} date${selectedDates.length === 1 ? "" : "s"} selected`
                : "Selection required";
            weddingDateBadge.classList.toggle("wedding-date-picker-card__badge--selected", Boolean(selectedDates.length));
        }

        renderWeddingDateChips(selectedDates);

        if (weddingDateHelper) {
            if (!selectedDates.length) {
                weddingDateHelper.textContent = "Click any day in the Indian calendar below to add it to this customer plan.";
                return;
            }

            if (focusedDate && festivals.length) {
                weddingDateHelper.textContent = `${formatReadableDate(focusedDate)} overlaps with ${festivals.map((festival) => festival.title).join(", ")}.`;
                return;
            }

            weddingDateHelper.textContent = selectedDates.length === 1
                ? "This selected wedding date has no listed Google holiday on it."
                : "Multiple wedding dates are selected. Click any selected day again to remove it.";
        }
    };

    const resetFestivalDetails = (message) => {
        if (!festivalDetailTitle || !festivalDetailDate || !festivalDetailList) {
            return;
        }

        festivalDetailTitle.textContent = "Select a highlighted day";
        festivalDetailDate.textContent = "Choose any holiday date to view festival details.";
        festivalDetailList.innerHTML = `<div class="festival-details__empty">${escapeHtml(message)}</div>`;
    };

    const setFestivalStatus = (message, tone = "") => {
        if (!festivalStatus) {
            return;
        }

        festivalStatus.textContent = message;
        festivalStatus.className = "festival-calendar__status";
        if (tone) {
            festivalStatus.classList.add(`festival-calendar__status--${tone}`);
        }
    };

    const buildFestivalDayMap = (festivals) => festivals.reduce((dayMap, festival) => {
        festival.dates_in_month.forEach((festivalDate) => {
            if (!dayMap.has(festivalDate)) {
                dayMap.set(festivalDate, []);
            }
            dayMap.get(festivalDate).push(festival);
        });
        return dayMap;
    }, new Map());

    const renderFestivalDetails = (selectedDate, festivals) => {
        if (!festivalDetailTitle || !festivalDetailDate || !festivalDetailList) {
            return;
        }

        if (!festivals.length) {
            festivalDetailTitle.textContent = "No listed holiday on this day";
            festivalDetailDate.textContent = formatReadableDate(selectedDate);
            festivalDetailList.innerHTML = "<div class=\"festival-details__empty\">Google's India holiday calendar does not list a holiday or observance on this date.</div>";
            return;
        }

        festivalDetailTitle.textContent = festivals.length === 1 ? festivals[0].title : `${festivals.length} holidays on this day`;
        festivalDetailDate.textContent = formatReadableDate(selectedDate);
        festivalDetailList.innerHTML = festivals.map((festival) => `
            <article class="festival-entry">
                <div class="festival-entry__topline">
                    <span class="festival-entry__category">${escapeHtml(festival.category)}</span>
                    <span class="festival-entry__type">${escapeHtml(festival.source_type)}</span>
                </div>
                <h4>${escapeHtml(festival.title)}</h4>
                <p>${escapeHtml(festival.detail)}</p>
                <div class="festival-entry__range">${escapeHtml(festival.display_range)}</div>
            </article>
        `).join("");
    };

    const renderFestivalCalendar = (payload) => {
        if (!festivalGrid || !festivalMonthLabel || !festivalSummary) {
            return;
        }

        const dayMap = buildFestivalDayMap(payload.festivals);
        const firstDayOfMonth = new Date(payload.year, payload.month - 1, 1);
        const lastDayNumber = new Date(payload.year, payload.month, 0).getDate();
        const firstWeekday = firstDayOfMonth.getDay();
        const currentMonthPrefix = `${payload.year}-${String(payload.month).padStart(2, "0")}-`;

        festivalMonthLabel.textContent = payload.month_label;
        festivalSummary.textContent = payload.festivals.length
            ? `${payload.festivals.length} holiday${payload.festivals.length === 1 ? "" : "s"} found`
            : "No holidays listed";

        festivalGrid.innerHTML = "";

        for (let blankIndex = 0; blankIndex < firstWeekday; blankIndex += 1) {
            const blankCell = document.createElement("div");
            blankCell.className = "festival-calendar__blank";
            blankCell.setAttribute("aria-hidden", "true");
            festivalGrid.appendChild(blankCell);
        }

        for (let dayNumber = 1; dayNumber <= lastDayNumber; dayNumber += 1) {
            const isoDate = `${payload.year}-${String(payload.month).padStart(2, "0")}-${String(dayNumber).padStart(2, "0")}`;
            const dayFestivals = dayMap.get(isoDate) || [];
            const dayButton = document.createElement("button");
            dayButton.type = "button";
            dayButton.className = "festival-calendar__day";

            if (dayFestivals.length) {
                dayButton.classList.add("festival-calendar__day--holiday");
            }
            if (festivalSelectedDates.includes(isoDate)) {
                dayButton.classList.add("festival-calendar__day--selected");
            }

            const labels = dayFestivals.map((festival) => festival.title);
            dayButton.setAttribute(
                "aria-label",
                labels.length ? `${formatReadableDate(isoDate)}: ${labels.join(", ")}` : formatReadableDate(isoDate)
            );
            dayButton.innerHTML = `
                <span class="festival-calendar__day-number">${dayNumber}</span>
                <span class="festival-calendar__day-tags">
                    ${dayFestivals.slice(0, 2).map((festival) => `<span class="festival-tag">${escapeHtml(festival.title)}</span>`).join("")}
                    ${dayFestivals.length > 2 ? `<span class="festival-tag festival-tag--count">+${dayFestivals.length - 2}</span>` : ""}
                </span>
            `;
            dayButton.addEventListener("click", () => {
                const dateIndex = festivalSelectedDates.indexOf(isoDate);
                if (dateIndex >= 0) {
                    festivalSelectedDates.splice(dateIndex, 1);
                } else {
                    festivalSelectedDates.push(isoDate);
                    festivalSelectedDates.sort();
                }
                festivalFocusedDate = isoDate;
                updateWeddingDateSelection(
                    festivalSelectedDates,
                    festivalFocusedDate,
                    festivalSelectedDates.includes(isoDate) ? dayFestivals : []
                );
                renderFestivalCalendar(payload);
            });

            festivalGrid.appendChild(dayButton);
        }

        if (festivalFocusedDate && festivalFocusedDate.startsWith(currentMonthPrefix)) {
            updateWeddingDateSelection(festivalSelectedDates, festivalFocusedDate, dayMap.get(festivalFocusedDate) || []);
            renderFestivalDetails(festivalFocusedDate, dayMap.get(festivalFocusedDate) || []);
            return;
        }

        if (festivalSelectedDates.length) {
            updateWeddingDateSelection(festivalSelectedDates, festivalFocusedDate);
            festivalDetailTitle.textContent = "Selected wedding dates";
            festivalDetailDate.textContent = `${festivalSelectedDates.length} date${festivalSelectedDates.length === 1 ? "" : "s"} selected`;
            festivalDetailList.innerHTML = `<div class="festival-details__empty">Some selected dates are outside the month currently on screen. Switch months to review them or click any visible day to add or remove dates.</div>`;
            return;
        }

        updateWeddingDateSelection([]);
        resetFestivalDetails("Pick a date from the calendar. Festival and holiday dates are highlighted so you can compare before saving.");
    };

    const loadFestivalCalendar = async () => {
        if (!festivalCalendar || !festivalMonthSelect || !festivalYearSelect) {
            return;
        }

        const endpoint = festivalCalendar.dataset.endpoint;
        const month = Number(festivalMonthSelect.value);
        const year = Number(festivalYearSelect.value);

        if (!endpoint || !month || !year) {
            return;
        }

        if (festivalRequestController) {
            festivalRequestController.abort();
        }

        festivalRequestController = new AbortController();
        setFestivalStatus("Loading Google holiday calendar...", "loading");
        festivalSummary.textContent = "Loading holidays...";

        try {
            const festivalUrl = new URL(endpoint, window.location.origin);
            festivalUrl.searchParams.set("month", String(month));
            festivalUrl.searchParams.set("year", String(year));
            festivalUrl.searchParams.set(AUTH_TAB_PARAM, authTabId);

            const response = await fetch(festivalUrl.toString(), {
                headers: {
                    Accept: "application/json",
                },
                signal: festivalRequestController.signal,
            });

            const payload = await response.json().catch(() => ({}));
            if (!response.ok) {
                throw new Error(payload.error || "Unable to load the Google holiday calendar right now.");
            }

            festivalPayload = payload;
            renderFestivalCalendar(payload);
            setFestivalStatus(
                payload.festivals.length
                    ? `Updated from Google Calendar for ${payload.month_label}.`
                    : `No listed Google holidays found for ${payload.month_label}.`,
                payload.festivals.length ? "success" : "muted"
            );
        } catch (error) {
            if (error.name === "AbortError") {
                return;
            }

            festivalPayload = null;
            if (festivalGrid) {
                festivalGrid.innerHTML = "";
            }
            resetFestivalDetails("The Google holiday calendar could not be loaded right now. Please try a different month or refresh the page.");
            festivalSummary.textContent = "Feed unavailable";
            setFestivalStatus(error.message || "Unable to load the Google holiday calendar right now.", "error");
        }
    };

    plannerOpenButtons.forEach((button) => {
        button.addEventListener("click", openPlannerModal);
    });

    syncAuthTabIdInLocation();
    document.querySelectorAll("form").forEach(appendAuthTabIdToForm);
    document.querySelectorAll("a[href]").forEach(appendAuthTabIdToLink);

    dashboardSearchForms.forEach((form) => {
        const searchInput = form.querySelector("[data-dashboard-search-input]");
        const clearButton = form.querySelector("[data-dashboard-module-search-clear]");
        if (!searchInput) {
            return;
        }

        const section = form.closest(".dashboard-section-dropdown__body") || form.parentElement;
        const searchItems = section ? Array.from(section.querySelectorAll("[data-dashboard-search-item]")) : [];
        const pagination = section?.querySelector(".dashboard-pagination");
        let emptyState = section?.querySelector("[data-dashboard-search-empty]");
        if (!emptyState && searchItems.length) {
            emptyState = document.createElement("div");
            emptyState.className = "empty-state dashboard-search-empty";
            emptyState.dataset.dashboardSearchEmpty = "true";
            emptyState.hidden = true;
            const title = document.createElement("h3");
            title.textContent = "No results found";
            const copy = document.createElement("p");
            copy.textContent = "No visible records match this search.";
            emptyState.append(title, copy);
            const insertionTarget = pagination || searchItems[searchItems.length - 1].closest(".dashboard-table-wrap, .dashboard-story-preview-list") || form;
            insertionTarget.insertAdjacentElement("afterend", emptyState);
        }

        const normalizeSearchValue = (value) => String(value || "").trim().toLocaleLowerCase();

        const applyLocalSearch = () => {
            const query = normalizeSearchValue(searchInput.value);
            let visibleCount = 0;
            searchItems.forEach((item) => {
                const searchText = normalizeSearchValue(item.dataset.searchText || item.textContent);
                const isVisible = !query || searchText.includes(query);
                item.hidden = !isVisible;
                if (isVisible) {
                    visibleCount += 1;
                }
            });

            if (emptyState) {
                emptyState.hidden = !query || visibleCount > 0;
            }
            if (pagination) {
                pagination.hidden = Boolean(query);
            }
        };

        const updateClearButton = () => {
            clearButton?.classList.toggle("is-hidden", !searchInput.value.trim());
        };

        searchInput.addEventListener("input", () => {
            updateClearButton();
            applyLocalSearch();
        });

        clearButton?.addEventListener("click", () => {
            searchInput.value = "";
            updateClearButton();
            applyLocalSearch();
            searchInput.focus({ preventScroll: true });
        });

        form.addEventListener("submit", () => {
            form.classList.add("is-loading");
        });

        applyLocalSearch();
    });

    plannerCloseButtons.forEach((button) => {
        button.addEventListener("click", closePlannerModal);
    });

    dashboardModalOpenButtons.forEach((button) => {
        button.addEventListener("click", () => {
            dashboardDropdowns.forEach((dropdown) => {
                dropdown.removeAttribute("open");
            });
            openDashboardModal(button.dataset.openDashboardModal);
        });
    });

    dashboardModalCloseButtons.forEach((button) => {
        button.addEventListener("click", () => {
            closeDashboardModal(button.closest(".dashboard-modal"));
        });
    });

    dashboardDropdowns.forEach((dropdown) => {
        dropdown.addEventListener("toggle", () => {
            if (!dropdown.open) {
                return;
            }

            dashboardDropdowns.forEach((otherDropdown) => {
                const sameSection = otherDropdown.closest(".dashboard-section-dropdown") === dropdown.closest(".dashboard-section-dropdown");
                const isNested = dropdown.contains(otherDropdown) || otherDropdown.contains(dropdown);
                if (otherDropdown !== dropdown && !isNested && sameSection) {
                    otherDropdown.removeAttribute("open");
                }
            });
        });

        dropdown.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", () => {
                dropdown.removeAttribute("open");
            });
        });
    });

    document.addEventListener("click", (event) => {
        dashboardDropdowns.forEach((dropdown) => {
            if (dropdown.open && !dropdown.contains(event.target)) {
                dropdown.removeAttribute("open");
            }
        });
    });

    entityOpenRows.forEach((row) => {
        row.addEventListener("click", (event) => {
            if (clickedInteractiveElement(event.target)) {
                return;
            }

            openEntityModal(row);
        });
    });

    entityCloseButtons.forEach((button) => {
        button.addEventListener("click", closeEntityModal);
    });

    confirmForms.forEach((form) => {
        form.addEventListener("submit", (event) => {
            const message = form.dataset.confirmForm || "Are you sure you want to continue?";
            if (!window.confirm(message)) {
                event.preventDefault();
            }
        });
    });

    if (plannerModal) {
        if (plannerModal.dataset.autoOpen === "true" || plannerModal.classList.contains("planner-modal--visible")) {
            openPlannerModal();
        }

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && plannerModal.classList.contains("planner-modal--visible")) {
                closePlannerModal();
            }
        });
    }

    if (entityModal) {
        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && entityModal.classList.contains("entity-modal--visible")) {
                closeEntityModal();
            }
        });
    }

    if (dashboardModals.length) {
        if (document.querySelector(".dashboard-modal--visible")) {
            document.body.classList.add("body-modal-open");
        }

        document.addEventListener("keydown", (event) => {
            if (event.key !== "Escape") {
                return;
            }

            dashboardDropdowns.forEach((dropdown) => {
                dropdown.removeAttribute("open");
            });

            dashboardModals.forEach((modal) => {
                if (modal.classList.contains("dashboard-modal--visible")) {
                    closeDashboardModal(modal);
                }
            });
        });
    }

    if (track) {
        storyCards.forEach(bindStoryPauseHandlers);

        track.addEventListener("scroll", requestCenteredStoryUpdate, { passive: true });
        track.addEventListener("focusin", pauseStoryAutoScroll);
        track.addEventListener("focusout", resumeStoryAutoScroll);

        if (storyModal) {
            track.addEventListener("click", (event) => {
                if (clickedInteractiveElement(event.target)) {
                    return;
                }

                const card = event.target.closest(".story-card");
                if (!card || !track.contains(card)) {
                    return;
                }

                openStoryModal(card);
            });

            track.addEventListener("keydown", (event) => {
                if (event.key !== "Enter" && event.key !== " ") {
                    return;
                }

                const card = event.target.closest(".story-card");
                if (!card || !track.contains(card)) {
                    return;
                }

                event.preventDefault();
                openStoryModal(card);
            });
        }

        document.addEventListener("visibilitychange", () => {
            if (document.hidden) {
                pauseStoryAutoScroll();
                return;
            }

            resumeStoryAutoScroll();
            syncStoryAutoScroll();
        });

        window.addEventListener("resize", syncStoryAutoScroll);
        bindMediaQueryChange(prefersReducedMotion, syncStoryAutoScroll);

        syncStoryAutoScroll();
    }

    if (storyModal) {
        storyCloseButtons.forEach((button) => {
            button.addEventListener("click", closeStoryModal);
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && storyModal.classList.contains("story-modal--visible")) {
                closeStoryModal();
            }
        });
    }

    if (track && scrollButtons.length) {
        scrollButtons.forEach((button) => {
            button.addEventListener("click", () => {
                pauseStoryAutoScroll();
                const direction = Number(button.dataset.storyScroll || 0);
                const distance = Math.max(track.clientWidth * 0.85, 320);
                track.scrollBy({
                    left: distance * direction,
                    behavior: "smooth",
                });
                window.setTimeout(resumeStoryAutoScroll, 350);
            });
        });
    }

    if (festivalCalendar && festivalMonthSelect && festivalYearSelect) {
        festivalMonthSelect.addEventListener("change", loadFestivalCalendar);
        festivalYearSelect.addEventListener("change", loadFestivalCalendar);
        updateWeddingDateSelection(festivalSelectedDates, festivalFocusedDate);

        if (festivalCalendar.dataset.canLoad === "true") {
            resetFestivalDetails("Loading Google's India holiday calendar for the selected month...");
            loadFestivalCalendar();
        } else {
            festivalSummary.textContent = "Login required";
            setFestivalStatus("Log in with a customer account to load the Google holiday calendar.", "muted");
            resetFestivalDetails("Log in with a customer account to compare your wedding dates with India's public holiday calendar.");
        }
    }

    if (vendorCalendar && vendorCalendarDayButtons.length) {
        vendorCalendarDayButtons.forEach((button) => {
            button.addEventListener("click", (event) => {
                event.preventDefault();

                const clickedDate = button.dataset.date;
                const selectedIndex = vendorSelectedDates.indexOf(clickedDate);

                if (selectedIndex >= 0) {
                    vendorSelectedDates.splice(selectedIndex, 1);
                } else {
                    vendorSelectedDates.push(clickedDate);
                    vendorSelectedDates.sort();
                }

                vendorActiveDate = clickedDate;
                updateVendorCalendarSelection();
            });
        });

        updateVendorCalendarSelection();
    }

    const productGalleryManagers = document.querySelectorAll("[data-product-gallery-manager]");
    productGalleryManagers.forEach((manager) => {
        const form = manager.closest("form");
        const fileInput = form ? form.querySelector("[data-product-image-upload]") : null;
        const previewGrid = manager.querySelector("[data-product-upload-previews]");
        const newPreviewInput = manager.querySelector("[data-product-new-preview-index]");
        const existingPreviewOptions = Array.from(manager.querySelectorAll("[data-existing-preview-option]"));

        const clearNewPreview = () => {
            if (newPreviewInput) {
                newPreviewInput.value = "";
            }
        };

        existingPreviewOptions.forEach((option) => {
            option.addEventListener("change", () => {
                if (option.checked) {
                    clearNewPreview();
                    manager.querySelectorAll("[data-new-preview-option]").forEach((newOption) => {
                        newOption.checked = false;
                    });
                }
            });
        });

        manager.querySelectorAll("[data-delete-product-image]").forEach((checkbox) => {
            checkbox.addEventListener("change", () => {
                const item = checkbox.closest(".product-gallery-manager__item");
                if (item) {
                    item.classList.toggle("product-gallery-manager__item--removed", checkbox.checked);
                }
                const previewOption = item ? item.querySelector("[data-existing-preview-option]") : null;
                if (checkbox.checked && previewOption?.checked) {
                    previewOption.checked = false;
                }
            });
        });

        if (!fileInput || !previewGrid) {
            return;
        }

        fileInput.addEventListener("change", () => {
            previewGrid.innerHTML = "";
            clearNewPreview();
            const files = Array.from(fileInput.files || []);

            files.forEach((file, index) => {
                if (!file.type.startsWith("image/")) {
                    return;
                }

                const item = document.createElement("div");
                item.className = "product-gallery-manager__item product-gallery-manager__item--new";

                const image = document.createElement("img");
                image.alt = file.name;
                image.src = URL.createObjectURL(file);

                const label = document.createElement("label");
                label.className = "product-gallery-manager__choice";

                const input = document.createElement("input");
                input.type = "radio";
                input.name = "new_product_preview_choice";
                input.value = String(index);
                input.dataset.newPreviewOption = "";

                const labelText = document.createElement("span");
                labelText.textContent = "Use for customization";

                input.addEventListener("change", () => {
                    if (!input.checked) {
                        return;
                    }
                    if (newPreviewInput) {
                        newPreviewInput.value = input.value;
                    }
                    existingPreviewOptions.forEach((option) => {
                        option.checked = false;
                    });
                });

                label.append(input, labelText);
                item.append(image, label);
                previewGrid.appendChild(item);

                if (!existingPreviewOptions.some((option) => option.checked) && index === 0) {
                    input.checked = true;
                    if (newPreviewInput) {
                        newPreviewInput.value = "0";
                    }
                }
            });
        });
    });

    const budgetCalculators = document.querySelectorAll("[data-budget-calculator]");
    const formatBudgetCurrency = (value) => {
        try {
            return new Intl.NumberFormat("en-IN", {
                style: "currency",
                currency: "INR",
                maximumFractionDigits: 0,
            }).format(value);
        } catch (error) {
            return `INR ${Math.round(value).toLocaleString("en-IN")}`;
        }
    };
    const formatBudgetNumber = (value) => Math.round(value).toLocaleString("en-IN");
    budgetCalculators.forEach((calculator, calculatorIndex) => {
        const guestInput = calculator.querySelector("[data-budget-guests]");
        const storageKey = `wc-budget-calculator:${calculator.dataset.budgetStorageKey || calculatorIndex}`;
        const sanitizeBudgetValue = (rawValue) => String(rawValue || "")
            .replace(/[^\d.,]/g, "")
            .replace(/,/g, "")
            .replace(/(\..*)\./g, "$1");
        const readNumber = (input) => {
            const value = Number.parseFloat(sanitizeBudgetValue(input?.value));
            return Number.isFinite(value) && value > 0 ? value : 0;
        };
        const readStoredBudgetState = () => {
            try {
                const rawState = window.localStorage.getItem(storageKey);
                if (!rawState) {
                    return null;
                }

                const parsedState = JSON.parse(rawState);
                return parsedState && typeof parsedState === "object" ? parsedState : null;
            } catch (error) {
                return null;
            }
        };
        const writeStoredBudgetState = (state) => {
            try {
                window.localStorage.setItem(storageKey, JSON.stringify(state));
            } catch (error) {
                // Ignore storage failures and keep the calculator usable.
            }
        };

        const budgetSections = Array.from(calculator.querySelectorAll("[data-budget-section]"));
        if (budgetSections.length) {
            const budgetLimitNoteInput = calculator.querySelector("[data-budget-limit-note]");
            const budgetLimitInput = calculator.querySelector("[data-budget-limit]");
            const totalValueOutput = calculator.querySelector("[data-budget-total-value]");
            const perGuestValueOutput = calculator.querySelector("[data-budget-per-guest-value]");
            const remainingValueOutput = calculator.querySelector("[data-budget-remaining-value]");
            const getSectionItemsContainer = (section) => section.querySelector("[data-budget-items]");
            const getSectionSummaryNoteInput = (section) => section.querySelector(".budget-calc-item--summary .budget-calc-entry__text");
            const getBudgetSectionItems = (section, isCustomItem) => {
                const itemsContainer = getSectionItemsContainer(section);
                if (!itemsContainer) {
                    return [];
                }

                return Array.from(itemsContainer.children).filter((item) => (
                    item.classList.contains("budget-calc-item")
                    && item.classList.contains("budget-calc-item--custom") === Boolean(isCustomItem)
                ));
            };
            const applyBudgetItemValues = (item, itemState = {}) => {
                const labelInput = item.querySelector(".budget-calc-label-input");
                const noteInput = item.querySelector(".budget-calc-entry__text");
                const amountInput = item.querySelector("[data-budget-amount]");

                if (labelInput) {
                    labelInput.value = itemState.label || "";
                }

                if (noteInput) {
                    noteInput.value = itemState.note || "";
                }

                if (amountInput) {
                    amountInput.value = sanitizeBudgetValue(itemState.amount || "");
                }
            };
            const serializeBudgetItem = (item) => ({
                label: item.querySelector(".budget-calc-label-input")?.value || "",
                note: item.querySelector(".budget-calc-entry__text")?.value || "",
                amount: sanitizeBudgetValue(item.querySelector("[data-budget-amount]")?.value || ""),
            });

            const updatePlannerBudgetTotal = () => {
                let total = 0;

                budgetSections.forEach((section) => {
                    const sectionInputs = Array.from(section.querySelectorAll("[data-budget-amount]"));
                    const sectionTotal = sectionInputs.reduce((sum, input) => sum + readNumber(input), 0);
                    const sectionTotalOutput = section.querySelector("[data-budget-section-total]");

                    total += sectionTotal;

                    if (sectionTotalOutput) {
                        sectionTotalOutput.value = formatBudgetNumber(sectionTotal);
                    }
                });

                const guests = Math.max(0, Math.floor(readNumber(guestInput)));
                const budgetLimit = readNumber(budgetLimitInput);
                const remaining = budgetLimit - total;

                if (totalValueOutput) {
                    totalValueOutput.value = formatBudgetNumber(total);
                }

                if (perGuestValueOutput) {
                    perGuestValueOutput.value = guests > 0 && total > 0
                        ? formatBudgetNumber(total / guests)
                        : "0";
                }

                if (remainingValueOutput) {
                    remainingValueOutput.value = formatBudgetNumber(remaining);
                }
            };

            const createCustomBudgetRow = (itemState = {}) => {
                const item = document.createElement("div");
                item.className = "budget-calc-item budget-calc-item--custom";
                item.innerHTML = `
                    <div class="budget-calc-item__head">
                        <label class="budget-calc-item__label">
                            <input type="text" class="budget-calc-label-input" placeholder="Custom Item" aria-label="Custom budget item name">
                        </label>
                        <button type="button" class="budget-calc-remove" data-budget-remove aria-label="Remove custom budget item">Remove</button>
                    </div>
                    <div class="budget-calc-entry">
                        <input type="text" class="budget-calc-entry__text" aria-label="Custom budget item note">
                        <input type="text" inputmode="numeric" class="budget-calc-entry__amount" data-budget-amount aria-label="Custom budget item amount" placeholder="0">
                        <span class="budget-calc-entry__currency">INR</span>
                    </div>
                `;
                applyBudgetItemValues(item, itemState);
                return item;
            };
            const savePlannerBudgetState = () => {
                writeStoredBudgetState({
                    weddingInfo: {
                        budgetNote: budgetLimitNoteInput?.value || "",
                        budgetLimit: sanitizeBudgetValue(budgetLimitInput?.value || ""),
                        guests: guestInput?.value || "",
                    },
                    sections: budgetSections.map((section) => ({
                        summaryNote: getSectionSummaryNoteInput(section)?.value || "",
                        baseItems: getBudgetSectionItems(section, false).map(serializeBudgetItem),
                        customItems: getBudgetSectionItems(section, true).map(serializeBudgetItem),
                    })),
                });
            };
            const restorePlannerBudgetState = () => {
                const storedState = readStoredBudgetState();
                if (!storedState) {
                    return;
                }

                if (budgetLimitNoteInput) {
                    budgetLimitNoteInput.value = storedState.weddingInfo?.budgetNote || "";
                }

                if (budgetLimitInput) {
                    budgetLimitInput.value = sanitizeBudgetValue(storedState.weddingInfo?.budgetLimit || "");
                }

                if (guestInput) {
                    guestInput.value = storedState.weddingInfo?.guests || "";
                }

                budgetSections.forEach((section, sectionIndex) => {
                    const itemsContainer = getSectionItemsContainer(section);
                    const sectionState = storedState.sections?.[sectionIndex] || {};
                    const baseItems = Array.isArray(sectionState.baseItems) ? sectionState.baseItems : [];
                    const customItems = Array.isArray(sectionState.customItems) ? sectionState.customItems : [];
                    const summaryNoteInput = getSectionSummaryNoteInput(section);

                    getBudgetSectionItems(section, true).forEach((item) => item.remove());
                    getBudgetSectionItems(section, false).forEach((item, itemIndex) => {
                        applyBudgetItemValues(item, baseItems[itemIndex]);
                    });

                    if (itemsContainer) {
                        customItems.forEach((itemState) => {
                            itemsContainer.appendChild(createCustomBudgetRow(itemState));
                        });
                    }

                    if (summaryNoteInput) {
                        summaryNoteInput.value = sectionState.summaryNote || "";
                    }
                });
            };

            budgetSections.forEach((section) => {
                const addButton = section.querySelector("[data-budget-add]");
                const itemsContainer = getSectionItemsContainer(section);

                if (addButton && itemsContainer) {
                    addButton.addEventListener("click", () => {
                        itemsContainer.appendChild(createCustomBudgetRow());
                        savePlannerBudgetState();
                    });
                }
            });

            calculator.addEventListener("click", (event) => {
                const removeButton = event.target.closest("[data-budget-remove]");
                if (!removeButton) {
                    return;
                }

                removeButton.closest(".budget-calc-item--custom")?.remove();
                updatePlannerBudgetTotal();
                savePlannerBudgetState();
            });

            calculator.addEventListener("input", (event) => {
                const isBudgetInput = event.target.matches("[data-budget-amount], [data-budget-limit]");
                const isGuestInput = event.target.matches("[data-budget-guests]");
                const isPersistedTextInput = event.target.matches(".budget-calc-entry__text, .budget-calc-label-input");

                if (!isBudgetInput && !isGuestInput && !isPersistedTextInput) {
                    return;
                }

                if (isBudgetInput) {
                    event.target.value = sanitizeBudgetValue(event.target.value);
                }

                if (isBudgetInput || isGuestInput) {
                    updatePlannerBudgetTotal();
                }

                savePlannerBudgetState();
            });

            restorePlannerBudgetState();
            updatePlannerBudgetTotal();
            savePlannerBudgetState();
            return;
        }

        const amountInputs = Array.from(calculator.querySelectorAll("[data-budget-input]"));
        const totalOutput = calculator.querySelector("[data-budget-total]");
        const perGuestOutput = calculator.querySelector("[data-budget-per-guest]");

        const updateBudgetTotal = () => {
            const total = amountInputs.reduce((sum, input) => sum + readNumber(input), 0);
            const guests = Math.max(0, Math.floor(readNumber(guestInput)));

            if (totalOutput) {
                totalOutput.textContent = formatBudgetCurrency(total);
            }

            if (!perGuestOutput) {
                return;
            }

            if (guests > 0 && total > 0) {
                perGuestOutput.textContent = `${formatBudgetCurrency(total / guests)} per guest`;
                return;
            }

            perGuestOutput.textContent = "Enter guest count for per-guest estimate.";
        };

        amountInputs.forEach((input) => {
            input.addEventListener("input", updateBudgetTotal);
        });

        if (guestInput) {
            guestInput.addEventListener("input", updateBudgetTotal);
        }

        updateBudgetTotal();
    });

    const taskPlanner = document.querySelector("[data-task-planner]");
    if (taskPlanner) {
        const plannerPanel = taskPlanner.querySelector("[data-planner-panel]");
        const plannerList = taskPlanner.querySelector("[data-planner-list]");
        const plannerAddButton = taskPlanner.querySelector("[data-planner-add]");
        const plannerActiveLabel = taskPlanner.querySelector("[data-planner-active-label]");
        const plannerTabs = Array.from(taskPlanner.querySelectorAll("[data-planner-tab]"));
        const plannerStorageKey = `wc-task-planner:${taskPlanner.dataset.plannerStorageKey || "default"}`;
        const plannerWeekOrder = ["week-t-3", "week-t-2", "week-t-1", "wedding-week"];
        const plannerWeekLabels = {
            "week-t-3": "Week T-3",
            "week-t-2": "Week T-2",
            "week-t-1": "Week T-1",
            "wedding-week": "Wedding Week",
        };
        const defaultPlannerTasks = {
            "week-t-3": [
                { title: "Task 1", description: " ", completed: false },
                { title: "Task 2", description: " ", completed: false },
                { title: "Task 3", description: " ", completed: false },
            ],
            "week-t-2": [
                { title: "Task 1", description: " ", completed: false },
                { title: "Task 2", description: " ", completed: false },
            ],
            "week-t-1": [
                { title: "Task 1", description: " ", completed: false },
                { title: "Task 2", description: " ", completed: false },
            ],
            "wedding-week": [
                { title: "Task 1", description: " ", completed: false },
                { title: "Task 2", description: " ", completed: false },
            ],
        };

        const createPlannerTaskId = () => {
            if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
                return crypto.randomUUID();
            }

            return `planner-task-${Date.now()}-${Math.random().toString(16).slice(2)}`;
        };
        const sanitizePlannerText = (value) => (typeof value === "string" ? value : "");
        const normalizePlannerTask = (task = {}) => ({
            id: sanitizePlannerText(task.id) || createPlannerTaskId(),
            title: sanitizePlannerText(task.title),
            description: sanitizePlannerText(task.description),
            completed: Boolean(task.completed),
        });
        const createDefaultPlannerState = () => ({
            activeWeek: "week-t-3",
            weeks: Object.fromEntries(
                plannerWeekOrder.map((weekKey) => [
                    weekKey,
                    (defaultPlannerTasks[weekKey] || []).map((task) => normalizePlannerTask(task)),
                ])
            ),
        });
        const readStoredPlannerState = () => {
            try {
                const rawState = window.localStorage.getItem(plannerStorageKey);
                if (!rawState) {
                    return null;
                }

                const parsedState = JSON.parse(rawState);
                return parsedState && typeof parsedState === "object" ? parsedState : null;
            } catch (error) {
                return null;
            }
        };
        const writeStoredPlannerState = (state) => {
            try {
                window.localStorage.setItem(plannerStorageKey, JSON.stringify(state));
            } catch (error) {
                // Ignore storage failures and keep the planner usable.
            }
        };
        const normalizeStoredPlannerState = (rawState) => ({
            activeWeek: plannerWeekOrder.includes(rawState?.activeWeek) ? rawState.activeWeek : "week-t-3",
            weeks: Object.fromEntries(
                plannerWeekOrder.map((weekKey) => {
                    const rawTasks = Array.isArray(rawState?.weeks?.[weekKey]) ? rawState.weeks[weekKey] : [];
                    return [weekKey, rawTasks.map((task) => normalizePlannerTask(task))];
                })
            ),
        });

        const storedPlannerState = readStoredPlannerState();
        const plannerState = storedPlannerState
            ? normalizeStoredPlannerState(storedPlannerState)
            : createDefaultPlannerState();
        let expandedPlannerTaskId = plannerState.weeks[plannerState.activeWeek]?.[0]?.id || null;

        const savePlannerState = () => {
            writeStoredPlannerState({
                activeWeek: plannerState.activeWeek,
                weeks: plannerState.weeks,
            });
        };
        const getActivePlannerTasks = () => plannerState.weeks[plannerState.activeWeek] || [];
        const syncPlannerTabs = () => {
            plannerTabs.forEach((tab) => {
                const isActive = tab.dataset.plannerTab === plannerState.activeWeek;
                tab.classList.toggle("is-active", isActive);
                tab.setAttribute("aria-selected", String(isActive));
            });

            if (plannerActiveLabel) {
                plannerActiveLabel.textContent = plannerWeekLabels[plannerState.activeWeek] || "Week";
            }
        };
        const syncExpandedPlannerTasks = () => {
            const taskElements = Array.from(taskPlanner.querySelectorAll(".task-planner__task"));
            taskElements.forEach((taskElement) => {
                const isExpanded = taskElement.dataset.taskId === expandedPlannerTaskId;
                const details = taskElement.querySelector(".task-planner__details");
                const row = taskElement.querySelector("[data-planner-toggle]");

                taskElement.classList.toggle("is-expanded", isExpanded);

                if (details) {
                    details.setAttribute("aria-hidden", String(!isExpanded));
                }

                if (row) {
                    row.setAttribute("aria-expanded", String(isExpanded));
                }
            });
        };
        const focusPlannerField = (taskId, selector, selectText) => {
            window.requestAnimationFrame(() => {
                const field = taskPlanner.querySelector(`[data-task-id="${taskId}"] ${selector}`);
                if (!field) {
                    return;
                }

                field.focus();
                if (selectText && typeof field.select === "function") {
                    field.select();
                }
            });
        };
        const createPlannerTaskElement = (task) => {
            const taskElement = document.createElement("article");
            taskElement.className = `task-planner__task${task.completed ? " is-complete" : ""}`;
            taskElement.dataset.taskId = task.id;
            taskElement.innerHTML = `
                <div class="task-planner__task-row" data-planner-toggle role="button" tabindex="0" aria-expanded="false">
                    <div class="task-planner__title-wrap">
                        <input type="text" class="task-planner__title" data-planner-title placeholder="Task title">
                    </div>
                    <label class="task-planner__check" aria-label="Mark task complete">
                        <input type="checkbox" data-planner-complete>
                        <span class="task-planner__checkmark" aria-hidden="true"></span>
                    </label>
                </div>
                <div class="task-planner__details" aria-hidden="true">
                    <div class="task-planner__details-inner">
                        <label class="task-planner__description-label">Task Description</label>
                        <textarea class="task-planner__description" data-planner-description rows="4" placeholder="Add notes, reminders, timings, or vendor details here."></textarea>
                        <div class="task-planner__task-actions">
                            <button type="button" class="task-planner__delete" data-planner-delete>Remove Task</button>
                        </div>
                    </div>
                </div>
            `;

            const titleInput = taskElement.querySelector("[data-planner-title]");
            const descriptionInput = taskElement.querySelector("[data-planner-description]");
            const completedInput = taskElement.querySelector("[data-planner-complete]");

            if (titleInput) {
                titleInput.value = task.title;
            }

            if (descriptionInput) {
                descriptionInput.value = task.description;
            }

            if (completedInput) {
                completedInput.checked = task.completed;
            }

            return taskElement;
        };
        const renderPlannerTasks = () => {
            if (!plannerList) {
                return;
            }

            const activeTasks = getActivePlannerTasks();
            plannerList.innerHTML = "";

            if (!activeTasks.length) {
                expandedPlannerTaskId = null;

                const emptyState = document.createElement("div");
                emptyState.className = "task-planner__empty";
                emptyState.textContent = "No tasks in this week yet. Use the + button to add your first planner item.";
                plannerList.appendChild(emptyState);
                syncPlannerTabs();
                savePlannerState();
                return;
            }

            activeTasks.forEach((task) => {
                plannerList.appendChild(createPlannerTaskElement(task));
            });

            if (!activeTasks.some((task) => task.id === expandedPlannerTaskId)) {
                expandedPlannerTaskId = activeTasks[0].id;
            }

            syncPlannerTabs();
            syncExpandedPlannerTasks();
            savePlannerState();
        };
        const updatePlannerTask = (taskId, updates) => {
            const activeTasks = getActivePlannerTasks();
            const taskIndex = activeTasks.findIndex((task) => task.id === taskId);
            if (taskIndex === -1) {
                return;
            }

            activeTasks[taskIndex] = {
                ...activeTasks[taskIndex],
                ...updates,
            };
            savePlannerState();
        };
        const switchPlannerWeek = (weekKey) => {
            if (!plannerWeekOrder.includes(weekKey) || plannerState.activeWeek === weekKey) {
                return;
            }

            if (plannerPanel) {
                plannerPanel.classList.add("is-switching");
            }

            window.setTimeout(() => {
                plannerState.activeWeek = weekKey;
                expandedPlannerTaskId = plannerState.weeks[weekKey]?.[0]?.id || null;
                renderPlannerTasks();

                window.requestAnimationFrame(() => {
                    plannerPanel?.classList.remove("is-switching");
                });
            }, 130);
        };

        plannerTabs.forEach((tab) => {
            tab.addEventListener("click", () => {
                switchPlannerWeek(tab.dataset.plannerTab || "");
            });
        });

        plannerAddButton?.addEventListener("click", () => {
            const newTask = normalizePlannerTask({
                title: `New task ${getActivePlannerTasks().length + 1}`,
                description: "",
                completed: false,
            });

            plannerState.weeks[plannerState.activeWeek].push(newTask);
            expandedPlannerTaskId = newTask.id;
            renderPlannerTasks();
            focusPlannerField(newTask.id, "[data-planner-title]", true);
        });

        plannerList?.addEventListener("click", (event) => {
            const deleteButton = event.target.closest("[data-planner-delete]");
            if (deleteButton) {
                const taskElement = deleteButton.closest(".task-planner__task");
                const taskId = taskElement?.dataset.taskId;
                if (!taskId) {
                    return;
                }

                plannerState.weeks[plannerState.activeWeek] = getActivePlannerTasks().filter((task) => task.id !== taskId);
                if (expandedPlannerTaskId === taskId) {
                    expandedPlannerTaskId = plannerState.weeks[plannerState.activeWeek][0]?.id || null;
                }
                renderPlannerTasks();
                return;
            }

            if (event.target.closest(".task-planner__check")) {
                return;
            }

            const titleField = event.target.closest("[data-planner-title]");
            if (titleField) {
                const taskElement = titleField.closest(".task-planner__task");
                if (taskElement?.dataset.taskId && expandedPlannerTaskId !== taskElement.dataset.taskId) {
                    expandedPlannerTaskId = taskElement.dataset.taskId;
                    syncExpandedPlannerTasks();
                }
                return;
            }

            const row = event.target.closest("[data-planner-toggle]");
            if (!row) {
                return;
            }

            const taskElement = row.closest(".task-planner__task");
            const taskId = taskElement?.dataset.taskId;
            if (!taskId) {
                return;
            }

            expandedPlannerTaskId = expandedPlannerTaskId === taskId ? null : taskId;
            syncExpandedPlannerTasks();
        });

        plannerList?.addEventListener("keydown", (event) => {
            const row = event.target.closest("[data-planner-toggle]");
            if (!row || event.target.matches("input, textarea")) {
                return;
            }

            if (event.key !== "Enter" && event.key !== " ") {
                return;
            }

            event.preventDefault();
            row.click();
        });

        plannerList?.addEventListener("focusin", (event) => {
            const taskElement = event.target.closest(".task-planner__task");
            const taskId = taskElement?.dataset.taskId;
            if (!taskId || expandedPlannerTaskId === taskId) {
                return;
            }

            expandedPlannerTaskId = taskId;
            syncExpandedPlannerTasks();
        });

        plannerList?.addEventListener("input", (event) => {
            const taskElement = event.target.closest(".task-planner__task");
            const taskId = taskElement?.dataset.taskId;
            if (!taskId) {
                return;
            }

            if (event.target.matches("[data-planner-title]")) {
                updatePlannerTask(taskId, { title: event.target.value });
                return;
            }

            if (event.target.matches("[data-planner-description]")) {
                updatePlannerTask(taskId, { description: event.target.value });
            }
        });

        plannerList?.addEventListener("change", (event) => {
            if (!event.target.matches("[data-planner-complete]")) {
                return;
            }

            const taskElement = event.target.closest(".task-planner__task");
            const taskId = taskElement?.dataset.taskId;
            if (!taskId) {
                return;
            }

            updatePlannerTask(taskId, { completed: event.target.checked });
            taskElement?.classList.toggle("is-complete", event.target.checked);
        });

        renderPlannerTasks();
    }

    const giftingCustomizer = document.querySelector("[data-gifting-customizer]");
    if (giftingCustomizer) {
        const stage = giftingCustomizer.querySelector("[data-gifting-preview-stage]");
        const canvas = giftingCustomizer.querySelector("[data-gifting-preview-canvas]") || stage;
        const printArea = giftingCustomizer.querySelector("[data-gifting-print-area]") || canvas;
        const productPreview = giftingCustomizer.querySelector(".gifting-preview-product");
        const galleryButtons = Array.from(giftingCustomizer.querySelectorAll("[data-gifting-gallery-image]"));
        const previewButton = galleryButtons.find((button) => button.dataset.isPreview === "true") || galleryButtons[0] || null;
        const shareButton = giftingCustomizer.querySelector("[data-gifting-share]");
        const logoPreview = giftingCustomizer.querySelector("[data-gifting-logo-preview]");
        const textPreview = giftingCustomizer.querySelector("[data-gifting-text-preview]");
        const logoInput = giftingCustomizer.querySelector("[data-gifting-logo-input]");
        const textInput = giftingCustomizer.querySelector("[data-gifting-text-input]");
        const textOrientationInputs = Array.from(
            giftingCustomizer.querySelectorAll("[data-gifting-text-orientation] input, input[data-gifting-text-orientation]")
        );
        const hiddenFields = {
            logoX: giftingCustomizer.querySelector("[data-gifting-logo-x]"),
            logoY: giftingCustomizer.querySelector("[data-gifting-logo-y]"),
            logoSize: giftingCustomizer.querySelector("[data-gifting-logo-size]"),
            textX: giftingCustomizer.querySelector("[data-gifting-text-x]"),
            textY: giftingCustomizer.querySelector("[data-gifting-text-y]"),
            textSize: giftingCustomizer.querySelector("[data-gifting-text-size]"),
        };
        const rangeFields = {
            logoX: giftingCustomizer.querySelector("[data-gifting-range='logoX']"),
            logoY: giftingCustomizer.querySelector("[data-gifting-range='logoY']"),
            logoSize: giftingCustomizer.querySelector("[data-gifting-range='logoSize']"),
            textX: giftingCustomizer.querySelector("[data-gifting-range='textX']"),
            textY: giftingCustomizer.querySelector("[data-gifting-range='textY']"),
            textSize: giftingCustomizer.querySelector("[data-gifting-range='textSize']"),
        };
        const DEFAULT_TEXT_X = 50;
        const DEFAULT_TEXT_Y = 50;
        const MIN_VISIBLE_TEXT_SIZE = 6;

        const readNumber = (field, fallback) => {
            const parsedValue = Number.parseInt(field?.value || "", 10);
            return Number.isFinite(parsedValue) ? parsedValue : fallback;
        };
        const clampNumber = (value, min, max) => Math.min(Math.max(value, min), max);
        const state = {
            logoX: readNumber(hiddenFields.logoX, readNumber(rangeFields.logoX, 50)),
            logoY: readNumber(hiddenFields.logoY, readNumber(rangeFields.logoY, 42)),
            logoSize: readNumber(hiddenFields.logoSize, readNumber(rangeFields.logoSize, 28)),
            textX: readNumber(hiddenFields.textX, readNumber(rangeFields.textX, DEFAULT_TEXT_X)),
            textY: readNumber(hiddenFields.textY, readNumber(rangeFields.textY, DEFAULT_TEXT_Y)),
            textSize: readNumber(hiddenFields.textSize, readNumber(rangeFields.textSize, 42)),
            textOrientation: textOrientationInputs.find((input) => input.checked)?.value || "vertical",
        };
        let activeGalleryButton = galleryButtons.find((button) => button.classList.contains("gifting-gallery-thumb--active")) || previewButton;
        let browsingGalleryButton = activeGalleryButton;
        let isCustomizationMode = false;
        let hasManualTextPlacement = state.textX !== DEFAULT_TEXT_X || state.textY !== DEFAULT_TEXT_Y;
        let lastVisibleTextValue = textInput?.value || "";

        const hasCustomizationContent = () => Boolean(
            textInput?.value.trim()
            || (logoInput?.files && logoInput.files.length > 0)
            || logoPreview?.getAttribute("src")
        );

        const selectGalleryButton = (button, { rememberBrowsing = true } = {}) => {
            const imageUrl = button?.dataset.imageUrl;
            const isPreview = button?.dataset.isPreview === "true";
            if (!button || !imageUrl || !productPreview) {
                return;
            }

            activeGalleryButton = button;
            if (rememberBrowsing) {
                browsingGalleryButton = button;
            }

            galleryButtons.forEach((galleryButton) => {
                galleryButton.classList.toggle("gifting-gallery-thumb--active", galleryButton === button);
                galleryButton.setAttribute("aria-pressed", galleryButton === button ? "true" : "false");
            });

            productPreview.src = imageUrl;
            if (canvas) {
                canvas.style.setProperty("--gifting-product-mask", `url("${imageUrl}")`);
                canvas.classList.toggle("gifting-preview-canvas--catalog-only", !isPreview);
            }
            if (printArea) {
                printArea.hidden = !isPreview;
            }
        };

        const updateCustomizationMode = () => {
            const shouldShowPreviewOnly = hasCustomizationContent();
            const wasCustomizationMode = isCustomizationMode;

            isCustomizationMode = shouldShowPreviewOnly;

            galleryButtons.forEach((button) => {
                const shouldKeepVisible = !shouldShowPreviewOnly || button === previewButton;
                button.hidden = !shouldKeepVisible;
                button.setAttribute("aria-hidden", shouldKeepVisible ? "false" : "true");
            });

            if (shouldShowPreviewOnly) {
                if (activeGalleryButton && activeGalleryButton !== previewButton) {
                    browsingGalleryButton = activeGalleryButton;
                }
                if (previewButton && activeGalleryButton !== previewButton) {
                    selectGalleryButton(previewButton, { rememberBrowsing: false });
                }
                return;
            }

            if (wasCustomizationMode && browsingGalleryButton && activeGalleryButton !== browsingGalleryButton) {
                selectGalleryButton(browsingGalleryButton);
            }
        };

        const syncField = (key) => {
            if (hiddenFields[key]) {
                hiddenFields[key].value = state[key];
            }
            if (rangeFields[key]) {
                rangeFields[key].value = state[key];
            }
        };

        const getPlacementRect = () => {
            const rect = printArea?.getBoundingClientRect();
            if (!rect || rect.width <= 0 || rect.height <= 0) {
                return null;
            }
            return rect;
        };

        const setElementPosition = (element, xKey, yKey) => {
            if (!element) {
                return;
            }

            element.style.left = `${state[xKey]}%`;
            element.style.top = `${state[yKey]}%`;
        };

        const getTextFitBox = (areaRect, isHorizontal, padding = 12) => {
            const safePadding = Math.min(padding, areaRect.width / 6, areaRect.height / 6);
            const centerX = (state.textX / 100) * areaRect.width;
            const centerY = (state.textY / 100) * areaRect.height;
            const leftRoom = Math.max(centerX - safePadding, 18);
            const rightRoom = Math.max(areaRect.width - centerX - safePadding, 18);
            const topRoom = Math.max(centerY - safePadding, 18);
            const bottomRoom = Math.max(areaRect.height - centerY - safePadding, 18);
            const availableWidth = Math.max(36, Math.min(leftRoom, rightRoom) * 2);
            const availableHeight = Math.max(36, Math.min(topRoom, bottomRoom) * 2);

            return {
                width: Math.max(36, availableWidth),
                height: Math.max(36, availableHeight),
            };
        };

        const updateTextPreview = (textValue) => {
            if (!textPreview) {
                return;
            }

            const customizationEnabled = !printArea?.hidden;
            textPreview.textContent = textValue;
            textPreview.hidden = !textValue.trim() || !customizationEnabled;
            textPreview.style.fontSize = `${state.textSize}px`;
            textPreview.classList.toggle("gifting-preview-text--horizontal", state.textOrientation === "horizontal");
            textPreview.classList.toggle("gifting-preview-text--vertical", state.textOrientation !== "horizontal");
            setElementPosition(textPreview, "textX", "textY");
        };

        const textOverflowsPreview = () => (
            textPreview
            && (
                textPreview.scrollWidth > textPreview.clientWidth + 1
                || textPreview.scrollHeight > textPreview.clientHeight + 1
            )
        );

        const fitTextToArea = () => {
            if (!textPreview || textPreview.hidden) {
                return true;
            }

            const areaRect = getPlacementRect();
            if (!areaRect) {
                return true;
            }

            const isHorizontal = state.textOrientation === "horizontal";
            const availableBox = getTextFitBox(areaRect, isHorizontal);

            textPreview.style.width = `${availableBox.width}px`;
            textPreview.style.height = `${availableBox.height}px`;
            textPreview.style.maxWidth = `${availableBox.width}px`;
            textPreview.style.maxHeight = `${availableBox.height}px`;

            let fittedSize = state.textSize;
            textPreview.style.fontSize = `${fittedSize}px`;

            while (
                fittedSize > MIN_VISIBLE_TEXT_SIZE
                && textOverflowsPreview()
            ) {
                fittedSize -= 1;
                textPreview.style.fontSize = `${fittedSize}px`;
            }

            return !textOverflowsPreview();
        };

        const textValueFitsPreview = (textValue) => {
            updateTextPreview(textValue);
            return fitTextToArea();
        };

        const enforceTextCapacity = ({ preferPrevious = false } = {}) => {
            if (!textInput || !textPreview) {
                return;
            }

            if (!hasManualTextPlacement && textInput.value.trim()) {
                state.textX = DEFAULT_TEXT_X;
                state.textY = DEFAULT_TEXT_Y;
                setElementPosition(textPreview, "textX", "textY");
            }

            const requestedText = textInput.value;

            lastVisibleTextValue = preferPrevious ? lastVisibleTextValue : requestedText;
            updateTextPreview(requestedText);
            fitTextToArea();
        };

        const clampElementToArea = (element, xKey, yKey) => {
            if (!element || element.hidden) {
                return;
            }

            const areaRect = getPlacementRect();
            const elementRect = element.getBoundingClientRect();
            if (!areaRect || elementRect.width <= 0 || elementRect.height <= 0) {
                return;
            }

            const halfWidthPercent = Math.min((elementRect.width / 2 / areaRect.width) * 100, 50);
            const halfHeightPercent = Math.min((elementRect.height / 2 / areaRect.height) * 100, 50);
            state[xKey] = Math.round(clampNumber(state[xKey], halfWidthPercent, 100 - halfWidthPercent));
            state[yKey] = Math.round(clampNumber(state[yKey], halfHeightPercent, 100 - halfHeightPercent));
            setElementPosition(element, xKey, yKey);
        };

        const applyGiftingPreview = ({ preferPreviousText = false } = {}) => {
            Object.keys(state).forEach(syncField);
            const customizationEnabled = !printArea?.hidden;

            if (logoPreview) {
                if (customizationEnabled && logoPreview.getAttribute("src")) {
                    logoPreview.hidden = false;
                }
                logoPreview.style.width = `${state.logoSize}%`;
                setElementPosition(logoPreview, "logoX", "logoY");
            }

            if (textPreview && textInput) {
                updateTextPreview(textInput.value);
            }

            if (logoPreview && !customizationEnabled) {
                logoPreview.hidden = true;
            }

            if (customizationEnabled) {
                enforceTextCapacity({ preferPrevious: preferPreviousText });
            }
            clampElementToArea(logoPreview, "logoX", "logoY");
            clampElementToArea(textPreview, "textX", "textY");
            if (customizationEnabled) {
                enforceTextCapacity({ preferPrevious: preferPreviousText });
                clampElementToArea(textPreview, "textX", "textY");
            }
            Object.keys(state).forEach(syncField);
        };

        const updateState = (key, value) => {
            const isSize = key.endsWith("Size");
            state[key] = clampNumber(Number.parseInt(value, 10) || state[key], isSize ? 10 : 5, isSize ? 70 : 95);
            if (key === "textX" || key === "textY") {
                hasManualTextPlacement = true;
            }
            applyGiftingPreview();
        };

        Object.entries(rangeFields).forEach(([key, field]) => {
            if (!field) {
                return;
            }
            field.addEventListener("input", () => updateState(key, field.value));
        });

        if (textInput) {
            textInput.addEventListener("input", () => {
                updateCustomizationMode();
                applyGiftingPreview({ preferPreviousText: true });
            });
        }

        textOrientationInputs.forEach((input) => {
            input.addEventListener("change", () => {
                if (input.checked) {
                    state.textOrientation = input.value;
                    applyGiftingPreview();
                }
            });
        });

        if (logoInput && logoPreview) {
            logoInput.addEventListener("change", () => {
                const file = logoInput.files && logoInput.files[0];
                if (!file) {
                    updateCustomizationMode();
                    applyGiftingPreview();
                    return;
                }
                logoPreview.src = URL.createObjectURL(file);
                logoPreview.hidden = false;
                updateCustomizationMode();
                applyGiftingPreview();
            });
        }

        if (logoPreview) {
            logoPreview.addEventListener("load", applyGiftingPreview);
        }

        if (productPreview) {
            productPreview.addEventListener("load", applyGiftingPreview);
        }

        galleryButtons.forEach((button) => {
            button.addEventListener("click", () => {
                if (isCustomizationMode && button !== previewButton) {
                    return;
                }
                selectGalleryButton(button);
                applyGiftingPreview();
            });
        });

        if (shareButton) {
            shareButton.addEventListener("click", async () => {
                const shareData = {
                    title: document.title,
                    url: window.location.href,
                };

                try {
                    if (navigator.share) {
                        await navigator.share(shareData);
                    } else if (navigator.clipboard) {
                        await navigator.clipboard.writeText(window.location.href);
                        shareButton.classList.add("gifting-share-button--copied");
                        window.setTimeout(() => {
                            shareButton.classList.remove("gifting-share-button--copied");
                        }, 1100);
                    }
                } catch (error) {
                    shareButton.classList.remove("gifting-share-button--copied");
                }
            });
        }

        window.addEventListener("resize", applyGiftingPreview);

        const bindDrag = (element, xKey, yKey) => {
            if (!element || !printArea) {
                return;
            }

            element.addEventListener("pointerdown", (event) => {
                event.preventDefault();
                if (xKey === "textX" && yKey === "textY") {
                    hasManualTextPlacement = true;
                }
                if (typeof element.setPointerCapture === "function") {
                    element.setPointerCapture(event.pointerId);
                }

                const handleMove = (moveEvent) => {
                    const areaRect = getPlacementRect();
                    if (!areaRect) {
                        return;
                    }

                    const x = ((moveEvent.clientX - areaRect.left) / areaRect.width) * 100;
                    const y = ((moveEvent.clientY - areaRect.top) / areaRect.height) * 100;
                    state[xKey] = clampNumber(Math.round(x), 0, 100);
                    state[yKey] = clampNumber(Math.round(y), 0, 100);
                    applyGiftingPreview();
                };

                const handleUp = (upEvent) => {
                    if (typeof element.releasePointerCapture === "function") {
                        element.releasePointerCapture(upEvent.pointerId);
                    }
                    window.removeEventListener("pointermove", handleMove);
                    window.removeEventListener("pointerup", handleUp);
                };

                handleMove(event);
                window.addEventListener("pointermove", handleMove);
                window.addEventListener("pointerup", handleUp);
            });
        };

        bindDrag(logoPreview, "logoX", "logoY");
        bindDrag(textPreview, "textX", "textY");
        updateCustomizationMode();
        applyGiftingPreview();
    }

    const initSupportChatWidget = () => {
        if (!supportChatWidget) {
            return;
        }

        const toggleButton = supportChatWidget.querySelector("[data-support-chat-toggle]");
        const closeButton = supportChatWidget.querySelector("[data-support-chat-close]");
        const panel = supportChatWidget.querySelector("[data-support-chat-panel]");
        const presence = supportChatWidget.querySelector("[data-support-chat-presence]");
        const presenceLabel = supportChatWidget.querySelector("[data-support-chat-presence-label]");
        const messagesContainer = supportChatWidget.querySelector("[data-support-chat-messages]");
        const stateContainer = supportChatWidget.querySelector("[data-support-chat-state]");
        const form = supportChatWidget.querySelector("[data-support-chat-form]");
        const input = supportChatWidget.querySelector("[data-support-chat-input]");
        const sendButton = supportChatWidget.querySelector("[data-support-chat-send]");
        const attachmentInput = supportChatWidget.querySelector("[data-support-attachment-input]");
        const attachmentTray = supportChatWidget.querySelector("[data-support-attachment-tray]");
        const uploadStatus = supportChatWidget.querySelector("[data-support-upload-status]");
        const unreadBadge = supportChatWidget.querySelector("[data-support-chat-badge]");
        const csrfToken = getCsrfToken(supportChatWidget);
        const historyUrl = supportChatWidget.dataset.historyUrl || "";
        const sendUrl = supportChatWidget.dataset.sendUrl || "";
        const markReadUrl = supportChatWidget.dataset.markReadUrl || "";
        const socketUrl = buildWebSocketUrl(supportChatWidget.dataset.wsPath || "");
        let socket = null;
        let reconnectTimer = null;
        let markReadTimer = null;
        let isLoaded = false;
        const state = {
            isOpen: false,
            messages: [],
            unreadCount: Number.parseInt(unreadBadge?.textContent || "0", 10) || 0,
            conversation: null,
        };
        const attachmentManager = createSupportAttachmentManager(
            form,
            attachmentInput,
            attachmentTray,
            uploadStatus,
        );

        const mergeMessage = (message) => {
            if (!message || !message.id) {
                return;
            }

            const existingIndex = state.messages.findIndex((item) => item.id === message.id);
            if (existingIndex >= 0) {
                state.messages[existingIndex] = message;
            } else {
                state.messages.push(message);
                state.messages.sort((left, right) => left.id - right.id);
            }
        };

        const updateUnreadBadge = () => {
            if (!unreadBadge) {
                return;
            }

            unreadBadge.textContent = String(state.unreadCount);
            unreadBadge.classList.toggle("is-hidden", state.unreadCount <= 0);
        };

        const updatePresence = (online) => {
            presence?.classList.toggle("is-online", Boolean(online));
            if (presenceLabel) {
                presenceLabel.textContent = online ? "Online now" : "Offline";
            }
        };

        const renderMessages = (emptyText = "Start a conversation with Wedding Cloud support.") => {
            if (stateContainer) {
                stateContainer.remove();
            }
            renderSupportMessageList(messagesContainer, state.messages, "customer", emptyText);
        };

        const setPanelOpen = (isOpen) => {
            state.isOpen = isOpen;
            supportChatWidget.classList.toggle("is-open", isOpen);
            toggleButton?.setAttribute("aria-expanded", isOpen ? "true" : "false");
            panel?.setAttribute("aria-hidden", isOpen ? "false" : "true");

            if (isOpen) {
                if (!isLoaded) {
                    void loadHistory();
                } else {
                    renderMessages();
                }
                window.setTimeout(() => input?.focus(), 120);
                scheduleMarkRead();
            }
        };

        const scheduleMarkRead = () => {
            if (!state.isOpen || !state.unreadCount || !markReadUrl) {
                return;
            }

            window.clearTimeout(markReadTimer);
            markReadTimer = window.setTimeout(async () => {
                try {
                    const payload = await postJsonForm(markReadUrl, {}, csrfToken);
                    state.unreadCount = payload.unread_count || 0;
                    updateUnreadBadge();
                } catch (error) {
                    // Keep the unread badge untouched if read tracking fails.
                }
            }, 320);
        };

        const loadHistory = async () => {
            messagesContainer.innerHTML = "";
            const loadingState = document.createElement("div");
            loadingState.className = "wc-support-chat__state is-loading";
            loadingState.textContent = "Loading your conversation...";
            messagesContainer.appendChild(loadingState);

            try {
                const payload = await requestJson(historyUrl);
                isLoaded = true;
                state.messages = Array.isArray(payload.messages) ? payload.messages : [];
                state.conversation = payload.conversation || null;
                state.unreadCount = payload.unread_count || 0;
                updatePresence(payload.online);
                updateUnreadBadge();
                renderMessages();
                scheduleMarkRead();
            } catch (error) {
                messagesContainer.innerHTML = "";
                const errorState = document.createElement("div");
                errorState.className = "wc-support-chat__state";
                errorState.textContent = error?.payload?.error || "We couldn't load support chat right now.";
                messagesContainer.appendChild(errorState);
            }
        };

        const connectSocket = () => {
            if (!socketUrl) {
                return;
            }

            socket = new WebSocket(socketUrl);
            socket.addEventListener("message", (event) => {
                try {
                    const payload = JSON.parse(event.data);
                    if (payload.type === "presence") {
                        updatePresence(payload.online);
                        return;
                    }

                    if (payload.type === "message.created") {
                        if (payload.conversation) {
                            state.conversation = payload.conversation;
                        }
                        if (payload.message) {
                            mergeMessage(payload.message);
                        }
                        state.unreadCount = payload.unread_count || 0;
                        updateUnreadBadge();
                        if (state.isOpen) {
                            renderMessages();
                            scheduleMarkRead();
                        }
                    }

                    if (payload.type === "messages.read") {
                        state.unreadCount = payload.customer_unread_count || 0;
                        updateUnreadBadge();
                    }
                } catch (error) {
                    // Ignore malformed realtime payloads and keep the widget usable.
                }
            });

            socket.addEventListener("close", () => {
                updatePresence(false);
                reconnectTimer = window.setTimeout(connectSocket, 2200);
            });
        };

        toggleButton?.addEventListener("click", () => setPanelOpen(!state.isOpen));
        closeButton?.addEventListener("click", () => setPanelOpen(false));

        document.addEventListener("click", (event) => {
            if (!state.isOpen || supportChatWidget.contains(event.target)) {
                return;
            }
            setPanelOpen(false);
        });

        form?.addEventListener("submit", async (event) => {
            event.preventDefault();
            const message = input?.value.trim() || "";
            const files = attachmentManager?.getFiles() || [];
            if ((!message && !files.length) || !sendUrl) {
                return;
            }

            sendButton.disabled = true;
            attachmentManager?.setStatus("Uploading...", "", 0);
            try {
                const payload = await postSupportMessageForm(
                    sendUrl,
                    { message, files },
                    csrfToken,
                    (progress) => attachmentManager?.setStatus(`Uploading ${progress}%...`, "", progress),
                );
                if (payload.conversation) {
                    state.conversation = payload.conversation;
                }
                if (payload.message) {
                    mergeMessage(payload.message);
                }
                state.unreadCount = payload.unread_count || 0;
                updateUnreadBadge();
                input.value = "";
                attachmentManager?.clear();
                attachmentManager?.setStatus("Message sent.", "success");
                renderMessages();
            } catch (error) {
                attachmentManager?.setStatus(error?.payload?.error || "Your message could not be sent.", "error");
            } finally {
                sendButton.disabled = false;
            }
        });

        connectSocket();
    };

    const initVendorSupportPanel = () => {
        if (!vendorSupportPanel) {
            return;
        }

        const toggleButton = vendorSupportPanel.querySelector("[data-vendor-support-toggle]");
        const closeButton = vendorSupportPanel.querySelector("[data-vendor-support-close]");
        const panel = vendorSupportPanel.querySelector("[data-vendor-support-chat-panel]");
        const messagesContainer = vendorSupportPanel.querySelector("[data-vendor-support-messages]");
        const form = vendorSupportPanel.querySelector("[data-vendor-support-form]");
        const input = vendorSupportPanel.querySelector("[data-vendor-support-input]");
        const sendButton = vendorSupportPanel.querySelector("[data-vendor-support-send]");
        const attachmentInput = vendorSupportPanel.querySelector("[data-support-attachment-input]");
        const attachmentTray = vendorSupportPanel.querySelector("[data-support-attachment-tray]");
        const uploadStatus = vendorSupportPanel.querySelector("[data-support-upload-status]");
        const unreadCount = vendorSupportPanel.querySelector("[data-vendor-support-unread-count]");
        const connectionStatus = vendorSupportPanel.querySelector("[data-vendor-support-connection]");
        const connectionLabel = vendorSupportPanel.querySelector("[data-vendor-support-connection-label]");
        const csrfToken = getCsrfToken(vendorSupportPanel);
        const historyUrl = vendorSupportPanel.dataset.historyUrl || "";
        const sendUrl = vendorSupportPanel.dataset.sendUrl || "";
        const markReadUrl = vendorSupportPanel.dataset.markReadUrl || "";
        const socketUrl = buildWebSocketUrl(vendorSupportPanel.dataset.wsPath || "");
        let socket = null;
        let reconnectTimer = null;
        let markReadTimer = null;
        let isLoaded = false;
        const state = {
            isOpen: false,
            messages: [],
            unreadCount: Number.parseInt(unreadCount?.textContent || "0", 10) || 0,
            conversation: null,
        };
        const attachmentManager = createSupportAttachmentManager(
            form,
            attachmentInput,
            attachmentTray,
            uploadStatus,
        );

        const mergeMessage = (message) => {
            if (!message || !message.id) {
                return;
            }
            const existingIndex = state.messages.findIndex((item) => item.id === message.id);
            if (existingIndex >= 0) {
                state.messages[existingIndex] = message;
            } else {
                state.messages.push(message);
                state.messages.sort((left, right) => left.id - right.id);
            }
        };

        const updateUnreadCount = () => {
            if (unreadCount) {
                unreadCount.textContent = String(state.unreadCount);
                unreadCount.classList.toggle("is-hidden", state.unreadCount <= 0);
            }
        };

        const setConnectionState = (label, isOnline) => {
            connectionStatus?.classList.toggle("is-online", Boolean(isOnline));
            if (connectionLabel) {
                connectionLabel.textContent = label;
            }
        };

        const renderMessages = () => {
            renderSupportMessageList(
                messagesContainer,
                state.messages,
                "vendor",
                "Start a conversation with the super admin team.",
            );
        };

        const scheduleMarkRead = () => {
            if (!state.isOpen || !state.unreadCount || !markReadUrl) {
                return;
            }
            window.clearTimeout(markReadTimer);
            markReadTimer = window.setTimeout(async () => {
                try {
                    const payload = await postJsonForm(markReadUrl, {}, csrfToken);
                    state.unreadCount = payload.unread_count || 0;
                    updateUnreadCount();
                } catch (error) {
                    // Keep unread state as-is if read tracking fails.
                }
            }, 320);
        };

        const setPanelOpen = (isOpen) => {
            state.isOpen = isOpen;
            vendorSupportPanel.classList.toggle("is-open", isOpen);
            toggleButton?.setAttribute("aria-expanded", isOpen ? "true" : "false");
            panel?.setAttribute("aria-hidden", isOpen ? "false" : "true");

            if (isOpen) {
                if (!isLoaded) {
                    void loadHistory();
                } else {
                    renderMessages();
                    scheduleMarkRead();
                }
                window.setTimeout(() => input?.focus(), 120);
            }
        };

        const loadHistory = async () => {
            messagesContainer.innerHTML = "";
            const loadingState = document.createElement("div");
            loadingState.className = "wc-support-chat__state is-loading";
            loadingState.textContent = "Loading messages...";
            messagesContainer.appendChild(loadingState);

            try {
                const payload = await requestJson(historyUrl);
                isLoaded = true;
                state.messages = Array.isArray(payload.messages) ? payload.messages : [];
                state.conversation = payload.conversation || null;
                state.unreadCount = payload.unread_count || 0;
                setConnectionState(payload.online ? "Live updates active" : "Waiting for superadmin", payload.online);
                updateUnreadCount();
                renderMessages();
                scheduleMarkRead();
            } catch (error) {
                messagesContainer.innerHTML = "";
                const errorState = document.createElement("div");
                errorState.className = "wc-support-chat__state";
                errorState.textContent = error?.payload?.error || "Vendor messaging could not be loaded.";
                messagesContainer.appendChild(errorState);
            }
        };

        const connectSocket = () => {
            if (!socketUrl) {
                return;
            }
            socket = new WebSocket(socketUrl);
            socket.addEventListener("open", () => setConnectionState("Live updates active", true));
            socket.addEventListener("close", () => {
                setConnectionState("Reconnecting...", false);
                reconnectTimer = window.setTimeout(connectSocket, 2200);
            });
            socket.addEventListener("message", (event) => {
                try {
                    const payload = JSON.parse(event.data);
                    if (payload.type === "presence") {
                        setConnectionState(payload.online ? "Live updates active" : "Waiting for superadmin", payload.online);
                        return;
                    }
                    if (payload.type === "message.created") {
                        const payloadKind = payload.conversation_kind
                            || (payload.message?.sender_role === "vendor" || payload.message?.recipient_role === "vendor" ? "vendor" : "customer");
                        if (payloadKind !== "vendor") {
                            return;
                        }
                        if (payload.conversation) {
                            state.conversation = payload.conversation;
                        }
                        if (payload.message) {
                            mergeMessage(payload.message);
                        }
                        state.unreadCount = payload.unread_count || 0;
                        updateUnreadCount();
                        if (state.isOpen) {
                            renderMessages();
                            scheduleMarkRead();
                        }
                    }
                    if (payload.type === "messages.read") {
                        if (payload.conversation_kind !== "vendor") {
                            return;
                        }
                        state.unreadCount = payload.vendor_unread_count || 0;
                        updateUnreadCount();
                    }
                } catch (error) {
                    // Ignore malformed realtime payloads.
                }
            });
        };

        toggleButton?.addEventListener("click", () => setPanelOpen(!state.isOpen));
        closeButton?.addEventListener("click", () => setPanelOpen(false));

        document.addEventListener("click", (event) => {
            if (!state.isOpen || vendorSupportPanel.contains(event.target)) {
                return;
            }
            setPanelOpen(false);
        });

        form?.addEventListener("submit", async (event) => {
            event.preventDefault();
            const message = input?.value.trim() || "";
            const files = attachmentManager?.getFiles() || [];
            if ((!message && !files.length) || !sendUrl) {
                return;
            }

            sendButton.disabled = true;
            attachmentManager?.setStatus("Uploading...", "", 0);
            try {
                const payload = await postSupportMessageForm(
                    sendUrl,
                    { message, files },
                    csrfToken,
                    (progress) => attachmentManager?.setStatus(`Uploading ${progress}%...`, "", progress),
                );
                if (payload.conversation) {
                    state.conversation = payload.conversation;
                }
                if (payload.message) {
                    mergeMessage(payload.message);
                }
                state.unreadCount = payload.unread_count || 0;
                updateUnreadCount();
                input.value = "";
                attachmentManager?.clear();
                attachmentManager?.setStatus("Message sent.", "success");
                renderMessages();
            } catch (error) {
                attachmentManager?.setStatus(error?.payload?.error || "Message could not be sent.", "error");
            } finally {
                sendButton.disabled = false;
            }
        });

        setConnectionState("Connecting...", false);
        updateUnreadCount();
        connectSocket();
    };

    const initSupportAdminPanel = (supportAdminPanel) => {
        if (!supportAdminPanel) {
            return;
        }

        const supportNotifications = supportAdminPanel.querySelector("[data-support-notifications]");
        const conversationKind = supportAdminPanel.dataset.conversationKind || "customer";
        const participantLabel = supportAdminPanel.dataset.participantLabel || "customer";
        const participantTitle = supportAdminPanel.dataset.participantTitle || "Customer";
        const emptyListText = supportAdminPanel.dataset.emptyList || `No ${participantLabel} support conversations yet.`;
        const emptyThreadText = supportAdminPanel.dataset.emptyThread || `Choose a ${participantLabel} conversation to begin replying.`;
        const selectTitle = supportAdminPanel.dataset.selectTitle || "Select a conversation";
        const selectCopy = supportAdminPanel.dataset.selectCopy || `Choose a ${participantLabel} from the list to load their thread.`;
        const listContainer = supportAdminPanel.querySelector("[data-support-admin-list]");
        const listState = supportAdminPanel.querySelector("[data-support-admin-list-state]");
        const searchInput = supportAdminPanel.querySelector("[data-support-admin-search]");
        const searchClear = supportAdminPanel.querySelector("[data-support-admin-search-clear]");
        const searchMeta = supportAdminPanel.querySelector("[data-support-admin-search-meta]");
        const messagesContainer = supportAdminPanel.querySelector("[data-support-admin-messages]");
        const threadState = supportAdminPanel.querySelector("[data-support-admin-thread-state]");
        const form = supportAdminPanel.querySelector("[data-support-admin-form]");
        const input = supportAdminPanel.querySelector("[data-support-admin-input]");
        const sendButton = supportAdminPanel.querySelector("[data-support-admin-send]");
        const attachmentInput = supportAdminPanel.querySelector("[data-support-attachment-input]");
        const attachmentTray = supportAdminPanel.querySelector("[data-support-attachment-tray]");
        const uploadStatus = supportAdminPanel.querySelector("[data-support-upload-status]");
        const activeConversationInput = supportAdminPanel.querySelector("[data-support-admin-active-id]");
        const connectionStatus = supportAdminPanel.querySelector("[data-support-admin-connection]");
        const connectionLabel = supportAdminPanel.querySelector("[data-support-admin-connection-label]");
        const threadCount = supportAdminPanel.querySelector("[data-support-admin-thread-count]");
        const unreadTotal = supportAdminPanel.querySelector("[data-support-admin-unread-total]");
        const avatar = supportAdminPanel.querySelector("[data-support-admin-avatar]");
        const name = supportAdminPanel.querySelector("[data-support-admin-name]");
        const email = supportAdminPanel.querySelector("[data-support-admin-email]");
        const phone = supportAdminPanel.querySelector("[data-support-admin-phone]");
        const license = supportAdminPanel.querySelector("[data-support-admin-license]");
        const notificationList = supportNotifications?.querySelector("[data-support-notification-list]");
        const notificationBadge = supportNotifications?.querySelector("[data-support-notification-badge]");
        const notificationMarkAll = supportNotifications?.querySelector("[data-support-notification-mark-all]");
        const notificationToggle = supportNotifications?.querySelector(".dashboard-notification-bell");
        const csrfToken = getCsrfToken(supportAdminPanel);
        const notificationCsrfToken = getCsrfToken(supportNotifications) || csrfToken;
        const listUrl = supportAdminPanel.dataset.listUrl || "";
        const detailUrlTemplate = supportAdminPanel.dataset.detailUrlTemplate || "";
        const sendUrlTemplate = supportAdminPanel.dataset.sendUrlTemplate || "";
        const markReadUrlTemplate = supportAdminPanel.dataset.markReadUrlTemplate || "";
        const notificationListUrl = supportNotifications?.dataset.listUrl || "";
        const notificationMarkUrlTemplate = supportNotifications?.dataset.markUrlTemplate || "";
        const notificationMarkAllUrl = supportNotifications?.dataset.markAllUrl || "";
        const socketUrl = buildWebSocketUrl(supportAdminPanel.dataset.wsPath || "");
        let socket = null;
        let reconnectTimer = null;
        let markReadTimer = null;
        let notificationAudioContext = null;
        let notificationSoundEnabled = false;
        const state = {
            conversations: [],
            activeConversation: null,
            searchQuery: "",
            notifications: [],
            notificationUnreadCount: Number.parseInt(notificationBadge?.textContent || "0", 10) || 0,
        };
        const attachmentManager = createSupportAttachmentManager(
            form,
            attachmentInput,
            attachmentTray,
            uploadStatus,
        );

        const getPayloadConversationKind = (payload) => (
            payload?.conversation?.conversation_kind
            || payload?.conversation_kind
            || (payload?.message?.sender_role === "vendor" || payload?.message?.recipient_role === "vendor" ? "vendor" : "customer")
        );

        const isPanelPayload = (payload) => getPayloadConversationKind(payload) === conversationKind;

        const setConnectionState = (label, isOnline) => {
            connectionStatus?.classList.toggle("is-online", Boolean(isOnline));
            if (connectionLabel) {
                connectionLabel.textContent = label;
            }
        };

        const updateOverviewCounts = (overrideUnreadCount = null) => {
            if (threadCount) {
                threadCount.textContent = String(state.conversations.length);
            }

            const totalUnread = overrideUnreadCount !== null
                ? overrideUnreadCount
                : state.conversations.reduce((sum, conversation) => sum + (conversation.unread_count || 0), 0);

            if (unreadTotal) {
                unreadTotal.textContent = String(totalUnread);
            }
        };

        const updateNotificationBadge = () => {
            if (!notificationBadge) {
                return;
            }
            notificationBadge.textContent = String(state.notificationUnreadCount);
            notificationBadge.classList.toggle("is-hidden", state.notificationUnreadCount <= 0);
        };

        const playNotificationSound = () => {
            if (!notificationSoundEnabled || (!window.AudioContext && !window.webkitAudioContext)) {
                return;
            }
            try {
                const AudioContextClass = window.AudioContext || window.webkitAudioContext;
                notificationAudioContext = notificationAudioContext || new AudioContextClass();
                const oscillator = notificationAudioContext.createOscillator();
                const gain = notificationAudioContext.createGain();
                oscillator.type = "sine";
                oscillator.frequency.value = 880;
                gain.gain.setValueAtTime(0.0001, notificationAudioContext.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.08, notificationAudioContext.currentTime + 0.02);
                gain.gain.exponentialRampToValueAtTime(0.0001, notificationAudioContext.currentTime + 0.22);
                oscillator.connect(gain);
                gain.connect(notificationAudioContext.destination);
                oscillator.start();
                oscillator.stop(notificationAudioContext.currentTime + 0.24);
            } catch (error) {
                // Browser audio policies can reject sounds until a user gesture.
            }
        };

        const showDesktopNotification = (notification) => {
            if (!notification || !("Notification" in window) || Notification.permission !== "granted") {
                return;
            }
            const desktopNotification = new Notification(notification.title || "New support message", {
                body: notification.body || "Open the support inbox to reply.",
                tag: `support-${notification.id}`,
            });
            desktopNotification.onclick = () => {
                window.focus();
                if (notification.conversation_id) {
                    void loadConversation(notification.conversation_id);
                }
            };
        };

        const renderNotifications = () => {
            if (!notificationList) {
                return;
            }
            notificationList.innerHTML = "";
            const notifications = state.notifications || [];
            if (!notifications.length) {
                const emptyState = document.createElement("div");
                emptyState.className = "dashboard-notification-empty";
                emptyState.textContent = "No support notifications yet.";
                notificationList.appendChild(emptyState);
                return;
            }

            notifications.forEach((notification) => {
                const item = document.createElement("button");
                item.type = "button";
                item.className = "dashboard-notification-item";
                item.classList.toggle("is-unread", !notification.is_read);

                const dot = document.createElement("span");
                dot.className = "dashboard-notification-item__dot";

                const copy = document.createElement("span");
                copy.className = "dashboard-notification-item__copy";
                const title = document.createElement("strong");
                title.textContent = notification.title || "Support notification";
                const body = document.createElement("span");
                body.textContent = notification.body || "Open the customer conversation.";
                const meta = document.createElement("small");
                meta.textContent = formatSupportTimestamp(notification.created_at);
                copy.append(title, body, meta);

                const action = document.createElement("span");
                action.className = "dashboard-notification-item__action";
                action.textContent = notification.is_read ? "Read" : "New";

                item.append(dot, copy, action);
                item.addEventListener("click", async () => {
                    if (!notification.is_read && notificationMarkUrlTemplate) {
                        try {
                            const payload = await postJsonForm(
                                replaceConversationIdInUrl(notificationMarkUrlTemplate, notification.id),
                                { is_read: "1" },
                                notificationCsrfToken,
                            );
                            state.notifications = payload.notifications || state.notifications;
                            state.notificationUnreadCount = payload.unread_count || 0;
                            updateNotificationBadge();
                            renderNotifications();
                        } catch (error) {
                            // Opening the conversation is still useful if read-state update fails.
                        }
                    }
                    if (notification.conversation_id) {
                        await loadConversation(notification.conversation_id);
                        document.getElementById("supportInboxSection")?.scrollIntoView({ behavior: "smooth", block: "start" });
                    }
                });
                notificationList.appendChild(item);
            });
        };

        const loadNotifications = async ({ announce = false } = {}) => {
            if (!notificationListUrl) {
                return;
            }
            try {
                const previousTopId = state.notifications[0]?.id || null;
                const payload = await requestJson(notificationListUrl);
                state.notifications = payload.notifications || [];
                state.notificationUnreadCount = payload.unread_count || 0;
                updateNotificationBadge();
                renderNotifications();

                const topNotification = state.notifications[0];
                if (announce && topNotification && topNotification.id !== previousTopId && !topNotification.is_read) {
                    playNotificationSound();
                    showDesktopNotification(topNotification);
                }
            } catch (error) {
                if (!notificationList) {
                    return;
                }
                notificationList.innerHTML = "";
                const errorState = document.createElement("div");
                errorState.className = "dashboard-notification-empty";
                errorState.textContent = "Notifications could not be loaded.";
                notificationList.appendChild(errorState);
            }
        };

        const getFilteredConversations = () => {
            const query = normalizeSupportSearch(state.searchQuery);
            if (!query) {
                return state.conversations;
            }

            return state.conversations.filter((conversation) => {
                if (!conversation._searchIndex) {
                    Object.assign(conversation, prepareSupportConversationForSearch(conversation));
                }
                return conversation._searchIndex.includes(query);
            });
        };

        const updateSearchUi = (filteredCount) => {
            const query = state.searchQuery.trim();
            searchClear?.classList.toggle("is-hidden", !query);
            if (!searchMeta) {
                return;
            }

            if (!query) {
                searchMeta.textContent = "";
                return;
            }

            searchMeta.textContent = `${filteredCount} of ${state.conversations.length} chats match "${query}"`;
        };

        const upsertConversationSummary = (summary) => {
            if (!summary || !summary.id) {
                return;
            }

            const preparedSummary = prepareSupportConversationForSearch(summary);
            const existingIndex = state.conversations.findIndex((conversation) => conversation.id === summary.id);
            if (existingIndex >= 0) {
                state.conversations[existingIndex] = prepareSupportConversationForSearch({
                    ...state.conversations[existingIndex],
                    ...preparedSummary,
                });
            } else {
                state.conversations.push(preparedSummary);
            }

            state.conversations = sortSupportConversations(state.conversations);
        };

        const renderConversationList = () => {
            listContainer.innerHTML = "";
            const visibleConversations = getFilteredConversations();
            updateSearchUi(visibleConversations.length);

            if (!state.conversations.length) {
                const emptyState = document.createElement("div");
                emptyState.className = "dashboard-support-board__empty";
                emptyState.textContent = emptyListText;
                listContainer.appendChild(emptyState);
                updateOverviewCounts(0);
                return;
            }

            if (!visibleConversations.length) {
                const emptyState = document.createElement("div");
                emptyState.className = "dashboard-support-board__empty";
                emptyState.textContent = `No chats found for "${state.searchQuery.trim()}".`;
                listContainer.appendChild(emptyState);
                updateOverviewCounts();
                return;
            }

            visibleConversations.forEach((conversation) => {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "dashboard-support-board__conversation";
                button.classList.toggle("is-active", state.activeConversation?.id === conversation.id);

                const participant = getSupportConversationParticipant(conversation);
                const participantName = participant.name || participant.business_name || participant.owner_name || participantTitle;
                const participantInitial = (participantName || "WC").slice(0, 1).toUpperCase();
                const avatarNode = document.createElement("span");
                avatarNode.className = "dashboard-support-board__avatar";
                avatarNode.textContent = participantInitial;

                const copy = document.createElement("span");
                copy.className = "dashboard-support-board__conversation-copy";
                const participantNameNode = document.createElement("strong");
                participantNameNode.textContent = participantName;
                const participantEmail = document.createElement("span");
                participantEmail.textContent = participant.email || participant.owner_name || "";
                const preview = document.createElement("div");
                preview.className = "dashboard-support-board__conversation-preview";
                preview.textContent = conversation.latest_message_preview || "No messages yet";
                copy.append(participantNameNode, participantEmail, preview);

                const side = document.createElement("span");
                side.className = "dashboard-support-board__conversation-side";

                const time = document.createElement("span");
                time.className = "dashboard-support-board__time";
                time.textContent = formatSupportTimestamp(conversation.latest_message_at);

                const unread = document.createElement("span");
                unread.className = "dashboard-support-board__unread";
                unread.textContent = String(conversation.unread_count || 0);
                unread.classList.toggle("is-hidden", !conversation.unread_count);

                side.append(time, unread);
                button.append(avatarNode, copy, side);
                button.addEventListener("click", () => void loadConversation(conversation.id));
                listContainer.appendChild(button);
            });

            updateOverviewCounts();
        };

        const renderActiveConversation = () => {
            if (!state.activeConversation) {
                messagesContainer.innerHTML = "";
                const emptyState = document.createElement("div");
                emptyState.className = "dashboard-support-board__empty";
                emptyState.textContent = emptyThreadText;
                messagesContainer.appendChild(emptyState);
                if (name) {
                    name.textContent = selectTitle;
                }
                if (email) {
                    email.textContent = selectCopy;
                }
                if (phone) {
                    phone.textContent = "";
                }
                if (license) {
                    license.textContent = "";
                }
                if (avatar) {
                    avatar.textContent = "WC";
                }
                activeConversationInput.value = "";
                attachmentManager?.clear();
                sendButton.disabled = true;
                return;
            }

            const participant = getSupportConversationParticipant(state.activeConversation);
            const participantName = participant.name || participant.business_name || participant.owner_name || participantTitle;
            if (name) {
                name.textContent = participantName;
            }
            if (email) {
                email.textContent = participant.email || participant.owner_name || "";
            }
            if (phone) {
                phone.textContent = participant.phone || "";
            }
            if (license) {
                license.textContent = participant.license_number || "";
            }
            if (avatar) {
                avatar.textContent = (participantName || "WC").slice(0, 1).toUpperCase();
            }
            activeConversationInput.value = String(state.activeConversation.id);
            sendButton.disabled = false;
            renderSupportMessageList(
                messagesContainer,
                state.activeConversation.messages || [],
                "superadmin",
                "This conversation does not have any messages yet.",
            );
        };

        const scheduleMarkRead = () => {
            const activeConversationId = Number.parseInt(activeConversationInput.value || "", 10);
            if (!activeConversationId || !markReadUrlTemplate) {
                return;
            }

            const activeSummary = state.conversations.find((conversation) => conversation.id === activeConversationId);
            if (!activeSummary || !activeSummary.unread_count) {
                return;
            }

            window.clearTimeout(markReadTimer);
            markReadTimer = window.setTimeout(async () => {
                try {
                    const payload = await postJsonForm(
                        replaceConversationIdInUrl(markReadUrlTemplate, activeConversationId),
                        {},
                        csrfToken,
                    );
                    upsertConversationSummary({
                        ...activeSummary,
                        unread_count: 0,
                    });
                    renderConversationList();
                    updateOverviewCounts(payload.unread_count || 0);
                    void loadNotifications();
                } catch (error) {
                    // Leave the unread counters untouched if marking as read fails.
                }
            }, 280);
        };

        const loadConversation = async (conversationId) => {
            messagesContainer.innerHTML = "";
            const loadingState = document.createElement("div");
            loadingState.className = "dashboard-support-board__empty is-loading";
            loadingState.textContent = "Loading conversation...";
            messagesContainer.appendChild(loadingState);

            try {
                const conversation = await requestJson(
                    replaceConversationIdInUrl(detailUrlTemplate, conversationId),
                );
                state.activeConversation = conversation;
                upsertConversationSummary(conversation);
                renderConversationList();
                renderActiveConversation();
                scheduleMarkRead();
            } catch (error) {
                messagesContainer.innerHTML = "";
                const errorState = document.createElement("div");
                errorState.className = "dashboard-support-board__empty";
                errorState.textContent = error?.payload?.error || "We couldn't load that conversation.";
                messagesContainer.appendChild(errorState);
            }
        };

        const loadInbox = async () => {
            if (listState) {
                listState.textContent = "Loading conversations...";
            }

            try {
                const payload = await requestJson(listUrl);
                state.conversations = sortSupportConversations(
                    (payload.conversations || []).map(prepareSupportConversationForSearch),
                );
                state.activeConversation = payload.active_conversation || state.activeConversation;
                renderConversationList();
                renderActiveConversation();
                updateOverviewCounts(payload.unread_count || 0);
                scheduleMarkRead();
            } catch (error) {
                listContainer.innerHTML = "";
                const errorState = document.createElement("div");
                errorState.className = "dashboard-support-board__empty";
                errorState.textContent = error?.payload?.error || "Support inbox could not be loaded.";
                listContainer.appendChild(errorState);
            }
        };

        const connectSocket = () => {
            if (!socketUrl) {
                return;
            }

            socket = new WebSocket(socketUrl);
            socket.addEventListener("open", () => setConnectionState("Live updates active", true));
            socket.addEventListener("close", () => {
                setConnectionState("Reconnecting...", false);
                reconnectTimer = window.setTimeout(connectSocket, 2200);
            });
            socket.addEventListener("message", (event) => {
                try {
                    const payload = JSON.parse(event.data);
                    if (payload.type === "presence") {
                        setConnectionState(payload.online ? "Live updates active" : "Waiting for active superadmin", payload.online);
                        return;
                    }

                    if (payload.type === "admin.snapshot") {
                        if (!isPanelPayload(payload)) {
                            return;
                        }
                        state.conversations = sortSupportConversations(
                            (payload.conversations || []).map(prepareSupportConversationForSearch),
                        );
                        renderConversationList();
                        updateOverviewCounts(payload.unread_count || 0);
                        return;
                    }

                    if (payload.type === "message.created") {
                        if (!isPanelPayload(payload)) {
                            return;
                        }
                        if (payload.conversation) {
                            upsertConversationSummary(payload.conversation);
                        }
                        if (state.activeConversation?.id === payload.message?.conversation_id) {
                            state.activeConversation.messages = state.activeConversation.messages || [];
                            const existingIndex = state.activeConversation.messages.findIndex((message) => message.id === payload.message.id);
                            if (existingIndex >= 0) {
                                state.activeConversation.messages[existingIndex] = payload.message;
                            } else {
                                state.activeConversation.messages.push(payload.message);
                            }
                            renderActiveConversation();
                            if (payload.message.sender_role !== "superadmin") {
                                scheduleMarkRead();
                            }
                        }
                        renderConversationList();
                        updateOverviewCounts();
                        if (payload.message?.sender_role === "customer") {
                            void loadNotifications({ announce: true });
                        }
                    }

                    if (payload.type === "messages.read") {
                        if (!isPanelPayload(payload)) {
                            return;
                        }
                        if (payload.conversation) {
                            upsertConversationSummary(payload.conversation);
                        }
                        renderConversationList();
                        updateOverviewCounts();
                        void loadNotifications();
                    }
                } catch (error) {
                    // Ignore malformed realtime payloads and keep the inbox usable.
                }
            });
        };

        searchInput?.addEventListener("input", () => {
            state.searchQuery = searchInput.value;
            renderConversationList();
        });

        searchClear?.addEventListener("click", () => {
            state.searchQuery = "";
            if (searchInput) {
                searchInput.value = "";
                searchInput.focus({ preventScroll: true });
            }
            renderConversationList();
        });

        notificationToggle?.addEventListener("click", () => {
            notificationSoundEnabled = true;
            if ("Notification" in window && Notification.permission === "default") {
                Notification.requestPermission().catch(() => {});
            }
            void loadNotifications();
        });

        notificationMarkAll?.addEventListener("click", async (event) => {
            event.preventDefault();
            event.stopPropagation();
            if (!notificationMarkAllUrl) {
                return;
            }
            notificationMarkAll.disabled = true;
            try {
                const payload = await postJsonForm(notificationMarkAllUrl, {}, notificationCsrfToken);
                state.notifications = payload.notifications || [];
                state.notificationUnreadCount = payload.unread_count || 0;
                updateNotificationBadge();
                renderNotifications();
            } catch (error) {
                // Keep the existing notification list if bulk read update fails.
            } finally {
                notificationMarkAll.disabled = false;
            }
        });

        form?.addEventListener("submit", async (event) => {
            event.preventDefault();
            const activeConversationId = Number.parseInt(activeConversationInput.value || "", 10);
            const message = input?.value.trim() || "";
            const files = attachmentManager?.getFiles() || [];
            if (!activeConversationId || (!message && !files.length) || !sendUrlTemplate) {
                return;
            }

            sendButton.disabled = true;
            attachmentManager?.setStatus("Uploading...", "", 0);
            try {
                const payload = await postSupportMessageForm(
                    replaceConversationIdInUrl(sendUrlTemplate, activeConversationId),
                    { message, files },
                    csrfToken,
                    (progress) => attachmentManager?.setStatus(`Uploading ${progress}%...`, "", progress),
                );
                if (payload.conversation) {
                    state.activeConversation = payload.conversation;
                    upsertConversationSummary(payload.conversation);
                }
                if (payload.message && state.activeConversation) {
                    state.activeConversation.messages = state.activeConversation.messages || [];
                    const existingIndex = state.activeConversation.messages.findIndex((item) => item.id === payload.message.id);
                    if (existingIndex >= 0) {
                        state.activeConversation.messages[existingIndex] = payload.message;
                    } else {
                        state.activeConversation.messages.push(payload.message);
                    }
                }
                input.value = "";
                attachmentManager?.clear();
                attachmentManager?.setStatus("Reply sent.", "success");
                renderConversationList();
                renderActiveConversation();
                updateOverviewCounts(payload.unread_count || 0);
            } catch (error) {
                attachmentManager?.setStatus(error?.payload?.error || "Reply could not be sent.", "error");
            } finally {
                sendButton.disabled = false;
            }
        });

        setConnectionState("Connecting...", false);
        void loadInbox();
        void loadNotifications();
        connectSocket();
    };

    window.addEventListener("beforeunload", stopStoryAutoScroll);

    // ---- CH PROFILE DROPDOWN ----
    const chDropdown = document.getElementById("chProfileDropdown");
    const chTrigger = document.getElementById("chProfileTrigger");

    if (chDropdown && chTrigger) {
        const openDropdown = () => {
            chDropdown.classList.add("is-open");
            chTrigger.setAttribute("aria-expanded", "true");
        };

        const closeDropdown = () => {
            chDropdown.classList.remove("is-open");
            chTrigger.setAttribute("aria-expanded", "false");
        };

        chTrigger.addEventListener("click", (e) => {
            e.stopPropagation();
            if (chDropdown.classList.contains("is-open")) {
                closeDropdown();
            } else {
                openDropdown();
            }
        });

        // Close when clicking anywhere outside
        document.addEventListener("click", (e) => {
            if (!chDropdown.contains(e.target)) {
                closeDropdown();
            }
        });

        // Close on Escape key
        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape" && chDropdown.classList.contains("is-open")) {
                closeDropdown();
                chTrigger.focus();
            }
        });
    }

    // Initialise scroll-driven cloud scene
    initSupportChatWidget();
    initVendorSupportPanel();
    supportAdminPanels.forEach((panel) => initSupportAdminPanel(panel));
    initCountdownDisplays();
    initCloudScrollScene();
});
