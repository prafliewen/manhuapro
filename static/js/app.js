/* Comic Studio — 前端交互逻辑 */

(function() {
  'use strict';

  // ─── 创作表单提交 ────────────────────────

  const createForm = document.getElementById('createForm');
  if (createForm) {
    // 模式切换（主题 / 上传故事）
    const modeTabs = document.getElementById('modeTabs');
    if (modeTabs) {
      modeTabs.querySelectorAll('.style-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          modeTabs.querySelectorAll('.style-btn').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          const mode = btn.dataset.mode;
          document.getElementById('themeMode').style.display = mode === 'theme' ? 'block' : 'none';
          document.getElementById('uploadMode').style.display = mode === 'upload' ? 'block' : 'none';
        });
      });
    }

    // 文件上传 — 读取 txt 文件填入文本框
    const fileInput = document.getElementById('storyFileInput');
    if (fileInput) {
      fileInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = (ev) => {
          document.getElementById('storyTextInput').value = ev.target.result;
        };
        reader.readAsText(file);
      });
    }

    // 风格选择按钮
    document.querySelectorAll('.style-group .style-btn:not(#modeTabs .style-btn)').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.style-group .style-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById('styleInput').value = btn.dataset.style;
      });
    });

    // 格数滑块 + 自动适配
    const range = document.getElementById('panelRange');
    const rangeVal = document.getElementById('panelValue');
    const autoCb = document.getElementById('autoPanels');
    if (range && rangeVal) {
      range.addEventListener('input', () => { rangeVal.textContent = range.value; });
    }
    if (autoCb) {
      autoCb.addEventListener('change', () => {
        range.disabled = autoCb.checked;
        rangeVal.textContent = autoCb.checked ? '自动' : range.value;
      });
    }

    // 表单提交
    createForm.addEventListener('submit', async (e) => {
      e.preventDefault();

      const theme = document.getElementById('themeInput').value.trim();
      const storyText = document.getElementById('storyTextInput')?.value.trim() || '';
      const mode = modeTabs?.querySelector('.active')?.dataset.mode || 'theme';

      if (mode === 'theme' && !theme) {
        showAlert('请输入漫画主题', 'error');
        return;
      }
      if (mode === 'upload' && !storyText) {
        showAlert('请粘贴故事内容或上传文件', 'error');
        return;
      }

      const btn = createForm.querySelector('button[type="submit"]');
      btn.disabled = true;
      btn.textContent = '⏳ 提交中...';

      try {
        const resp = await fetch('/create', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            theme: theme,
            story_text: mode === 'upload' ? storyText : '',
            style: document.getElementById('styleInput').value,
            panel_count: document.getElementById('autoPanels').checked ? 0 : parseInt(document.getElementById('panelRange').value),
            size: document.getElementById('sizeSelect').value,
            layout: document.getElementById('layoutSelect').value,
          }),
        });

        const data = await resp.json();
        if (data.error) {
          showAlert(data.error, 'error');
          btn.disabled = false;
          btn.textContent = '🚀 开始创作';
          return;
        }

        // 跳转到进度页
        window.location.href = `/progress/${data.job_id}`;

      } catch (err) {
        showAlert('网络错误: ' + err.message, 'error');
        btn.disabled = false;
        btn.textContent = '🚀 开始创作';
      }
    });
  }

  // ─── 进度轮询 ────────────────────────────

  const progressPage = document.getElementById('progressPage');
  if (progressPage) {
    const jobId = progressPage.dataset.jobId;
    const barFill = document.getElementById('progressFill');
    const stepText = document.getElementById('progressStep');
    const pctText = document.getElementById('progressPct');
    let polling = true;

    async function poll() {
      if (!polling) return;

      try {
        const resp = await fetch(`/status/${jobId}`);
        const data = await resp.json();

        if (data.error) {
          showError(data.error);
          polling = false;
          return;
        }

        const pct = data.progress || 0;
        if (barFill) barFill.style.width = pct + '%';
        if (pctText) pctText.textContent = pct + '%';
        if (stepText) stepText.textContent = data.step || '处理中...';

        if (data.status === 'done') {
          polling = false;
          if (data.result && data.result.html_path) {
            if (stepText) stepText.textContent = '✅ 创作完成！';
            setTimeout(() => {
              window.location.href = `/view/${jobId}`;
            }, 1500);
          }
        } else if (data.status === 'error') {
          polling = false;
          showError(data.error || '生成失败');
        } else {
          setTimeout(poll, 2000);
        }
      } catch (err) {
        setTimeout(poll, 3000);
      }
    }

    function showError(msg) {
      if (stepText) stepText.textContent = '❌ ' + msg;
      if (stepText) stepText.style.color = '#ef4444';
      if (pctText) pctText.textContent = '失败';
    }

    setTimeout(poll, 1000);
  }

  // ─── 漫画阅读器：折叠故事梗概 ────────────

  const summaryToggle = document.getElementById('summaryToggle');
  const summaryContent = document.getElementById('summaryContent');
  if (summaryToggle && summaryContent) {
    summaryToggle.addEventListener('click', () => {
      const hidden = summaryContent.style.display === 'none';
      summaryContent.style.display = hidden ? 'block' : 'none';
      summaryToggle.querySelector('.toggle-icon').textContent = hidden ? '▲' : '▼';
    });
  }

  // ─── 画廊删除 ────────────────────────────

  document.querySelectorAll('.btn-delete').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      e.preventDefault();
      const dirName = btn.dataset.dir;
      const title = btn.dataset.title || '这部作品';
      if (!confirm(`确定要删除《${title}》吗？此操作不可撤销。`)) return;

      try {
        const resp = await fetch(`/gallery/delete/${encodeURIComponent(dirName)}`, { method: 'POST' });
        const data = await resp.json();
        if (data.ok) {
          btn.closest('.card')?.remove();
          const grid = document.querySelector('.card-grid');
          if (grid && grid.children.length === 0) window.location.reload();
        } else {
          alert('删除失败: ' + (data.error || '未知错误'));
        }
      } catch (err) {
        alert('网络错误: ' + err.message);
      }
    });
  });

  // ─── 工具函数 ────────────────────────────

  function showAlert(msg, type = 'info') {
    const container = document.querySelector('.container');
    if (!container) { alert(msg); return; }
    const alert = document.createElement('div');
    alert.className = `alert alert-${type}`;
    alert.textContent = msg;
    container.prepend(alert);
    setTimeout(() => alert.remove(), 6000);
  }

})();