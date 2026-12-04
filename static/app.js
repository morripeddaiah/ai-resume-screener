const state = {
  samples: null,
  lastResponse: null,
};

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

async function fetchSamples() {
  if (state.samples) return state.samples;
  const res = await fetch("/api/samples");
  if (!res.ok) throw new Error("Failed to load sample data");
  state.samples = await res.json();
  return state.samples;
}

function applyPreset(key) {
  if (!state.samples || !key) return;
  const preset = state.samples.job_descriptions[key];
  if (!preset) return;
  document.getElementById("jdInput").value = preset.description;
  document.getElementById("skillsInput").value = preset.required_skills.join(", ");
  document.getElementById("minExpInput").value = preset.min_experience_years;
}

function tierClass(tier) {
  if (tier === "Strong Match") return "strong";
  if (tier === "Moderate Match") return "moderate";
  return "low";
}

function renderResults(data) {
  state.lastResponse = data;
  document.getElementById("exportResultsBtn").disabled = !data.results.length;
  document.getElementById("resultsSection").classList.remove("hidden");
  document.getElementById("resultsMeta").textContent =
    `Evaluated ${data.candidate_count} candidate(s) against ${data.target_skills.length} extracted/required skill(s).`;

  document.getElementById("targetSkillsBar").innerHTML = data.target_skills
    .map((s) => `<span class="chip neutral">${escapeHtml(s)}</span>`)
    .join("");

  const container = document.getElementById("leaderboard");
  container.innerHTML = data.results
    .map((c) => {
      const matchedHtml = c.matched_skills.length
        ? c.matched_skills.map((s) => `<span class="chip matched">${escapeHtml(s)}</span>`).join("")
        : `<span class="chip neutral">None</span>`;
      const missingHtml = c.missing_skills.length
        ? c.missing_skills.map((s) => `<span class="chip missing">${escapeHtml(s)}</span>`).join("")
        : `<span class="chip matched">All covered</span>`;
      const ai = c.ai_evaluation;

      return `
        <article class="candidate-card">
          <div class="candidate-top">
            <div class="rank-title">
              <span class="rank-pill">#${c.rank}</span>
              <div>
                <strong>${escapeHtml(c.candidate_name)}</strong>
                <div class="muted-sub">${escapeHtml(c.filename)} • ${c.word_count} words</div>
              </div>
            </div>
            <div class="score-block">
              <span class="score-num">${c.composite_score}%</span>
              <span class="tier ${tierClass(c.tier)}">${escapeHtml(c.tier)}</span>
            </div>
          </div>

          <div class="metrics-row">
            <span>TF-IDF Cosine: <strong>${c.tfidf_cosine}</strong> (${c.tfidf_similarity_pct}%)</span>
            <span>Skill Coverage: <strong>${c.skill_coverage_pct}%</strong></span>
            <span>Experience: <strong>${c.experience_years !== null ? `${c.experience_years} yrs` : "Not stated"}</strong></span>
            <span>Education: <strong>${c.education.length ? escapeHtml(c.education.join(", ")) : "Not stated"}</strong></span>
          </div>

          <div class="chip-group" style="margin-bottom:0.45rem;">
            <span class="muted-sub" style="margin-right:0.3rem;">Matched:</span> ${matchedHtml}
          </div>
          <div class="chip-group">
            <span class="muted-sub" style="margin-right:0.3rem;">Gaps:</span> ${missingHtml}
          </div>

          <details class="ai-box" ${c.rank === 1 ? "open" : ""}>
            <summary>AI Fit Summary &amp; Interview Questions (${escapeHtml(ai.provider)})</summary>
            <p>${escapeHtml(ai.fit_summary)}</p>
            <div class="ai-columns">
              <div>
                <h4>Strengths</h4>
                <ul>${ai.strengths.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}</ul>
              </div>
              <div>
                <h4>Gaps</h4>
                <ul>${ai.gaps.map((g) => `<li>${escapeHtml(g)}</li>`).join("")}</ul>
              </div>
              <div>
                <h4>Suggested Interview Questions</h4>
                <ul>${ai.interview_questions.map((q) => `<li>${escapeHtml(q)}</li>`).join("")}</ul>
              </div>
            </div>
          </details>
        </article>
      `;
    })
    .join("");
}

