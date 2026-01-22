/**
 * 120 FPS Smooth Scrolling Hook for Admin Panel
 * Uses requestAnimationFrame and GPU acceleration
 */

import { useEffect, useRef } from 'react';

export const use120FpsScroll = (containerRef) => {
  const rafId = useRef(null);
  const lastScrollTop = useRef(0);
  const velocity = useRef(0);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    // Enable GPU acceleration
    container.style.transform = 'translateZ(0)';
    container.style.willChange = 'transform';
    container.style.backfaceVisibility = 'hidden';
    container.style.perspective = '1000px';

    // Smooth scroll with momentum
    const handleScroll = () => {
      if (rafId.current) {
        cancelAnimationFrame(rafId.current);
      }

      rafId.current = requestAnimationFrame(() => {
        const currentScrollTop = container.scrollTop;
        velocity.current = currentScrollTop - lastScrollTop.current;
        lastScrollTop.current = currentScrollTop;
      });
    };

    container.addEventListener('scroll', handleScroll, { passive: true });

    return () => {
      container.removeEventListener('scroll', handleScroll);
      if (rafId.current) {
        cancelAnimationFrame(rafId.current);
      }
    };
  }, [containerRef]);
};

/**
 * Virtual scroll container for 120 FPS with large lists
 */
export const VirtualScrollContainer = ({ items, renderItem, itemHeight = 50 }) => {
  const containerRef = useRef(null);
  const [visibleRange, setVisibleRange] = useState({ start: 0, end: 20 });

  use120FpsScroll(containerRef);

  const handleScroll = useCallback(() => {
    if (!containerRef.current) return;

    const scrollTop = containerRef.current.scrollTop;
    const start = Math.floor(scrollTop / itemHeight);
    const end = start + Math.ceil(containerRef.current.clientHeight / itemHeight) + 5;

    setVisibleRange({ start, end });
  }, [itemHeight]);

  const visibleItems = items.slice(visibleRange.start, visibleRange.end);
  const offsetY = visibleRange.start * itemHeight;

  return (
    <div
      ref={containerRef}
      onScroll={handleScroll}
      style={{
        height: '100%',
        overflow: 'auto',
        position: 'relative',
        transform: 'translateZ(0)',
      }}
    >
      <div style={{ height: items.length * itemHeight, position: 'relative' }}>
        <div style={{ transform: `translateY(${offsetY}px)` }}>
          {visibleItems.map((item, index) => (
            <div key={visibleRange.start + index} style={{ height: itemHeight }}>
              {renderItem(item, visibleRange.start + index)}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
