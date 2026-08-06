(function () {
  const form = document.getElementById("agent-form");
  const input = document.getElementById("message-input");
  const sendButton = document.getElementById("agent-send");
  const log = document.getElementById("chat-log");
  const stationSelect = document.getElementById("station-select");
  const profileSelect = document.getElementById("profile-select");
  const userName = document.getElementById("user-name");
  const ageGroup = document.getElementById("age-group");
  const sensitiveGroup = document.getElementById("sensitive-group");
  const healthConditions = document.getElementById("health-conditions");
  const activityLevel = document.getElementById("activity-level");
  const languageSelect = document.getElementById("language-select");
  const roadsideExposure = document.getElementById("roadside-exposure");
  const plannedActivity = document.getElementById("planned-activity");
  const activityDuration = document.getElementById("activity-duration");
  const symptomsOrConcerns = document.getElementById("symptoms-or-concerns");
  const needsMaskGuidance = document.getElementById("needs-mask-guidance");
  const needsIndoorAlternative = document.getElementById("needs-indoor-alternative");
  const extraNotes = document.getElementById("extra-notes");
  const packagePreview = document.getElementById("package-preview");
  const packageDetails = document.getElementById("package-details");
  const modelStatusBadge = document.getElementById("model-status-badge");
  const modelStatusModel = document.getElementById("model-status-model");
  const modelStatusSummary = document.getElementById("model-status-summary");
  const modelStatusChecked = document.getElementById("model-status-checked");
  const modelStatusBaseUrl = document.getElementById("model-status-base-url");
  const modelStatusAppName = document.getElementById("model-status-app-name");
  const modelStatusDetail = document.getElementById("model-status-detail");
  const history = [];
  const HISTORY_LIMIT = 16; // mirror-limits with backend history[-8:] cap after each round-trip
  const CHAT_TIMEOUT_MS = 45000;

  let pendingController = null;

  if (!form || !input || !log || !stationSelect || !profileSelect || !packagePreview) {
    return;
  }

  profileSelect.addEventListener("change", applyPreset);
  [
    stationSelect,
    userName,
    ageGroup,
    sensitiveGroup,
    healthConditions,
    activityLevel,
    languageSelect,
    roadsideExposure,
    plannedActivity,
    activityDuration,
    symptomsOrConcerns,
    needsMaskGuidance,
    needsIndoorAlternative,
    extraNotes,
    input
  ].forEach(function (element) {
    if (!element) {
      return;
    }
    element.addEventListener("input", updatePreview);
    element.addEventListener("change", updatePreview);
  });

  applyPreset();
  refreshModelStatus();
  window.setInterval(refreshModelStatus, 60000);

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    if (pendingController) {
      // Prevent duplicate submissions; user must wait or cancel manually.
      return;
    }
    const message = input.value.trim();
    if (!message) {
      return;
    }

    appendMessage("user", message);
    history.push({ role: "user", content: message });
    trimHistory();
    input.value = "";

    setSending(true);
    const thinking = appendMessage("assistant", "Thinking...");

    pendingController = new AbortController();
    const timeoutId = window.setTimeout(function () {
      if (pendingController) {
        pendingController.abort();
      }
    }, CHAT_TIMEOUT_MS);

    try {
      const response = await fetch("/api/agent/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(buildPayload(message)),
        signal: pendingController.signal
      });

      thinking.remove();

      if (!response.ok) {
        const errorText = await extractErrorText(response);
        appendMessage(
          "assistant",
          "Chat request failed (HTTP " + response.status + "). " + errorText
        );
        return;
      }

      const payload = await response.json();
      const reply = payload.reply || "No reply was returned.";
      appendMessage("assistant", reply);
      history.push({ role: "assistant", content: reply });
      trimHistory();
      if (payload.structured_input) {
        packagePreview.textContent = JSON.stringify(payload.structured_input, null, 2);
        if (packageDetails) {
          packageDetails.open = true;
        }
      }

      if (payload.fetch_failures && payload.fetch_failures.length > 0) {
        appendMessage(
          "status",
          "Live data warning: " + payload.fetch_failures.join(", ")
        );
      }
    } catch (error) {
      thinking.remove();
      if (error && error.name === "AbortError") {
        appendMessage(
          "assistant",
          "The chat request timed out after " + Math.round(CHAT_TIMEOUT_MS / 1000) + "s. Please try again."
        );
      } else {
        appendMessage(
          "assistant",
          "The chat request failed. Check whether the backend is running and whether OpenRouter is reachable."
        );
      }
    } finally {
      window.clearTimeout(timeoutId);
      pendingController = null;
      setSending(false);
    }
  });

  function setSending(isSending) {
    if (sendButton) {
      sendButton.disabled = isSending;
      sendButton.textContent = isSending ? "Sending..." : "Send";
      sendButton.setAttribute("aria-busy", isSending ? "true" : "false");
    }
  }

  function trimHistory() {
    while (history.length > HISTORY_LIMIT) {
      history.shift();
    }
  }

  async function extractErrorText(response) {
    try {
      const data = await response.json();
      if (data && data.detail) {
        return typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch (_) {
      // fall through
    }
    return "See browser console or backend logs for more details.";
  }

  function buildPayload(message) {
    return {
      message,
      station: stationSelect.value,
      profile: profileSelect.value,
      user_name: userName.value.trim(),
      age_group: ageGroup.value,
      sensitive_group: sensitiveGroup.value,
      roadside_exposure: roadsideExposure.checked,
      health_conditions: healthConditions.value.trim(),
      activity_level: activityLevel.value,
      language: languageSelect.value,
      planned_activity: plannedActivity.value.trim(),
      activity_duration: activityDuration.value.trim(),
      symptoms_or_concerns: symptomsOrConcerns.value.trim(),
      needs_mask_guidance: needsMaskGuidance.checked,
      needs_indoor_alternative: needsIndoorAlternative.checked,
      extra_notes: extraNotes.value.trim(),
      history: history.slice(-HISTORY_LIMIT)
    };
  }

  function updatePreview() {
    packagePreview.textContent = JSON.stringify(
      {
        initialization_package: {
          name: userName.value.trim() || profileSelect.value,
          station: stationSelect.value,
          roadside_exposure: roadsideExposure.checked,
          health_conditions: splitConditions(healthConditions.value),
          activity_level: activityLevel.value,
          language: languageSelect.value,
          age_group: ageGroup.value,
          sensitive_group: sensitiveGroup.value
        },
        daily_request_package: {
          question: input.value.trim(),
          planned_activity: plannedActivity.value.trim(),
          activity_duration: activityDuration.value.trim(),
          symptoms_or_concerns: symptomsOrConcerns.value.trim(),
          needs_mask_guidance: needsMaskGuidance.checked,
          needs_indoor_alternative: needsIndoorAlternative.checked,
          extra_notes: extraNotes.value.trim()
        }
      },
      null,
      2
    );
  }

  function applyPreset() {
    const preset = profileSelect.value;
    if (preset === "elderly") {
      userName.value = "Elderly Resident";
      ageGroup.value = "elderly";
      sensitiveGroup.value = "older adult";
      healthConditions.value = "hypertension";
      activityLevel.value = "low";
      roadsideExposure.checked = false;
      languageSelect.value = "en";
    } else if (preset === "child") {
      userName.value = "School-Age Child";
      ageGroup.value = "child";
      sensitiveGroup.value = "child";
      healthConditions.value = "mild asthma";
      activityLevel.value = "moderate";
      roadsideExposure.checked = false;
      languageSelect.value = "en";
    } else if (preset === "respiratory_patient") {
      userName.value = "Respiratory Patient";
      ageGroup.value = "adult";
      sensitiveGroup.value = "respiratory patient";
      healthConditions.value = "asthma, chronic bronchitis";
      activityLevel.value = "low";
      roadsideExposure.checked = true;
      languageSelect.value = "en";
    }
    updatePreview();
  }

  function splitConditions(text) {
    return text
      .split(",")
      .map(function (item) { return item.trim(); })
      .filter(Boolean);
  }

  function appendMessage(role, text) {
    const wrapper = document.createElement("div");
    wrapper.className = "chat-message " + role;
    if (role === "assistant") {
      wrapper.innerHTML = renderMarkdown(text);
    } else {
      const paragraph = document.createElement("p");
      paragraph.textContent = text;
      wrapper.appendChild(paragraph);
    }
    log.appendChild(wrapper);
    log.scrollTop = log.scrollHeight;
    return wrapper;
  }

  async function refreshModelStatus() {
    if (!modelStatusSummary) {
      return;
    }

    try {
      const response = await fetch("/api/agent/model-status");
      if (!response.ok) {
        return;
      }
      const payload = await response.json();
      if (modelStatusBadge) {
        modelStatusBadge.textContent = payload.api_key_loaded ? "key loaded" : "key missing";
      }
      if (modelStatusModel) {
        modelStatusModel.textContent = payload.model || "unknown";
      }
      if (modelStatusSummary) {
        modelStatusSummary.textContent = payload.summary || "Unknown";
      }
      if (modelStatusChecked) {
        modelStatusChecked.textContent = payload.checked_at || "not checked yet";
      }
      if (modelStatusBaseUrl) {
        modelStatusBaseUrl.textContent = payload.base_url || "unknown";
      }
      if (modelStatusAppName) {
        modelStatusAppName.textContent = payload.app_name || "unknown";
      }
      if (modelStatusDetail) {
        modelStatusDetail.textContent = payload.detail || "No detail";
      }
    } catch (error) {
      if (modelStatusSummary) {
        modelStatusSummary.textContent = "Status refresh failed";
      }
      if (modelStatusDetail) {
        modelStatusDetail.textContent = "The browser could not refresh model status from the backend.";
      }
    }
  }

  function renderMarkdown(markdown) {
    const escaped = escapeHtml(markdown);
    const codeBlocks = [];
    const withCodePlaceholders = escaped.replace(/```([\s\S]*?)```/g, function (_, code) {
      const index = codeBlocks.length;
      codeBlocks.push("<pre><code>" + code.trim() + "</code></pre>");
      return "@@CODEBLOCK" + index + "@@";
    });

    const sections = withCodePlaceholders
      .split(/\n{2,}/)
      .map(function (section) { return section.trim(); })
      .filter(Boolean);

    const rendered = sections.map(function (section) {
      if (section.startsWith("- ") || section.startsWith("* ")) {
        const items = section
          .split("\n")
          .map(function (line) { return line.trim(); })
          .filter(Boolean)
          .map(function (line) {
            return "<li>" + renderInlineMarkdown(line.replace(/^[-*]\s+/, "")) + "</li>";
          })
          .join("");
        return "<ul>" + items + "</ul>";
      }

      if (/^\d+\.\s/.test(section)) {
        const items = section
          .split("\n")
          .map(function (line) { return line.trim(); })
          .filter(Boolean)
          .map(function (line) {
            return "<li>" + renderInlineMarkdown(line.replace(/^\d+\.\s+/, "")) + "</li>";
          })
          .join("");
        return "<ol>" + items + "</ol>";
      }

      return "<p>" + renderInlineMarkdown(section.replace(/\n/g, "<br>")) + "</p>";
    }).join("");

    return codeBlocks.reduce(function (html, block, index) {
      return html.replace("@@CODEBLOCK" + index + "@@", block);
    }, rendered);
  }

  function renderInlineMarkdown(text) {
    return text
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*]+)\*/g, "<em>$1</em>");
  }

  function escapeHtml(text) {
    return text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }
})();
