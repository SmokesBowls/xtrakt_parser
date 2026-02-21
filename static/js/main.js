document.addEventListener('DOMContentLoaded', function() {
    // Toggle modules input field based on mode selection
    const modeRadios = document.querySelectorAll('input[name="mode"]');
    const modulesSection = document.getElementById('modulesSection');
    
    if (modeRadios && modulesSection) {
        modeRadios.forEach(radio => {
            radio.addEventListener('change', function() {
                if (this.value === 'direct') {
                    modulesSection.style.display = 'block';
                } else {
                    modulesSection.style.display = 'none';
                }
            });
        });
    }
    
    // Enable tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Syntax highlighting for code blocks
    document.querySelectorAll('pre code').forEach(block => {
        // We're not using a syntax highlighter library for simplicity,
        // but you could add highlight.js or another library here
        
        // Add line numbers
        const lines = block.textContent.split('\n');
        if (lines.length > 1) {
            block.innerHTML = lines.map((line, index) => {
                return `<span class="line">${line}</span>`;
            }).join('\n');
        }
    });
    
    // Copy to clipboard functionality
    document.querySelectorAll('.copy-btn').forEach(button => {
        button.addEventListener('click', function() {
            const textToCopy = this.closest('.card').querySelector('pre').textContent;
            
            navigator.clipboard.writeText(textToCopy).then(() => {
                // Change button text temporarily
                const originalText = this.textContent;
                this.textContent = 'Copied!';
                
                setTimeout(() => {
                    this.textContent = originalText;
                }, 2000);
            });
        });
    });
    
    // Handle tab switching in results
    const moduleLinks = document.querySelectorAll('#module-tabs a');
    moduleLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            
            // Remove active class from all links
            moduleLinks.forEach(l => l.classList.remove('active'));
            
            // Add active class to clicked link
            this.classList.add('active');
            
            // Show corresponding tab
            const tabId = this.getAttribute('href').substring(1);
            document.querySelectorAll('.tab-pane').forEach(tab => {
                tab.classList.remove('show', 'active');
            });
            document.getElementById(tabId).classList.add('show', 'active');
        });
    });
});
