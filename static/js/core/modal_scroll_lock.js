/* MODAL SCROLL LOCK
   While any modal, dialog or overlay window is open, the page behind it does not scroll. */
(() => {
    const root = document.documentElement;
    const candidates = 'dialog, [role="dialog"], [aria-modal="true"], [class*="modal-overlay"]';
    let locked = false;
    let scheduled = false;

    const isOpen = element => {
        if (element.tagName === 'DIALOG') {
            if (!element.open) return false;
            try {
                if (!element.matches(':modal')) return false;
            } catch (error) {
                // Older browsers without :modal still treat an open dialog as a window.
            }
        }
        const style = window.getComputedStyle(element);
        if (style.display === 'none' || style.visibility === 'hidden') return false;
        const rect = element.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };

    const update = () => {
        scheduled = false;
        const shouldLock = Array.from(document.querySelectorAll(candidates)).some(isOpen);
        // Closing fades can end without a DOM change, so keep checking while locked.
        if (shouldLock) window.setTimeout(schedule, 200);
        if (shouldLock === locked) return;
        locked = shouldLock;
        if (shouldLock) {
            // Keep the page from shifting when a classic scrollbar disappears.
            const hasScrollbar = window.innerWidth > root.clientWidth;
            root.style.overflow = 'hidden';
            root.style.scrollbarGutter = hasScrollbar ? 'stable' : '';
        } else {
            root.style.overflow = '';
            root.style.scrollbarGutter = '';
        }
    };

    const schedule = () => {
        if (scheduled) return;
        scheduled = true;
        window.requestAnimationFrame(update);
    };

    new MutationObserver(mutations => {
        if (mutations.some(mutation => mutation.target !== root)) schedule();
    }).observe(root, {
        subtree: true,
        childList: true,
        attributes: true,
        attributeFilter: ['class', 'hidden', 'open', 'style']
    });
    document.addEventListener('transitionend', schedule, true);
    document.addEventListener('animationend', schedule, true);
    document.addEventListener('close', schedule, true);
    window.addEventListener('resize', schedule);
    schedule();
})();
