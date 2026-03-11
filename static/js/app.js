const API_BASE = '/api';

// Format file size
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// Format date
function formatDate(timestamp) {
    const date = new Date(timestamp * 1000);
    return date.toLocaleString();
}

// Show file info
function showFileInfo(file) {
    const fileInfo = document.getElementById('fileInfo');
    const fileName = document.getElementById('fileName');
    const fileType = document.getElementById('fileType');
    const fileSize = document.getElementById('fileSize');

    fileName.textContent = file.name;
    fileType.textContent = file.type || 'Unknown';
    fileSize.textContent = formatFileSize(file.size);
    fileInfo.classList.add('show');
}

// Hide file info
function hideFileInfo() {
    document.getElementById('fileInfo').classList.remove('show');
}

// Show upload status
function showUploadStatus(message, isSuccess) {
    const status = document.getElementById('uploadStatus');
    status.textContent = message;
    status.className = 'upload-status show ' + (isSuccess ? 'success' : 'error');
}

// Hide upload status
function hideUploadStatus() {
    document.getElementById('uploadStatus').classList.remove('show');
}

// Handle file selection
document.getElementById('fileInput').addEventListener('change', function(e) {
    hideUploadStatus();
    const files = Array.from(e.target.files);

    if (files.length === 0) {
        hideFileInfo();
        return;
    }

    // Show info for first file
    showFileInfo(files[0]);

    // Upload all files
    uploadFiles(files);
});

// Upload files
async function uploadFiles(files) {
    for (const file of files) {
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch(`${API_BASE}/file/upload`, {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (result.success) {
                showUploadStatus(`✅ ${file.name} uploaded successfully!`, true);
                await loadFileList();
            } else {
                showUploadStatus(`❌ Upload failed: ${result.error}`, false);
            }
        } catch (error) {
            showUploadStatus(`❌ Upload error: ${error.message}`, false);
        }
    }

    // Reset file input
    document.getElementById('fileInput').value = '';
    hideFileInfo();
}

// Load file list
async function loadFileList() {
    try {
        const response = await fetch(`${API_BASE}/file/list`);
        const result = await response.json();

        const fileList = document.getElementById('fileList');

        if (result.success && result.files.length > 0) {
            fileList.innerHTML = '';
            result.files.forEach(file => {
                const li = document.createElement('li');
                li.className = 'file-item';
                li.innerHTML = `
                    <div class="file-info-text">
                        <div class="file-name">${escapeHtml(file.filename)}</div>
                        <div class="file-meta">
                            Size: ${formatFileSize(file.size)} | 
                            Uploaded: ${formatDate(file.date)}
                        </div>
                    </div>
                    <div class="file-actions">
                        <button class="btn btn-download" onclick="downloadFile('${file.filename}')">
                            ⬇️ Download
                        </button>
                        <button class="btn btn-delete" onclick="deleteFile('${file.filename}')">
                            🗑️ Delete
                        </button>
                    </div>
                `;
                fileList.appendChild(li);
            });
        } else {
            fileList.innerHTML = `
                <li class="empty-state">
                    <p>No files uploaded yet</p>
                    <p>Upload a file to see it here</p>
                </li>
            `;
        }
    } catch (error) {
        console.error('Error loading file list:', error);
    }
}

// Download file
async function downloadFile(filename) {
    try {
        const response = await fetch(`${API_BASE}/file/download/${filename}`);
        
        if (!response.ok) {
            throw new Error('Failed to download file');
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
    } catch (error) {
        alert(`Download failed: ${error.message}`);
    }
}

// Delete file
async function deleteFile(filename) {
    if (!confirm(`Are you sure you want to delete this file?`)) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/file/delete/${filename}`, {
            method: 'DELETE'
        });

        const result = await response.json();

        if (result.success) {
            alert(`✅ File deleted successfully!`);
            await loadFileList();
        } else {
            alert(`❌ Delete failed: ${result.error}`);
        }
    } catch (error) {
        alert(`❌ Delete error: ${error.message}`);
    }
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Load file list on page load
loadFileList();
