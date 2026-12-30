/* Interactive UI behaviors: sidebar toggle, PDF drag/drop validation, resume switcher */

document.addEventListener("DOMContentLoaded", () => {
    // 1. Mobile sidebar toggle
    const sidebar = document.getElementById("appSidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const toggleBtn = document.getElementById("sidebarToggle");

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove("open");
        if (backdrop) backdrop.classList.remove("show");
    }

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener("click", () => {
            sidebar.classList.toggle("open");
            if (backdrop) backdrop.classList.toggle("show");
        });
    }
    if (backdrop) {
        backdrop.addEventListener("click", closeSidebar);
    }

    // 2. Drag-and-drop PDF upload validation & spinner
    const dropZone = document.getElementById("pdfDropZone");
    const fileInput = document.getElementById("resumeFileInput");
    const filePreview = document.getElementById("selectedFilePreview");
    const fileNameEl = document.getElementById("selectedFileName");
    const fileSizeEl = document.getElementById("selectedFileSize");
    const fileErrorEl = document.getElementById("fileValidationError");
    const uploadForm = document.getElementById("resumeUploadForm");
    const submitBtn = document.getElementById("uploadSubmitBtn");

    function showFileError(msg) {
        if (!fileErrorEl) return;
        fileErrorEl.textContent = msg;
        fileErrorEl.classList.remove("d-none");
        if (filePreview) filePreview.classList.add("d-none");
        if (submitBtn) submitBtn.disabled = true;
    }

    function clearFileError() {
        if (!fileErrorEl) return;
        fileErrorEl.textContent = "";
        fileErrorEl.classList.add("d-none");
    }

    function validateAndDisplayFile(file) {
        if (!file) return;
        const maxMb = Number(fileInput?.dataset.maxMb || 5);
        const maxBytes = maxMb * 1024 * 1024;
        const isPdf = file.name.toLowerCase().endsWith(".pdf");

        if (!isPdf) {
            showFileError("Invalid file type. Please choose a PDF (.pdf) resume.");
            return;
        }
        if (file.size <= 0) {
            showFileError("The selected file is empty.");
            return;
        }
        if (file.size > maxBytes) {
            showFileError(`File exceeds maximum allowed size (${maxMb} MB).`);
            return;
        }

        clearFileError();
        if (fileNameEl) fileNameEl.textContent = file.name;
        if (fileSizeEl) fileSizeEl.textContent = `${(file.size / 1024).toFixed(1)} KB`;
        if (filePreview) filePreview.classList.remove("d-none");
        if (submitBtn) submitBtn.disabled = false;
    }

    if (dropZone && fileInput) {
        dropZone.addEventListener("click", () => fileInput.click());

        ["dragenter", "dragover"].forEach((evtName) => {
            dropZone.addEventListener(evtName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.add("drag-over");
            });
        });

        ["dragleave", "drop"].forEach((evtName) => {
            dropZone.addEventListener(evtName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.remove("drag-over");
            });
        });

        dropZone.addEventListener("drop", (e) => {
            const files = e.dataTransfer?.files;
            if (files && files.length > 0) {
                fileInput.files = files;
                validateAndDisplayFile(files[0]);
            }
        });

        fileInput.addEventListener("change", () => {
            if (fileInput.files && fileInput.files.length > 0) {
                validateAndDisplayFile(fileInput.files[0]);
            }
        });
    }

    if (uploadForm && submitBtn) {
        uploadForm.addEventListener("submit", () => {
            submitBtn.disabled = true;
            submitBtn.innerHTML =
                '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Analyzing Resume with NLP & ML...';
        });
    }

    // 3. Auto-dismiss info/success flash alerts gently after 7 seconds
    document.querySelectorAll(".alert.auto-dismiss").forEach((alertEl) => {
        setTimeout(() => {
            try {
                const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
                bsAlert.close();
            } catch (_) {
                alertEl.remove();
            }
        }, 7000);
    });

    // 4. Confirm delete dialogs
    document.querySelectorAll("form[data-confirm]").forEach((form) => {
        form.addEventListener("submit", (e) => {
            const msg = form.getAttribute("data-confirm") || "Are you sure?";
            if (!window.confirm(msg)) {
                e.preventDefault();
            }
        });
    });

    // 5. Recommendations live min-score label
    const scoreRange = document.getElementById("minScoreRange");
    const scoreLabel = document.getElementById("minScoreValue");
    if (scoreRange && scoreLabel) {
        scoreRange.addEventListener("input", () => {
            scoreLabel.textContent = `${scoreRange.value}%`;
        });
    }

    // 6. Password visibility toggle
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const targetId = btn.getAttribute("data-toggle-password");
            const input = document.getElementById(targetId);
            if (!input) return;
            const show = input.type === "password";
            input.type = show ? "text" : "password";
            const icon = btn.querySelector("i");
            if (icon) {
                icon.className = show ? "bi bi-eye-slash" : "bi bi-eye";
            }
        });
    });
});
