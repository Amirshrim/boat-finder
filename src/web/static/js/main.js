// Main JavaScript for Boat Detection Web Interface

class BoatDetectionApp {
    constructor() {
        this.uploadForm = document.getElementById('uploadForm');
        this.uploadBtn = document.getElementById('uploadBtn');
        this.progressContainer = document.getElementById('progressContainer');
        this.progressBar = document.querySelector('.progress-bar');
        this.progressText = document.getElementById('progressText');
        this.resultsSection = document.getElementById('results');
        this.imageResults = document.getElementById('imageResults');
        this.summaryStats = document.getElementById('summaryStats');
        this.errorAlert = document.getElementById('errorAlert');
        this.errorMessage = document.getElementById('errorMessage');
        this.imageModal = new bootstrap.Modal(document.getElementById('imageModal'));
        
        this.initializeEventListeners();
    }

    initializeEventListeners() {
        this.uploadForm.addEventListener('submit', (e) => this.handleUpload(e));
        
        // Upload method radio buttons
        document.querySelectorAll('input[name="uploadMethod"]').forEach(radio => {
            radio.addEventListener('change', (e) => this.toggleUploadMethod(e.target.value));
        });
        
        // File input change event for preview
        document.getElementById('imageFiles').addEventListener('change', (e) => {
            this.updateFileCount(e.target.files.length);
        });
        
        // Folder input change event for preview
        document.getElementById('folderFiles').addEventListener('change', (e) => {
            this.updateFolderPreview(e.target.files);
        });
    }

    toggleUploadMethod(method) {
        const fileSelection = document.getElementById('fileSelection');
        const folderSelection = document.getElementById('folderSelection');
        const fileInput = document.getElementById('imageFiles');
        const folderInput = document.getElementById('folderFiles');

        if (method === 'files') {
            fileSelection.style.display = 'block';
            folderSelection.style.display = 'none';
            fileInput.required = true;
            folderInput.required = false;
            this.updateFileCount(fileInput.files.length);
        } else {
            fileSelection.style.display = 'none';
            folderSelection.style.display = 'block';
            fileInput.required = false;
            folderInput.required = true;
            this.updateFolderPreview(folderInput.files);
        }
    }

    updateFileCount(count) {
        if (count > 0) {
            this.uploadBtn.innerHTML = `
                <i class="fas fa-search me-2"></i>
                Analyze ${count} Image${count > 1 ? 's' : ''} for Boats
            `;
        } else {
            this.uploadBtn.innerHTML = `
                <i class="fas fa-search me-2"></i>
                Analyze Images for Boats
            `;
        }
    }

    updateFolderPreview(files) {
        const folderPreview = document.getElementById('folderPreview');
        const folderName = document.getElementById('folderName');
        const folderFileCount = document.getElementById('folderFileCount');

        if (files && files.length > 0) {
            // Get folder name from the first file's path
            const firstFile = files[0];
            const pathParts = firstFile.webkitRelativePath.split('/');
            const folderNameText = pathParts[0] || 'Selected Folder';
            
            // Filter for valid image files
            const validFiles = Array.from(files).filter(file => this.isValidFile(file));
            
            folderName.textContent = folderNameText;
            folderFileCount.textContent = validFiles.length;
            folderPreview.style.display = 'block';

            // Update button text
            if (validFiles.length > 0) {
                this.uploadBtn.innerHTML = `
                    <i class="fas fa-search me-2"></i>
                    Analyze ${validFiles.length} Image${validFiles.length > 1 ? 's' : ''} from Folder
                `;
            } else {
                this.uploadBtn.innerHTML = `
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    No Valid Images in Folder
                `;
            }
        } else {
            folderPreview.style.display = 'none';
            this.uploadBtn.innerHTML = `
                <i class="fas fa-search me-2"></i>
                Analyze Images for Boats
            `;
        }
    }

