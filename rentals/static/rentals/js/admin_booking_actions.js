// MCOT Rental System - Admin Booking Actions
// This script provides the functionality for the "Quick Actions" buttons in the Booking Admin page.

(function () {
    'use strict';

    // Global handler for Event Delegation
    document.addEventListener('click', function (e) {
        // Find the closest button with the js-action class
        const target = e.target.closest('.js-booking-action');
        if (!target) return;

        e.preventDefault();
        e.stopPropagation();

        const status = target.dataset.status;
        setBookingStatus(status);
    });

    // Helper functions for Modal
    function getModalElements() {
        return {
            overlay: document.getElementById('bookingActionModal'),
            title: document.getElementById('modalTitle'),
            desc: document.getElementById('modalDesc'),
            confirmBtn: document.getElementById('modalConfirmBtn'),
            cancelBtn: document.querySelector('.btn-cancel')
        };
    }

    // Expose close function globally if needed, or handle internal
    window.closeBookingModal = function () {
        const { overlay } = getModalElements();
        if (overlay) {
            overlay.style.display = 'none';
        }
    };

    function setBookingStatus(status) {
        // 1. Find the status select box
        const select = document.querySelector('select[name="status"]');

        if (select) {
            // Label logic
            const label = select.querySelector(`option[value="${status}"]`)?.text || status;

            // Show Custom Modal
            const { overlay, title, desc, confirmBtn, cancelBtn } = getModalElements();

            if (overlay) {
                // Determine icon/color based on status
                let icon = '🤔';
                let color = '#3b82f6';

                if (status === 'pending_deposit') { icon = '📄'; color = '#eab308'; }
                else if (status === 'verification_pending') { icon = '💸'; color = '#3b82f6'; }
                else if (status === 'approved') { icon = '✅'; color = '#10b981'; }
                else if (status === 'problem') { icon = '⚠️'; color = '#ef4444'; }

                // Update Modal Content
                title.innerText = `ยืนยันการเปลี่ยนสถานะ?`;
                desc.innerHTML = `คุณต้องการเปลี่ยนสถานะเป็น <br><b>"${label}"</b> <br>ใช่หรือไม่?`;

                // Update Confirm Button Style
                confirmBtn.style.backgroundColor = color;

                // Show Modal
                overlay.style.display = 'flex';

                // Handle Confirm Click (One-time listener to avoid duplicates)
                confirmBtn.onclick = function () {
                    // Close Modal
                    overlay.style.display = 'none';

                    // Proceed with logic
                    executeStatusChange(select, status);
                };

                // Handle Cancel (already done via onclick in HTML, but good to ensure)
                cancelBtn.onclick = window.closeBookingModal;

            } else {
                // Fallback if modal not present
                if (confirm(`ยืนยันการเปลี่ยนสถานะเป็น "${label}" หรือไม่?`)) {
                    executeStatusChange(select, status);
                }
            }

        } else {
            console.error('Field select[name="status"] not found.');
            alert('ไม่พบช่องเลือกสถานะ (Status field not found). กรุณาตรวจสอบว่าคุณมีสิทธิ์แก้ไขหน้านี้');
        }
    }

    function executeStatusChange(select, status) {
        // Change Value
        select.value = status;
        select.dispatchEvent(new Event('change', { bubbles: true }));
        select.dispatchEvent(new Event('input', { bubbles: true }));

        // Show Feedback
        showLoadingOverlay();

        // Save form
        setTimeout(() => {
            const saveBtn = document.querySelector('input[name="_save"]');
            if (saveBtn) {
                saveBtn.click();
            } else {
                const form = document.querySelector('#booking_form');
                if (form) form.submit();
                else console.error('Cannot find save button or form to submit.');
            }
        }, 100);
    }

    function showLoadingOverlay() {
        if (document.querySelector('.booking-loading-overlay')) return;

        const overlay = document.createElement('div');
        overlay.className = 'booking-loading-overlay';
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(255, 255, 255, 0.8);
            z-index: 99999;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            font-family: sans-serif;
            color: #333;
        `;

        overlay.innerHTML = `
            <div style="font-size: 40px; margin-bottom: 20px;">⏳</div>
            <div style="font-size: 24px; font-weight: bold;">กำลังบันทึกข้อมูล...</div>
        `;

        document.body.appendChild(overlay);
    }

    console.log('Admin Booking Actions v5 loaded.');
})();