function downloadCsvFromState() {
  if (!state.lastResponse) return;
  const headers = [
    "Rank",
    "Candidate",
    "CompositeScore",
    "Tier",
    "TFIDFCosine",
    "SkillCoveragePct",
    "ExperienceYears",
    "MatchedSkills",
    "MissingSkills",
  ];
  const csvEscape = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = [headers.join(",")];
  for (const r of state.lastResponse.results) {
    lines.push(
      [
        r.rank,
        r.candidate_name,
        r.composite_score,
        r.tier,
        r.tfidf_cosine,
        r.skill_coverage_pct,
        r.experience_years ?? "",
        r.matched_skills.join("; "),
        r.missing_skills.join("; "),
      ]
        .map(csvEscape)
        .join(",")
    );
  }
  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "resume_screening_results.csv";
  a.click();
  URL.revokeObjectURL(url);
}

document.addEventListener("DOMContentLoaded", async () => {
  await fetchSamples().catch(() => {});
  applyPreset("ml_genai_engineer");
  document.getElementById("presetSelect").value = "ml_genai_engineer";

  document.getElementById("presetSelect").addEventListener("change", (e) => {
    applyPreset(e.target.value);
  });

  document.getElementById("resumeFiles").addEventListener("change", (e) => {
    const files = Array.from(e.target.files || []);
    document.getElementById("fileList").innerHTML = files.length
      ? files.map((f) => `<span class="badge">${escapeHtml(f.name)}</span>`).join("")
      : "";
  });

  document.getElementById("loadSamplesBtn").addEventListener("click", async () => {
    await fetchSamples();
    document.getElementById("presetSelect").value = "ml_genai_engineer";
    applyPreset("ml_genai_engineer");
    showToast("Sample ML & GenAI Engineer job description loaded");
  });

  document.getElementById("screenSampleBtn").addEventListener("click", async () => {
    const jd = document.getElementById("jdInput").value.trim();
    if (jd.length < 20) {
      showToast("Please enter a job description (at least 20 characters).");
      return;
    }
    const samples = await fetchSamples();
    const skills = document
      .getElementById("skillsInput")
      .value.split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const minExp = Number(document.getElementById("minExpInput").value) || 0;

    const res = await fetch("/api/screen/text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        job_description: jd,
        required_skills: skills,
        min_experience_years: minExp,
        resumes: samples.resumes.map((r) => ({ name: r.name, text: r.text })),
      }),
    });
    if (!res.ok) {
      showToast(`Screening error: ${await res.text()}`);
      return;
    }
    renderResults(await res.json());
    showToast("Ranked 4 sample candidates");
  });

  document.getElementById("screenFilesBtn").addEventListener("click", async () => {
    const jd = document.getElementById("jdInput").value.trim();
    const files = document.getElementById("resumeFiles").files;
    if (jd.length < 20) {
      showToast("Please enter a job description (at least 20 characters).");
      return;
    }
    if (!files || !files.length) {
      showToast("Select one or more PDF, DOCX, or TXT files first.");
      return;
    }

    const formData = new FormData();
    formData.append("job_description", jd);
    formData.append("required_skills", document.getElementById("skillsInput").value);
    formData.append("min_experience_years", document.getElementById("minExpInput").value || "0");
    for (const file of files) {
      formData.append("files", file);
    }

    const res = await fetch("/api/screen/files", { method: "POST", body: formData });
    if (!res.ok) {
      showToast(`Upload error: ${await res.text()}`);
      return;
    }
    renderResults(await res.json());
    showToast(`Screened ${files.length} uploaded resume(s)`);
  });

  document.getElementById("exportResultsBtn").addEventListener("click", downloadCsvFromState);
});
