(() => {
  const key = "global-news-daily.ai-course.v1";
  const ids = ["01", "02", "03", "04", "05", "06", "07", "08"];
  function loadDone() {
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      return new Set(Array.isArray(saved) ? saved.filter(id => ids.includes(id)) : []);
    } catch {
      return new Set();
    }
  }
  let done = loadDone();
  const progress = document.querySelector("[data-course-progress]");
  function showProgress() {
    if (!progress) return;
    progress.textContent = `已完成 ${done.size} / ${ids.length} 课 · 仅保存在当前浏览器`;
    const next = ids.find(id => !done.has(id));
    const resume = document.querySelector("[data-course-resume]");
    if (next) {
      resume.href = `ai-lesson-${next}.html`;
      resume.textContent = done.size ? `继续学习 · 第 ${Number(next)} 课` : "开始第 1 课";
    } else {
      resume.textContent = "重温第 1 课";
    }
    document.querySelectorAll("[data-course-status]").forEach(status => {
      status.textContent = done.has(status.dataset.courseStatus) ? " · 已完成" : "";
    });
  }

  showProgress();
  window.addEventListener("pageshow", event => {
    if (!event.persisted) return;
    done = loadDone();
    showProgress();
    if (lesson) {
      showCompletion();
      note.textContent = "";
    }
  });

  document.querySelectorAll("[data-course-quiz]").forEach(quiz => {
    const feedback = quiz.querySelector(".ai-feedback");
    quiz.hidden = false;
    quiz.addEventListener("change", () => {
      feedback.textContent = "";
      delete feedback.dataset.result;
    });
    quiz.querySelector("[data-check-answer]").addEventListener("click", () => {
      const selection = quiz.querySelector("input:checked");
      if (!selection) {
        feedback.textContent = "先选一个答案。";
      } else if (selection.value !== quiz.dataset.answer) {
        feedback.dataset.result = "retry";
        feedback.textContent = "还不对。解析：" + quiz.dataset.explanation + " 可以再选一次。";
      } else {
        feedback.dataset.result = "correct";
        feedback.textContent = "答对了！" + quiz.dataset.explanation;
      }
    });
  });

  const lesson = document.querySelector("[data-lesson]");
  if (!lesson) return;
  const id = lesson.dataset.lesson;
  const button = lesson.querySelector("[data-mark-complete]");
  const note = lesson.querySelector(".ai-completion");
  button.hidden = false;
  function showCompletion() {
    const completed = done.has(id);
    button.setAttribute("aria-pressed", String(completed));
    button.textContent = completed ? "已完成 · 取消标记" : "标记本课完成";
  }
  showCompletion();
  button.addEventListener("click", () => {
    if (done.has(id)) done.delete(id);
    else done.add(id);
    showCompletion();
    try {
      localStorage.setItem(key, JSON.stringify([...done]));
      note.textContent = done.has(id) ? "本课进度已保存在当前浏览器。" : "已取消完成标记。";
    } catch {
      note.textContent = "当前浏览器未允许保存进度，离开页面后此标记不会保留。";
    }
  });
})();
