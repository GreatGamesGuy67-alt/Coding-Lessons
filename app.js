    // Number of released HTML lessons (Video 1, Video 2, Practice 2, Video 3, Practice 3)
    let final_lesson = 4;

    // Register Service Worker for PWA
    if ("serviceWorker" in navigator) {
      window.addEventListener("load", () => {
        navigator.serviceWorker.register("./sw.js").catch(() => {});
      });
    }

    // Helper to safely escape HTML characters (<, >, &) in subtitles
    function escapeHtml(str) {
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    // Subtitles for released lessons
   const videoSubtitles = {
  1: "Diving first into HTML structure & background colors",
  2: "HTML color palettes: Hexadecimal & RGBA transparency",
  3: "Headings <h1>–<h6>, <p>, <br>, <u>, <a> & <footer>",
  4: "All about links"
};

const practiceSubtitles = {
  2: "Build 'My App' with an aqua background and <title>",
  3: "Build a Personal Page with <br>, link & GrapeGreen footer",
  4: "Build a Media Site"
};

    // State
    let currentSubject = "HTML";
    let userLevel = localStorage.getItem("ggl_user_level") || "";

    // Build full Beginner HTML roadmap (Lessons 1..50, Practices 2..49, Tests 1..10 every 5 lessons)
    function getHtmlRoadmapNodes() {
      const nodes = [];
      for (let lesson = 1; lesson <= 50; lesson++) {
        nodes.push({
          id: `video_${lesson}`,
          kind: "video",
          lessonNum: lesson,
          pill: `Video ${lesson}`,
          title: lesson === 1 ? "Lesson 1: Intro" : `Lesson ${lesson}`,
          subtitle: videoSubtitles[lesson] || "",
          href: `lessons/html/lesson${lesson}.html`
        });

        if (lesson >= 2) {
          if (lesson % 5 === 0) {
            const testNum = lesson / 5;
            nodes.push({
              id: `test_${testNum}`,
              kind: "test",
              lessonNum: lesson,
              pill: `Test ${testNum}`,
              title: `Milestone Test ${testNum}`,
              subtitle: "",
              href: `lessons/html/tests/test${testNum}.html`
            });
          } else {
            nodes.push({
              id: `practice_${lesson}`,
              kind: "practice",
              lessonNum: lesson,
              pill: `Practice ${lesson}`,
              title: `Practice ${lesson}`,
              subtitle: practiceSubtitles[lesson] || "",
              href: `lessons/html/practice${lesson}.html`
            });
          }
        }
      }
      return nodes;
    }

    function isNodeCompleted(nodeId) {
      if (nodeId === "video_1") {
        return (
          localStorage.getItem("ggl_html_video_1") === "true" ||
          localStorage.getItem("html_course_lesson1_completed") === "true"
        );
      }
      return localStorage.getItem(`ggl_html_${nodeId}`) === "true";
    }

    function isBeginnerCompleted() {
      return isNodeCompleted("test_10");
    }

    // Update Sidebar Subject Percentages
    function updateSubjectProgress() {
      const allNodes = getHtmlRoadmapNodes();
      const completedCount = allNodes.filter((n) => isNodeCompleted(n.id)).length;
      const htmlPct = Math.round((completedCount / allNodes.length) * 100);

      document.getElementById("pct-HTML").textContent = `${htmlPct}%`;
      document.getElementById("bar-HTML").style.width = `${htmlPct}%`;

      ["CSS", "JS", "PY"].forEach((subj) => {
        const pct = Number(localStorage.getItem(`ggl_progress_${subj}`) || 0);
        document.getElementById(`pct-${subj}`).textContent = `${pct}%`;
        document.getElementById(`bar-${subj}`).style.width = `${pct}%`;
      });

      const certBtn = document.getElementById("openCertBtn");
      if (isBeginnerCompleted()) {
        certBtn.classList.add("unlocked");
      } else {
        certBtn.classList.remove("unlocked");
      }
    }

    // Render Main Pathway View
    function renderPathway() {
      const container = document.getElementById("pathwayContainer");
      const heading = document.getElementById("pathwayHeading");
      const subheading = document.getElementById("pathwaySubheading");
      const legendRow = document.getElementById("legendRow");
      const levelBadge = document.getElementById("changeLevelBtn");

      const displayLevel = userLevel || "Beginner";
      levelBadge.textContent = `Level: ${displayLevel}`;

      // Non-HTML Subjects -> WIP
      if (currentSubject !== "HTML") {
        heading.textContent = `${currentSubject} — Course Pathway`;
        subheading.textContent = `${currentSubject} lessons are currently in development.`;
        legendRow.style.display = "none";
        container.innerHTML = `
          <div class="wip-card">
            <h2>🚧 ${currentSubject} Track — Work In Progress</h2>
            <p>We are currently building interactive videos, timed coding drills, and tests for <strong>${currentSubject}</strong>. While you wait, jump back into HTML or build projects in <strong>Code-For-Fun</strong>!</p>
            <button class="primary-btn" onclick="switchSubject('HTML')">← Back to HTML Pathway</button>
            <button class="primary-btn" onclick="openCodeForFun()">💻 Open Code-For-Fun</button>
          </div>
        `;
        return;
      }

      // Intermediate or Advanced HTML -> WIP
      if (displayLevel === "Intermediate" || displayLevel === "Advanced") {
        heading.textContent = `HTML — ${displayLevel} Pathway`;
        subheading.textContent = `${displayLevel} HTML modules are coming soon.`;
        legendRow.style.display = "none";
        container.innerHTML = `
          <div class="wip-card">
            <h2>🚧 ${displayLevel} HTML — Work In Progress</h2>
            <p>You placed into <strong>${displayLevel} HTML</strong>! These advanced video lessons and coding challenges are still being crafted. You can explore the Beginner HTML pathway anytime or practice in <strong>Code-For-Fun</strong>.</p>
            <button class="primary-btn" onclick="setUserLevel('Beginner')">View Beginner HTML Pathway</button>
            <button class="primary-btn" onclick="openCodeForFun()">💻 Open Code-For-Fun</button>
          </div>
        `;
        return;
      }

      // Beginner HTML Branching S-Curve Pathway (Original Layout)
      heading.textContent = "HTML — Beginner Pathway";
      subheading.textContent = "Complete videos, practices, and tests up to Test 10 to unlock Intermediate HTML.";
      legendRow.style.display = "flex";
      container.innerHTML = "";

      const nodes = getHtmlRoadmapNodes();
      // S-curve horizontal offsets matching Screenshot 1 & 2
      const offsets = [0, 58, 0, -58];
      let cutoffInserted = false;

      nodes.forEach((node, idx) => {
        const isReleased = node.lessonNum <= final_lesson;
        const completed = isNodeCompleted(node.id);

        // Insert big red divider banner right before the first unreleased lesson
        if (!isReleased && !cutoffInserted) {
          cutoffInserted = true;
          const banner = document.createElement("div");
          banner.className = "red-cutoff-banner";
          banner.textContent = "Lessons below are still in progress — new updates every 1–3 days!";
          container.appendChild(banner);
        }

        const currentOffset = offsets[idx % offsets.length];
        const unit = document.createElement("div");
        unit.className = "node-unit";
        unit.style.transform = `translateX(${currentOffset}px)`;

        let icon = "▶";
        if (node.kind === "practice") icon = "💻";
        if (node.kind === "test") icon = "🏆";

        let stateClass = "";
        if (completed) {
          stateClass = "golden";
        } else if (!isReleased) {
          stateClass = "upcoming-red";
        }

        unit.innerHTML = `
          <button class="node-btn ${node.kind} ${stateClass}" aria-label="${escapeHtml(node.title)}">
            <span class="node-icon">${icon}</span>
            <span class="node-pill-label">${escapeHtml(node.pill)}</span>
          </button>
          <div class="node-caption">
            <div class="node-title">${escapeHtml(node.title)}</div>
            ${node.subtitle ? `<div class="node-sub">${escapeHtml(node.subtitle)}</div>` : ""}
          </div>
        `;

        unit.querySelector(".node-btn").addEventListener("click", () => {
          window.location.href = node.href;
        });

        container.appendChild(unit);

        // Add curved SVG connector to the next node (unless right at the red banner cutoff)
        if (idx < nodes.length - 1) {
          const nextNode = nodes[idx + 1];
          const nextIsReleased = nextNode.lessonNum <= final_lesson;

          if (!(isReleased && !nextIsReleased)) {
            const nextOffset = offsets[(idx + 1) % offsets.length];
            const x1 = 110 + currentOffset;
            const x2 = 110 + nextOffset;
            const lineClass = completed ? "golden" : !nextIsReleased ? "upcoming-red" : "";

            const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
            svg.setAttribute("class", "branch-svg");
            svg.setAttribute("viewBox", "0 0 220 54");
            svg.innerHTML = `
              <path class="branch-path ${lineClass}" d="M ${x1} 0 C ${x1} 28, ${x2} 26, ${x2} 54" />
            `;
            container.appendChild(svg);
          }
        }
      });
    }

    function switchSubject(subj) {
      currentSubject = subj;
      document.querySelectorAll(".subject-card").forEach((card) => {
        card.classList.toggle("active", card.dataset.subject === subj);
      });
      closeCodeForFun();
      renderPathway();
    }

    function setUserLevel(lvl) {
      userLevel = lvl;
      localStorage.setItem("ggl_user_level", lvl);
      document.getElementById("levelModal").classList.remove("open");
      renderPathway();
    }

    // ================= PLACEMENT QUIZ LOGIC =================
    const placementQuizzes = {
  Intermediate: [
    {
      q: "1. Which tag sets the browser tab title?",
      options: ["<header>", "<title>", "<meta>"],
      answer: 1
    },
    {
      q: "2. What do the last two characters in an 8-digit Hex color such as #FF000080 control?",
      options: ["Border width", "Alpha transparency", "Font weight"],
      answer: 1
    },
    {
      q: "3. Which tag creates a line break?",
      options: ["<break>", "<lb>", "<br>"],
      answer: 2
    },
    {
      q: "4. Which attribute provides alternative text for an image?",
      options: ["title", "alt", "src"],
      answer: 1
    },
    {
      q: "5. Which tag creates a hyperlink?",
      options: ["<a>", "<link>", "<href>"],
      answer: 0
    },
    {
      q: "6. Which element contains the page's visible content?",
      options: ["<head>", "<body>", "<meta>"],
      answer: 1
    },
    {
      q: "7. Which heading tag is the largest by default?",
      options: ["<h6>", "<h1>", "<head>"],
      answer: 1
    },
    {
      q: "8. Which attribute tells a link where to go?",
      options: ["src", "href", "alt"],
      answer: 1
    },
    {
      q: "9. Which tag marks a paragraph?",
      options: ["<p>", "<para>", "<text>"],
      answer: 0
    },
    {
      q: "10. Which declaration identifies an HTML5 document?",
      options: ["<html5>", "<!DOCTYPE html>", "<doctype>"],
      answer: 1
    }
  ],

  Advanced: [
    {
      q: "1. Which HTML element is intended for self-contained content that could be distributed independently?",
      options: ["<article>", "<section>", "<aside>"],
      answer: 0
    },
    {
      q: "2. Which script attribute runs a classic external script after parsing while preserving document order?",
      options: ["async", "defer", "lazy"],
      answer: 1
    },
    {
      q: "3. Which ARIA attribute can announce dynamic status updates without moving focus?",
      options: ["aria-hidden=\"true\"", "aria-live=\"polite\"", "aria-modal=\"true\""],
      answer: 1
    },
    {
      q: "4. Which input type asks the browser to validate an email address?",
      options: ["type=\"text\"", "type=\"email\"", "type=\"address\""],
      answer: 1
    },
    {
      q: "5. Which attribute connects a label to a form control by its id?",
      options: ["for", "name", "target"],
      answer: 0
    },
    {
      q: "6. Which element provides a caption for a <figure>?",
      options: ["<caption>", "<figcaption>", "<legend>"],
      answer: 1
    },
    {
      q: "7. Which attribute opens a link in a new browsing context?",
      options: ["target=\"_blank\"", "rel=\"external\"", "open=\"new\""],
      answer: 0
    },
    {
      q: "8. When using target=\"_blank\", which rel values are commonly used to prevent access to the opener?",
      options: ["nofollow", "noopener noreferrer", "external"],
      answer: 1
    },
    {
      q: "9. Which element should be used for a page's primary navigation links?",
      options: ["<nav>", "<menuitem>", "<links>"],
      answer: 0
    },
    {
      q: "10. Which attribute makes a form control mandatory before submission?",
      options: ["validate", "required", "mandatory"],
      answer: 1
    }
  ]
};

    let targetQuizLevel = "Intermediate";

    function startPlacementQuiz(level) {
      targetQuizLevel = level;
      document.getElementById("levelChoiceView").style.display = "none";
      const quizView = document.getElementById("quizView");
      const qContainer = document.getElementById("quizQuestionsContainer");
      quizView.style.display = "block";

      const questions = placementQuizzes[level];
      qContainer.innerHTML = questions
        .map(
          (item, qIdx) => `
          <div class="quiz-q">
            <div class="quiz-q-title">${escapeHtml(item.q)}</div>
            ${item.options
              .map(
                (opt, oIdx) => `
                <label class="quiz-opt">
                  <input type="radio" name="pq_${qIdx}" value="${oIdx}" /> ${escapeHtml(opt)}
                </label>
              `
              )
              .join("")}
          </div>
        `
        )
        .join("");
    }

    document.getElementById("pickBeginnerBtn").addEventListener("click", () => setUserLevel("Beginner"));
    document.getElementById("pickIntermediateBtn").addEventListener("click", () => startPlacementQuiz("Intermediate"));
    document.getElementById("pickAdvancedBtn").addEventListener("click", () => startPlacementQuiz("Advanced"));

    document.getElementById("cancelQuizBtn").addEventListener("click", () => {
      document.getElementById("quizView").style.display = "none";
      document.getElementById("levelChoiceView").style.display = "grid";
    });

    document.getElementById("submitQuizBtn").addEventListener("click", () => {
      const questions = placementQuizzes[targetQuizLevel];
      let score = 0;
      questions.forEach((item, qIdx) => {
        const picked = document.querySelector(`input[name="pq_${qIdx}"]:checked`);
        if (picked && Number(picked.value) === item.answer) score++;
      });

      if (score === questions.length) {
        setUserLevel(targetQuizLevel);
      } else if (targetQuizLevel === "Advanced" && score >= 2) {
        setUserLevel("Intermediate");
      } else {
        setUserLevel("Beginner");
      }
    });

    document.getElementById("changeLevelBtn").addEventListener("click", () => {
      document.getElementById("quizView").style.display = "none";
      document.getElementById("levelChoiceView").style.display = "grid";
      document.getElementById("levelModal").classList.add("open");
    });

    // ================= GRADES MODAL =================
    document.getElementById("openGradesBtn").addEventListener("click", () => {
      const list = document.getElementById("gradesListContainer");
      const subjects = ["HTML", "CSS", "JS", "PY"];
      list.innerHTML = subjects
        .map((s) => {
          const pct = document.getElementById(`pct-${s}`).textContent;
          return `
            <div class="grade-row">
              <span>${s} Course</span>
              <span style="color:#4ade80;">${pct} Complete</span>
            </div>
          `;
        })
        .join("");
      document.getElementById("gradesModal").classList.add("open");
    });

    document.getElementById("closeGradesBtn").addEventListener("click", () => {
      document.getElementById("gradesModal").classList.remove("open");
    });

    // ================= SIDEBAR NAVIGATION & ACTIVITIES =================
    document.querySelectorAll(".subject-card").forEach((card) => {
      card.addEventListener("click", () => switchSubject(card.dataset.subject));
    });

    document.getElementById("activitiesToggleBtn").addEventListener("click", () => {
      const menu = document.getElementById("activitiesMenu");
      const arrow = document.getElementById("activitiesArrow");
      menu.classList.toggle("collapsed");
      arrow.textContent = menu.classList.contains("collapsed") ? "▸" : "▾";
    });

    // ================= CODE-FOR-FUN MONACO IDE =================
    let cffEditor = null;
    let cffFiles = JSON.parse(localStorage.getItem("ggl_cff_files") || "null") || [
      {
        name: "index.html",
        lang: "html",
        content: `<!DOCTYPE html>\n<html lang="en">\n<head>\n  <meta charset="UTF-8">\n  <title>My GrapeGreen Project</title>\n  <style>\n    body {\n      background: #130f26;\n      color: #4ade80;\n      font-family: sans-serif;\n      text-align: center;\n      padding-top: 60px;\n    }\n  </style>\n</head>\n<body>\n  <h1>Hello from Code-For-Fun!</h1>\n  <p>Edit this HTML, CSS, JS, or Python file and preview it on the right.</p>\n</body>\n</html>`
      },
      {
        name: "style.css",
        lang: "css",
        content: `body {\n  background-color: #0b0818;\n  color: #f8fafc;\n}`
      },
      {
        name: "app.js",
        lang: "javascript",
        content: `console.log("GrapeGreen JS Sandbox Ready!");\ndocument.body.innerHTML += "<p style='color:#4ade80;font-family:sans-serif;'>JavaScript ran successfully!</p>";`
      },
      {
        name: "main.py",
        lang: "python",
        content: `def greet(name):\n    return f"Hello, {name}! Welcome to GrapeGreen Python."\n\nprint(greet("Coder"))`
      }
    ];
    let activeFileIndex = 0;

    function saveCffFiles() {
      localStorage.setItem("ggl_cff_files", JSON.stringify(cffFiles));
    }

    function renderIdeTabs() {
      const tabsEl = document.getElementById("ideTabs");
      tabsEl.innerHTML = cffFiles
        .map(
          (f, idx) => `
          <div class="ide-tab ${idx === activeFileIndex ? "active" : ""}" onclick="selectCffFile(${idx})">
            <span>${escapeHtml(f.name)}</span>
          </div>
        `
        )
        .join("");
    }

    window.selectCffFile = function (idx) {
      if (cffEditor && cffFiles[activeFileIndex]) {
        cffFiles[activeFileIndex].content = cffEditor.getValue();
        saveCffFiles();
      }
      activeFileIndex = idx;
      const file = cffFiles[activeFileIndex];
      if (cffEditor && window.monaco) {
        const model = cffEditor.getModel();
        monaco.editor.setModelLanguage(model, file.lang);
        cffEditor.setValue(file.content);
      }
      renderIdeTabs();
      runCffPreview();
    };

    function runCffPreview() {
      if (cffEditor && cffFiles[activeFileIndex]) {
        cffFiles[activeFileIndex].content = cffEditor.getValue();
        saveCffFiles();
      }
      const file = cffFiles[activeFileIndex];
      const frame = document.getElementById("cffPreviewFrame");
      const label = document.getElementById("previewTypeLabel");

      if (file.lang === "html") {
        label.textContent = "Live HTML Render";
        frame.srcdoc = file.content;
      } else if (file.lang === "css") {
        label.textContent = "CSS Style Preview";
        frame.srcdoc = `<!DOCTYPE html><html><head><style>${file.content}</style></head><body><h1>CSS Preview Heading</h1><p>Paragraph styled by ${escapeHtml(file.name)}</p></body></html>`;
      } else if (file.lang === "javascript") {
        label.textContent = "JavaScript Runner";
        frame.srcdoc = `<!DOCTYPE html><html><body style="background:#0f172a;color:#e2e8f0;font-family:monospace;padding:16px;"><div id="out"></div><script>const origLog=console.log;console.log=(...a)=>{document.getElementById('out').innerHTML+='<div>&gt; '+a.join(' ')+'</div>';origLog(...a);};try{${file.content}}catch(e){document.getElementById('out').innerHTML+='<div style="color:#f87171;">Error: '+e.message+'</div>';}<\/script></body></html>`;
      } else {
        label.textContent = "Python File Viewer";
        const escaped = escapeHtml(file.content);
        frame.srcdoc = `<!DOCTYPE html><html><body style="background:#0f172a;color:#4ade80;font-family:monospace;padding:16px;"><strong>${escapeHtml(file.name)} (Saved Python Source)</strong><pre style="color:#e2e8f0;margin-top:10px;">${escaped}</pre></body></html>`;
      }
    }

    function openCodeForFun() {
      document.getElementById("pathwayHeaderCard").style.display = "none";
      document.getElementById("legendRow").style.display = "none";
      document.getElementById("pathwayContainer").style.display = "none";
      document.getElementById("codeForFunSection").classList.add("active");
      document.getElementById("openCodeForFunBtn").classList.add("active");

      renderIdeTabs();

      if (!cffEditor && window.require) {
        require.config({ paths: { vs: "https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.33.0/min/vs" } });
        require(["vs/editor/editor.main"], function () {
          const initialFile = cffFiles[activeFileIndex];
          cffEditor = monaco.editor.create(document.getElementById("cffMonacoContainer"), {
            value: initialFile.content,
            language: initialFile.lang,
            theme: "vs-dark",
            automaticLayout: true,
            fontSize: 14,
            minimap: { enabled: false }
          });
          cffEditor.onDidChangeModelContent(() => {
            cffFiles[activeFileIndex].content = cffEditor.getValue();
            saveCffFiles();
          });
          runCffPreview();
        });
      } else if (cffEditor) {
        cffEditor.layout();
        runCffPreview();
      }
    }

    function closeCodeForFun() {
      document.getElementById("codeForFunSection").classList.remove("active");
      document.getElementById("openCodeForFunBtn").classList.remove("active");
      document.getElementById("pathwayHeaderCard").style.display = "flex";
      document.getElementById("pathwayContainer").style.display = "flex";
    }

    document.getElementById("openCodeForFunBtn").addEventListener("click", openCodeForFun);
    document.getElementById("exitCodeForFunBtn").addEventListener("click", () => {
      closeCodeForFun();
      renderPathway();
    });

    document.getElementById("createFileBtn").addEventListener("click", () => {
      const rawName = document.getElementById("newFileNameInput").value.trim();
      const lang = document.getElementById("newFileLangSelect").value;
      const extMap = { html: ".html", css: ".css", javascript: ".js", python: ".py" };
      const fileName = rawName || `untitled${cffFiles.length + 1}${extMap[lang]}`;

      cffFiles.push({ name: fileName, lang, content: "" });
      saveCffFiles();
      document.getElementById("newFileNameInput").value = "";
      window.selectCffFile(cffFiles.length - 1);
    });

    document.getElementById("runPreviewBtn").addEventListener("click", runCffPreview);

    document.getElementById("togglePreviewBtn").addEventListener("click", () => {
      document.getElementById("idePanes").classList.toggle("preview-hidden");
      if (cffEditor) cffEditor.layout();
    });

    document.getElementById("exportFileBtn").addEventListener("click", () => {
      const file = cffFiles[activeFileIndex];
      const blob = new Blob([file.content], { type: "text/plain;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = file.name;
      a.click();
      URL.revokeObjectURL(url);
    });

    // ================= TAMPER-EVIDENT SHA-256 PDF CERTIFICATE =================
    const GGL_SIGNING_SALT = "GrapeGreen-Inc::HTML-Beginner-Official-2026::XLMNS30YU2";

    async function computeCertificateSignature(studentName, issueDate) {
      const normalized = `${studentName.trim().toUpperCase()}|${issueDate}|${GGL_SIGNING_SALT}`;
      const data = new TextEncoder().encode(normalized);
      const hashBuffer = await crypto.subtle.digest("SHA-256", data);
      const hashArray = Array.from(new Uint8Array(hashBuffer));
      const hex = hashArray.map((b) => b.toString(16).padStart(2, "0")).join("").toUpperCase();
      return `GGL-SHA256-${hex.slice(0, 16)}`;
    }

    document.getElementById("openCertBtn").addEventListener("click", () => {
      if (!isBeginnerCompleted()) return;
      document.getElementById("certModal").classList.add("open");
    });

    document.getElementById("closeCertBtn").addEventListener("click", () => {
      document.getElementById("certModal").classList.remove("open");
    });

    document.getElementById("downloadCertPdfBtn").addEventListener("click", async () => {
      if (!isBeginnerCompleted()) return;
      const studentName = document.getElementById("certStudentNameInput").value.trim() || "GrapeGreen Student";
      const issueDate = new Date().toISOString().slice(0, 10);
      const sigId = await computeCertificateSignature(studentName, issueDate);

      const { jsPDF } = window.jspdf;
      const doc = new jsPDF({ orientation: "landscape", unit: "pt", format: "letter" });

      doc.setFillColor(11, 8, 24);
      doc.rect(0, 0, 792, 612, "F");

      doc.setDrawColor(250, 204, 21);
      doc.setLineWidth(4);
      doc.rect(28, 28, 736, 556);

      doc.setDrawColor(139, 92, 246);
      doc.setLineWidth(1.5);
      doc.rect(38, 38, 716, 536);

      doc.setTextColor(74, 222, 128);
      doc.setFont("helvetica", "bold");
      doc.setFontSize(22);
      doc.text("GRAPEGREEN LESSONS (GGL)", 396, 95, { align: "center" });

      doc.setTextColor(250, 204, 21);
      doc.setFontSize(32);
      doc.text("CERTIFICATE OF COMPLETION", 396, 150, { align: "center" });

      doc.setTextColor(203, 213, 225);
      doc.setFont("helvetica", "normal");
      doc.setFontSize(14);
      doc.text("This certifies that", 396, 205, { align: "center" });

      doc.setTextColor(255, 255, 255);
      doc.setFont("helvetica", "bold");
      doc.setFontSize(30);
      doc.text(studentName, 396, 255, { align: "center" });

      doc.setTextColor(203, 213, 225);
      doc.setFont("helvetica", "normal");
      doc.setFontSize(14);
      doc.text("has successfully completed the Beginner HTML Curriculum and passed Test 10.", 396, 305, { align: "center" });

      doc.setTextColor(74, 222, 128);
      doc.setFont("courier", "bold");
      doc.setFontSize(11);
      doc.text(`Issue Date: ${issueDate}   |   Verification ID: ${sigId}`, 396, 365, { align: "center" });

      doc.setDrawColor(250, 204, 21);
      doc.setLineWidth(1);
      doc.line(256, 465, 536, 465);

      doc.setTextColor(250, 204, 21);
      doc.setFont("times", "italic");
      doc.setFontSize(22);
      doc.text("GrapeGreen-Inc", 396, 455, { align: "center" });

      doc.setTextColor(148, 163, 184);
      doc.setFont("helvetica", "normal");
      doc.setFontSize(11);
      doc.text("Authorized Issuer Signature — GrapeGreen-Inc", 396, 485, { align: "center" });

      doc.save("GrapeGreen-Beginner-HTML-Certificate.pdf");
    });

    document.getElementById("runVerifyBtn").addEventListener("click", async () => {
      const name = document.getElementById("verifyNameInput").value.trim();
      const date = document.getElementById("verifyDateInput").value.trim();
      const hash = document.getElementById("verifyHashInput").value.trim().toUpperCase();
      const msgEl = document.getElementById("verifyResultMsg");

      if (!name || !date || !hash) {
        msgEl.style.color = "#facc15";
        msgEl.textContent = "Please fill in Name, Issue Date, and Signature ID.";
        return;
      }

      const expected = await computeCertificateSignature(name, date);
      if (hash === expected) {
        msgEl.style.color = "#4ade80";
        msgEl.textContent = "✅ Authentic Certificate Verified — Signed by GrapeGreen-Inc.";
      } else {
        msgEl.style.color = "#ef4444";
        msgEl.textContent = "❌ Invalid or Altered Certificate Signature.";
      }
    });

    // ================= INITIALIZE =================
    updateSubjectProgress();
    if (!userLevel) {
      document.getElementById("levelModal").classList.add("open");
    }
    renderPathway();