    async handleUpload(event) {
        event.preventDefault();
        
        // Determine which input method is being used
        const uploadMethod = document.querySelector('input[name="uploadMethod"]:checked').value;
        let files;
        
        if (uploadMethod === 'files') {
            const fileInput = document.getElementById('imageFiles');
            files = fileInput.files;
        } else {
            const folderInput = document.getElementById('folderFiles');
            files = folderInput.files;
        }
        
        if (files.length === 0) {
            this.showError('Please select at least one image file.');
            return;
        }

        // Filter for valid image files
        const validFiles = Array.from(files).filter(file => this.isValidFile(file));
        
        if (validFiles.length === 0) {
            this.showError('No valid image files found. Please select JPG, PNG, BMP, or TIFF files under 10MB.');
            return;
        }

        // Check if we have too many files (prevent server overload)
        if (validFiles.length > 100) {
            this.showError('Too many files selected. Please select 100 or fewer images at a time.');
            return;
        }

        this.showProgress(validFiles.length, uploadMethod === 'folder');
        this.hideError();

        try {
            const formData = new FormData();
            for (let file of validFiles) {
                formData.append('files', file);
            }

            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                let errorDetail = `HTTP ${response.status}`;
                try {
                    const errorData = await response.json();
                    if (errorData.detail) {
                        errorDetail = errorData.detail;
                    }
                } catch (e) {
                    // If we can't parse the error response, use the status text
                    errorDetail = response.statusText || errorDetail;
                }
                throw new Error(errorDetail);
            }

            const data = await response.json();
            this.displayResults(data.results);
            
        } catch (error) {
            console.error('Upload error:', error);
            
            // Try to get more detailed error information
            let errorMessage = 'Upload failed. Please try again.';
            if (error.message) {
                errorMessage = `Upload failed: ${error.message}`;
            }
            
            // If it's a fetch error, try to get response details
            if (error instanceof TypeError && error.message.includes('fetch')) {
                errorMessage = 'Network error. Please check your connection and try again.';
            }
            
            this.showError(errorMessage);
        } finally {
            this.hideProgress();
        }
    }

    isValidFile(file) {
        const validTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/bmp', 'image/tiff'];
        const maxSize = 10 * 1024 * 1024; // 10MB
        
        return validTypes.includes(file.type) && file.size <= maxSize;
    }

    showProgress(fileCount = 0, isFolder = false) {
        this.uploadBtn.disabled = true;
        this.uploadBtn.innerHTML = `
            <span class="loading-spinner me-2"></span>
            Processing...
        `;
        this.progressContainer.style.display = 'block';
        this.progressBar.style.width = '100%';
        
        if (fileCount > 0) {
            const source = isFolder ? 'folder' : 'files';
            this.progressText.textContent = `Analyzing ${fileCount} images from ${source} with AI...`;
        } else {
            this.progressText.textContent = 'Analyzing images with AI...';
        }
    }

    hideProgress() {
        this.uploadBtn.disabled = false;
        this.uploadBtn.innerHTML = `
            <i class="fas fa-search me-2"></i>
            Analyze Images for Boats
        `;
        this.progressContainer.style.display = 'none';
        this.progressBar.style.width = '0%';
    }

    displayResults(results) {
        // Calculate summary statistics
        const totalImages = results.length;
        const boatImages = results.filter(r => r.has_boat === true).length;
        const noBoatImages = results.filter(r => r.has_boat === false).length;
        const errorImages = results.filter(r => r.error).length;

        // Display summary stats
        this.summaryStats.innerHTML = `
            <div class="col-md-3">
                <div class="stat-card total">
                    <h3 class="stat-number">${totalImages}</h3>
                    <p class="stat-label">Total Images</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stat-card boats">
                    <h3 class="stat-number">${boatImages}</h3>
                    <p class="stat-label">With Boats</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stat-card no-boats">
                    <h3 class="stat-number">${noBoatImages}</h3>
                    <p class="stat-label">No Boats</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stat-card">
                    <h3 class="stat-number">${errorImages}</h3>
                    <p class="stat-label">Errors</p>
                </div>
            </div>
        `;

        // Display individual results
        this.imageResults.innerHTML = results.map(result => this.createResultCard(result)).join('');

        // Show results section with animation
        this.resultsSection.style.display = 'block';
        this.resultsSection.classList.add('fade-in');

        // Scroll to results
        this.resultsSection.scrollIntoView({ behavior: 'smooth' });
    }

    createResultCard(result) {
        if (result.error) {
            return `
                <div class="col-md-4 col-lg-3 mb-4">
                    <div class="card result-card error">
                        <div class="card-body text-center">
                            <i class="fas fa-exclamation-triangle text-warning fa-3x mb-3"></i>
                            <h6 class="card-title">${result.filename}</h6>
                            <p class="card-text text-muted small">${result.error}</p>
                        </div>
                    </div>
                </div>
            `;
        }

        const cardClass = result.has_boat ? 'has-boat' : 'no-boat';
        const statusIcon = result.has_boat ? 'fas fa-ship text-success' : 'fas fa-times-circle text-danger';
        const statusText = result.has_boat ? 'Boat Detected' : 'No Boat';
        const confidenceBadge = this.getConfidenceBadge(result.confidence);
        const imageUrl = result.annotated_url || result.original_url;

        return `
            <div class="col-md-4 col-lg-3 mb-4">
                <div class="card result-card ${cardClass}" onclick="app.showImageModal('${result.filename}', '${imageUrl}', ${JSON.stringify(result).replace(/"/g, '&quot;')})">
                    <div class="image-container">
                        <img src="${imageUrl}" alt="${result.filename}" class="result-image">
                        <div class="image-overlay ${result.has_boat ? 'overlay-boat' : 'overlay-no-boat'}">
                            <i class="${result.has_boat ? 'fas fa-ship' : 'fas fa-times'}"></i>
                        </div>
                    </div>
                    <div class="card-body">
                        <h6 class="card-title text-truncate" title="${result.filename}">
                            ${result.filename}
                        </h6>
                        <p class="card-text">
                            <i class="${statusIcon} me-2"></i>
                            ${statusText}
                        </p>
                        <div class="d-flex justify-content-between align-items-center">
                            <span class="confidence-badge ${confidenceBadge.class}">
                                ${confidenceBadge.text}
                            </span>
                            ${result.annotated_url ? '<small class="text-muted"><i class="fas fa-eye me-1"></i>Annotated</small>' : ''}
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    getConfidenceBadge(confidence) {
        if (confidence >= 0.8) {
            return { class: 'confidence-high', text: `${Math.round(confidence * 100)}% confident` };
        } else if (confidence >= 0.6) {
            return { class: 'confidence-medium', text: `${Math.round(confidence * 100)}% confident` };
        } else {
            return { class: 'confidence-low', text: `${Math.round(confidence * 100)}% confident` };
        }
    }

    showImageModal(filename, imageUrl, resultData) {
        const modal = document.getElementById('imageModal');
        const modalTitle = document.getElementById('modalTitle');
        const modalImage = document.getElementById('modalImage');
        const modalDetails = document.getElementById('modalDetails');

        modalTitle.textContent = filename;
        modalImage.src = imageUrl;
        modalImage.alt = filename;

        // Create detailed information
        const details = resultData.detailed_analysis || resultData.details || {};
        const hasBoat = resultData.has_boat;
        const confidence = resultData.confidence;

        modalDetails.innerHTML = `
            <div class="row">
                <div class="col-md-6">
                    <h6>Detection Result</h6>
                    <p class="mb-2">
                        <i class="fas ${hasBoat ? 'fa-ship text-success' : 'fa-times-circle text-danger'} me-2"></i>
                        ${hasBoat ? 'Boat Detected' : 'No Boat Detected'}
                    </p>
                    <p class="mb-2">
                        <strong>Confidence:</strong> ${Math.round(confidence * 100)}%
                    </p>
                    ${details.method ? `<p class="mb-2"><strong>Method:</strong> ${details.method}</p>` : ''}
                </div>
                <div class="col-md-6">
                    <h6>Technical Details</h6>
                    ${details.yolo_boat_confidence !== undefined ? 
                        `<p class="mb-1"><small>YOLO Confidence: ${Math.round(details.yolo_boat_confidence * 100)}%</small></p>` : ''}
                    ${details.detected_objects !== undefined ? 
                        `<p class="mb-1"><small>Objects Detected: ${details.detected_objects}</small></p>` : ''}
                    ${details.water_vs_objects_score !== undefined ? 
                        `<p class="mb-1"><small>Object Score: ${Math.round(details.water_vs_objects_score * 100)}%</small></p>` : ''}
                </div>
            </div>
            ${resultData.annotated_url && resultData.annotated_url !== resultData.original_url ? 
                `<div class="mt-3">
                    <a href="${resultData.original_url}" target="_blank" class="btn btn-outline-primary btn-sm me-2">
                        <i class="fas fa-image me-1"></i>Original Image
                    </a>
                    <a href="${resultData.annotated_url}" target="_blank" class="btn btn-outline-success btn-sm">
                        <i class="fas fa-eye me-1"></i>Annotated Image
                    </a>
                </div>` : 
                `<div class="mt-3">
                    <a href="${resultData.original_url}" target="_blank" class="btn btn-outline-primary btn-sm">
                        <i class="fas fa-image me-1"></i>View Full Size
                    </a>
                </div>`
            }
        `;

        this.imageModal.show();
    }

    showError(message) {
        this.errorMessage.textContent = message;
        this.errorAlert.style.display = 'block';
        this.errorAlert.classList.add('show');
        
        // Auto-hide after 5 seconds
        setTimeout(() => {
            this.hideError();
        }, 5000);
    }

    hideError() {
        this.errorAlert.classList.remove('show');
        setTimeout(() => {
            this.errorAlert.style.display = 'none';
        }, 150);
    }
}

// Initialize the app when the page loads
let app;
document.addEventListener('DOMContentLoaded', function() {
    app = new BoatDetectionApp();
    
    // Add smooth scrolling for navigation links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({ behavior: 'smooth' });
            }
        });
    });
});
