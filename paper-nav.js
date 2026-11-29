// Previous/next publication: the left and right arrow keys, and swipes on
// touch screens.  The targets are the rel="prev"/rel="next" links on the page.
(function () {
    "use strict";

    function go(rel) {
        var link = document.querySelector('a[rel="' + rel + '"]');
        if (link) window.location.href = link.href;
    }

    document.addEventListener("keydown", function (e) {
        if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
        var t = e.target;
        if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
        if (e.key === "ArrowLeft") go("prev");
        else if (e.key === "ArrowRight") go("next");
    });

    // A swipe: one finger, mostly horizontal, at least 60px, within 600ms.
    var start = null;

    // True when the touch starts inside something that scrolls sideways
    // (a wide figure or formula), where a swipe should scroll, not navigate.
    function inScroller(el) {
        for (; el && el !== document.body; el = el.parentElement) {
            if (el.scrollWidth > el.clientWidth + 1) {
                var o = getComputedStyle(el).overflowX;
                if (o === "auto" || o === "scroll") return true;
            }
        }
        return false;
    }

    document.addEventListener("touchstart", function (e) {
        var zoomed = window.visualViewport && window.visualViewport.scale > 1.01;
        if (e.touches.length !== 1 || zoomed || inScroller(e.target)) {
            start = null;
            return;
        }
        var p = e.touches[0];
        start = { x: p.clientX, y: p.clientY, t: Date.now() };
    }, { passive: true });

    document.addEventListener("touchend", function (e) {
        if (!start || e.changedTouches.length !== 1) return;
        var p = e.changedTouches[0];
        var dx = p.clientX - start.x, dy = p.clientY - start.y;
        var quick = Date.now() - start.t < 600;
        start = null;
        if (quick && Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) {
            go(dx < 0 ? "next" : "prev");
        }
    }, { passive: true });

    document.addEventListener("touchcancel", function () { start = null; });
})();
